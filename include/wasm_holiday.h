#ifndef GUARD_WASM_HOLIDAY_H
#define GUARD_WASM_HOLIDAY_H

#if WASM

// Christmas extras for the web build (src/wasm_holiday.c): Prof. Birch's
// PokeNav call about legendary sightings, the legendaries and other-region
// starters that turn up in the wild afterwards, and Mom's Christmas present.

bool8 WasmHolidayWildMon(bool8 water, u16 *species, u8 *level);
void WasmHolidayAfterCreateWildMon(void);
void WasmHolidayAfterBattle(void);
bool8 WasmTryHolidayCall(void);
const u8 *WasmHolidayObjectScript(u8 objectEventId, const u8 *script);

#endif // WASM

#endif // GUARD_WASM_HOLIDAY_H
