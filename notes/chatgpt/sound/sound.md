# ROM sound

Run these from the remaster root with Python 3 and NumPy. The default ROM is Boundless Black 2 v1.1.0 in the sibling Boundless Deluxe project. Pass `--rom PATH` before the command to use a different local ROM.

```powershell
python notes/chatgpt/sound/sound.py list
python notes/chatgpt/sound/sound.py render 1104 aspertia-city.wav
python notes/chatgpt/sound/sound.py render SEQ_BGM_VS_NORAPOKE wild-battle.wav --loops 2
python notes/chatgpt/sound/sound.py render STRM_TITLE title.wav
python notes/chatgpt/sound/sound.py cry 25 pikachu.wav
python notes/chatgpt/sound/sound.py check
```

WAVs go in `extracted/sound/`. Sequence WAVs are stereo 16-bit PCM at 32,728 Hz. Streams and base cries use the rate and channel count recorded in the ROM. Cry numbers are National Pokédex numbers 1–649. For a tune with a fixed loop, `--loops 1` writes the intro and one pass. The command prints the loop start and exclusive end in sample frames and puts the loop in the WAV's `smpl` chunk. `list` reports time through the first pass or sequence end. Release tails can make a one-shot WAV longer. For sound effects the game holds until it sends a stop command, set a length with `--seconds 4`.

The player uses the DS envelope and volume tables and the archive's channel masks. Pitch, modulation, resampling, and the final mix are approximations. It plays each cue on its own. The game's live layers, fades, variable writes, and form-specific or pitch-shifted cries are outside this reader. Randomized ambience renders a seeded pass through each track's loop and has no fixed WAV loop marker. `check` validates the archive bytecode and measures the two test renders in memory. The mix and loop joins have not been checked by ear. [GBATEK sound reference](https://problemkaputt.de/gbatek.htm#dssound), [Nitro sequence commands](https://gota7.github.io/NitroStudio2/specs/sequence.html), [SSEQ playback tables](https://github.com/kode54/SSEQPlayer/blob/main/common.h), [Nitro note-wait behavior](https://docs.rs/nitro-sequencer/latest/nitro_sequencer/engine/struct.Track.html)

## Cues for the remaster

IDs are decimal. Map headers are from `a/0/1/2`. Field scripts are from `a/0/5/6`. The numbers and symbols were checked in the supplied ROM.

| Cue | ID | Evidence |
| --- | --- | --- |
| Title screen | stream 0 | `STRM_TITLE`. The title screen starts stream 0 during initialization. [Title code](https://github.com/fuddlesworth/pokebw2/blob/main/src/demo/title/title.c#L388) |
| Aspertia City | 1104 | `SEQ_BGM_SW_C_12`. Zone 427 puts 1104 in all four music fields. |
| Inside an Aspertia house | 1104 | Zones 428–434 put 1104 in the same fields. |
| Pokémon Center | 1060 | `SEQ_BGM_POKECEN`. The Aspertia Center, zone 435, puts 1060 in all four music fields. |
| Wild battle | 1128 | `SEQ_BGM_VS_NORAPOKE`, meaning a battle against a wild Pokémon. |
| Wild battle victory | 1148 | `SEQ_BGM_WIN1`. The Unova cue list identifies 1148 as wild victory. The battle client also plays it after the catch jingle. [Cue list](https://forums.pokemmo.com/index.php?%2Ftopic%2F74035-how-to-make-music-mod%2F=), [Battle client](https://github.com/fuddlesworth/pokebw2/blob/main/src/battle/client/client.c#L6626) |
| Low HP | 1146 | `SEQ_BGM_BATTLEPINCH`. |
| Healing jingle | 1300 | `SEQ_ME_ASA`. Aspertia home script 856 at `0x647` plays it immediately after `PokemonPartyRecoverAll`. |
| Level up | 1301 | `SEQ_ME_LVUP`. |
| Caught Pokémon | 1304 | `SEQ_ME_POKEGET`, the Pokémon acquisition jingle. |
| Item received | 1302 | `SEQ_ME_ITEM`. Key items have their own jingle, 1303, which the Aspertia script uses for the Pokédex. |
| Menu move | 1352 | `SEQ_SE_SELECT1`. The menu plays it when the cursor moves. [Title menu code](https://github.com/fuddlesworth/pokebw2/blob/main/src/demo/title/title_start_menu.c) |
| Confirm | 1356 | `SEQ_SE_DECIDE1`. The title menu plays it for A. [Title menu code](https://github.com/fuddlesworth/pokebw2/blob/main/src/demo/title/title_start_menu.c) |
| Cancel | 1361 | `SEQ_SE_CANCEL1`. The title menu plays it for B. [Title menu code](https://github.com/fuddlesworth/pokebw2/blob/main/src/demo/title/title_start_menu.c) |
| Text advance | 1351 | `SEQ_SE_MESSAGE` plays before `PrintStream_Continue`. [Title menu code](https://github.com/fuddlesworth/pokebw2/blob/main/src/demo/title/title_start_menu.c) |
| Menu open | 1364 | `SEQ_SE_OPEN1` plays as the field menu opens. [Field menu code](https://github.com/fuddlesworth/pokebw2/blob/main/src/field/menu/menu.c#L368) |
| Door | 1669 open, 1670 close, 1671 either | ROM overlay 36 at `0x4B2E4` maps type 1 to `SEQ_SE_FLD_20` and `SEQ_SE_FLD_21`, and type 2 to `SEQ_SE_FLD_22` both ways. The Aspertia exterior bundle has both types. [Door table](https://github.com/fuddlesworth/pokebw2/blob/main/src/field/map/map_build_model.c#L40) |
| Bump into a wall | 1370 | `SEQ_SE_WALL_HIT`. |
| Hit, normal | 1380 | `SEQ_SE_KOUKA_M`. The default damage case plays `0x564`. [Damage sound code](https://github.com/fuddlesworth/pokebw2/blob/main/src/battle/view/view_core.c#L1323) |
| Hit, super effective | 1379 | `SEQ_SE_KOUKA_H`. The super-effective case plays `0x563`. [Damage sound code](https://github.com/fuddlesworth/pokebw2/blob/main/src/battle/view/view_core.c#L1323) |
| Hit, not very effective | 1381 | `SEQ_SE_KOUKA_L`. The not-very-effective case plays `0x565`. [Damage sound code](https://github.com/fuddlesworth/pokebw2/blob/main/src/battle/view/view_core.c#L1323) |
| Faint | 1388 | The faint animation, `a/0/6/6` file 10, plays `SEQ_SE_DEAD` at `0xA2`. [Battle effect IDs](https://github.com/fuddlesworth/pokebw2/blob/main/generated/battle_view_effects.txt) |
| Ball throw | 1382 normal, 1404 critical | Capture animation `a/0/6/6` file 9 plays `SEQ_SE_NAGERU` at `0xF2` or `SEQ_SE_NAGERU2` at `0xC6`, depending on the critical-capture flag. [Ball throw effect](https://github.com/fuddlesworth/pokebw2/blob/main/src/move_effect/move_effect_battle_view_effect.c#L544) |
| Ball shake | 1387 | Capture animation file 9 plays `SEQ_SE_KON` at `0x436`, `0x4EC` and `0x5A8` for the three shakes. |
| Ball open | 1383 to draw it in, 1384 to let it out | Capture animation file 9 plays `SEQ_SE_BOWA2` at `0x208` and `SEQ_SE_BOWA1` on breakout, for example at `0x608`. Aspertia script 854 at `0x6E0` also uses 1384 to let the starter out. |
| Run away | 1386 | `SEQ_SE_NIGERU`, meaning to flee. |
| Save | 1368 | `SEQ_SE_SAVE`. |
