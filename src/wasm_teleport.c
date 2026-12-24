#if WASM
// Admin teleport: Fly without a Pokémon.
//
// The page's More menu shows "Teleport" only to the game admin's own player
// (web/app.js). It opens the game's Fly map with every town open, visited or
// not; picking one lands the player there with the normal Fly arrival, and B
// goes back to where they were. The Fly map side is in src/region_map.c and
// the landing in src/field_effect.c, both under gWasmTeleport.
//
// web/app.js calls WasmTeleport between frames. Like the trade evolution, it
// only starts from the overworld while the player is free to move.

#include "global.h"
#include "event_object_movement.h"
#include "field_screen_effect.h"
#include "field_weather.h"
#include "link.h"
#include "main.h"
#include "overworld.h"
#include "palette.h"
#include "region_map.h"
#include "script.h"
#include "task.h"
#include "constants/rgb.h"

extern bool8 gWasmTeleport;

static void Task_WasmTeleport(u8 taskId);

static bool32 IsFreeInOverworld(void)
{
    return gMain.callback2 == CB2_Overworld
        && gMain.callback1 == CB1_Overworld
        && !ArePlayerFieldControlsLocked()
        && !ScriptContext_IsEnabled()
        && !gPaletteFade.active
        && !gReceivedRemoteLinkPlayers
        && FuncIsActiveTask(Task_WasmTeleport) == FALSE;
}

static void Task_WasmTeleport(u8 taskId)
{
    if (gPaletteFade.active)
        return;
    DestroyTask(taskId);
    PlayRainStoppingSoundEffect();
    CleanupOverworldWindowsAndTilemaps();
    gWasmTeleport = TRUE;
    SetMainCallback2(CB2_OpenFlyMap);
}

// 0 = Fly map opening, 1 = not now (walk around freely first).
u32 WasmTeleport(void)
{
    if (!IsFreeInOverworld())
        return 1;
    LockPlayerFieldControls();
    FreezeObjectEvents();
    BeginNormalPaletteFade(PALETTES_ALL, 0, 0, 16, RGB_BLACK);
    CreateTask(Task_WasmTeleport, 10);
    return 0;
}

#endif // WASM
