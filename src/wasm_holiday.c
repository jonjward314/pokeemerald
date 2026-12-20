#if WASM

// Christmas extras for the web build.
//
// - In December (Dec 1 to Jan 1 by the game clock), the first time the
//   player walks around outdoors with a Pokemon, Prof. Birch calls on the
//   PokeNav: legendary Pokemon from faraway regions have been seen in Hoenn.
// - From then on (for good, it's saved), the Pokemon in sSightings turn up
//   in the wild at the places below, until that save has caught one.
// - From Christmas Day to New Year's Day, Mom has a present once a year.
//
// The scripts are in data/wasm/holiday_scripts.s.

#include "global.h"
#include "event_data.h"
#include "event_object_movement.h"
#include "field_player_avatar.h"
#include "item.h"
#include "main.h"
#include "overworld.h"
#include "pokedex.h"
#include "pokemon.h"
#include "random.h"
#include "script.h"
#include "wasm_holiday.h"
#include "wasm_rules.h"
#include "constants/event_objects.h"
#include "constants/flags.h"
#include "constants/items.h"
#include "constants/maps.h"
#include "constants/species.h"
#include "constants/vars.h"

// Saved in the game's own unused flag and var, so it travels with the save.
#define FLAG_WASM_LEGENDARY_CALL FLAG_UNUSED_0x020 // Birch has called
#define VAR_WASM_GIFT_YEAR       VAR_UNUSED_0x404E // last Christmas Mom gave a present

extern const u8 WasmHoliday_EventScript_LegendaryCall[];
extern const u8 WasmHoliday_EventScript_MomGift[];

struct Sighting
{
    u16 map;      // MAP_* (group << 8 | num)
    bool8 water;  // FALSE = grass or cave, TRUE = surfing
    u8 percent;   // chance that a wild encounter there is this Pokemon
    u16 species;
    u8 minLevel;
    u8 maxLevel;
};

// Roughly in the order a player reaches them. Starters from other regions
// come early; legendaries sit a bit above the level of the area around them.
static const struct Sighting sSightings[] = {
    // Starters from Kanto and Johto
    { MAP_ROUTE102,          FALSE, 5, SPECIES_BULBASAUR,  5,  7 },
    { MAP_ROUTE103,          FALSE, 5, SPECIES_TOTODILE,   5,  7 },
    { MAP_ROUTE104,          FALSE, 5, SPECIES_CHARMANDER, 6,  8 },
    { MAP_PETALBURG_WOODS,   FALSE, 5, SPECIES_CHIKORITA,  6,  8 },
    { MAP_ROUTE116,          FALSE, 5, SPECIES_CYNDAQUIL,  7,  9 },
    { MAP_ROUTE117,          FALSE, 5, SPECIES_SQUIRTLE,  12, 14 },
    // Legendaries
    { MAP_ROUTE110,          FALSE, 2, SPECIES_RAIKOU,    22, 24 },
    { MAP_FIERY_PATH,        FALSE, 2, SPECIES_MOLTRES,   28, 30 },
    { MAP_JAGGED_PASS,       FALSE, 2, SPECIES_ENTEI,     30, 32 },
    { MAP_NEW_MAUVILLE_INSIDE, FALSE, 2, SPECIES_ZAPDOS,  32, 34 },
    { MAP_ROUTE119,          FALSE, 1, SPECIES_CELEBI,    33, 35 },
    { MAP_ROUTE120,          TRUE,  2, SPECIES_SUICUNE,   35, 37 },
    { MAP_ROUTE121,          FALSE, 1, SPECIES_MEW,       38, 40 },
    { MAP_MT_PYRE_EXTERIOR,  FALSE, 1, SPECIES_HO_OH,     42, 44 },
    { MAP_MT_PYRE_SUMMIT,    FALSE, 1, SPECIES_HO_OH,     42, 44 },
    { MAP_SHOAL_CAVE_LOW_TIDE_ENTRANCE_ROOM, FALSE, 2, SPECIES_ARTICUNO, 42, 44 },
    { MAP_SHOAL_CAVE_LOW_TIDE_INNER_ROOM,    FALSE, 2, SPECIES_ARTICUNO, 42, 44 },
    { MAP_SHOAL_CAVE_LOW_TIDE_STAIRS_ROOM,   FALSE, 2, SPECIES_ARTICUNO, 42, 44 },
    { MAP_SHOAL_CAVE_LOW_TIDE_LOWER_ROOM,    FALSE, 2, SPECIES_ARTICUNO, 42, 44 },
    { MAP_SHOAL_CAVE_LOW_TIDE_ICE_ROOM,      FALSE, 2, SPECIES_ARTICUNO, 42, 44 },
    { MAP_ROUTE128,          TRUE,  1, SPECIES_LUGIA,     50, 52 },
    { MAP_VICTORY_ROAD_1F,   FALSE, 1, SPECIES_MEWTWO,    60, 62 },
    { MAP_VICTORY_ROAD_B1F,  FALSE, 1, SPECIES_MEWTWO,    60, 62 },
    { MAP_VICTORY_ROAD_B2F,  FALSE, 1, SPECIES_MEWTWO,    60, 62 },
};

// The game clock's date (local time from the page, see gWasmRules).
static bool8 GetDate(u16 *year, u8 *month, u8 *day)
{
    // Days since 2000-01-01 to a civil date (Howard Hinnant's algorithm).
    s32 z, era, doe, yoe, doy, mp;

    if (!WasmRtcAvailable())
        return FALSE;
    z = (s32)(gWasmRules.hostSeconds / 86400) + 730425; // days since 0000-03-01
    era = z / 146097;
    doe = z - era * 146097;
    yoe = (doe - doe / 1460 + doe / 36524 - doe / 146096) / 365;
    doy = doe - (365 * yoe + yoe / 4 - yoe / 100);
    mp = (5 * doy + 2) / 153;
    *day = doy - (153 * mp + 2) / 5 + 1;
    *month = mp < 10 ? mp + 3 : mp - 9;
    *year = yoe + era * 400 + (*month <= 2);
    return TRUE;
}

static bool8 InHolidaySeason(void)
{
    u16 year;
    u8 month, day;

    if (!GetDate(&year, &month, &day))
        return FALSE;
    return month == 12 || (month == 1 && day == 1);
}

// Christmas Day to New Year's Day; *giftYear is the Christmas it belongs to.
static bool8 InChristmasWeek(u16 *giftYear)
{
    u16 year;
    u8 month, day;

    if (!GetDate(&year, &month, &day))
        return FALSE;
    if (month == 12 && day >= 25)
        *giftYear = year;
    else if (month == 1 && day == 1)
        *giftYear = year - 1;
    else
        return FALSE;
    return TRUE;
}

static bool8 AlreadyCaught(u16 species)
{
    return GetSetPokedexFlag(SpeciesToNationalPokedexNum(species), FLAG_GET_CAUGHT);
}

bool8 WasmHolidayWildMon(bool8 water, u16 *species, u8 *level)
{
    u32 i;
    u16 map;

    if (!FlagGet(FLAG_WASM_LEGENDARY_CALL))
        return FALSE;
    map = (gSaveBlock1Ptr->location.mapGroup << 8) | (u8)gSaveBlock1Ptr->location.mapNum;
    for (i = 0; i < ARRAY_COUNT(sSightings); i++)
    {
        const struct Sighting *sighting = &sSightings[i];
        if (sighting->map != map || sighting->water != water)
            continue;
        if (AlreadyCaught(sighting->species) || Random() % 100 >= sighting->percent)
            return FALSE;
        *species = sighting->species;
        *level = sighting->minLevel + Random() % (sighting->maxLevel - sighting->minLevel + 1);
        return TRUE;
    }
    return FALSE;
}

// Mew only obeys if it came from an event, so mark the wild one as such.
void WasmHolidayAfterCreateWildMon(void)
{
    bool8 fateful = TRUE;

    if (GetMonData(&gEnemyParty[0], MON_DATA_SPECIES, NULL) == SPECIES_MEW)
        SetMonData(&gEnemyParty[0], MON_DATA_MODERN_FATEFUL_ENCOUNTER, &fateful);
}

// Checked on each step, next to the game's own trainer calls.
bool8 WasmTryHolidayCall(void)
{
    if (FlagGet(FLAG_WASM_LEGENDARY_CALL) || !FlagGet(FLAG_SYS_POKEMON_GET))
        return FALSE;
    if (!IsMapTypeOutdoors(gMapHeader.mapType) || !InHolidaySeason())
        return FALSE;
    if (TestPlayerAvatarFlags(PLAYER_AVATAR_FLAG_SURFING | PLAYER_AVATAR_FLAG_UNDERWATER))
        return FALSE;
    ScriptContext_SetupScript(WasmHoliday_EventScript_LegendaryCall);
    return TRUE;
}

// Talking to Mom in the player's house in Christmas week: her present.
const u8 *WasmHolidayObjectScript(u8 objectEventId, const u8 *script)
{
    u16 giftYear;
    u16 map = (gSaveBlock1Ptr->location.mapGroup << 8) | (u8)gSaveBlock1Ptr->location.mapNum;

    if (gObjectEvents[objectEventId].graphicsId != OBJ_EVENT_GFX_MOM)
        return script;
    if (map != MAP_LITTLEROOT_TOWN_BRENDANS_HOUSE_1F && map != MAP_LITTLEROOT_TOWN_MAYS_HOUSE_1F)
        return script;
    if (!FlagGet(FLAG_SYS_POKEMON_GET) || !InChristmasWeek(&giftYear) || VarGet(VAR_WASM_GIFT_YEAR) == giftYear)
        return script;
    return WasmHoliday_EventScript_MomGift;
}

// callnative from WasmHoliday_EventScript_MomGift once the present is in the bag.
void WasmHoliday_MarkGiftGiven(void)
{
    u16 giftYear;

    if (InChristmasWeek(&giftYear))
        VarSet(VAR_WASM_GIFT_YEAR, giftYear);
}

#endif // WASM
