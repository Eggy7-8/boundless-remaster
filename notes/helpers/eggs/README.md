# Day care, incubation, and hatching

Base commit **8ae3f0a**. The working copy is `%TEMP%\br-eggs`.

The day-care interface has two places. Deposit keeps at least one battle-ready party member. Residents earn experience as the player walks. Withdrawal requires an open party space, applies the accumulated experience, and restores the resident's health. The script-facing methods are `FStory::DepositCare`, `WithdrawCare`, and `AddEgg`. Acceptance, pricing, and nursery dialogue belong to the eventual map scripts.

An incubating egg occupies one party slot. It has a distinct party row and a single summary page. Items and party healing skip it, as do single- and double-battle selection. It hatches after its assigned walking steps. A warm companion with Flame Body or Magma Armor advances incubation by two steps per field step. The field fades into the evolution stage. The original egg silhouette shakes three times before a short teal glow and a scatter of sparks reveal the hatchling. The scene uses the project's existing creature sprite and cry, then offers the existing nickname screen. Simultaneous hatches are presented in party order. Tile scripts resume after the hatch scenes and naming.

## Save integration

The current version stays at 10. When there is no care resident or incubating egg, the extension is absent. Older saves end at the existing field-item block and still load. The optional block is last in `Pack` and `Unpack` and consists of:

1. uint32 marker 0x53474745 (EGGS).
2. One int32 incubation-steps value for each party member in party order.
3. Two slots in order. Each has a uint8 presence flag. An occupied slot has the existing `PartyMon` record, an int32 nickname length and that many uint16 characters, then an int32 walking-experience count.

During the integration that assigns save versions and orders the medals block, retain the existing version-10 EOF case and put this block after the preceding sections. `Unpack` validates the marker and bounds, and uses the normal member validation for the care records.

## Test switches and scope

`-EggTest` gives the test party a starter if needed and an egg with three steps remaining. `-CareTest` places a supplied test resident into the first care slot. `-EggCheck` covers the API, battle availability, save round trips, old layouts, hatch steps, warm companions, simultaneous hatches of the same species, one report per hatch, and withdrawal. The existing converter outputs are sufficient for this patch. The existing data converter already exports gender ratio, hatch data, and groups.

Breeding compatibility, egg production, inheritance, care pricing, the Egg-move converter, and the day-care map scripts are outside this patch. The Egg summary and hatch dialogue use original text, and the Egg itself uses the procedural silhouette. Incubation accepts the step budget from its caller. Eggs stay in the party. Residents gain walking experience and apply it on withdrawal. Automatic move learning in care remains open. Controller verification uses injected keys.

## Reproducing the hatch

No converters need to be rerun. With the project's usual local assets in place, run the following commands from the project root.

```powershell
.\convert\test.ps1 'R3 V:egg-hatch-frame,0.2,16 W4.4 A P:Yes W0.7 K:B K:E K:A K:N S:egg-hatch-name K:Enter W0.45 S:egg-hatch-return Q' -Size 1920x1080 -At '427,16,38' -Fast -More @('-EggTest','-Set=40A1:7','-Seed=5')
.\convert\test.ps1 'R3 W4.4 A W0.8 S:egg-hatch-ask P:No W0.55 S:egg-hatch-declined Q' -Size 1920x1080 -At '427,16,38' -Fast -More @('-EggTest','-Set=40A1:7','-Seed=5')
```

The 1920×1080 captures were reviewed across the transition, shake, reveal, prompt, naming board, and return to the field. The Yes run logged that the hatchling was named Bean. The No run returned to the field without opening the naming board. The editor build succeeded, and the cumulative patch passed `git apply --check` against a fresh checkout of 8ae3f0a.

```powershell
foreach ($check in 'EggCheck','BattleCheck','BoxCheck','SaveCheck','DexCheck') {
    .\convert\test.ps1 'Q' -Size 960x540 -More @("-$check",'-NullRHI')
}
.\convert\controller_check.ps1
```

The egg, battle, box, save, and Pokédex checks each reported **0 wrong**.
All **27 controller checkpoints** passed, including the shop purchase. The existing center script still logs unsupported command 1000 during that run.
