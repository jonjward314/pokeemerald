@ Talking to another family player on the map (WASM build only; see
@ src/wasm_presence.c). Built by the wasm Makefile rules, never by the GBA build.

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

@ Pressed A facing another player: offer them a trade or a battle.
WasmPresence_EventScript_Talk::
	lockall
	callnative WasmPresence_PrepareTalk
	goto_if_eq VAR_RESULT, 0, WasmPresence_EventScript_Release
	message WasmPresence_Text_AskLink
	waitmessage
	multichoice 0, 0, MULTI_CABLE_CLUB_NO_RECORD_MIX, FALSE
	switch VAR_RESULT
	case 0, WasmPresence_EventScript_OfferTrade
	case 1, WasmPresence_EventScript_OfferBattle
	goto WasmPresence_EventScript_Close
	end

WasmPresence_EventScript_OfferBattle::
	setvar VAR_0x8004, USING_SINGLE_BATTLE
	goto WasmPresence_EventScript_SaveAndInvite
	end

WasmPresence_EventScript_OfferTrade::
	call CableClub_EventScript_CheckPartyTradeRequirements
	goto_if_eq VAR_RESULT, 0, WasmPresence_EventScript_Close
	setvar VAR_0x8004, USING_TRADE_CENTER
	goto WasmPresence_EventScript_SaveAndInvite
	end

WasmPresence_EventScript_SaveAndInvite::
	call Common_EventScript_SaveGame
	goto_if_eq VAR_RESULT, 0, WasmPresence_EventScript_Close
	callnative WasmPresence_SendInvite
	message WasmPresence_Text_WaitingForAnswer
	waitmessage
	goto WasmPresence_EventScript_Linkup
	end

@ Another player asked this one to trade or battle.
WasmPresence_EventScript_Invited::
	lockall
	callnative WasmPresence_PrepareInvited
	playse SE_PIN
	goto_if_eq VAR_0x8004, USING_TRADE_CENTER, WasmPresence_EventScript_AskTrade
	msgbox WasmPresence_Text_WantsToBattle, MSGBOX_YESNO
	goto_if_eq VAR_RESULT, NO, WasmPresence_EventScript_Decline
	goto WasmPresence_EventScript_AcceptAndSave
	end

WasmPresence_EventScript_AskTrade::
	msgbox WasmPresence_Text_WantsToTrade, MSGBOX_YESNO
	goto_if_eq VAR_RESULT, NO, WasmPresence_EventScript_Decline
	call CableClub_EventScript_CheckPartyTradeRequirements
	goto_if_eq VAR_RESULT, 0, WasmPresence_EventScript_Decline
	goto WasmPresence_EventScript_AcceptAndSave
	end

WasmPresence_EventScript_AcceptAndSave::
	call Common_EventScript_SaveGame
	goto_if_eq VAR_RESULT, 0, WasmPresence_EventScript_Decline
	callnative WasmPresence_Accept
	message gText_PleaseWaitForLink
	waitmessage
	goto WasmPresence_EventScript_Linkup
	end

WasmPresence_EventScript_Decline::
	callnative WasmPresence_Decline
	goto WasmPresence_EventScript_Close
	end

@ Both players: the Cable Club's own linkup, then straight into the room.
WasmPresence_EventScript_Linkup::
	goto_if_eq VAR_0x8004, USING_TRADE_CENTER, WasmPresence_EventScript_TradeLinkup
	special TryBattleLinkup
	goto_if_eq VAR_RESULT, LINKUP_SUCCESS, WasmPresence_EventScript_EnterColosseum
	goto WasmPresence_EventScript_LinkFailed
	end

WasmPresence_EventScript_TradeLinkup::
	special TryTradeLinkup
	goto_if_eq VAR_RESULT, LINKUP_SUCCESS, WasmPresence_EventScript_EnterTradeCenter
	goto WasmPresence_EventScript_LinkFailed
	end

WasmPresence_EventScript_LinkFailed::
	goto_if_eq VAR_RESULT, LINKUP_SOMEONE_NOT_READY, CableClub_EventScript_AbortLinkSomeoneNotReady
	goto_if_eq VAR_RESULT, LINKUP_DIFF_SELECTIONS, CableClub_EventScript_AbortLinkDifferentSelections
	goto_if_eq VAR_RESULT, LINKUP_CONNECTION_ERROR, CableClub_EventScript_AbortLinkConnectionError
	goto_if_eq VAR_RESULT, LINKUP_PLAYER_NOT_READY, CableClub_EventScript_AbortLinkPlayerNotReady
	goto_if_eq VAR_RESULT, LINKUP_PARTNER_NOT_READY, CableClub_EventScript_AbortLinkOtherTrainerNotReady
	special CloseLink
	callnative WasmPresence_CheckDeclined
	goto_if_eq VAR_RESULT, FALSE, WasmPresence_EventScript_Close
	msgbox WasmPresence_Text_Declined, MSGBOX_DEFAULT
	goto WasmPresence_EventScript_Close
	end

WasmPresence_EventScript_EnterColosseum::
	special HealPlayerParty
	special SavePlayerParty
	special LoadPlayerBag
	closemessage
	callnative WasmPresence_SetReturnWarp
	release
	setwarp MAP_BATTLE_COLOSSEUM_2P, 6, 8
	special DoCableClubWarp
	end

WasmPresence_EventScript_EnterTradeCenter::
	closemessage
	callnative WasmPresence_SetReturnWarp
	release
	setwarp MAP_TRADE_CENTER, 5, 8
	special DoCableClubWarp
	end

WasmPresence_EventScript_Close::
	closemessage
WasmPresence_EventScript_Release::
	releaseall
	end

WasmPresence_Text_AskLink:
	.string "Link up with {STR_VAR_1}?$"

WasmPresence_Text_WaitingForAnswer:
	.string "Waiting for {STR_VAR_1} to answer…\n"
	.string "… … B Button: Cancel$"

WasmPresence_Text_WantsToBattle:
	.string "{STR_VAR_1} wants to battle!\n"
	.string "Will you battle?$"

WasmPresence_Text_WantsToTrade:
	.string "{STR_VAR_1} wants to trade!\n"
	.string "Will you trade?$"

WasmPresence_Text_Declined:
	.string "{STR_VAR_1} can't link up right now.$"
