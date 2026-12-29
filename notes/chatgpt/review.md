# C++ review

Reviewed the source as it stood at the start of the review on 28 December 2026, with line references against `327f743`. Concurrent edits added version-2 saves and trainer battles during the review. The last read of `Menus.cpp` showed the version-1 reader still present and the validation and replacement paths in findings 1–3 still applicable. Findings are ordered by player impact. “Proved” means the code path and its inputs were traced statically. I used the extracted Boundless data, existing logs where noted, and the installed UE 5.9 source for engine behavior. I did not start Unreal or run a build.

## Findings

### 1. High — Continue trusts invalid data from a checksum-valid save

**Where** — `Source/Remaster/Menus.cpp:25–37,47–55,72–75`, `Source/Remaster/RemasterGame.cpp:107–113,399–403,437`, `Source/Remaster/Battle.h:39`.

**Repro and effect** — In a version-1 or version-2 save, change the first 32-bit body field, `Zone`, from 427 to 99999 and update the body CRC in the header. Continue accepts the primary, skips the backup, and dereferences a missing scene in `Load`. Alternatively, set the fourth 32-bit body field, `Facing`, to 4 and press Confirm in the field. `Talk` reads past `STEP[4]`. A Pokémon index outside the Dex likewise passes load and fails when its name or stats are drawn. A checksum-valid body with a very large positive nested container count can also force allocation before `FMemoryReader` detects a short body. The local UE `Containers/Array.h:4230–4301` checks negative counts and limits network archives, then allocates before reading the elements.

**Smallest repair** — Validate the scene, spawn coordinates, facing, finite play time, and party, move and item bounds before accepting either save candidate. Bound file size before the read and use bounded count reads before allocating v1 containers. Require the reader to reach the end of the v1 payload. Return failure on validation so `ReadSave` tries the backup.

**Proof** — Proved by tracing the reader and consumers. Ordinary edits without an updated checksum fail earlier, as intended.

### 2. High — Two writers can promote each other’s save and delete the newly installed primary

**Where** — `Source/Remaster/Menus.cpp:41–44,57–69`. UE `Core/Private/HAL/FileManagerGeneric.cpp:300–356` and `Core/Private/Windows/WindowsPlatformFile.cpp:1217–1220`.

**Repro and effect** — Run two standalone instances with the same save path. Let A finish verifying `.new`, then let B write and verify its own bytes at the same `.new` path. Let B move the primary to `.bak` and pause before promotion. A sees the primary missing, installs B’s bytes, and displays success for A’s journey. Then B calls `Move(Path, New)`. UE’s default replacement deletes the destination first, then Windows attempts to rename the now-missing source. Continue falls back to the older backup, and A’s progress was never installed. Separately, even with one writer a locked primary that is still readable can make the backup rotation delete the older `.bak` before failing to rename the primary.

**Smallest repair** — Serialize the read, overwrite check, and commit for each slot across processes. Stage in a unique same-directory file. Use a platform-backed replacement that keeps the existing primary until the verified stage can replace it, and keep the older backup until its own replacement succeeds. For the Windows target, use an appropriate Windows replace operation with a backup and handle its failure states.

**Proof** — Proved by the interleaving and the installed UE replacement implementation. A full disk that fails the initial write or verification exits before either rename. UE’s `SaveArrayToFile` explicitly closes the writer and checks its archive error state.

### 3. High — Overwrite approval follows a session Boolean instead of the save being replaced

**Where** — `Source/Remaster/Menus.cpp:47–55,65–74,103,125–130`, `Source/Remaster/RemasterGame.h:142`.

**Repro and effect** — Continue journey A. Replace the slot on disk with a valid save from journey B while A remains open. Select Save and confirm. `Pick` reads B into `Saved`, but `bOwn` stays true from A’s Continue, so the separate overwrite question is skipped. With no valid backup, a primary with an unsupported version also produces `bSaved == false` and can be overwritten after the ordinary Yes. That conflates a slot the game cannot read with an empty slot.

**Smallest repair** — Store the exact identity of the on-disk save accepted on Continue or last committed by this session. Compare it under the slot lock before replacing, invalidate prior approval if the slot changes, and require explicit approval for an existing unreadable or unsupported save. Preserve those bytes if the player chooses to replace them.

**Proof** — Proved by the assignments to `bOwn` and both paths through `Answered`.

### 4. Medium — Continue rebuilds the current visit and loses script changes

**Where** — `Source/Remaster/Menus.cpp:28–32,57–60,72–75`, `Source/Remaster/RemasterGame.cpp:107–147,257–260`, `Source/Remaster/Story.cpp:204–216`.

**Repro and effect** —

- In the bedroom, cross zone 428’s trigger at local `(10,8)` while `0x40A0=0` and finish Mom’s scene. Script file 856, script 3, routes actor 0 to `(8,7)` and sets `0x40A0=1` at `0x37D`. Save in that room and Continue. The progress variable survives, but actor 0 is rebuilt from the scene record at `(4,5)` rather than the position reached in the scene.
- In Aspertia, save immediately after Hugh joins in script 18, before the school path. The saved companion attributes survive. His position, facing, and visibility do not. Continue spawns actor 254 hidden at the hero’s tile, even if Hugh was standing alongside the hero when saved.
- Continue also clears serialized flags 0–99 and vars `0x4000–0x401F`, and reconstructs the waiting-trigger list. The lookout tutorial in zone 489 illustrates why the trigger reset alone does not prove a replay. Script 3 waits for `0x40A9 == 0` and sets it to 1 at `0x21A` in file 978. That variable survives Continue and keeps the tutorial from immediately repeating.

**Smallest repair** — Give Continue a current-visit restore path. Restore the saved zone-local flag/var subset, consumed waiting-trigger IDs, and script changes to actor presence and pose after scene construction. For the smallest fix to the bedroom case, use the existing `0x40A0` state to reconstruct Mom’s post-scene position. Save and restore the companion’s current tile and visual state.

**Proof** — Actor and companion loss and the trigger reset are proved by the save and load paths. I did not establish a current-data trigger replay.

### 5. Medium — A valid species with no extracted battle sprite crashes battle entry

**Where** — `Source/Remaster/RemasterGame.cpp:93–96`, `Source/Remaster/BattleScreen.cpp:104–115,143–150`, `convert/battle.py:110–125`.

**Repro and effect** — The supported test arguments `-At=427,15,58 -Set=P25:5` create a valid Pikachu. Start Wild battle. The player’s `Come` event indexes `Dex.Pictures[25]`, which is absent from the extracted table. The same failure is possible with a structurally valid edited save containing species 25. It occurs before any battle action. The converter limits battle strips to the three starters and Route 19 encounter species.

**Smallest repair** — Use `Find` for the display record and fall back to a placeholder quad and bounds for both sides. If unsupported species must be rejected instead, check before entering the battle and show a message. Keep valid saved species intact.

**Proof** — Proved from the current Dex and picture keys. The Summary already handles a missing picture via `Find`.

### 6. Medium — The field Bag treats a Poké Ball as an antidote

**Where** — `convert/battle.py:97–102`, `Source/Remaster/Battle.cpp:69–82,212–215`, `Source/Remaster/Menus.cpp:168–179`.

**Repro and effect** — Tackle a Poison Point Wooper in a wild battle, let the ability poison the lead, and leave with that Pokémon still conscious. In the field Bag choose Poké Ball → Use on the poisoned lead. Extracted item 4 is `[0,200,0,0,0,3,0]`. The code interprets byte 16 as a cure mask across all records, so `3 & 2` is true for poison. It clears the status and consumes a ball. A related failure uses Rare Candy (50) or Inf. Rare Candy (887) on a fainted party member. Both have the exported revive bit with zero HP amount. The game reports recovery and consumes the item without changing HP or level.

**Smallest repair** — Decode or check the ROM’s party-use effect discriminator before interpreting bytes as medicine. Keep capture items out of `FDex::Use`. Handle candies through level-up or return no effect until that path is implemented. Add a poisoned Poké Ball case to the existing Bag checks, which currently try it only on a healthy party member.

**Proof** — Proved with the extracted item and ability records. [Poké Ball behavior](https://bulbapedia.bulbagarden.net/wiki/Pok%C3%A9_Ball_(item)) · [Rare Candy behavior](https://bulbapedia.bulbagarden.net/wiki/Rare_Candy)

### 7. Medium — The audio mixer reads shared state outside its lock

**Where** — `Source/Remaster/Sound.cpp:31–39,53–65`, `Source/Remaster/Sound.h:24–30`, `Source/Remaster/RemasterGame.cpp:390–394`.

**Repro and effect** — Enter a battle with audio enabled. Every battle frame calls `Music` and reads `Goal`, `Next.Id`, or `Now.Id` outside `Lock`. At the fade boundary the PCM callback writes all three under `Lock`. EndPlay reads `Made` outside the lock while the callback can still increment it. These are C++ data races, including during ordinary transitions. A stale track decision can skip or requeue a transition. I cannot attribute a crash to these reads from static review alone.

**Smallest repair** — Check the current and pending IDs under `Lock`. Keep WAV loading outside the lock and reacquire it for publication. Expose a locked read or an atomic counter for `Made`. Keep playback metadata immutable after a clip is published.

**Proof** — The conflicting accesses and callback threading are proved, including in local UE `Engine/Private/SoundWaveProcedural.cpp:77–85`. Audible glitches and crashes from a particular interleaving are suspected.

### 8. Medium — The looping mixer survives world teardown on a retained audio device

**Where** — `Source/Remaster/Sound.cpp:11–18`, `Source/Remaster/RemasterGame.cpp:390–395`. UE `Engine/Private/GameplayStatics.cpp:1495–1526` and `Engine/Private/AudioDevice.cpp:6993–7010`.

**Repro and effect** — With sound enabled, tear down the game world while retaining its audio device, for example by replacing the world in-process. The component is spawned persistent and non-auto-destroying, and EndPlay does not stop it. UE skips the persistent sound during a world-specific flush. A new game mode on that device can start a second mixer while the old one is still active. Full process exit flushes the audio device, and I found no evidence here of a wave use-after-free on exit.

**Smallest repair** — Spawn with world persistence disabled and auto-destroy enabled, keep a reflected component reference, and stop the component during EndPlay. Title, field zones, and battles already share the same world.

**Proof** — Proved for a world-specific flush on a retained device. I did not perform world travel or quit the running application.

### 9. Medium — Gen V sleep keeps its shortened counter across a switch

**Where** — `Source/Remaster/Battle.cpp:165–172,232–239,314–319`, `Source/Remaster/Battle.h:19–23`.

**Repro and effect** — A level-18 Patrat can learn Hypnosis (move 95), whose ROM duration is 2–4. Land Hypnosis on a wild Pokémon, roll a duration of 4, and let the target attempt one action. Catch it asleep with `Sleep == 3`. Put it into a later battle, have it spend one attempted action asleep, and switch it out with `Sleep == 2`. After it returns, the next two attempted actions decrement to 1 and 0, so it wakes on the second. Under Gen V the counter resets to its original duration on switching out.

**Smallest repair** — Track the original rolled duration separately. Restore it for a sleeping Pokémon on switch-out and clear it alongside the current count when healed. Persist the original duration in the next save version, with a reasonable fallback for existing saves.

**Proof** — Proved for the implementation and the Gen V baseline. [Generation V sleep](https://bulbapedia.bulbagarden.net/wiki/Asleep)

### 10. Low — Struggle recoil rounds down instead of to nearest

**Where** — `Source/Remaster/Battle.cpp:195–211,229`.

**Repro and effect** — Exhaust a level-5 Snivy’s PP. With HP IV 0 and EV 0, its ROM base HP of 45 gives 19 maximum HP. On a successful Struggle, the game takes `19 / 4 = 4` recoil. Gen V rounds 4.75 to 5. At 5 current HP this changes survival.

**Smallest repair** — Use `(Dex.Most(M) + 2) / 4` in the Struggle branch and keep the minimum-one clamp.

**Proof** — Proved from the exact input and the Gen V rounding rule. [Generation V Struggle](https://bulbapedia.bulbagarden.net/wiki/Struggle_(move)#Generation_V_onwards)

### 11. Low — A successful catch plays its jingle before the ball is thrown

**Where** — `Source/Remaster/Battle.cpp:304–311`, `Source/Remaster/BattleScreen.cpp:97–110,123,134–141`.

**Repro and effect** — Throw any ball that will succeed. A Master Ball is a deterministic test input. `Throw` sets `End=Caught` immediately and queues the throw text before the ball animation. The first `EShow::Say`, which still says Nate threw the ball, starts the success jingle. The player hears the result before the throw effect or shakes.

**Smallest repair** — Queue a distinct caught event after the ball event and start the jingle and set `bWon` from that event. The throw announcement can then remain common to both outcomes.

**Proof** — Proved from the event order and the current jingle asset.

### 12. Low — A jingle holds a pending transition, then exposes the outgoing tune again

**Where** — `Source/Remaster/Sound.cpp:37–39,53–65`, `Source/Remaster/BattleScreen.cpp:72–80,109,125`.

**Repro and effect** — Start the 4.277-second caught jingle, then advance the throw, catch, and outcome text promptly so the battle closes while the jingle is still active. `Close` requests the field track, but the mixer’s jingle branch holds `Volume`, `Now`, and `Next` until the jingle ends. With `Goal==0`, it then emits the outgoing battle track at its old gain and fades it before the field track begins. If several fades were requested under the jingle, the last destination wins but the outgoing track still leaks back in.

**Smallest repair** — Keep the tune playhead paused under a jingle but advance or complete pending fades and handoffs while music is inaudible. If the destination changes under a jingle, start from that destination when the jingle ends and ramp it in.

**Proof** — Proved by following the mixer sample loop. The audible duration depends on when the player advances text and when the handoff was queued.

### 13. Low — An interrupted sound conversion can leave music that rerunning the converter cannot repair

**Where** — `convert/sound.py:27,37–45`.

**Repro and effect** — Interrupt the first conversion after a worker creates `1104.wav` and before the parent commits `sound.json`. On the next run the WAV’s existence causes `todo` to skip it. Its loop entry is absent, so the final assertion fails. The same mismatch occurs if only the manifest is lost. A truncated WAV left on disk can also pass the existence-only cache check when an older loop entry remains.

**Smallest repair** — Require a valid WAV with compatible frame bounds and a manifest loop entry before skipping a music job. Write each WAV and the manifest through temporary files so an interrupted write cannot publish a partial file.

**Proof** — Proved from the write and cache order. All 13 loop entries in the inspected output match the actual WAV frame counts.

## Findings at a glance

1. Invalid checksum-valid save data reaches allocation, scene lookup, and array indexes.
2. Two game instances can share a staging file and delete the newly installed save.
3. Save overwrite approval can bypass a changed or unreadable slot.
4. Continue rebuilds current-visit actors, local state, and consumed trigger state.
5. Battle entry assumes a sprite exists for every valid saved species.
6. Poké Balls can cure poison, and candies can be consumed without doing anything.
7. Track selection and the audio frame counter contain data races.
8. The old mixer can keep playing after its world has ended.
9. Gen V sleep resumes its shortened count after switching.
10. Struggle loses one point of recoil at some max HP values.
11. The catch jingle reveals success before the throw.
12. An outgoing tune can return after a jingle and before the intended music.
13. Interrupted sound extraction can strand WAVs outside the manifest.

## Read and checked

- Read `notes/STATUS.md`, `notes/PLAN.md`, every file under `Source/Remaster/`, and both requested converters.
- The normal input path blocks Save during a running story, a zone or battle transition, a battle, and the loan choice. The loan party and loan bag are separate, and battle close clears the loan before the field menu accepts input again.
- The primary checksum, backup fallback, and pre-rotation write-failure check work on the covered paths. Menu Cancel leaves the save untouched. The current format includes party stats, moves and PP, held items, story inventory, flags, and the companion’s identity.
- Current door links target valid door indexes in loaded zones. Normal script waits for walking, dialogue, fades, zones, and audio have a corresponding update path. I did not establish a permanent field input deadlock with the unedited assets.
- Registered scene components are owned by the stage, dynamic materials are assigned to their components, and the HUD texture cache and speaker are reflected references. I found no dangling-actor dereference in normal title, field, and battle transitions.
- Ordinary priority and damage ordering, use of the Boundless type chart, forced switch selection, and the checked Potion, Revive, and Ether paths agree with the local data and the stated scope. Every move learned by the current starters and wild roster has a nonempty battle message. The escape calculation uses unmodified Speed and counts the current attempt, as Gen V does. The project notes leave Boundless-specific formula changes unverified. [Generation V escape](https://bulbapedia.bulbagarden.net/wiki/Run#Generation_V_onwards)
