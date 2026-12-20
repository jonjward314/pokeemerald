@ Christmas extras (WASM build only; see src/wasm_holiday.c). Built by the
@ wasm Makefile rules, never by the GBA build.

#include "config.h"
#include "constants/global.h"
#include "constants/apprentice.h"
#include "constants/battle.h"
#include "constants/battle_arena.h"
#include "constants/battle_dome.h"
#include "constants/battle_factory.h"
#include "constants/battle_frontier.h"
#include "constants/battle_palace.h"
#include "constants/battle_pike.h"
#include "constants/battle_pyramid.h"
#include "constants/battle_setup.h"
#include "constants/battle_tent.h"
#include "constants/battle_tower.h"
#include "constants/berry.h"
#include "constants/cable_club.h"
#include "constants/coins.h"
#include "constants/comparison_operators.h"
#include "constants/contest.h"
#include "constants/daycare.h"
#include "constants/decorations.h"
#include "constants/easy_chat.h"
#include "constants/event_objects.h"
#include "constants/event_object_movement.h"
#include "constants/field_effects.h"
#include "constants/field_poison.h"
#include "constants/field_specials.h"
#include "constants/field_tasks.h"
#include "constants/field_weather.h"
#include "constants/flags.h"
#include "constants/frontier_util.h"
#include "constants/game_stat.h"
#include "constants/item.h"
#include "constants/items.h"
#include "constants/heal_locations.h"
#include "constants/layouts.h"
#include "constants/lilycove_lady.h"
#include "constants/map_scripts.h"
#include "constants/maps.h"
#include "constants/mauville_old_man.h"
#include "constants/metatile_labels.h"
#include "constants/moves.h"
#include "constants/party_menu.h"
#include "constants/pokemon.h"
#include "constants/pokemon_size_record.h"
#include "constants/roulette.h"
#include "constants/script_menu.h"
#include "constants/secret_bases.h"
#include "constants/songs.h"
#include "constants/sound.h"
#include "constants/species.h"
#include "constants/trade.h"
#include "constants/trainer_hill.h"
#include "constants/trainers.h"
#include "constants/tv.h"
#include "constants/union_room.h"
#include "constants/vars.h"
#include "constants/weather.h"
	.include "asm/macros.inc"
	.include "asm/macros/event.inc"
	.include "constants/constants.inc"

	.section script_data, "aw", %progbits

@ December: Prof. Birch calls about legendary Pokemon seen around Hoenn.
WasmHoliday_EventScript_LegendaryCall::
	lockall
	setflag FLAG_UNUSED_0x020
	pokenavcall WasmHoliday_Text_LegendaryCall
	waitmessage
	closemessage
	releaseall
	end

@ Christmas week: Mom's present, once a year.
WasmHoliday_EventScript_MomGift::
	lock
	faceplayer
	msgbox WasmHoliday_Text_MomMerryChristmas, MSGBOX_DEFAULT
	giveitem ITEM_MASTER_BALL
	goto_if_eq VAR_RESULT, FALSE, WasmHoliday_EventScript_MomGiftBagFull
	giveitem ITEM_RARE_CANDY, 5
	callnative WasmHoliday_MarkGiftGiven
	msgbox WasmHoliday_Text_MomAfterGift, MSGBOX_DEFAULT
	release
	end

WasmHoliday_EventScript_MomGiftBagFull::
	msgbox WasmHoliday_Text_MomBagFull, MSGBOX_DEFAULT
	release
	end

WasmHoliday_Text_LegendaryCall:
	.string "… … … … … …\n"
	.string "… … … … … Beep!\p"
	.string "PROF. BIRCH: {PLAYER}!\n"
	.string "Have you heard the news?\p"
	.string "LEGENDARY POKéMON from faraway\n"
	.string "regions have been seen in HOENN!\p"
	.string "People say ZAPDOS, MOLTRES,\n"
	.string "ARTICUNO, RAIKOU, ENTEI,\l"
	.string "SUICUNE and more are out there!\p"
	.string "Even the partner POKéMON that\n"
	.string "new TRAINERS get in KANTO and\l"
	.string "JOHTO are turning up!\p"
	.string "Look in tall grass, in caves and\n"
	.string "out on the water.\p"
	.string "They're very rare, so keep at it.\n"
	.string "Good luck, {PLAYER}!\p"
	.string "… … … … … …\n"
	.string "… … … … … Click!$"

WasmHoliday_Text_MomMerryChristmas:
	.string "MOM: Merry Christmas, {PLAYER}!\p"
	.string "I heard rare POKéMON have been\n"
	.string "seen all over HOENN.\p"
	.string "So I got you something to help\n"
	.string "you catch one!$"

WasmHoliday_Text_MomAfterGift:
	.string "MOM: Save that MASTER BALL for\n"
	.string "a really special POKéMON, okay?\p"
	.string "Merry Christmas, honey!$"

WasmHoliday_Text_MomBagFull:
	.string "MOM: Oh, your BAG is full!\n"
	.string "Make some room and come back.$"
