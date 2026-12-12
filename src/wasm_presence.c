#if WASM
// Other family players on the map.
//
// web/presence.js keeps a WebSocket open to the family presence server
// (worker/presence.js). Each frame it:
//   - reads this game's spot on the map from sSelf and sends it when it
//     changes, and
//   - writes where the other players are into sRemotes, one slot each, then
//     calls WasmPresenceUpdate.
//
// WasmPresenceUpdate shows each other player who is on the same map as an
// ordinary object event that looks like the rival Brendan or May, and walks
// it one tile at a time to the spot the browser asked for. These objects use
// local ids that no map uses (WASM_PRESENCE_LOCALID_BASE and up). The player
// walks through them, talking to them does nothing, and they never take one
// of the last few object slots that a map script might need.
//
// Everything here only touches the game while the overworld is running.

#include "global.h"
#include "event_data.h"
#include "event_object_movement.h"
#include "field_player_avatar.h"
#include "fieldmap.h"
#include "link.h"
#include "main.h"
#include "overworld.h"
#include "script.h"
#include "sprite.h"
#include "constants/event_objects.h"
#include "constants/event_object_movement.h"
#include "constants/trainer_types.h"

#define WASM_PRESENCE_MAX_REMOTES 7
// Below LOCALID_BERRY_BLENDER_PLAYER_END - MAX_RFU_PLAYERS (236), and above
// any local id a map uses.
#define WASM_PRESENCE_LOCALID_BASE 0xE0
// Object event slots left free for the map's own scripts.
#define WASM_PRESENCE_FREE_SLOTS 4

enum {
    FORM_NORMAL,
    FORM_MACH_BIKE,
    FORM_ACRO_BIKE,
    FORM_SURFING,
};

enum {
    SPEED_WALK,
    SPEED_RUN,
    SPEED_FASTER,
    SPEED_FAST,
};

// Shared with web/presence.js: one array of s16 each, read and written by
// field index.
enum {
    SELF_VALID,
    SELF_MAP_GROUP,
    SELF_MAP_NUM,
    SELF_X,
    SELF_Y,
    SELF_FACING,
    SELF_GENDER,
    SELF_FORM,
    SELF_SPEED,
    SELF_ELEVATION,
    SELF_FIELDS = 16,
};

enum {
    // Written by the browser.
    REMOTE_ACTIVE,
    REMOTE_MAP_GROUP,
    REMOTE_MAP_NUM,
    REMOTE_X,
    REMOTE_Y,
    REMOTE_FACING,
    REMOTE_GENDER,
    REMOTE_FORM,
    REMOTE_SPEED,
    REMOTE_ELEVATION,
    // Written by the game.
    REMOTE_SHOWN,     // 1 while this player's object is on screen
    REMOTE_SCREEN_X,  // centre of the sprite, in GBA screen pixels
    REMOTE_SCREEN_Y,  // top of the sprite
    REMOTE_READY,     // 1 when the object stands still on its spot (send the next one)
    // Written by the browser.
    REMOTE_AVATAR,    // OBJ_EVENT_GFX_* the player picked to walk as, 0 for Brendan/May
    REMOTE_FIELDS = 16,
};

static s16 sSelf[SELF_FIELDS];
// OBJ_EVENT_GFX_* this player walks as (More > Your look), 0 for Brendan/May.
static u8 sOwnAvatar;
static u8 sLastOwnLook;
static s16 sRemotes[WASM_PRESENCE_MAX_REMOTES][REMOTE_FIELDS];

void WasmRemoveObjectEvent(u8 objectEventId);
u8 GetPlayerAvatarGraphicsIdByStateIdAndGender(u8 state, u8 gender); // field_player_avatar.c

s16 *WasmPresenceSelf(void)
{
    return sSelf;
}

s16 *WasmPresenceRemotes(void)
{
    return &sRemotes[0][0];
}

u32 WasmPresenceMaxRemotes(void)
{
    return WASM_PRESENCE_MAX_REMOTES;
}

void WasmPresenceSetOwnAvatar(u32 graphicsId)
{
    sOwnAvatar = graphicsId < NUM_OBJ_EVENT_GFX ? graphicsId : 0;
}

bool8 WasmIsPresenceObjectEvent(const struct ObjectEvent *objectEvent)
{
    return objectEvent->localId >= WASM_PRESENCE_LOCALID_BASE
        && objectEvent->localId < WASM_PRESENCE_LOCALID_BASE + WASM_PRESENCE_MAX_REMOTES;
}

static bool8 InOverworld(void)
{
    return gMain.callback2 == CB2_Overworld && !gReceivedRemoteLinkPlayers;
}

static void UpdateSelf(void)
{
    struct ObjectEvent *player;
    u8 flags;

    if (!InOverworld())
        return; // Keep the last spot while in a menu, battle or warp.

    player = &gObjectEvents[gPlayerAvatar.objectEventId];
    flags = gPlayerAvatar.flags;
    sSelf[SELF_VALID] = 1;
    sSelf[SELF_MAP_GROUP] = gSaveBlock1Ptr->location.mapGroup;
    sSelf[SELF_MAP_NUM] = gSaveBlock1Ptr->location.mapNum;
    sSelf[SELF_X] = player->currentCoords.x;
    sSelf[SELF_Y] = player->currentCoords.y;
    sSelf[SELF_FACING] = player->facingDirection;
    sSelf[SELF_GENDER] = gSaveBlock2Ptr->playerGender;
    sSelf[SELF_ELEVATION] = player->currentElevation;

    if (flags & PLAYER_AVATAR_FLAG_MACH_BIKE)
    {
        sSelf[SELF_FORM] = FORM_MACH_BIKE;
        sSelf[SELF_SPEED] = SPEED_FASTER;
    }
    else if (flags & PLAYER_AVATAR_FLAG_ACRO_BIKE)
    {
        sSelf[SELF_FORM] = FORM_ACRO_BIKE;
        sSelf[SELF_SPEED] = SPEED_FAST;
    }
    else if (flags & PLAYER_AVATAR_FLAG_SURFING)
    {
        sSelf[SELF_FORM] = FORM_SURFING;
        sSelf[SELF_SPEED] = SPEED_FAST;
    }
    else
    {
        sSelf[SELF_FORM] = FORM_NORMAL;
        sSelf[SELF_SPEED] = (flags & PLAYER_AVATAR_FLAG_DASH) ? SPEED_RUN : SPEED_WALK;
    }
}

// A trainer look picked in More (web/avatars.js), used on foot only.
static bool8 UsesAvatar(const s16 *remote)
{
    return remote[REMOTE_FORM] == FORM_NORMAL
        && remote[REMOTE_AVATAR] > 0 && remote[REMOTE_AVATAR] < NUM_OBJ_EVENT_GFX;
}

// On foot, the player walks as the trainer they picked. Swaps the sprite
// whenever it is the plain Brendan/May one (after a map load, getting off a
// bike, ...) or a picked look that has since changed, never mid-step.
static void UpdateOwnLook(void)
{
    struct ObjectEvent *player = &gObjectEvents[gPlayerAvatar.objectEventId];
    u8 normal = GetPlayerAvatarGraphicsIdByStateIdAndGender(PLAYER_AVATAR_STATE_NORMAL, gSaveBlock2Ptr->playerGender);
    u8 wanted = sOwnAvatar ? sOwnAvatar : normal;

    if (!(gPlayerAvatar.flags & PLAYER_AVATAR_FLAG_ON_FOOT) || player->graphicsId == wanted)
        return;
    if (player->graphicsId != normal && player->graphicsId != sLastOwnLook)
        return; // A field move, fishing, watering...: leave the game's own pose.
    if (ObjectEventIsHeldMovementActive(player) && !player->heldMovementFinished)
        return;
    ObjectEventSetGraphicsId(player, wanted);
    ObjectEventTurn(player, player->facingDirection);
    sLastOwnLook = wanted;
}

static u8 GraphicsFor(const s16 *remote)
{
    bool8 female = remote[REMOTE_GENDER] == FEMALE;

    switch (remote[REMOTE_FORM])
    {
    case FORM_MACH_BIKE:
        return female ? OBJ_EVENT_GFX_RIVAL_MAY_MACH_BIKE : OBJ_EVENT_GFX_RIVAL_BRENDAN_MACH_BIKE;
    case FORM_ACRO_BIKE:
        return female ? OBJ_EVENT_GFX_RIVAL_MAY_ACRO_BIKE : OBJ_EVENT_GFX_RIVAL_BRENDAN_ACRO_BIKE;
    case FORM_SURFING:
        return female ? OBJ_EVENT_GFX_RIVAL_MAY_SURFING : OBJ_EVENT_GFX_RIVAL_BRENDAN_SURFING;
    default:
        if (UsesAvatar(remote))
            return remote[REMOTE_AVATAR];
        return female ? OBJ_EVENT_GFX_RIVAL_MAY_NORMAL : OBJ_EVENT_GFX_RIVAL_BRENDAN_NORMAL;
    }
}

static u8 Facing(const s16 *remote)
{
    u8 facing = remote[REMOTE_FACING];
    return (facing >= DIR_SOUTH && facing <= DIR_EAST) ? facing : DIR_SOUTH;
}

static bool8 OnThisMap(const s16 *remote)
{
    return remote[REMOTE_ACTIVE]
        && remote[REMOTE_MAP_GROUP] == gSaveBlock1Ptr->location.mapGroup
        && remote[REMOTE_MAP_NUM] == gSaveBlock1Ptr->location.mapNum;
}

// Same area RemoveObjectEventsOutsideView keeps, so a spawned object isn't
// removed again on the next camera step.
static bool8 InView(s16 x, s16 y)
{
    return x >= gSaveBlock1Ptr->pos.x - 2 && x <= gSaveBlock1Ptr->pos.x + 17
        && y >= gSaveBlock1Ptr->pos.y && y <= gSaveBlock1Ptr->pos.y + 16;
}

static u8 FreeObjectEventSlots(void)
{
    u8 i, count = 0;

    for (i = 0; i < OBJECT_EVENTS_COUNT; i++)
    {
        if (!gObjectEvents[i].active)
            count++;
    }
    return count;
}

// Removes presence objects that no longer belong here: the player left, went
// to another map, or this map was loaded from a save that had them in it.
static void RemoveStaleObjects(void)
{
    u8 i;

    for (i = 0; i < OBJECT_EVENTS_COUNT; i++)
    {
        struct ObjectEvent *objectEvent = &gObjectEvents[i];
        const s16 *remote;

        if (!objectEvent->active || !WasmIsPresenceObjectEvent(objectEvent))
            continue;
        remote = sRemotes[objectEvent->localId - WASM_PRESENCE_LOCALID_BASE];
        if (!OnThisMap(remote)
         || objectEvent->mapGroup != gSaveBlock1Ptr->location.mapGroup
         || objectEvent->mapNum != gSaveBlock1Ptr->location.mapNum)
            WasmRemoveObjectEvent(i);
    }
}

static u8 SpawnRemote(u8 slot, const s16 *remote)
{
    struct ObjectEventTemplate template = {0};
    u8 objectEventId;

    template.localId = WASM_PRESENCE_LOCALID_BASE + slot;
    template.graphicsId = GraphicsFor(remote);
    template.kind = OBJ_KIND_NORMAL;
    template.x = remote[REMOTE_X] - MAP_OFFSET;
    template.y = remote[REMOTE_Y] - MAP_OFFSET;
    template.elevation = remote[REMOTE_ELEVATION];
    template.movementType = MOVEMENT_TYPE_NONE;
    template.trainerType = TRAINER_TYPE_NONE;
    objectEventId = SpawnSpecialObjectEvent(&template);
    if (objectEventId < OBJECT_EVENTS_COUNT)
        ObjectEventTurn(&gObjectEvents[objectEventId], Facing(remote));
    return objectEventId;
}

static u8 StepAction(u8 direction, u8 speed, bool8 avatar)
{
    // Other trainers' sprites have no running frames.
    if (avatar && speed == SPEED_RUN)
        speed = SPEED_FAST;
    switch (speed)
    {
    case SPEED_RUN:
        return GetPlayerRunMovementAction(direction);
    case SPEED_FASTER:
        return GetWalkFasterMovementAction(direction);
    case SPEED_FAST:
        return GetWalkFastMovementAction(direction);
    default:
        return GetWalkNormalMovementAction(direction);
    }
}

static void MoveRemote(struct ObjectEvent *objectEvent, s16 *remote)
{
    s16 dx = remote[REMOTE_X] - objectEvent->currentCoords.x;
    s16 dy = remote[REMOTE_Y] - objectEvent->currentCoords.y;
    s16 distance = (dx < 0 ? -dx : dx) + (dy < 0 ? -dy : dy);
    u8 direction;
    u8 graphicsId = GraphicsFor(remote);

    if (ObjectEventIsHeldMovementActive(objectEvent) && !objectEvent->heldMovementFinished)
        return;
    ObjectEventClearHeldMovementIfFinished(objectEvent);

    if (objectEvent->graphicsId != graphicsId)
        ObjectEventSetGraphicsId(objectEvent, graphicsId);
    objectEvent->currentElevation = remote[REMOTE_ELEVATION];

    if (distance == 0)
    {
        if (objectEvent->facingDirection != Facing(remote))
            ObjectEventSetHeldMovement(objectEvent, GetFaceDirectionMovementAction(Facing(remote)));
        else
            remote[REMOTE_READY] = 1;
        return;
    }

    if (dx > 0)
        direction = DIR_EAST;
    else if (dx < 0)
        direction = DIR_WEST;
    else if (dy > 0)
        direction = DIR_SOUTH;
    else
        direction = DIR_NORTH;

    if (distance == 1)
        ObjectEventSetHeldMovement(objectEvent, StepAction(direction, remote[REMOTE_SPEED], UsesAvatar(remote)));
    else if (distance == 2 && (dx == 0 || dy == 0))
        ObjectEventSetHeldMovement(objectEvent, GetJump2MovementAction(direction)); // a ledge
    else
    {
        MoveObjectEventToMapCoords(objectEvent, remote[REMOTE_X], remote[REMOTE_Y]);
        ObjectEventTurn(objectEvent, Facing(remote));
    }
}

static void UpdateLabel(s16 *remote, struct ObjectEvent *objectEvent)
{
    struct Sprite *sprite = &gSprites[objectEvent->spriteId];

    if (objectEvent->invisible || objectEvent->offScreen || sprite->invisible)
        return;
    remote[REMOTE_SHOWN] = 1;
    remote[REMOTE_SCREEN_X] = sprite->x + sprite->x2 + gSpriteCoordOffsetX;
    // The top few rows of a trainer sprite are empty; put the name just above the hat.
    remote[REMOTE_SCREEN_Y] = sprite->y + sprite->y2 + sprite->centerToCornerVecY + gSpriteCoordOffsetY + 6;
}

void WasmPresenceUpdate(void)
{
    u8 slot;
    bool8 canSpawn;

    UpdateSelf();
    for (slot = 0; slot < WASM_PRESENCE_MAX_REMOTES; slot++)
    {
        sRemotes[slot][REMOTE_SHOWN] = 0;
        sRemotes[slot][REMOTE_READY] = 0;
    }
    if (!InOverworld())
        return;

    UpdateOwnLook();
    RemoveStaleObjects();
    canSpawn = !ArePlayerFieldControlsLocked();
    for (slot = 0; slot < WASM_PRESENCE_MAX_REMOTES; slot++)
    {
        s16 *remote = sRemotes[slot];
        u8 objectEventId;

        if (!OnThisMap(remote))
        {
            remote[REMOTE_READY] = 1;
            continue;
        }
        objectEventId = GetObjectEventIdByLocalIdAndMap(WASM_PRESENCE_LOCALID_BASE + slot,
                                                        gSaveBlock1Ptr->location.mapNum,
                                                        gSaveBlock1Ptr->location.mapGroup);
        if (objectEventId >= OBJECT_EVENTS_COUNT)
        {
            // Not shown, so there is nothing to walk: jump straight to the
            // newest spot.
            remote[REMOTE_READY] = 1;
            if (!canSpawn || !InView(remote[REMOTE_X], remote[REMOTE_Y])
             || FreeObjectEventSlots() <= WASM_PRESENCE_FREE_SLOTS)
                continue;
            objectEventId = SpawnRemote(slot, remote);
            if (objectEventId >= OBJECT_EVENTS_COUNT)
                continue;
        }
        MoveRemote(&gObjectEvents[objectEventId], remote);
        UpdateLabel(remote, &gObjectEvents[objectEventId]);
    }
}

#endif // WASM
