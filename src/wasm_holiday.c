#if WASM

// Christmas extras for the web build. Everything here only happens in
// holiday mode (gWasmRules.holiday), which the admin page sets: on from
// December 1 to New Year's Day by default, or switched on or off.
//
// - In holiday mode, the first time the
//   player walks around outdoors with a Pokemon, Prof. Birch calls on the
//   PokeNav: legendary Pokemon from faraway regions have been seen in Hoenn.
// - From then on (in holiday mode), the Pokemon in sSightings turn up
//   in the wild at the places below, until that save has caught one.
// - Each different day the player plays in holiday mode makes legendaries
//   more likely (+3% per day, up to +30% after 10 days). Missed days don't
//   lose anything; the count only starts over the next December.
// - Every battle won (wild or trainer) and every Pokemon caught adds +3%
//   to the chance of a legendary or rare Pokemon, up to 50%: at the spots
//   below, and anywhere else as a surprise visit from one this save hasn't
//   caught. Catching one of them starts the bonus over.
// - Legendaries and rare Pokemon met this way can't end the battle on their
//   own: Whirlwind, Roar and Teleport become Swift.
// - Safety net: every 10th wild encounter (grass, caves or surfing,
//   anywhere) is a legendary they haven't caught, at about the area's level.
// - From Christmas Day to New Year's Day (or any day the admin has holiday
//   mode switched on), Mom has a present once a year.
//
// The scripts are in data/wasm/holiday_scripts.s.

#include "global.h"
#include "battle.h"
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
#include "constants/battle.h"
#include "constants/moves.h"
#include "constants/maps.h"
#include "constants/species.h"
#include "constants/vars.h"

// Saved in the game's own unused flag and var, so it travels with the save.
#define FLAG_WASM_LEGENDARY_CALL FLAG_UNUSED_0x020 // Birch has called
#define VAR_WASM_GIFT_YEAR       VAR_UNUSED_0x404E // last Christmas Mom gave a present
#define VAR_WASM_SEASON_DAYS     VAR_UNUSED_0x4083 // days played this holiday season
#define VAR_WASM_LAST_DAY        VAR_UNUSED_0x408B // last day played (days since 2000)
#define VAR_WASM_PITY            VAR_UNUSED_0x4091 // wild encounters since the last legendary
#define VAR_WASM_WIN_BONUS       VAR_UNUSED_0x409B // bonus from battles won and catches, in tenths of a percent

// Legendary odds bonus, in tenths of a percent.
#define BONUS_PER_DAY  30  // +3% for each day played
#define MAX_BONUS      300 // up to +30%
#define PITY_ENCOUNTERS 10 // safety net: every 10th wild encounter
#define WIN_BONUS_STEP  30  // +3% for each battle won or Pokemon caught
#define MAX_CHANCE      500 // no chance goes above 50%

extern const u8 WasmHoliday_EventScript_LegendaryCall[];
extern const u8 WasmHoliday_EventScript_MomGift[];

struct Sighting
{
    u16 map;      // MAP_* (group << 8 | num)
    bool8 water;  // FALSE = grass or cave, TRUE = surfing
    u8 percent;   // chance that a wild encounter there is this Pokemon
    bool8 legendary; // gets the days-played bonus
    u16 species;
    u8 minLevel;
    u8 maxLevel;
};

// Roughly in the order a player reaches them. Starters from other regions
// come early; legendaries sit a bit above the level of the area around them.
static const struct Sighting sSightings[] = {
    // Starters from Kanto and Johto
    { MAP_ROUTE102,          FALSE, 5, FALSE, SPECIES_BULBASAUR,  5,  7 },
    { MAP_ROUTE103,          FALSE, 5, FALSE, SPECIES_TOTODILE,   5,  7 },
    { MAP_ROUTE104,          FALSE, 5, FALSE, SPECIES_CHARMANDER, 6,  8 },
    { MAP_PETALBURG_WOODS,   FALSE, 5, FALSE, SPECIES_CHIKORITA,  6,  8 },
    { MAP_ROUTE116,          FALSE, 5, FALSE, SPECIES_CYNDAQUIL,  7,  9 },
    { MAP_ROUTE117,          FALSE, 5, FALSE, SPECIES_SQUIRTLE,  12, 14 },
    // Legendaries
    { MAP_ROUTE110,          FALSE, 5, TRUE,  SPECIES_RAIKOU,    22, 24 },
    { MAP_FIERY_PATH,        FALSE, 5, TRUE,  SPECIES_MOLTRES,   28, 30 },
    { MAP_JAGGED_PASS,       FALSE, 5, TRUE,  SPECIES_ENTEI,     30, 32 },
    { MAP_NEW_MAUVILLE_INSIDE, FALSE, 5, TRUE,  SPECIES_ZAPDOS,  32, 34 },
    { MAP_ROUTE119,          FALSE, 5, TRUE,  SPECIES_CELEBI,    33, 35 },
    { MAP_ROUTE120,          TRUE,  5, TRUE,  SPECIES_SUICUNE,   35, 37 },
    { MAP_ROUTE121,          FALSE, 5, TRUE,  SPECIES_MEW,       38, 40 },
    { MAP_MT_PYRE_EXTERIOR,  FALSE, 5, TRUE,  SPECIES_HO_OH,     42, 44 },
    { MAP_MT_PYRE_SUMMIT,    FALSE, 5, TRUE,  SPECIES_HO_OH,     42, 44 },
    { MAP_SHOAL_CAVE_LOW_TIDE_ENTRANCE_ROOM, FALSE, 5, TRUE,  SPECIES_ARTICUNO, 42, 44 },
    { MAP_SHOAL_CAVE_LOW_TIDE_INNER_ROOM,    FALSE, 5, TRUE,  SPECIES_ARTICUNO, 42, 44 },
    { MAP_SHOAL_CAVE_LOW_TIDE_STAIRS_ROOM,   FALSE, 5, TRUE,  SPECIES_ARTICUNO, 42, 44 },
    { MAP_SHOAL_CAVE_LOW_TIDE_LOWER_ROOM,    FALSE, 5, TRUE,  SPECIES_ARTICUNO, 42, 44 },
    { MAP_SHOAL_CAVE_LOW_TIDE_ICE_ROOM,      FALSE, 5, TRUE,  SPECIES_ARTICUNO, 42, 44 },
    { MAP_ROUTE128,          TRUE,  5, TRUE,  SPECIES_LUGIA,     50, 52 },
    { MAP_VICTORY_ROAD_1F,   FALSE, 5, TRUE,  SPECIES_MEWTWO,    60, 62 },
    { MAP_VICTORY_ROAD_B1F,  FALSE, 5, TRUE,  SPECIES_MEWTWO,    60, 62 },
    { MAP_VICTORY_ROAD_B2F,  FALSE, 5, TRUE,  SPECIES_MEWTWO,    60, 62 },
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

static bool8 HolidayMode(void)
{
    return gWasmRules.holiday != 0;
}

// Christmas Day to New Year's Day in holiday mode, or any day the admin has
// switched it on; *giftYear is the Christmas the present belongs to.
static bool8 InChristmasWeek(u16 *giftYear)
{
    u16 year;
    u8 month, day;

    if (!HolidayMode() || !GetDate(&year, &month, &day))
        return FALSE;
    if (month == 12 && day >= 25)
        *giftYear = year;
    else if (month == 1 && day == 1)
        *giftYear = year - 1;
    else if (gWasmRules.holiday == 2)
        *giftYear = (month == 1) ? year - 1 : year;
    else
        return FALSE;
    return TRUE;
}

static bool8 AlreadyCaught(u16 species)
{
    return GetSetPokedexFlag(SpeciesToNationalPokedexNum(species), FLAG_GET_CAUGHT);
}

// Chance in tenths of a percent.
static u32 Chance(const struct Sighting *sighting)
{
    u32 chance = sighting->percent * 10;
    u32 bonus;

    if (sighting->legendary)
    {
        bonus = VarGet(VAR_WASM_SEASON_DAYS) * BONUS_PER_DAY;
        chance += bonus > MAX_BONUS ? MAX_BONUS : bonus;
    }
    chance += VarGet(VAR_WASM_WIN_BONUS);
    return chance > MAX_CHANCE ? MAX_CHANCE : chance;
}

// Counts each different day played in holiday mode. A gap of more
// than 40 days means last season's count, so it starts over.
static void CountSeasonDay(void)
{
    u16 today, last, days;

    if (!HolidayMode())
        return;
    today = gWasmRules.hostSeconds / 86400;
    last = VarGet(VAR_WASM_LAST_DAY);
    if (today == last)
        return;
    days = VarGet(VAR_WASM_SEASON_DAYS);
    if (last == 0 || today < last || today - last > 40)
        days = 0;
    if (days < 0xFF)
        days++;
    VarSet(VAR_WASM_SEASON_DAYS, days);
    VarSet(VAR_WASM_LAST_DAY, today);
}

// A random Pokemon from sSightings this save hasn't caught: only the
// legendaries, or the rare starters too.
static u16 RandomUncaught(bool8 legendaryOnly)
{
    u16 choices[ARRAY_COUNT(sSightings)];
    u32 i, j, count = 0;

    for (i = 0; i < ARRAY_COUNT(sSightings); i++)
    {
        if ((legendaryOnly && !sSightings[i].legendary) || AlreadyCaught(sSightings[i].species))
            continue;
        for (j = 0; j < count && choices[j] != sSightings[i].species; j++)
            ;
        if (j == count)
            choices[count++] = sSightings[i].species;
    }
    return count ? choices[Random() % count] : SPECIES_NONE;
}

static bool8 IsSightingLegendary(u16 species)
{
    u32 i;

    for (i = 0; i < ARRAY_COUNT(sSightings); i++)
        if (sSightings[i].legendary && sSightings[i].species == species)
            return TRUE;
    return FALSE;
}

static bool8 TrySighting(bool8 water, u16 *species, u8 *level)
{
    u32 i;
    u16 map = (gSaveBlock1Ptr->location.mapGroup << 8) | (u8)gSaveBlock1Ptr->location.mapNum;

    for (i = 0; i < ARRAY_COUNT(sSightings); i++)
    {
        const struct Sighting *sighting = &sSightings[i];
        if (sighting->map != map || sighting->water != water)
            continue;
        if (AlreadyCaught(sighting->species) || Random() % 1000 >= Chance(sighting))
            return FALSE;
        *species = sighting->species;
        *level = sighting->minLevel + Random() % (sighting->maxLevel - sighting->minLevel + 1);
        return TRUE;
    }
    return FALSE;
}

// The safety net: counts wild encounters in holiday mode and makes every
// PITY_ENCOUNTERS-th one a legendary the player hasn't caught yet, at the
// area's level plus 5.
static bool8 TrySafetyNet(u16 *species, u8 *level)
{
    u16 pity;
    u16 legendary;

    if (!HolidayMode())
        return FALSE;
    pity = VarGet(VAR_WASM_PITY) + 1;
    if (pity < PITY_ENCOUNTERS || (legendary = RandomUncaught(TRUE)) == SPECIES_NONE)
    {
        VarSet(VAR_WASM_PITY, pity);
        return FALSE;
    }
    *species = legendary;
    *level = *level + 5 > MAX_LEVEL ? MAX_LEVEL : *level + 5;
    return TRUE;
}

// Anywhere: the bonus from wins and catches is the chance that a wild
// Pokemon is a legendary or rare Pokemon this save hasn't caught.
static bool8 TrySurpriseVisit(u16 *species, u8 *level)
{
    u32 chance = VarGet(VAR_WASM_WIN_BONUS);
    u16 visitor;

    if (chance > MAX_CHANCE)
        chance = MAX_CHANCE;
    if (Random() % 1000 >= chance || (visitor = RandomUncaught(FALSE)) == SPECIES_NONE)
        return FALSE;
    *species = visitor;
    *level = *level + 5 > MAX_LEVEL ? MAX_LEVEL : *level + 5;
    return TRUE;
}

static bool8 IsSightingSpecies(u16 species)
{
    u32 i;

    for (i = 0; i < ARRAY_COUNT(sSightings); i++)
        if (sSightings[i].species == species)
            return TRUE;
    return FALSE;
}

bool8 WasmHolidayWildMon(bool8 water, u16 *species, u8 *level)
{
    bool8 found;

    if (!HolidayMode() || !FlagGet(FLAG_WASM_LEGENDARY_CALL))
        return FALSE;
    found = TrySighting(water, species, level);
    if (!found)
        found = TrySurpriseVisit(species, level);
    if (!found)
        found = TrySafetyNet(species, level);
    if (found && IsSightingLegendary(*species))
        VarSet(VAR_WASM_PITY, 0);
    return found;
}

static bool8 IsEscapeMove(u16 move)
{
    return move == MOVE_WHIRLWIND || move == MOVE_ROAR || move == MOVE_TELEPORT;
}

// Mew only obeys if it came from an event, so mark the wild one as such.
// And so the kids get a fair try at catching them, these Pokemon lose any
// move that ends a wild battle by itself (Lugia and Ho-Oh know Whirlwind,
// the legendary dogs Roar).
void WasmHolidayAfterCreateWildMon(void)
{
    struct Pokemon *mon = &gEnemyParty[0];
    u16 species = GetMonData(mon, MON_DATA_SPECIES, NULL);
    u16 moves[MAX_MON_MOVES];
    u8 pp[MAX_MON_MOVES];
    u32 i, count = 0;
    bool8 fateful = TRUE;

    if (species == SPECIES_MEW)
        SetMonData(mon, MON_DATA_MODERN_FATEFUL_ENCOUNTER, &fateful);
    if (!IsSightingSpecies(species))
        return;

    // Each such move becomes Swift (a plain attack), or is dropped if it
    // already knows Swift. A low-level Lugia knows only Whirlwind.
    for (i = 0; i < MAX_MON_MOVES; i++)
    {
        u16 move = GetMonData(mon, MON_DATA_MOVE1 + i, NULL);
        u8 movePp = GetMonData(mon, MON_DATA_PP1 + i, NULL);
        u32 j;

        if (move == MOVE_NONE)
            continue;
        if (IsEscapeMove(move))
        {
            move = MOVE_SWIFT;
            movePp = gBattleMoves[MOVE_SWIFT].pp;
        }
        for (j = 0; j < count && moves[j] != move; j++)
            ;
        if (j < count)
            continue;
        moves[count] = move;
        pp[count] = movePp;
        count++;
    }
    for (i = 0; i < MAX_MON_MOVES; i++)
    {
        u16 move = i < count ? moves[i] : MOVE_NONE;
        u8 movePp = i < count ? pp[i] : 0;
        SetMonData(mon, MON_DATA_MOVE1 + i, &move);
        SetMonData(mon, MON_DATA_PP1 + i, &movePp);
    }
}

// After every wild or trainer battle (src/battle_setup.c): a win or a
// catch raises the bonus, and catching a legendary or rare Pokemon
// starts it over.
void WasmHolidayAfterBattle(void)
{
    u16 bonus;

    if (!HolidayMode() || !FlagGet(FLAG_WASM_LEGENDARY_CALL))
        return;
    if (gBattleOutcome == B_OUTCOME_CAUGHT && IsSightingSpecies(GetMonData(&gEnemyParty[0], MON_DATA_SPECIES, NULL)))
    {
        VarSet(VAR_WASM_WIN_BONUS, 0);
        return;
    }
    if (gBattleOutcome != B_OUTCOME_WON && gBattleOutcome != B_OUTCOME_CAUGHT)
        return;
    bonus = VarGet(VAR_WASM_WIN_BONUS) + WIN_BONUS_STEP;
    VarSet(VAR_WASM_WIN_BONUS, bonus > MAX_CHANCE ? MAX_CHANCE : bonus);
}

// Checked on each step, next to the game's own trainer calls.
bool8 WasmTryHolidayCall(void)
{
    if (!FlagGet(FLAG_SYS_POKEMON_GET))
        return FALSE;
    CountSeasonDay();
    if (FlagGet(FLAG_WASM_LEGENDARY_CALL))
        return FALSE;
    if (!IsMapTypeOutdoors(gMapHeader.mapType) || !HolidayMode())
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
