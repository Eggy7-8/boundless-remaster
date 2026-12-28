# Black 2 field events · a/0/5/6

## Entry points

**CONFIRMED** [Disassembler](https://github.com/fuddlesworth/pokebw2/blob/main/tools/script/field_script.py) · [binary macros](https://github.com/fuddlesworth/pokebw2/blob/main/include/asm/field_script.inc) · [ID resolver](https://github.com/fuddlesworth/pokebw2/blob/main/src/field/script/script_system.c)

- In a script member, start at byte 0. At each slot p, stop on little-endian u16 0xFD13 (13 FD). Otherwise consume a little-endian u32 displacement. Target = p + 4 + displacement modulo 2³². Ordinary local ID n selects p = 4(n−1). Global ranges subtract their table start. No count prefix.
- Synthetic check (CONFIRMED by macro arithmetic) — `04 00 00 00 02 00 00 00 13 FD 02 00` would target 8 (the marker, invalid) and 10. Change the first byte to 06 for two entries sharing a halt.
- A separate map table has (u16 event kind, u32 script ID) rows ending with u16 zero. Kind 1 instead uses a relative pointer from the end of that word to (u16 variable, u16 value, u16 script ID) triples ending in u16 zero.
- Decode reachable code as u16 opcode then packed operands. Movement targets contain (u16 action, u16 repeat count) pairs ending in (0xFE,0). IDs ≥1000 decimal use zone plugins. GUESS for Boundless — reject unknown lengths and out-of-member targets, preserve unfamiliar IDs.

## Opening sequence command subset

**CONFIRMED** [IDs and signatures](https://github.com/fuddlesworth/pokebw2/blob/main/tools/script/field_commands.json) · [widths](https://github.com/fuddlesworth/pokebw2/blob/main/include/asm/field_script.inc) · [VM dispatch](https://github.com/fuddlesworth/pokebw2/blob/main/src/system/game/game_vm.c). Each row links its handler. Count excludes opcode. B = 1 byte, H = literal 2, V = variable reference 2, A = hybrid literal/variable 2, R = 4 relative to end of operand. First variable is destination for assignments. [Operand readers](https://github.com/fuddlesworth/pokebw2/blob/main/src/field/script/script_command_vm.c).

**CONFIRMED** [Conditions](https://github.com/fuddlesworth/pokebw2/blob/main/include/constants/field_script.h) and [branch handlers](https://github.com/fuddlesworth/pokebw2/blob/main/src/field/script/script_command_vm.c) — B values 0…5 test LT, EQ, GT, LE, GE, NE against comparison state. JumpIf 0xFF pops and jumps if value ≠ 1. CallIf lacks that special case.

**CONFIRMED** N continues dispatch, Y yields for callback, E yields to event or chains event (does not guarantee playback finishes), C conditional or delegated, H ends execution. Handler behavior takes precedence over optional metadata.

|Hex|Command|Count · operands|Effect in operand order|Wait|Evidence|
|---|---|---|---|---|---|
|0x0034|SystemMessage|2 · A H|Print message ID with window parameter|Y|[CONFIRMED](https://github.com/fuddlesworth/pokebw2/blob/main/src/field/script/script_command_message.c)|
|0x0035|SystemMessageAsync|2 · A H|Print immediately, same operands|N|[CONFIRMED](https://github.com/fuddlesworth/pokebw2/blob/main/src/field/script/script_command_message.c)|
|0x0036|SystemMessageClose|0 · —|Close system window|N|[CONFIRMED](https://github.com/fuddlesworth/pokebw2/blob/main/src/field/script/script_command_message.c)|
|0x003C|ActorMessage|5 · A A A A A|Print file, message, actor, position, frame if setup succeeds|C|[CONFIRMED](https://github.com/fuddlesworth/pokebw2/blob/main/src/field/script/script_command_message.c)|
|0x003D|ParentActorMessage|4 · A A A A|As above using parent actor, yields if missing|C|[CONFIRMED](https://github.com/fuddlesworth/pokebw2/blob/main/src/field/script/script_command_message.c)|
|0x003E|ActorMessageClose|0 · —|Close actor window|Y|[CONFIRMED](https://github.com/fuddlesworth/pokebw2/blob/main/src/field/script/script_command_message.c)|
|0x0031|ABKeyWait|0 · —|Await A/B|Y|[CONFIRMED](https://github.com/fuddlesworth/pokebw2/blob/main/src/field/script/script_command_vm.c)|
|0x0047|YesNoWindow|1 · V|Open choice and write result|E|[CONFIRMED](https://github.com/fuddlesworth/pokebw2/blob/main/src/field/script/script_command_menu.c)|
|0x0023|FlagSet|1 · A|Set flag|N|[CONFIRMED](https://github.com/fuddlesworth/pokebw2/blob/main/src/field/script/script_command_vm.c)|
|0x0024|FlagReset|1 · A|Clear flag|N|[CONFIRMED](https://github.com/fuddlesworth/pokebw2/blob/main/src/field/script/script_command_vm.c)|
|0x0025|FlagGet|2 · A V|Read flag into destination|N|[CONFIRMED](https://github.com/fuddlesworth/pokebw2/blob/main/src/field/script/script_command_vm.c)|
|0x0028|WorkSetConst|2 · V H|Assign literal to destination|N|[CONFIRMED](https://github.com/fuddlesworth/pokebw2/blob/main/src/field/script/script_command_vm.c)|
|0x002A|WorkSet|2 · V A|Assign resolved value to destination|N|[CONFIRMED](https://github.com/fuddlesworth/pokebw2/blob/main/src/field/script/script_command_vm.c)|
|0x0026|WorkAdd|2 · V A|Add to destination|N|[CONFIRMED](https://github.com/fuddlesworth/pokebw2/blob/main/src/field/script/script_command_vm.c)|
|0x0027|WorkSub|2 · V A|Subtract from destination|N|[CONFIRMED](https://github.com/fuddlesworth/pokebw2/blob/main/src/field/script/script_command_vm.c)|
|0x0019|WorkCmpConst|2 · V H|Compare variable with literal|N|[CONFIRMED](https://github.com/fuddlesworth/pokebw2/blob/main/src/field/script/script_command_vm.c)|
|0x001A|WorkCmpWork|2 · V V|Compare variables|N|[CONFIRMED](https://github.com/fuddlesworth/pokebw2/blob/main/src/field/script/script_command_vm.c)|
|0x0010|VMStackPushFlag|1 · A|Push flag value|N|[CONFIRMED](https://github.com/fuddlesworth/pokebw2/blob/main/src/field/script/script_command_vm.c)|
|0x0011|VMStackCmp|1 · H|Compare stack operands using selector|N|[CONFIRMED](https://github.com/fuddlesworth/pokebw2/blob/main/src/field/script/script_command_vm.c)|
|0x001E|VMJump|1 · R|Jump relative|N|[CONFIRMED](https://github.com/fuddlesworth/pokebw2/blob/main/src/field/script/script_command_vm.c)|
|0x001F|VMJumpIf|2 · B R|Jump on condition|N|[CONFIRMED](https://github.com/fuddlesworth/pokebw2/blob/main/src/field/script/script_command_vm.c)|
|0x0004|VMCall|1 · R|Save return PC and jump|N|[CONFIRMED](https://github.com/fuddlesworth/pokebw2/blob/main/src/field/script/script_command_vm.c)|
|0x0020|VMCallIf|2 · B R|Call on condition|N|[CONFIRMED](https://github.com/fuddlesworth/pokebw2/blob/main/src/field/script/script_command_vm.c)|
|0x0005|VMReturn|0 · —|Restore caller PC|N|[CONFIRMED](https://github.com/fuddlesworth/pokebw2/blob/main/src/field/script/script_command_vm.c)|
|0x0002|VMHalt|0 · —|Stop VM|H|[CONFIRMED](https://github.com/fuddlesworth/pokebw2/blob/main/src/field/script/script_command_vm.c)|
|0x0003|VMSleep|1 · H|Set delay counter|Y|[CONFIRMED](https://github.com/fuddlesworth/pokebw2/blob/main/src/field/script/script_command_vm.c)|
|0x001C|RTCallGlobal|1 · H|Run script ID, reduced mode runs inline|C|[CONFIRMED](https://github.com/fuddlesworth/pokebw2/blob/main/src/field/script/script_command_vm.c)|
|0x001D|RTEndGlobal|0 · —|End global script|H|[CONFIRMED](https://github.com/fuddlesworth/pokebw2/blob/main/src/field/script/script_command_vm.c)|
|0x002E|ActorsPauseAll|0 · —|Request actor pause via pause helper|C|[CONFIRMED](https://github.com/fuddlesworth/pokebw2/blob/main/src/field/script/script_command_vm.c)|
|0x002F|ActorsUnpauseAll|0 · —|Resume actors, yield for BGM stack cleanup|C|[CONFIRMED](https://github.com/fuddlesworth/pokebw2/blob/main/src/field/script/script_command_vm.c)|
|0x0064|ActorCommandExec|2 · A R|Start actor movement at relative target|N|[CONFIRMED](https://github.com/fuddlesworth/pokebw2/blob/main/src/field/script/script_command_field_actor.c)|
|0x0065|ActorCommandWait|0 · —|Await movement|Y|[CONFIRMED](https://github.com/fuddlesworth/pokebw2/blob/main/src/field/script/script_command_field_actor.c)|
|0x0074|ActorSetEyeToEye|0 · —|Face parent opposite player direction|N|[CONFIRMED](https://github.com/fuddlesworth/pokebw2/blob/main/src/field/script/script_command_field_actor.c)|
|0x00C2|MapChangeWarp|4 · H H H H|Chain warp to zone, x, z, direction at y=0|E|[CONFIRMED](https://github.com/fuddlesworth/pokebw2/blob/main/src/field/script/script_command_map_change.c)|
|0x00C4|MapChangeCore|5 · H H H H H|Chain transition to zone, x, y, z, direction|E|[CONFIRMED](https://github.com/fuddlesworth/pokebw2/blob/main/src/field/script/script_command_map_change.c)|
|0x00B5|ItemAdd|3 · A A V|Add item, count, write result|N|[CONFIRMED](https://github.com/fuddlesworth/pokebw2/blob/main/src/field/script/script_command_item.c)|
|0x00B7|ItemCheckSpace|3 · A A V|Check space for item, count, write result|N|[CONFIRMED](https://github.com/fuddlesworth/pokebw2/blob/main/src/field/script/script_command_item.c)|
|0x010C|PokemonPartyAdd|4 · V A A A|Write result of adding species, form, level|N|[CONFIRMED](https://github.com/fuddlesworth/pokebw2/blob/main/src/field/script/script_command_pokemon.c)|
|0x0085|CallTrainerBattle|3 · A A A|Start trainer encounter, trainer1, trainer2, flags|E|[CONFIRMED](https://github.com/fuddlesworth/pokebw2/blob/main/src/field/script/script_command_trainer.c)|
|0x008D|TrainerBattleIsVictory|1 · V|Write victory test|N|[CONFIRMED](https://github.com/fuddlesworth/pokebw2/blob/main/src/field/script/script_command_game_state.c)|
|0x0174|CallWildBattle|3 · A A A|Start wild encounter, species, level, flags|E|[CONFIRMED](https://github.com/fuddlesworth/pokebw2/blob/main/src/field/script/script_command_encounter.c)|
|0x00B3|FadeEx|4 · H H H H|Start fade, mode, start, end, slowness|N|[CONFIRMED](https://github.com/fuddlesworth/pokebw2/blob/main/src/field/script/script_command_fade.c)|
|0x00B4|FadeExWait|0 · —|Await extended fade|Y|[CONFIRMED](https://github.com/fuddlesworth/pokebw2/blob/main/src/field/script/script_command_fade.c)|
|0x01AB|FadeInBlack|0 · —|Fade in from black|N|[CONFIRMED](https://github.com/fuddlesworth/pokebw2/blob/main/src/field/script/script_command_fade.c)|
|0x01AC|FadeOutBlack|0 · —|Fade out to black|N|[CONFIRMED](https://github.com/fuddlesworth/pokebw2/blob/main/src/field/script/script_command_fade.c)|
|0x01A7|FadeWait|0 · —|Await fade|Y|[CONFIRMED](https://github.com/fuddlesworth/pokebw2/blob/main/src/field/script/script_command_fade.c)|
|0x0098|BGMPlay|1 · H|Start music by ID|E|[CONFIRMED](https://github.com/fuddlesworth/pokebw2/blob/main/src/field/script/script_command_sound.c)|
|0x00A6|SEPlay|1 · A|Play effect by ID|N|[CONFIRMED](https://github.com/fuddlesworth/pokebw2/blob/main/src/field/script/script_command_sound.c)|
|0x00A8|SEWait|0 · —|Await effect|Y|[CONFIRMED](https://github.com/fuddlesworth/pokebw2/blob/main/src/field/script/script_command_sound.c)|
|0x00A9|MEPlay|1 · A|Start musical cue by ID|E|[CONFIRMED](https://github.com/fuddlesworth/pokebw2/blob/main/src/field/script/script_command_sound.c)|
|0x00AA|MEWait|0 · —|Await cue|Y|[CONFIRMED](https://github.com/fuddlesworth/pokebw2/blob/main/src/field/script/script_command_sound.c)|

## Unconfirmed

- **GUESS** Boundless may change plugin dispatch, global ranges, gift IDs and battle flags. No hack-specific handlers verified.
- **GUESS** Exact choice return codes, full-party behavior, delay units, pause helper timing, frame enums and all battle flag bits remain unresolved. Do not infer them from widths.
