# Black 2 trainer decisions

**CONFIRMED** [AI bits](https://github.com/fuddlesworth/pokebw2/blob/main/include/constants/tr_ai.h) · [script mapping](https://github.com/fuddlesworth/pokebw2/blob/main/generated/tr_ai_scripts.txt) · [command definitions](https://github.com/fuddlesworth/pokebw2/blob/main/include/asm/tr_ai.inc). Each row links the corresponding script. Probabilities below are conditional on reaching that test. SE = super effective.

|Bit|Mask|Evidence|Decision|
|---|---|---|---|
|0|0x00000001|[CONFIRMED](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s)|Basic — immunity commonly −10 or −12. Tests move-specific failures including existing status and capped stages. Partner skipped.|
|1|0x00000002|[CONFIRMED](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/eval_attack.s)|Eval attack — ordinary KO +4. Priority +1 effect gets +2 then +4. Halve-defense KO gets nothing. Conditional last-hit, first-if-attacking and delayed-hit KO get +4 on 86/256. Non-KO below best minimum damage −1 and stop. Otherwise first two conditional effects and halve-defense risk −2 on 205/256. Quad effectiveness then +2 on 176/256.|
|2|0x00000004|[CONFIRMED](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s)|Expert — situational effect dispatch including speed, typing, previous moves, status and party checks. Multiple changes can accumulate. See numerical index.|
|3|0x00000008|[CONFIRMED](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/setup_first_turn.s)|Turn zero setup list +2 on 176/256.|
|4|0x00000010|[CONFIRMED](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/target_hp.s)|Damaging turn zero +1. Nondamaging against ≤50% +1 on 128/256, independently repeat at ≤25%.|
|5|0x00000020|[CONFIRMED](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/fusion_moves.s)|Reshiram or Zekrom on turn zero using either Fusion attack +10.|
|6|0x00000040|[CONFIRMED](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/baton_pass.s)|Baton Pass — reserve required, nondamaging only. Without pass knowledge enter on 176/256. Four setup moves +5 turn zero, otherwise −10 below 60% or +1. Protect after Protect/Detect −2, otherwise +2. Pass turn zero −2, later positive Attack then SpA stages +1/+2/+3 capped at +3. Other status moves can gain +3 on 236/256 and fall through to setup.|
|7|0x00000080|[CONFIRMED](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s)|Tag strategy — spread and allied target interactions in doubles/triples. See index.|
|8|0x00000100|[CONFIRMED](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/check_hp.s)|HP mismatch lists for user then target, bands ≤30, 31–70, >70%. Each qualifying penalty −2 on 206/256.|
|9|0x00000200|[CONFIRMED](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/weather.s)|Turn zero and first turn active +5 if intended weather absent. Unmatched effects also fall through to the sun check.|
|10|0x00000400|[CONFIRMED](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/harassment.s)|Harassment list +2 on 128/256.|
|11|0x00000800|[CONFIRMED](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/roaming_pokemon.s)|Roaming escape subject to trapping checks.|
|12|0x00001000|[CONFIRMED](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/safari.s)|Safari legacy routine with mismatched dummy operand. No reliable ordinary trainer meaning.|
|13|0x00002000|[CONFIRMED](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/catch_tutorial.s)|Tutorial escape when defender HP percentage ≤20.|
|14–31|0xffffc000|GUESS|No definitions in the linked header. Treat set bits as unknown.|

## Scoring and ties

**CONFIRMED** [TrainerAI_Setup, ChooseMove, ChooseMoveAndTarget, RunScripts, AIIncrementScore](https://github.com/fuddlesworth/pokebw2/blob/main/src/battle/ai/ai_trainer_ai.c). Usable slots begin at 100, others 0. Each score addition clamps immediately at zero. No PP or unreachable triple target can zero a slot. Damage randomness per slot is 100 minus a draw 0…15. A turn random test reuses the setup draw, ordinary random tests draw afresh from 0…255. Do not multiply shared-test probabilities as if independent.

**CONFIRMED** [Selection loops](https://github.com/fuddlesworth/pokebw2/blob/main/src/battle/ai/ai_trainer_ai.c). Scan slots with slot zero as initial incumbent, collecting equal maxima and resetting on improvement. Choose a random index among ties. For multi-target decisions do this per position, reject partner results below 100 with score −1, then randomize among best positions. A position with more tied moves does not get more target weight.

## Before move scoring

**CONFIRMED** [Battle client, AICheckItemUse and AISwitchChecks](https://github.com/fuddlesworth/pokebw2/blob/main/src/battle/client/client.c). Item first. Embargo prevents use. Check four bag slots in order against current party count limits 6,4,2,1, stopping at the first exceeded limit. HP restoration requires HP ≤ DivideMaxHp(mon,4). This branch takes precedence over status curing. Otherwise check valid X boosts, crit boost at stage zero or a matching condition cure. Clear the first chosen item slot.

**CONFIRMED** [Switch helper chain](https://github.com/fuddlesworth/pokebw2/blob/main/src/battle/client/client.c). For nonzero battle type require legal switching, more living members than covered positions and a random opponent, using its Illusion disguise. Stop at first success.

1. Perish count + 1 equals duration.
2. Singles Wonder Guard, no SE answer but reserve has one, 2/3.
3. At least two attacks and all immune, try SE reserve 2/3 or normal fallback 1/2. Choice-locked immune attack uses similar tests. Locked status move has a 1/2 check.
4. Absorption pivot skips 1/3 if already holding an SE answer. For matching recorded damage and available absorbing ability, test 1/2.
5. Natural Cure asleep or frozen at ≥50% HP, take a resisting reserve against recorded damage, or 1/2 without a record.
6. Final check skips 9/10 with SE coverage, rejects summed stage values ≥4. For incoming damage and a bench SE answer, immunity gets 1/2, resistance 1/3. GUESS whether the raw stage sum makes this unreachable in typical states.
7. If no specific destination, rank ready candidates and take first unreserved. Reserve chosen slot.

## Pseudocode

**CONFIRMED** summary of [client](https://github.com/fuddlesworth/pokebw2/blob/main/src/battle/client/client.c) and [VM](https://github.com/fuddlesworth/pokebw2/blob/main/src/battle/ai/ai_trainer_ai.c).

```text
if eligible bag action succeeds, return it
if ordered switch checks succeed, return reserved switch
resolve rotation if applicable
for each candidate position
    reset four scores
    for each active bit low to high
        evaluate that script for each slot, honoring early exits
    sample one highest scoring slot
    exclude under-threshold ally result
sample one best remaining position and use its sampled move
```

## Limits

**GUESS** Boundless script revisions, extra bits, new type and move behavior, seeds and per-trainer choices are unknown. The index below is a numerical cross-reference, not a full condition interpreter. It includes shared score destinations and potentially dead branches. Follow each line link for the complete predicates, tables and fallthrough. A branch to a score and its destination are one change, never two.

## Numerical index

### Bit 0 · CONFIRMED [basic.s](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s)

|Line|Context|Local operation or branch destination|
|---|---|---|
|[15](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L15)|CheckForImmunity|branch → −10|
|[33](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L33)|CheckElectricAbsorption|branch → −12|
|[38](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L38)|CheckWaterAbsorption|branch → −12|
|[43](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L43)|CheckFireAbsorption|branch → −12|
|[49](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L49)|CheckWonderGuard|branch → −12|
|[53](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L53)|CheckGroundAbsorption|branch → −12|
|[58](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L58)|CheckWaterAbsorption2|branch → −12|
|[63](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L63)|CheckGrassAbsorption|branch → −12|
|[71](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L71)|CheckSoundproof|branch → −10|
|[72](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L72)|CheckSoundproof|branch → −10|
|[73](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L73)|CheckSoundproof|branch → −10|
|[74](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L74)|CheckSoundproof|branch → −10|
|[75](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L75)|CheckSoundproof|branch → −10|
|[76](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L76)|CheckSoundproof|branch → −10|
|[77](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L77)|CheckSoundproof|branch → −10|
|[78](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L78)|CheckSoundproof|branch → −10|
|[79](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L79)|CheckSoundproof|branch → −10|
|[80](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L80)|CheckSoundproof|branch → −10|
|[81](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L81)|CheckSoundproof|branch → −10|
|[82](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L82)|CheckSoundproof|branch → −10|
|[83](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L83)|CheckSoundproof|branch → −10|
|[84](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L84)|CheckSoundproof|branch → −10|
|[85](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L85)|CheckSoundproof|branch → −10|
|[435](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L435)|CheckCannotSleep|branch → −10|
|[436](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L436)|CheckCannotSleep|branch → −10|
|[438](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L438)|CheckCannotSleep|branch → −10|
|[439](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L439)|CheckCannotSleep|branch → −10|
|[440](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L440)|CheckCannotSleep|branch → −10|
|[444](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L444)|CheckCannotExplode|branch → −10|
|[448](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L448)|CheckCannotExplode|branch → −10|
|[454](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L454)|CheckLastMon|branch → −10|
|[455](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L455)|CheckLastMon|branch → −1|
|[461](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L461)|CheckNightmare|branch → −10|
|[462](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L462)|CheckNightmare|branch → −8|
|[464](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L464)|CheckNightmare|branch → −10|
|[468](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L468)|CheckDreamEater|branch → −8|
|[469](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L469)|CheckDreamEater|branch → −10|
|[473](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L473)|CheckBellyDrum|branch → −10|
|[476](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L476)|CheckHighStatStage_Attack|branch → −10|
|[480](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L480)|CheckHighStatStage_Defense|branch → −10|
|[484](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L484)|CheckHighStatStage_Speed|branch → −10|
|[485](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L485)|CheckHighStatStage_Speed|branch → −10|
|[489](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L489)|CheckHighStatStage_SpAttack|branch → −10|
|[493](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L493)|CheckHighStatStage_SpDefense|branch → −10|
|[498](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L498)|CheckHighStatStage_Accuracy|branch → −10|
|[500](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L500)|CheckHighStatStage_Accuracy|branch → −10|
|[501](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L501)|CheckHighStatStage_Accuracy|branch → −10|
|[506](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L506)|CheckHighStatStage_Evasion|branch → −10|
|[508](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L508)|CheckHighStatStage_Evasion|branch → −10|
|[509](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L509)|CheckHighStatStage_Evasion|branch → −10|
|[513](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L513)|CheckLowStatStage_Attack|branch → −10|
|[515](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L515)|CheckLowStatStage_Attack|branch → −12|
|[519](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L519)|CheckLowStatStage_Attack|branch → −10|
|[523](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L523)|CheckLowStatStage_Defense|branch → −10|
|[527](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L527)|CheckLowStatStage_Defense|branch → −10|
|[531](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L531)|CheckLowStatStage_Speed|branch → −10|
|[532](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L532)|CheckLowStatStage_Speed|branch → −10|
|[534](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L534)|CheckLowStatStage_Speed|branch → −10|
|[538](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L538)|CheckLowStatStage_SpAttack|branch → −10|
|[542](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L542)|CheckLowStatStage_SpDefense|branch → −10|
|[546](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L546)|CheckLowStatStage_Accuracy|branch → −10|
|[548](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L548)|CheckLowStatStage_Accuracy|branch → −10|
|[550](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L550)|CheckLowStatStage_Accuracy|branch → −10|
|[554](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L554)|CheckLowStatStage_Accuracy|branch → −10|
|[558](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L558)|CheckLowStatStage_Evasion|branch → −10|
|[560](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L560)|CheckLowStatStage_Evasion|branch → −10|
|[562](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L562)|CheckLowStatStage_Evasion|branch → −10|
|[566](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L566)|CheckClearBodyEffect|branch → −12|
|[570](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L570)|CheckClearBodyEffect|branch → −10|
|[571](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L571)|CheckClearBodyEffect|branch → −10|
|[572](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L572)|CheckClearBodyEffect|branch → −12|
|[592](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L592)|CheckStatStageImbalance|branch → −10|
|[599](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L599)|CheckCanForceSwitch|branch → −10|
|[603](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L603)|CheckCanForceSwitch|branch → −10|
|[604](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L604)|CheckCanForceSwitch|branch → −12|
|[611](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L611)|CheckCanRecoverHP|apply -8|
|[618](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L618)|CheckCannotPoison|branch → −10|
|[619](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L619)|CheckCannotPoison|branch → −10|
|[621](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L621)|CheckCannotPoison|branch → −10|
|[622](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L622)|CheckCannotPoison|branch → −10|
|[624](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L624)|CheckCannotPoison|branch → −10|
|[625](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L625)|CheckCannotPoison|branch → −10|
|[626](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L626)|CheckCannotPoison|branch → −10|
|[630](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L630)|CheckCannotPoison|branch → −12|
|[633](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L633)|CheckCannotPoison|branch → −10|
|[639](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L639)|CheckCannotPoison_Hydration|branch → −10|
|[642](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L642)|CheckCannotPoison_StatusOrSafeguard|branch → −10|
|[643](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L643)|CheckCannotPoison_StatusOrSafeguard|branch → −10|
|[647](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L647)|CheckAlreadyUnderLightScreen|branch → −8|
|[651](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L651)|CheckOHKOWouldFail|branch → −10|
|[655](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L655)|CheckOHKOWouldFail|branch → −10|
|[658](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L658)|CheckOHKOWouldFail_Levels|branch → −10|
|[665](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L665)|CheckMagnitude|branch → −10|
|[668](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L668)|CheckNonStandardDamageOrChargeTurn|branch → −10|
|[675](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L675)|CheckNonStandardDamageOrChargeTurn|branch → −10|
|[681](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L681)|CheckAlreadyUnderMist|branch → −8|
|[685](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L685)|CheckAlreadyPumpedUp|branch → −10|
|[689](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L689)|CheckCannotConfuse|branch → −5|
|[690](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L690)|CheckCannotConfuse|branch → −10|
|[692](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L692)|CheckCannotConfuse|branch → −10|
|[696](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L696)|CheckCannotConfuse|branch → −12|
|[702](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L702)|CheckAlreadyUnderReflect|branch → −8|
|[706](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L706)|CheckCannotParalyze|branch → −10|
|[708](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L708)|CheckCannotParalyze|branch → −10|
|[709](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L709)|CheckCannotParalyze|branch → −10|
|[717](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L717)|CheckCannotParalyze_ThunderWave|branch → −10|
|[718](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L718)|CheckCannotParalyze_ThunderWave|branch → −10|
|[719](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L719)|CheckCannotParalyze_ThunderWave|branch → −12|
|[722](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L722)|CheckCannotParalyze_ImmuneToStatus|branch → −10|
|[723](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L723)|CheckCannotParalyze_ImmuneToStatus|branch → −10|
|[727](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L727)|CheckCannotSubstitute|branch → −8|
|[728](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L728)|CheckCannotSubstitute|branch → −10|
|[732](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L732)|CheckCannotLeechSeed|branch → −10|
|[734](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L734)|CheckCannotLeechSeed|branch → −10|
|[736](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L736)|CheckCannotLeechSeed|branch → −10|
|[738](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L738)|CheckCannotLeechSeed|branch → −10|
|[739](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L739)|CheckCannotLeechSeed|branch → −12|
|[743](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L743)|CheckCannotDisable|branch → −8|
|[747](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L747)|CheckCannotDisable|branch → −12|
|[753](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L753)|CheckCannotEncore|branch → −8|
|[757](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L757)|CheckCannotEncore|branch → −12|
|[764](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L764)|CheckAttackerAsleep|branch → −8|
|[768](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L768)|CheckLockOn|branch → −10|
|[770](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L770)|CheckLockOn|branch → −10|
|[772](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L772)|CheckLockOn|branch → −10|
|[776](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L776)|CheckMeanLook|branch → −10|
|[780](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L780)|CheckMeanLook|branch → −12|
|[790](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L790)|CheckCurse|branch → −10|
|[791](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L791)|CheckCurse|branch → −8|
|[795](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L795)|CheckCurse_GhostType|branch → −10|
|[797](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L797)|CheckCurse_GhostType|branch → −10|
|[802](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L802)|CheckSpikes|branch → −10|
|[804](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L804)|CheckSpikes|branch → −10|
|[808](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L808)|CheckSpikes|branch → −12|
|[814](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L814)|CheckForesight|branch → −10|
|[818](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L818)|CheckForesight|branch → −12|
|[824](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L824)|CheckPerishSong|branch → −10|
|[829](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L829)|CheckSandstorm|branch → −8|
|[833](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L833)|CheckCannotAttract|branch → −10|
|[835](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L835)|CheckCannotAttract|branch → −10|
|[839](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L839)|CheckCannotAttract|branch → −12|
|[845](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L845)|CheckCannotAttract_Gender|branch → −10|
|[850](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L850)|CheckCannotAttract_BothMale|branch → −10|
|[855](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L855)|CheckCannotAttract_BothFemale|branch → −10|
|[861](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L861)|CheckAlreadyUnderSafeguard|branch → −8|
|[866](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L866)|CheckMemento|branch → −12|
|[870](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L870)|CheckMemento|branch → −10|
|[871](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L871)|CheckMemento|branch → −10|
|[874](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L874)|CheckMemento_CheckStatStages|branch → −10|
|[875](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L875)|CheckMemento_CheckStatStages|branch → −8|
|[877](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L877)|CheckMemento_CheckStatStages|branch → −10|
|[882](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L882)|CheckBatonPass|branch → −10|
|[891](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L891)|CheckRainDance|branch → −8|
|[895](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L895)|CheckCurrentWeatherIsRain|branch → −8|
|[900](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L900)|CheckSunnyDay|branch → −8|
|[904](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L904)|CheckFutureSight|branch → −12|
|[909](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L909)|CheckFirstTurnInBattle|branch → −10|
|[914](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L914)|CheckMaxStockpile|branch → −10|
|[918](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L918)|CheckCanSpitUpOrSwallow|branch → −10|
|[920](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L920)|CheckCanSpitUpOrSwallow|branch → −10|
|[926](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L926)|CheckHail|branch → −8|
|[932](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L932)|CheckTorment|branch → −10|
|[936](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L936)|CheckTorment|branch → −12|
|[943](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L943)|CheckCannotBurn|branch → −10|
|[944](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L944)|CheckCannotBurn|branch → −10|
|[945](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L945)|CheckCannotBurn|branch → −10|
|[947](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L947)|CheckCannotBurn|branch → −10|
|[949](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L949)|CheckCannotBurn|branch → −10|
|[950](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L950)|CheckCannotBurn|branch → −10|
|[954](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L954)|CheckCannotBurn|branch → −12|
|[961](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L961)|CheckMakeGlobalTarget|branch → −10|
|[965](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L965)|CheckTaunt|branch → −10|
|[970](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L970)|CheckHelpingHand|branch → −10|
|[975](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L975)|CheckCanRemoveItem|branch → −10|
|[977](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L977)|CheckCanRemoveItem|branch → −10|
|[981](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L981)|CheckAlreadyIngrained|branch → −10|
|[986](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L986)|CheckCanRecycle|branch → −10|
|[990](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L990)|CheckCanImprison|branch → −10|
|[998](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L998)|CheckCanRefreshStatus|branch → −10|
|[1004](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1004)|CheckCanMudSport|branch → −10|
|[1009](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1009)|CheckTickle|branch → −12|
|[1013](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1013)|CheckTickle|branch → −10|
|[1014](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1014)|CheckTickle|branch → −10|
|[1015](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1015)|CheckTickle|branch → −12|
|[1018](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1018)|CheckTickle_CheckStatStages|branch → −10|
|[1019](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1019)|CheckTickle_CheckStatStages|branch → −8|
|[1023](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1023)|CheckCosmicPower|branch → −10|
|[1024](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1024)|CheckCosmicPower|branch → −8|
|[1028](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1028)|CheckBulkUp|branch → −10|
|[1029](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1029)|CheckBulkUp|branch → −8|
|[1033](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1033)|CheckWaterSport|branch → −10|
|[1037](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1037)|CheckCalmMind|branch → −10|
|[1038](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1038)|CheckCalmMind|branch → −8|
|[1042](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1042)|CheckDragonDance|branch → −10|
|[1043](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1043)|CheckDragonDance|branch → −10|
|[1044](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1044)|CheckDragonDance|branch → −8|
|[1051](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1051)|CheckGravityActive|branch → −10|
|[1055](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1055)|CheckMiracleEye|branch → −10|
|[1059](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1059)|CheckMiracleEye|branch → −12|
|[1065](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1065)|CheckHealingWish|apply -20|
|[1067](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1067)|CheckHealingWish|branch → −10|
|[1070](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1070)|CheckHealingWish|branch → −10|
|[1077](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1077)|CheckNaturalGift|branch → −10|
|[1078](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1078)|CheckNaturalGift|branch → −10|
|[1149](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1149)|CheckTailwind|branch → −8|
|[1150](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1150)|CheckTailwind|branch → −10|
|[1154](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1154)|CheckAcupressure|branch → −10|
|[1155](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1155)|CheckAcupressure|branch → −10|
|[1156](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1156)|CheckAcupressure|branch → −10|
|[1157](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1157)|CheckAcupressure|branch → −10|
|[1158](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1158)|CheckAcupressure|branch → −10|
|[1159](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1159)|CheckAcupressure|branch → −10|
|[1160](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1160)|CheckAcupressure|branch → −10|
|[1164](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1164)|CheckMetalBurst|branch → −10|
|[1166](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1166)|CheckMetalBurst|branch → −10|
|[1168](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1168)|CheckMetalBurst|branch → −10|
|[1173](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1173)|CheckMetalBurst|branch → −10|
|[1179](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1179)|CheckEmbargo|branch → −10|
|[1183](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1183)|CheckEmbargo|branch → −10|
|[1187](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1187)|CheckEmbargo|branch → −12|
|[1193](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1193)|CheckFling|branch → −10|
|[1195](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1195)|CheckFling|branch → −10|
|[1197](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1197)|CheckFling|branch → −10|
|[1222](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1222)|FlingPoison_AttackerChecks|branch → −5|
|[1223](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1223)|FlingPoison_AttackerChecks|branch → −5|
|[1225](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1225)|FlingPoison_AttackerChecks|branch → −5|
|[1226](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1226)|FlingPoison_AttackerChecks|branch → −5|
|[1228](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1228)|FlingPoison_AttackerChecks|branch → −5|
|[1229](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1229)|FlingPoison_AttackerChecks|branch → −5|
|[1231](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1231)|FlingPoison_AttackerChecks|branch → −5|
|[1232](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1232)|FlingPoison_AttackerChecks|branch → −5|
|[1233](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1233)|FlingPoison_AttackerChecks|branch → −5|
|[1234](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1234)|FlingPoison_AttackerChecks|branch → −5|
|[1235](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1235)|FlingPoison_AttackerChecks|branch → −5|
|[1251](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1251)|FlingBurn_AttackerChecks|branch → −5|
|[1252](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1252)|FlingBurn_AttackerChecks|branch → −5|
|[1254](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1254)|FlingBurn_AttackerChecks|branch → −5|
|[1256](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1256)|FlingBurn_AttackerChecks|branch → −5|
|[1258](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1258)|FlingBurn_AttackerChecks|branch → −5|
|[1259](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1259)|FlingBurn_AttackerChecks|branch → −5|
|[1260](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1260)|FlingBurn_AttackerChecks|branch → −5|
|[1261](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1261)|FlingBurn_AttackerChecks|branch → −5|
|[1265](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1265)|FlingParalyze|branch → −5|
|[1266](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1266)|FlingParalyze|branch → −5|
|[1268](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1268)|FlingParalyze|branch → −5|
|[1285](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1285)|CheckCanPsychoShift|branch → −10|
|[1286](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1286)|CheckCanPsychoShift|branch → −10|
|[1290](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1290)|CheckCanPsychoShift|branch → −10|
|[1293](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1293)|PsychoShift_CheckSafeguard|branch → −10|
|[1302](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1302)|PsychoShift_Poison|branch → −10|
|[1304](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1304)|PsychoShift_Poison|branch → −10|
|[1305](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1305)|PsychoShift_Poison|branch → −10|
|[1307](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1307)|PsychoShift_Poison|branch → −10|
|[1308](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1308)|PsychoShift_Poison|branch → −10|
|[1310](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1310)|PsychoShift_Poison|branch → −10|
|[1311](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1311)|PsychoShift_Poison|branch → −10|
|[1312](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1312)|PsychoShift_Poison|branch → −10|
|[1317](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1317)|PsychoShift_Burn|branch → −10|
|[1319](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1319)|PsychoShift_Burn|branch → −10|
|[1321](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1321)|PsychoShift_Burn|branch → −10|
|[1322](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1322)|PsychoShift_Burn|branch → −10|
|[1327](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1327)|PsychoShift_Paralysis|branch → −10|
|[1333](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1333)|CheckHealBlock|branch → −10|
|[1337](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1337)|CheckHealBlock|branch → −12|
|[1343](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1343)|CheckPowerTrick|branch → −10|
|[1347](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1347)|CheckGastroAcid|branch → −10|
|[1349](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1349)|CheckGastroAcid|branch → −10|
|[1350](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1350)|CheckGastroAcid|branch → −10|
|[1351](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1351)|CheckGastroAcid|branch → −10|
|[1352](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1352)|CheckGastroAcid|branch → −10|
|[1353](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1353)|CheckGastroAcid|branch → −10|
|[1354](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1354)|CheckGastroAcid|branch → −10|
|[1355](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1355)|CheckGastroAcid|branch → −10|
|[1356](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1356)|CheckGastroAcid|branch → −10|
|[1360](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1360)|CheckGastroAcid|branch → −12|
|[1366](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1366)|CheckLuckyChant|branch → −10|
|[1373](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1373)|CheckCopycat|branch → −10|
|[1385](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1385)|CheckGuardSwap_SpAttack|branch → −10|
|[1397](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1397)|CheckGuardSwap_SpDefense|branch → −10|
|[1404](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1404)|CheckLastResort|apply -10|
|[1411](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1411)|CheckWorrySeed|branch → −10|
|[1412](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1412)|CheckWorrySeed|branch → −10|
|[1413](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1413)|CheckWorrySeed|branch → −10|
|[1414](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1414)|CheckWorrySeed|branch → −10|
|[1415](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1415)|CheckWorrySeed|branch → −10|
|[1419](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1419)|CheckWorrySeed|apply -10|
|[1423](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1423)|CheckWorrySeed|branch → −12|
|[1430](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1430)|CheckToxicSpikes|branch → −10|
|[1432](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1432)|CheckToxicSpikes|branch → −10|
|[1436](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1436)|CheckToxicSpikes|branch → −12|
|[1442](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1442)|CheckAquaRing|branch → −10|
|[1446](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1446)|CheckMagnetRise|branch → −10|
|[1448](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1448)|CheckMagnetRise|branch → −10|
|[1450](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1450)|CheckMagnetRise|branch → −10|
|[1452](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1452)|CheckMagnetRise|branch → −10|
|[1462](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1462)|CheckDefog|branch → −12|
|[1469](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1469)|CheckDefog_Weather|branch → −10|
|[1473](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1473)|CheckDefog_Weather|branch → −10|
|[1479](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1479)|CheckTrickRoom|branch → −10|
|[1480](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1480)|CheckTrickRoom|branch → −10|
|[1485](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1485)|CheckCaptivate|branch → −12|
|[1489](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1489)|CheckCaptivate|branch → −10|
|[1490](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1490)|CheckCaptivate|branch → −10|
|[1491](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1491)|CheckCaptivate|branch → −10|
|[1492](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1492)|CheckCaptivate|branch → −12|
|[1498](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1498)|CheckCaptivate_CheckGender|branch → −10|
|[1503](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1503)|CheckCaptivate_CheckMale|branch → −10|
|[1508](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1508)|CheckCaptivate_CheckFemale|branch → −10|
|[1511](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1511)|CheckCaptivate_CheckStatStage|branch → −10|
|[1515](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1515)|CheckStealthRock|branch → −10|
|[1517](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1517)|CheckStealthRock|branch → −10|
|[1521](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1521)|CheckStealthRock|branch → −12|
|[1527](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1527)|CheckLunarDance|apply -20|
|[1529](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1529)|CheckLunarDance|branch → −10|
|[1533](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1533)|CheckLunarDance|branch → −10|
|[1541](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1541)|CheckHoneClaws|branch → −10|
|[1542](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1542)|CheckHoneClaws|branch → −8|
|[1545](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1545)|CheckHoneClaws_StatStages|branch → −10|
|[1546](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1546)|CheckHoneClaws_StatStages|branch → −8|
|[1551](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1551)|CheckWideGuard|branch → −10|
|[1561](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1561)|CheckWonderRoom|branch → −10|
|[1571](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1571)|CheckAutotomize|branch → −10|
|[1575](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1575)|CheckTelekinesis|branch → −10|
|[1579](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1579)|CheckTelekinesis|branch → −12|
|[1585](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1585)|CheckMagicRoom|branch → −10|
|[1598](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1598)|CheckQuiverDance|branch → −10|
|[1599](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1599)|CheckQuiverDance|branch → −8|
|[1600](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1600)|CheckQuiverDance|branch → −6|
|[1616](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1616)|CheckSoak|branch → −10|
|[1632](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1632)|CheckSimpleBeam|branch → −10|
|[1633](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1633)|CheckSimpleBeam|branch → −10|
|[1634](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1634)|CheckSimpleBeam|branch → −10|
|[1635](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1635)|CheckSimpleBeam|branch → −10|
|[1639](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1639)|CheckSimpleBeam|branch → −12|
|[1648](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1648)|CheckEntrainment|branch → −12|
|[1655](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1655)|CheckAfterYou|branch → −10|
|[1660](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1660)|CheckRound|branch → −10|
|[1680](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1680)|CheckAllySwitch|branch → −10|
|[1684](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1684)|CheckShellSmash|branch → −10|
|[1685](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1685)|CheckShellSmash|branch → −8|
|[1686](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1686)|CheckShellSmash|branch → −6|
|[1691](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1691)|CheckHealPulse|branch → −10|
|[1701](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1701)|CheckShiftGear|branch → −10|
|[1702](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1702)|CheckShiftGear|branch → −8|
|[1713](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1713)|CheckQuash|branch → −10|
|[1717](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1717)|CheckGrowth|branch → −10|
|[1718](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1718)|CheckGrowth|branch → −8|
|[1734](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1734)|CheckFinalGambit|branch → −10|
|[1735](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1735)|CheckFinalGambit|branch → −1|
|[1744](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1744)|CheckCoil|branch → −10|
|[1745](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1745)|CheckCoil|branch → −8|
|[1746](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1746)|CheckCoil|branch → −6|
|[1751](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1751)|CheckBestow|branch → −10|
|[1753](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1753)|CheckBestow|branch → −10|
|[1766](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1766)|CheckWorkUp|branch → −10|
|[1767](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1767)|CheckWorkUp|branch → −8|
|[1771](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1771)|CheckCottonGuard|branch → −10|
|[1790](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1790)|ScoreMinus1|apply -1|
|[1794](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1794)|ScoreMinus2|apply -2|
|[1798](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1798)|ScoreMinus3|apply -3|
|[1802](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1802)|ScoreMinus5|apply -5|
|[1806](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1806)|ScoreMinus6|apply -6|
|[1810](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1810)|ScoreMinus8|apply -8|
|[1814](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1814)|ScoreMinus10|apply -10|
|[1818](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1818)|ScoreMinus12|apply -12|
|[1822](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1822)|ScoreMinus30|apply -30|
|[1826](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1826)|ScorePlus1|apply +1|
|[1830](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1830)|ScorePlus2|apply +2|
|[1834](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1834)|ScorePlus3|apply +3|
|[1838](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1838)|ScorePlus5|apply +5|
|[1842](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/basic.s#L1842)|ScorePlus10|apply +10|

### Bit 1 · CONFIRMED [eval_attack.s](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/eval_attack.s)

|Line|Context|Local operation or branch destination|
|---|---|---|
|[10](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/eval_attack.s#L10)|Main|branch → −1|
|[17](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/eval_attack.s#L17)|MaybeDeprioritize|fresh < 51 → 51/256 → EvalAttack_CheckQuadEffective|
|[18](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/eval_attack.s#L18)|MaybeDeprioritize|apply -2|
|[25](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/eval_attack.s#L25)|TryScorePlus2|fresh < 80 → 80/256 → EvalAttack_Terminate|
|[26](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/eval_attack.s#L26)|TryScorePlus2|apply +2|
|[38](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/eval_attack.s#L38)|TryScorePlus4|fresh < 170 → 170/256 → EvalAttack_Terminate|
|[42](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/eval_attack.s#L42)|ScorePlus2|apply +2|
|[45](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/eval_attack.s#L45)|ScorePlus4|apply +4|
|[51](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/eval_attack.s#L51)|ScoreMinus1|apply -1|
|[55](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/eval_attack.s#L55)|ScoreMinus2|apply -2|
|[59](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/eval_attack.s#L59)|ScoreMinus3|apply -3|
|[63](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/eval_attack.s#L63)|ScoreMinus5|apply -5|
|[67](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/eval_attack.s#L67)|ScoreMinus6|apply -6|
|[71](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/eval_attack.s#L71)|ScoreMinus8|apply -8|
|[75](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/eval_attack.s#L75)|ScoreMinus10|apply -10|
|[79](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/eval_attack.s#L79)|ScoreMinus12|apply -12|
|[83](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/eval_attack.s#L83)|ScoreMinus30|apply -30|
|[87](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/eval_attack.s#L87)|ScorePlus1|apply +1|
|[91](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/eval_attack.s#L91)|ScorePlus2|apply +2|
|[95](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/eval_attack.s#L95)|ScorePlus3|apply +3|
|[99](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/eval_attack.s#L99)|ScorePlus5|apply +5|
|[103](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/eval_attack.s#L103)|ScorePlus10|apply +10|

### Bit 2 · CONFIRMED [expert.s](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s)

|Line|Context|Local operation or branch destination|
|---|---|---|
|[365](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L365)|StatusSleep_ScoreMinus1|apply -1|
|[368](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L368)|StatusSleep_TryScoreMinus1|fresh < 128 → 128/256 → Expert_StatusSleep_End|
|[369](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L369)|StatusSleep_TryScoreMinus1|apply -1|
|[373](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L373)|StatusSleep_TryScorePlus1|fresh < 128 → 128/256 → Expert_StatusSleep_End|
|[374](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L374)|StatusSleep_TryScorePlus1|apply +1|
|[388](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L388)|DrainMove_TryScoreMinus3|fresh < 50 → 50/256 → Expert_DrainMove_End|
|[389](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L389)|DrainMove_TryScoreMinus3|apply -3|
|[396](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L396)|Explosion|apply -1|
|[398](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L398)|Explosion|fresh < 128 → 128/256 → Expert_Explosion_CheckUserHighHP|
|[399](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L399)|Explosion|apply -1|
|[404](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L404)|Explosion_CheckUserHighHP|shared < 50 → 50/256 → Expert_Explosion_End|
|[405](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L405)|Explosion_CheckUserHighHP|branch → −3|
|[409](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L409)|Explosion_CheckUserMediumHP|shared > 128 → 127/256 → Expert_Explosion_CheckUserLowHP|
|[410](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L410)|Explosion_CheckUserMediumHP|apply +1|
|[414](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L414)|Explosion_CheckUserLowHP|shared > 128 → 127/256 → Expert_Explosion_End|
|[415](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L415)|Explosion_CheckUserLowHP|apply +1|
|[419](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L419)|Explosion_TryScoreMinus1|shared < 50 → 50/256 → Expert_Explosion_End|
|[420](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L420)|Explosion_TryScoreMinus1|apply -1|
|[435](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L435)|DreamEater_TryScorePlus3|fresh < 51 → 51/256 → Expert_DreamEater_End|
|[436](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L436)|DreamEater_TryScorePlus3|apply +3|
|[440](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L440)|DreamEater_ScoreMinus1|fresh < 50 → 50/256 → Expert_DreamEater_TryScoreMinus1|
|[441](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L441)|DreamEater_ScoreMinus1|apply -2|
|[444](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L444)|DreamEater_TryScoreMinus1|fresh < 50 → 50/256 → Expert_DreamEater_End|
|[445](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L445)|DreamEater_TryScoreMinus1|apply -1|
|[454](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L454)|MirrorMove|fresh < 128 → 128/256 → Expert_MirrorMove_End|
|[455](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L455)|MirrorMove|apply +2|
|[461](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L461)|MirrorMove_TryScoreMinus1|fresh < 80 → 80/256 → Expert_MirrorMove_End|
|[462](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L462)|MirrorMove_TryScoreMinus1|apply -1|
|[521](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L521)|StatusAttackUp|fresh < 100 → 100/256 → Expert_StatusAttackUp_CheckUserHPRange|
|[522](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L522)|StatusAttackUp|apply -1|
|[528](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L528)|StatusAttackUp_CheckUserAtMaxHP|fresh < 128 → 128/256 → Expert_StatusAttackUp_CheckUserHPRange|
|[531](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L531)|StatusAttackUp_ScorePlus2|apply +2|
|[536](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L536)|StatusAttackUp_CheckUserHPRange|fresh < 40 → 40/256 → Expert_StatusAttackUp_End|
|[539](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L539)|StatusAttackUp_ScoreMinus2|apply -2|
|[546](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L546)|StatusDefenseUp|fresh < 100 → 100/256 → Expert_StatusDefenseUp_ScorePlus2|
|[547](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L547)|StatusDefenseUp|apply -1|
|[553](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L553)|StatusDefenseUp_CheckUserAtMaxHP|fresh < 128 → 128/256 → Expert_StatusDefenseUp_CheckUserHighHP|
|[556](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L556)|StatusDefenseUp_ScorePlus2|apply +2|
|[560](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L560)|StatusDefenseUp_CheckUserHighHP|fresh < 200 → 200/256 → Expert_StatusDefenseUp_End|
|[569](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L569)|StatusDefenseUp_CheckUserMediumHP|fresh < 60 → 60/256 → Expert_StatusDefenseUp_End|
|[572](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L572)|StatusDefenseUp_UserAtLowHP|fresh < 60 → 60/256 → Expert_StatusDefenseUp_End|
|[575](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L575)|StatusDefenseUp_ScoreMinus2|apply -2|
|[582](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L582)|Autotomize|fresh < 60 → 60/256 → Expert_StatusSpeedUp|
|[583](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L583)|Autotomize|apply +1|
|[587](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L587)|StatusSpeedUp|apply -3|
|[604](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L604)|StatusSpeedUp_TryScorePlus2|fresh < 70 → 70/256 → Expert_StatusSpeedUp_TryScorePlus2_2|
|[605](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L605)|StatusSpeedUp_TryScorePlus2|apply +2|
|[608](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L608)|StatusSpeedUp_TryScorePlus2_2|fresh < 70 → 70/256 → Expert_StatusSpeedUp_End|
|[609](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L609)|StatusSpeedUp_TryScorePlus2_2|apply +2|
|[616](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L616)|StatusSpAttackUp|fresh < 100 → 100/256 → Expert_StatusSpAttackUp_CheckUserHPRange|
|[617](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L617)|StatusSpAttackUp|apply -1|
|[623](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L623)|StatusSpAttackUp_CheckUserAtMaxHP|fresh < 128 → 128/256 → Expert_StatusSpAttackUp_CheckUserHPRange|
|[626](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L626)|StatusSpAttackUp_ScorePlus2|apply +2|
|[631](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L631)|StatusSpAttackUp_CheckUserHPRange|fresh < 70 → 70/256 → Expert_StatusSpAttackUp_End|
|[634](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L634)|StatusSpAttackUp_ScoreMinus2|apply -2|
|[641](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L641)|StatusSpDefenseUp|fresh < 100 → 100/256 → Expert_StatusSpDefenseUp_CheckUserHighHP|
|[642](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L642)|StatusSpDefenseUp|apply -1|
|[648](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L648)|StatusSpDefenseUp_CheckUserAtMaxHP|fresh < 128 → 128/256 → Expert_StatusSpDefenseUp_CheckUserHighHP|
|[651](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L651)|StatusSpDefenseUp_ScorePlus2|apply +2|
|[655](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L655)|StatusSpDefenseUp_CheckUserHighHP|fresh < 200 → 200/256 → Expert_StatusSpDefenseUp_End|
|[664](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L664)|StatusSpDefenseUp_CheckUserMediumHP|fresh < 60 → 60/256 → Expert_StatusSpDefenseUp_End|
|[667](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L667)|StatusSpDefenseUp_UserAtLowHP|fresh < 60 → 60/256 → Expert_StatusSpDefenseUp_End|
|[670](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L670)|StatusSpDefenseUp_TryScoreMinus2|apply -2|
|[677](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L677)|StatusAccuracyUp|fresh < 50 → 50/256 → Expert_StatusAccuracyUp_TryScoreMinus2|
|[678](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L678)|StatusAccuracyUp|apply -2|
|[682](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L682)|StatusAccuracyUp_TryScoreMinus2|apply -2|
|[732](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L732)|StatusEvasionUp_TryScorePlus1|fresh < 50 → 50/256 → Expert_StatusEvasionUp_CheckEnemyCursed|
|[733](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L733)|StatusEvasionUp_TryScorePlus1|apply +1|
|[737](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L737)|StatusEvasionUp_TryScoreMinus1|fresh < 50 → 50/256 → Expert_StatusEvasionUp_CheckEnemyCursed|
|[738](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L738)|StatusEvasionUp_TryScoreMinus1|apply -1|
|[751](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L751)|StatusEvasionUp_CheckHPRanges|fresh < 50 → 50/256 → Expert_StatusEvasionUp_End|
|[754](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L754)|StatusEvasionUp_ScoreMinus2|apply +1|
|[780](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L780)|StatusEvasionUp_TryScorePlus1_2|fresh < 50 → 50/256 → Expert_StatusEvasionUp_CheckEvasionStage|
|[781](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L781)|StatusEvasionUp_TryScorePlus1_2|apply +1|
|[787](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L787)|StatusEvasionUp_CheckEvasionStage|fresh < 50 → 50/256 → Expert_StatusEvasionUp_CheckBatonPass|
|[788](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L788)|StatusEvasionUp_CheckEvasionStage|apply -1|
|[793](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L793)|StatusEvasionUp_CheckBatonPass|fresh < 50 → 50/256 → Expert_StatusEvasionUp_CheckHP|
|[794](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L794)|StatusEvasionUp_CheckBatonPass|apply +1|
|[798](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L798)|StatusEvasionUp_CheckHP|fresh < 70 → 70/256 → Expert_StatusEvasionUp_End_2|
|[801](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L801)|StatusEvasionUp_ScoreMinus2_2|apply -2|
|[814](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L814)|BypassAccuracyMove_ScorePlus1|apply +1|
|[817](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L817)|BypassAccuracyMove_TryScorePlus1|fresh < 100 → 100/256 → Expert_BypassAccuracyMove_End|
|[818](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L818)|BypassAccuracyMove_TryScorePlus1|apply +1|
|[825](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L825)|StatusAttackDown|apply -1|
|[827](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L827)|StatusAttackDown|apply -1|
|[831](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L831)|StatusAttackDown_CheckTargetStatStage|fresh < 50 → 50/256 → Expert_StatusAttackDown_CheckTargetHP|
|[832](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L832)|StatusAttackDown_CheckTargetStatStage|apply -2|
|[836](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L836)|StatusAttackDown_CheckTargetHP|apply -2|
|[841](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L841)|StatusAttackDown_CheckLastUsedMove|fresh < 128 → 128/256 → Expert_StatusAttackDown_End|
|[842](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L842)|StatusAttackDown_CheckLastUsedMove|apply -2|
|[861](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L861)|StatusDefenseDown_TryScoreMinus2|fresh < 50 → 50/256 → Expert_StatusDefenseDown_CheckTargetHP|
|[862](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L862)|StatusDefenseDown_TryScoreMinus2|apply -2|
|[866](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L866)|StatusDefenseDown_CheckTargetHP|apply -2|
|[889](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L889)|StatusSpeedDown|apply -3|
|[893](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L893)|StatusSpeedDown_TryScorePlus2|fresh < 70 → 70/256 → Expert_StatusSpeedDown_End|
|[894](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L894)|StatusSpeedDown_TryScorePlus2|apply +2|
|[901](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L901)|StatusSpAttackDown|apply -1|
|[903](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L903)|StatusSpAttackDown|apply -1|
|[907](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L907)|StatusSpAttackDown_CheckTargetStatStage|fresh < 50 → 50/256 → Expert_StatusSpAttackDown_CheckTargetHP|
|[908](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L908)|StatusSpAttackDown_CheckTargetStatStage|apply -2|
|[912](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L912)|StatusSpAttackDown_CheckTargetHP|apply -2|
|[917](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L917)|StatusSpAttackDown_CheckLastUsedMove|fresh < 128 → 128/256 → Expert_StatusSpAttackDown_End|
|[918](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L918)|StatusSpAttackDown_CheckLastUsedMove|apply -2|
|[939](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L939)|StatusSpDefenseDown_TryScoreMinus2|fresh < 50 → 50/256 → Expert_StatusSpDefenseDown_CheckTargetHP|
|[940](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L940)|StatusSpDefenseDown_TryScoreMinus2|apply -2|
|[944](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L944)|StatusSpDefenseDown_CheckTargetHP|apply -2|
|[954](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L954)|StatusAccuracyDown_TryScoreMinus1|fresh < 100 → 100/256 → Expert_StatusAccuracyDown_CheckUserAccuracy|
|[955](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L955)|StatusAccuracyDown_TryScoreMinus1|apply -1|
|[959](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L959)|StatusAccuracyDown_CheckUserAccuracy|fresh < 80 → 80/256 → Expert_StatusAccuracyDown_CheckTargetBadlyPoisoned|
|[960](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L960)|StatusAccuracyDown_CheckUserAccuracy|apply -2|
|[964](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L964)|StatusAccuracyDown_CheckTargetBadlyPoisoned|fresh < 70 → 70/256 → Expert_StatusAccuracyDown_CheckTargetSeeded|
|[965](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L965)|StatusAccuracyDown_CheckTargetBadlyPoisoned|apply +2|
|[969](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L969)|StatusAccuracyDown_CheckTargetSeeded|fresh < 70 → 70/256 → Expert_StatusAccuracyDown_CheckUserIngrained|
|[970](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L970)|StatusAccuracyDown_CheckTargetSeeded|apply +2|
|[974](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L974)|StatusAccuracyDown_CheckUserIngrained|fresh < 128 → 128/256 → Expert_StatusAccuracyDown_CheckTargetCursed|
|[975](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L975)|StatusAccuracyDown_CheckUserIngrained|apply +1|
|[980](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L980)|StatusAccuracyDown_CheckUserAquaRing|fresh < 128 → 128/256 → Expert_StatusAccuracyDown_CheckTargetCursed|
|[981](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L981)|StatusAccuracyDown_CheckUserAquaRing|apply +1|
|[985](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L985)|StatusAccuracyDown_CheckTargetCursed|fresh < 70 → 70/256 → Expert_StatusAccuracyDown_CheckHPRanges|
|[986](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L986)|StatusAccuracyDown_CheckTargetCursed|apply +2|
|[993](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L993)|StatusAccuracyDown_CheckHPRanges|fresh < 70 → 70/256 → Expert_StatusAccuracyDown_End|
|[996](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L996)|StatusAccuracyDown_ScoreMinus2|apply -2|
|[1006](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1006)|StatusEvasionDown_TryScoreMinus2|fresh < 50 → 50/256 → Expert_StatusEvasionDown_CheckTargetHP|
|[1007](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1007)|StatusEvasionDown_TryScoreMinus2|apply -2|
|[1011](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1011)|StatusEvasionDown_CheckTargetHP|apply -2|
|[1030](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1030)|Haze_TryScoreMinus3|fresh < 50 → 50/256 → Expert_Haze_CheckToEncourage|
|[1031](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1031)|Haze_TryScoreMinus3|apply -3|
|[1044](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1044)|Haze_CheckToEncourage|fresh < 50 → 50/256 → Expert_Haze_End|
|[1045](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1045)|Haze_CheckToEncourage|apply -1|
|[1049](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1049)|Haze_TryScorePlus3|fresh < 50 → 50/256 → Expert_Haze_End|
|[1050](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1050)|Haze_TryScorePlus3|apply +3|
|[1057](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1057)|Bide|apply -2|
|[1073](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1073)|ForceSwitch|apply -3|
|[1077](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1077)|ForceSwitch_75PercentScorePlus2|fresh < 64 → 64/256 → Expert_ForceSwitch_50PercentScorePlus2|
|[1078](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1078)|ForceSwitch_75PercentScorePlus2|apply +2|
|[1081](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1081)|ForceSwitch_50PercentScorePlus2|fresh < 128 → 128/256 → Expert_ForceSwitch_End|
|[1082](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1082)|ForceSwitch_50PercentScorePlus2|apply +2|
|[1089](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1089)|Conversion|apply -2|
|[1094](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1094)|Conversion_CheckTurnCount|fresh < 200 → 200/256 → ScoreMinus2|
|[1107](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1107)|Synthesis_ScoreMinus2|apply -2|
|[1112](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1112)|Recovery|apply -8|
|[1116](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1116)|Recovery|fresh < 70 → 70/256 → Expert_Recovery_CheckForSnatch|
|[1119](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1119)|Recovery_ScoreMinus3AndEnd|apply -3|
|[1124](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1124)|Recovery_CheckHP|fresh < 30 → 30/256 → Expert_Recovery_CheckForSnatch|
|[1125](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1125)|Recovery_CheckHP|apply -3|
|[1130](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1130)|Recovery_CheckForSnatch|fresh < 100 → 100/256 → Expert_Recovery_End|
|[1133](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1133)|Recovery_TryScorePlus2|fresh < 20 → 20/256 → Expert_Recovery_End|
|[1134](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1134)|Recovery_TryScorePlus2|apply +2|
|[1142](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1142)|ToxicLeechSeed|fresh < 50 → 50/256 → Expert_ToxicLeechSeed_CheckTargetHP|
|[1143](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1143)|ToxicLeechSeed|apply -3|
|[1147](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1147)|ToxicLeechSeed_CheckTargetHP|fresh < 50 → 50/256 → Expert_ToxicLeechSeed_CheckMoveEffectsKnown|
|[1148](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1148)|ToxicLeechSeed_CheckTargetHP|apply -3|
|[1156](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1156)|ToxicLeechSeed_TryScorePlus2|fresh < 60 → 60/256 → Expert_ToxicLeechSeed_End|
|[1157](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1157)|ToxicLeechSeed_TryScorePlus2|apply +2|
|[1165](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1165)|LightScreen|fresh < 30 → 30/256 → Expert_LightScreen_CheckLastUsedMove|
|[1166](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1166)|LightScreen|apply +1|
|[1170](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1170)|LightScreen_CheckLastUsedMove|fresh < 64 → 64/256 → Expert_LightScreen_End|
|[1171](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1171)|LightScreen_CheckLastUsedMove|apply +1|
|[1175](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1175)|LightScreen_ScoreMinus2|fresh < 30 → 30/256 → Expert_LightScreen_End|
|[1176](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1176)|LightScreen_ScoreMinus2|apply -2|
|[1184](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1184)|Rest|apply -8|
|[1190](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1190)|Rest_FasterCheckHP|fresh < 70 → 70/256 → Expert_Rest_CheckForSnatch|
|[1193](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1193)|Rest_FasterScoreMinus3|apply -3|
|[1199](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1199)|Rest_SlowerCheckHP|fresh < 50 → 50/256 → Expert_Rest_CheckForSnatch|
|[1202](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1202)|Rest_SlowerScoreMinus3|apply -3|
|[1207](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1207)|Rest_CheckForSnatch|fresh < 50 → 50/256 → Expert_Rest_End|
|[1210](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1210)|Rest_TryScorePlus3|fresh < 10 → 10/256 → Expert_Rest_End|
|[1211](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1211)|Rest_TryScorePlus3|apply +3|
|[1217](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1217)|OHKOMove|fresh < 192 → 192/256 → Expert_OHKOMove_End|
|[1218](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1218)|OHKOMove|apply +1|
|[1225](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1225)|SuperFang|apply -1|
|[1238](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1238)|BindingMove_TryScorePlus1|fresh < 128 → 128/256 → Expert_BindingMove_End|
|[1239](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1239)|BindingMove_TryScorePlus1|apply +1|
|[1250](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1250)|HighCritical|fresh < 128 → 128/256 → Expert_HighCritical_End|
|[1253](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1253)|HighCritical_TryScorePlus1|fresh < 128 → 128/256 → Expert_HighCritical_End|
|[1254](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1254)|HighCritical_TryScorePlus1|apply +1|
|[1263](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1263)|Flatter|fresh < 128 → 128/256 → Expert_StatusConfuse|
|[1264](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1264)|Flatter|apply +1|
|[1268](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1268)|StatusConfuse|fresh < 128 → 128/256 → Expert_StatusConfuse_CheckHP|
|[1269](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1269)|StatusConfuse|apply -1|
|[1273](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1273)|StatusConfuse_CheckHP|apply -1|
|[1275](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1275)|StatusConfuse_CheckHP|apply -1|
|[1282](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1282)|Swagger_PsychUp|apply +3|
|[1285](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1285)|Swagger_PsychUp|apply +2|
|[1289](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1289)|Swagger_ScoreMinus5|apply -5|
|[1297](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1297)|Reflect|fresh < 30 → 30/256 → Expert_Reflect_CheckLastUsedMove|
|[1298](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1298)|Reflect|apply +1|
|[1302](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1302)|Reflect_CheckLastUsedMove|fresh < 64 → 64/256 → Expert_Reflect_End|
|[1303](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1303)|Reflect_CheckLastUsedMove|apply +1|
|[1307](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1307)|Reflect_ScoreMinus2|fresh < 30 → 30/256 → Expert_LightScreen_End|
|[1308](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1308)|Reflect_ScoreMinus2|apply -2|
|[1318](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1318)|StatusPoison_ScoreMinus1|apply -1|
|[1326](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1326)|StatusParalyze|apply -1|
|[1330](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1330)|StatusParalyze_TryScorePlus3|fresh < 20 → 20/256 → Expert_StatusParalyze_End|
|[1331](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1331)|StatusParalyze_TryScorePlus3|apply +3|
|[1340](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1340)|VitalThrow|fresh < 180 → 180/256 → Expert_VitalThrow_End|
|[1343](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1343)|VitalThrow_TryScoreMinus1|fresh < 50 → 50/256 → Expert_VitalThrow_End|
|[1344](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1344)|VitalThrow_TryScoreMinus1|apply -1|
|[1351](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1351)|Substitute|fresh < 96 → 96/256 → Expert_Substitute_CheckUserHP|
|[1352](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1352)|Substitute|apply +1|
|[1358](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1358)|Substitute_CheckUserHP|fresh < 100 → 100/256 → Expert_Substitute_TryScoreMinus1_SecondRound|
|[1359](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1359)|Substitute_CheckUserHP|apply -1|
|[1362](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1362)|Substitute_TryScoreMinus1_SecondRound|fresh < 100 → 100/256 → Expert_Substitute_TryScoreMinus1_FinalRound|
|[1363](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1363)|Substitute_TryScoreMinus1_SecondRound|apply -1|
|[1366](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1366)|Substitute_TryScoreMinus1_FinalRound|fresh < 100 → 100/256 → Expert_Substitute_CheckTargetLastMove|
|[1367](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1367)|Substitute_TryScoreMinus1_FinalRound|apply -1|
|[1394](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1394)|Substitute_TryScorePlus1|fresh < 100 → 100/256 → Expert_Substitute_End|
|[1395](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1395)|Substitute_TryScorePlus1|apply +1|
|[1411](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1411)|RechargeTurn_TryScorePlus1|fresh < 80 → 80/256 → Expert_RechargeTurn_End|
|[1412](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1412)|RechargeTurn_TryScorePlus1|apply +1|
|[1419](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1419)|RechargeTurn_ScoreMinus1|apply -1|
|[1429](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1429)|Disable|apply +1|
|[1433](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1433)|Disable_TryScoreMinus1|fresh < 100 → 100/256 → Expert_Disable_End|
|[1434](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1434)|Disable_TryScoreMinus1|apply -1|
|[1444](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1444)|Counter|fresh < 10 → 10/256 → Expert_Counter_CheckAboveHalfHP|
|[1445](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1445)|Counter|apply -1|
|[1449](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1449)|Counter_CheckAboveHalfHP|fresh < 100 → 100/256 → Expert_Counter_CheckLastUsedMove|
|[1450](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1450)|Counter_CheckAboveHalfHP|apply -1|
|[1458](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1458)|Counter_CheckLastUsedMove|fresh < 100 → 100/256 → Expert_Counter_CheckPhysicalMove|
|[1459](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1459)|Counter_CheckLastUsedMove|apply +1|
|[1464](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1464)|Counter_CheckPhysicalMove|fresh < 100 → 100/256 → Expert_Counter_End2|
|[1465](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1465)|Counter_CheckPhysicalMove|apply +1|
|[1470](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1470)|Counter_TryScorePlus1|fresh < 100 → 100/256 → Expert_Counter_CheckOpponentTypes|
|[1471](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1471)|Counter_TryScorePlus1|apply +1|
|[1478](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1478)|Counter_CheckOpponentTypes|fresh < 50 → 50/256 → Expert_Counter_End2|
|[1481](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1481)|Counter_TryScorePlus4|fresh < 100 → 100/256 → Expert_Counter_End|
|[1482](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1482)|Counter_TryScorePlus4|apply +4|
|[1488](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1488)|Counter_ScoreMinus1|apply -1|
|[1513](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1513)|Encore_TryScorePlus3|fresh < 30 → 30/256 → Expert_Encore_End|
|[1514](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1514)|Encore_TryScorePlus3|apply +3|
|[1518](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1518)|Encore_ScoreMinus2|apply -2|
|[1612](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1612)|PainSplit|apply +1|
|[1617](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1617)|PainSplit_CheckUserHP|apply +1|
|[1621](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1621)|PainSplit_ScoreMinus1|apply -1|
|[1627](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1627)|Nightmare|apply +2|
|[1631](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1631)|LockOn|fresh < 128 → 128/256 → Expert_LockOn_End|
|[1632](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1632)|LockOn|apply +2|
|[1638](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1638)|SleepTalk|branch → +10|
|[1639](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1639)|SleepTalk|apply -5|
|[1643](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1643)|DestinyBond|apply -1|
|[1646](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1646)|DestinyBond|fresh < 128 → 128/256 → Expert_DestinyBond_CheckUserMediumHP|
|[1647](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1647)|DestinyBond|apply +1|
|[1651](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1651)|DestinyBond_CheckUserMediumHP|fresh < 128 → 128/256 → Expert_DestinyBond_CheckUserLowHP|
|[1652](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1652)|DestinyBond_CheckUserMediumHP|apply +1|
|[1656](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1656)|DestinyBond_CheckUserLowHP|fresh < 100 → 100/256 → Expert_DestinyBond_End|
|[1657](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1657)|DestinyBond_CheckUserLowHP|apply +2|
|[1675](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1675)|Reversal_ScorePlus1|apply +1|
|[1678](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1678)|Reversal_TryScorePlus1|fresh < 100 → 100/256 → Expert_Reversal_End|
|[1679](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1679)|Reversal_TryScorePlus1|apply +1|
|[1683](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1683)|Reversal_ScoreMinus1|apply -1|
|[1691](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1691)|HealBell|apply -5|
|[1699](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1699)|Thief|fresh < 50 → 50/256 → Expert_Thief_End|
|[1700](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1700)|Thief|apply +1|
|[1704](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1704)|Thief_ScoreMinus2|apply -2|
|[1748](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1748)|Curse_HighChanceScorePlus1|fresh < 32 → 32/256 → Expert_Curse_CheckDefenseStage|
|[1749](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1749)|Curse_HighChanceScorePlus1|apply +1|
|[1752](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1752)|Curse_FlipCoinScorePlus1|fresh < 128 → 128/256 → Expert_Curse_CheckDefenseStage|
|[1753](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1753)|Curse_FlipCoinScorePlus1|apply +1|
|[1757](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1757)|Curse_CheckDefenseStage|fresh < 128 → 128/256 → Expert_Curse_CheckDefenseStageAnyBoosts|
|[1758](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1758)|Curse_CheckDefenseStage|apply +1|
|[1762](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1762)|Curse_CheckDefenseStageAnyBoosts|fresh < 128 → 128/256 → Expert_Curse_End|
|[1763](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1763)|Curse_CheckDefenseStageAnyBoosts|apply +1|
|[1768](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1768)|Curse_GhostCheckHP|apply -1|
|[1779](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1779)|Protect_TryScoreMinus2|shared < 128 → 128/256 → Expert_Protect_CheckStatusConditions|
|[1780](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1780)|Protect_TryScoreMinus2|apply -2|
|[1803](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1803)|Protect_CheckStatusConditions|fresh < 85 → 85/256 → Expert_Protect_ScorePlus2|
|[1807](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1807)|Protect_ScorePlus2|apply +2|
|[1810](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1810)|Protect_TryScoreMinus1|shared < 128 → 128/256 → Expert_Protect_CheckEmptyChain|
|[1811](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1811)|Protect_TryScoreMinus1|apply -2|
|[1816](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1816)|Protect_CheckEmptyChain|apply -1|
|[1817](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1817)|Protect_CheckEmptyChain|fresh < 128 → 128/256 → Expert_Protect_End|
|[1818](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1818)|Protect_CheckEmptyChain|apply -1|
|[1825](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1825)|Protect_ScoreMinus2|apply -2|
|[1831](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1831)|Spikes|fresh < 128 → 128/256 → Expert_Spikes_End|
|[1832](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1832)|Spikes|apply +1|
|[1838](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1838)|Spikes_TryScorePlus1|fresh < 64 → 64/256 → Expert_Spikes_End|
|[1839](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1839)|Spikes_TryScorePlus1|apply +1|
|[1851](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1851)|Foresight|apply -2|
|[1855](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1855)|Foresight_FirstRoll|fresh < 80 → 80/256 → Expert_Foresight_End|
|[1858](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1858)|Foresight_SecondRoll|fresh < 80 → 80/256 → Expert_Foresight_End|
|[1859](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1859)|Foresight_SecondRoll|apply +2|
|[1869](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1869)|Endure_ScoreMinus1|apply -1|
|[1873](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1873)|Endure_TryScorePlus1|fresh < 70 → 70/256 → Expert_Endure_End|
|[1874](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1874)|Endure_TryScorePlus1|apply +1|
|[1896](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1896)|BatonPass_HighStatStage_TryScorePlus2|fresh < 80 → 80/256 → Expert_BatonPass_End|
|[1897](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1897)|BatonPass_HighStatStage_TryScorePlus2|apply +2|
|[1917](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1917)|BatonPass_ScoreMinus2|apply -2|
|[1936](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1936)|Pursuit_TryScorePlus1|fresh < 128 → 128/256 → Expert_Pursuit_CheckUturn|
|[1937](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1937)|Pursuit_TryScorePlus1|apply +1|
|[1941](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1941)|Pursuit_CheckUturn|fresh < 128 → 128/256 → Expert_Pursuit_End|
|[1942](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1942)|Pursuit_CheckUturn|apply +1|
|[1966](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1966)|RainDance_ScorePlus1|apply +1|
|[1970](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1970)|RainDance_ScoreMinus1|apply -1|
|[1989](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1989)|SunnyDay_ScorePlus1|apply +1|
|[1993](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L1993)|SunnyDay_ScoreMinus1|apply -1|
|[2003](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2003)|BellyDrum_ScoreMinus2|apply -2|
|[2022](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2022)|PsychUp_CheckUserStatStages|fresh < 50 → 50/256 → Expert_PsychUp_End|
|[2026](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2026)|PsychUp_ScorePlus2|apply +1|
|[2029](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2029)|PsychUp_ScorePlus1|apply +1|
|[2033](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2033)|PsychUp_ScoreMinus2|apply -2|
|[2043](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2043)|MirrorCoat|fresh < 10 → 10/256 → Expert_MirrorCoat_CheckAboveHalfHP|
|[2044](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2044)|MirrorCoat|apply -1|
|[2048](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2048)|MirrorCoat_CheckAboveHalfHP|fresh < 100 → 100/256 → Expert_MirrorCoat_CheckLastUsedMove|
|[2049](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2049)|MirrorCoat_CheckAboveHalfHP|apply -1|
|[2057](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2057)|MirrorCoat_CheckLastUsedMove|fresh < 100 → 100/256 → Expert_MirrorCoat_CheckSpecialMove|
|[2058](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2058)|MirrorCoat_CheckLastUsedMove|apply +1|
|[2063](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2063)|MirrorCoat_CheckSpecialMove|fresh < 100 → 100/256 → Expert_MirrorCoat_End2|
|[2064](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2064)|MirrorCoat_CheckSpecialMove|apply +1|
|[2069](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2069)|MirrorCoat_TryScorePlus1|fresh < 100 → 100/256 → Expert_MirrorCoat_CheckOpponentTypes|
|[2070](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2070)|MirrorCoat_TryScorePlus1|apply +1|
|[2077](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2077)|MirrorCoat_CheckOpponentTypes|fresh < 50 → 50/256 → Expert_MirrorCoat_End2|
|[2080](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2080)|MirrorCoat_TryScorePlus4|fresh < 100 → 100/256 → Expert_MirrorCoat_End|
|[2081](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2081)|MirrorCoat_TryScorePlus4|apply +4|
|[2087](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2087)|MirrorCoat_ScoreMinus1|apply -1|
|[2113](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2113)|ChargeTurnNoInvuln_CheckForSunnyWeather|apply +2|
|[2121](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2121)|ChargeTurnNoInvuln_ScorePlus2|apply +2|
|[2127](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2127)|ChargeTurnNoInvuln_CheckForProtectAndHP|apply -1|
|[2131](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2131)|ChargeTurnNoInvuln_ScoreMinus2|apply -2|
|[2143](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2143)|ChargeTurnNoInvuln_CheckEffectivenessAndWeather|apply +1|
|[2147](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2147)|ChargeTurnNoInvuln_TryScoreMinus3|fresh < 50 → 50/256 → Expert_ChargeTurnNoInvuln_End_2|
|[2148](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2148)|ChargeTurnNoInvuln_TryScoreMinus3|apply -3|
|[2156](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2156)|ChargeTurnWithInvuln|apply -1|
|[2167](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2167)|ChargeTurnWithInvuln_ScorePlus1AndEnd|apply +1|
|[2206](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2206)|ChargeTurnWithInvuln_TryScorePlus1|fresh < 80 → 80/256 → Expert_ChargeTurnWithInvuln_End|
|[2207](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2207)|ChargeTurnWithInvuln_TryScorePlus1|apply +1|
|[2213](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2213)|ChargeTurnWithInvuln_ScorePlus1|apply +1|
|[2223](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2223)|FakeOut|apply +2|
|[2229](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2229)|Stockpile|fresh < 128 → 128/256 → Expert_Stockpile_CheckHP|
|[2232](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2232)|Stockpile_ScorePlus2|apply +2|
|[2236](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2236)|Stockpile_CheckHP|fresh < 200 → 200/256 → Expert_Stockpile_End|
|[2240](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2240)|Stockpile_CheckLowHP|fresh < 60 → 60/256 → Expert_Stockpile_End|
|[2243](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2243)|Stockpile_ScoreMinus2|apply -2|
|[2251](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2251)|SpitUp|fresh < 80 → 80/256 → Expert_SpitUp_End|
|[2252](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2252)|SpitUp|apply +2|
|[2266](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2266)|Hail_ScorePlus1AndCheckBlizzard|apply +1|
|[2268](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2268)|Hail_ScorePlus1AndCheckBlizzard|apply +2|
|[2273](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2273)|Hail_CheckIceBody|apply +2|
|[2277](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2277)|Hail_ScoreMinus1|apply -1|
|[2290](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2290)|Facade_ScorePlus1|apply +1|
|[2299](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2299)|FocusPunch|branch → +2|
|[2300](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2300)|FocusPunch|branch → +2|
|[2301](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2301)|FocusPunch|branch → +2|
|[2306](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2306)|FocusPunch|fresh < 200 → 200/256 → Expert_FocusPunch_End|
|[2307](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2307)|FocusPunch|apply +1|
|[2311](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2311)|FocusPunch_ScoreMinus1|apply -1|
|[2315](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2315)|FocusPunch_TryScorePlus1|fresh < 100 → 100/256 → Expert_FocusPunch_End|
|[2318](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2318)|FocusPunch_ScorePlus1|apply +1|
|[2328](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2328)|SmellingSalts_ScorePlus1|apply +1|
|[2342](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2342)|Trick_ScoreMinus3|apply -3|
|[2348](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2348)|Trick_CheckOpponentItem|apply +5|
|[2367](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2367)|Trick_CheckOpponentForPoison|apply +5|
|[2385](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2385)|Trick_CheckAttackerForPoison|apply +5|
|[2401](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2401)|Trick_CheckOpponentForBurn|apply +5|
|[2408](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2408)|Trick_CheckAttackerForBurn|branch → −5|
|[2416](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2416)|Trick_CheckAttackerForBurn|apply +5|
|[2429](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2429)|Trick_CheckOpponentForSludge|apply +5|
|[2441](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2441)|Trick_CheckAttackerForSludge|apply +5|
|[2447](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2447)|Trick_CheckOpponentForFlavorBerry|fresh < 50 → 50/256 → Expert_Trick_End|
|[2448](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2448)|Trick_CheckOpponentForFlavorBerry|apply +2|
|[2544](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2544)|ChangeUserAbility_ScoreMinus1|apply -1|
|[2548](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2548)|ChangeUserAbility_TryScorePlus2|fresh < 50 → 50/256 → Expert_ChangeUserAbility_End|
|[2549](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2549)|ChangeUserAbility_TryScorePlus2|apply +2|
|[2605](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2605)|Superpower_ScoreMinus1|apply -1|
|[2612](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2612)|MagicCoat|fresh < 100 → 100/256 → Expert_MagicCoat_CheckUserFirstTurn|
|[2613](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2613)|MagicCoat|apply -1|
|[2618](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2618)|MagicCoat_CheckUserFirstTurn|fresh < 150 → 150/256 → Expert_MagicCoat_End|
|[2619](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2619)|MagicCoat_CheckUserFirstTurn|apply +1|
|[2621](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2621)|MagicCoat_CheckUserFirstTurn|fresh < 50 → 50/256 → Expert_MagicCoat_End|
|[2624](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2624)|MagicCoat_TryScoreMinus1|fresh < 30 → 30/256 → Expert_MagicCoat_End|
|[2625](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2625)|MagicCoat_TryScoreMinus1|apply -1|
|[2633](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2633)|Recycle|fresh < 50 → 50/256 → Expert_Recycle_End|
|[2634](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2634)|Recycle|apply +1|
|[2638](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2638)|Recycle_ScoreMinus2|apply -2|
|[2653](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2653)|Revenge|fresh < 180 → 180/256 → Expert_Revenge_ScoreMinus2|
|[2654](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2654)|Revenge|apply +2|
|[2658](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2658)|Revenge_ScoreMinus2|apply -2|
|[2669](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2669)|BrickBreak_ScorePlus1|apply +1|
|[2676](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2676)|KnockOff|branch → −5|
|[2680](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2680)|KnockOff|fresh < 180 → 180/256 → Expert_KnockOff_End|
|[2681](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2681)|KnockOff|apply +1|
|[2690](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2690)|Endeavor|apply +1|
|[2695](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2695)|Endeavor_SlowerCheckHP|apply +1|
|[2699](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2699)|Endeavor_ScoreMinus1|apply -1|
|[2714](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2714)|WaterSpout_TryScorePlus1|fresh < 30 → 30/256 → Expert_WaterSpout_End|
|[2715](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2715)|WaterSpout_TryScorePlus1|apply +1|
|[2720](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2720)|WaterSpout_ScorePlus1|apply +1|
|[2727](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2727)|WaterSpout_ScoreMinus1|apply -1|
|[2735](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2735)|Imprison|fresh < 100 → 100/256 → Expert_Imprison_End|
|[2736](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2736)|Imprison|apply +2|
|[2746](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2746)|Refresh_ScoreMinus1|apply -1|
|[2754](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2754)|Snatch|fresh < 30 → 30/256 → Expert_Snatch_End|
|[2758](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2758)|Snatch|fresh < 60 → 60/256 → Expert_Snatch_End|
|[2769](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2769)|Snatch_TryScorePlus2|fresh < 150 → 150/256 → Expert_Snatch_End|
|[2770](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2770)|Snatch_TryScorePlus2|apply +2|
|[2774](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2774)|Snatch_TryScorePlus1|fresh < 230 → 230/256 → Expert_Snatch_TryScoreMinus2|
|[2775](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2775)|Snatch_TryScorePlus1|apply +1|
|[2779](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2779)|Snatch_TryScoreMinus2|fresh < 30 → 30/256 → Expert_Snatch_End|
|[2780](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2780)|Snatch_TryScoreMinus2|apply -2|
|[2794](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2794)|MudSport_ScorePlus1|apply +1|
|[2798](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2798)|MudSport_ScoreMinus1|apply -1|
|[2817](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2817)|Overheat_CheckEffectiveness|fresh < 50 → 50/256 → Expert_Gravity_TryScorePlus1|
|[2818](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2818)|Overheat_CheckEffectiveness|apply +2|
|[2825](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2825)|Overheat_ScoreMinus1|apply -1|
|[2839](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2839)|WaterSport_ScorePlus1|apply +1|
|[2843](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2843)|WaterSport_ScoreMinus1|apply -1|
|[2851](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2851)|DragonDance|fresh < 50 → 50/256 → Expert_DragonDance_End|
|[2852](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2852)|DragonDance|apply -1|
|[2856](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2856)|DragonDance_TryScorePlus1|fresh < 50 → 50/256 → Expert_DragonDance_End|
|[2857](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2857)|DragonDance_TryScorePlus1|apply +1|
|[2871](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2871)|Gravity|fresh < 128 → 128/256 → Expert_Gravity_TryScorePlus1|
|[2875](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2875)|Gravity_TryScorePlus1|fresh < 64 → 64/256 → Expert_Gravity_End|
|[2876](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2876)|Gravity_TryScorePlus1|apply +1|
|[2887](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2887)|MiracleEye|apply -2|
|[2891](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2891)|MiracleEye_ExtraRandomGate|fresh < 80 → 80/256 → Expert_MiracleEye_End|
|[2894](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2894)|MiracleEye_ScorePlus2|fresh < 80 → 80/256 → Expert_MiracleEye_End|
|[2895](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2895)|MiracleEye_ScorePlus2|apply +2|
|[2908](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2908)|WakeUpSlap_ScoreMinus1|apply -1|
|[2912](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2912)|WakeUpSlap_ScorePlus1|apply +1|
|[2925](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2925)|HammerArm_ScoreMinus1|apply -1|
|[2929](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2929)|HammerArm_ScorePlus1|apply +1|
|[2942](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2942)|Brine|apply +1|
|[2943](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2943)|Brine|fresh < 128 → 128/256 → Expert_Brine_End|
|[2944](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2944)|Brine|apply +1|
|[2948](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2948)|Brine_ScoreMinus1|apply -1|
|[2955](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2955)|Feint|fresh < 64 → 64/256 → Expert_Feint_CheckConditions|
|[2968](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2968)|Feint_CheckFirstTurn|apply +2|
|[2982](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2982)|Feint_TryScorePlus1|fresh < 128 → 128/256 → Expert_Feint_CheckProtectChain|
|[2983](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2983)|Feint_TryScorePlus1|apply +1|
|[2992](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2992)|Feint_TryScorePlus1_2|fresh < 128 → 128/256 → Expert_Feint_End|
|[2993](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2993)|Feint_TryScorePlus1_2|apply +1|
|[2997](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2997)|Feint_TryScorePlus1_3|fresh < 192 → 192/256 → Expert_Feint_End|
|[2998](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L2998)|Feint_TryScorePlus1_3|apply +1|
|[3002](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3002)|Feint_ScoreMinus2|apply -2|
|[3018](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3018)|Pluck|fresh < 64 → 64/256 → Expert_Pluck_TryScorePlus1|
|[3019](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3019)|Pluck|apply +1|
|[3022](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3022)|Pluck_TryScorePlus1|fresh < 128 → 128/256 → Expert_Pluck_End|
|[3023](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3023)|Pluck_TryScorePlus1|apply +1|
|[3027](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3027)|Pluck_ScoreMinus1|apply -1|
|[3033](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3033)|Tailwind|fresh < 64 → 64/256 → Expert_Tailwind_End|
|[3037](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3037)|Tailwind|fresh < 64 → 64/256 → Expert_Tailwind_End|
|[3040](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3040)|Tailwind_ScorePlus1|apply +1|
|[3044](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3044)|Tailwind_ScoreMinus1|apply -1|
|[3052](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3052)|Acupressure|fresh < 128 → 128/256 → Expert_Acupressure_End|
|[3055](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3055)|Acupressure_TryScorePlus1|fresh < 64 → 64/256 → Expert_Acupressure_End|
|[3056](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3056)|Acupressure_TryScorePlus1|apply +1|
|[3060](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3060)|Acupressure_ScoreMinus1|apply -1|
|[3073](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3073)|MetalBurst|fresh < 10 → 10/256 → Expert_MetalBurst_MediumHPTryScoreMinus1|
|[3074](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3074)|MetalBurst|apply -1|
|[3078](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3078)|MetalBurst_MediumHPTryScoreMinus1|fresh < 100 → 100/256 → Expert_MetalBurst_HighHPTryScorePlus1|
|[3079](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3079)|MetalBurst_MediumHPTryScoreMinus1|apply -1|
|[3082](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3082)|MetalBurst_HighHPTryScorePlus1|fresh < 192 → 192/256 → Expert_MetalBurst_CheckLastUsedMove|
|[3083](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3083)|MetalBurst_HighHPTryScorePlus1|apply +1|
|[3090](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3090)|MetalBurst_CheckLastUsedMove|fresh < 100 → 100/256 → Expert_MetalBurst_TryScorePlus1|
|[3091](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3091)|MetalBurst_CheckLastUsedMove|apply +1|
|[3095](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3095)|MetalBurst_TryScorePlus1|fresh < 100 → 100/256 → Expert_MetalBurst_End|
|[3096](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3096)|MetalBurst_TryScorePlus1|apply +1|
|[3100](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3100)|MetalBurst_ScoreMinus1|apply -1|
|[3115](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3115)|UTurn_ScoreMinus1|apply -1|
|[3119](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3119)|UTurn_TryScoreMinus2|fresh < 64 → 64/256 → Expert_UTurn_CheckPartyDamage|
|[3120](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3120)|UTurn_TryScoreMinus2|apply -2|
|[3124](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3124)|UTurn_CheckPartyDamage|fresh < 64 → 64/256 → Expert_UTurn_CheckTargetHP|
|[3125](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3125)|UTurn_CheckPartyDamage|apply -2|
|[3131](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3131)|UTurn_CheckTargetHP|fresh < 128 → 128/256 → Expert_UTurn_CheckSpeed|
|[3135](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3135)|UTurn_75PercentScorePlus1|fresh < 64 → 64/256 → Expert_UTurn_50PercentScorePlus1|
|[3136](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3136)|UTurn_75PercentScorePlus1|apply +1|
|[3139](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3139)|UTurn_50PercentScorePlus1|fresh < 128 → 128/256 → Expert_UTurn_CheckSpeed|
|[3140](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3140)|UTurn_50PercentScorePlus1|apply +1|
|[3144](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3144)|UTurn_CheckSpeed|fresh < 128 → 128/256 → Expert_UTurn_End|
|[3147](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3147)|UTurn_ScorePlus1|apply +1|
|[3164](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3164)|CloseCombat_ScoreMinus1|apply -1|
|[3175](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3175)|Payback|fresh < 64 → 64/256 → Expert_Payback_End|
|[3176](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3176)|Payback|apply +1|
|[3180](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3180)|Payback_ScoreMinus1|apply -1|
|[3194](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3194)|Assurance|fresh < 128 → 128/256 → Expert_Assurance_TryScorePlus1|
|[3198](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3198)|Assurance_ScoreMinus1|apply -1|
|[3202](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3202)|Assurance_TryScorePlus1|fresh < 128 → 128/256 → Expert_Assurance_End|
|[3203](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3203)|Assurance_TryScorePlus1|apply +1|
|[3214](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3214)|Embargo|fresh < 128 → 128/256 → Expert_Embargo_End|
|[3215](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3215)|Embargo|apply +1|
|[3228](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3228)|Fling|fresh < 128 → 128/256 → Expert_Fling_End|
|[3229](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3229)|Fling|apply -1|
|[3233](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3233)|Fling_ScoreMinus2|apply -2|
|[3239](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3239)|Fling_CheckWeakness|fresh < 128 → 128/256 → Expert_Fling_TryScorePlus1|
|[3240](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3240)|Fling_CheckWeakness|apply +1|
|[3244](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3244)|Fling_ScorePlus4|apply +4|
|[3247](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3247)|Fling_TryScorePlus1|fresh < 64 → 64/256 → Expert_Fling_End|
|[3248](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3248)|Fling_TryScorePlus1|apply +1|
|[3254](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3254)|Fling_CheckAttackerItem|apply -1|
|[3268](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3268)|PsychoShift|branch → −10|
|[3269](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3269)|PsychoShift|fresh < 128 → 128/256 → Expert_PsychoShift_End|
|[3271](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3271)|PsychoShift|apply +1|
|[3286](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3286)|TrumpCard|fresh < 30 → 30/256 → Expert_TrumpCard_CheckStats|
|[3287](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3287)|TrumpCard|apply +1|
|[3297](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3297)|TrumpCard_ScorePlus1Maybe2|apply +1|
|[3300](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3300)|TrumpCard_ScorePlus1|fresh < 100 → 100/256 → Expert_TrumpCard_End|
|[3301](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3301)|TrumpCard_ScorePlus1|apply +1|
|[3305](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3305)|TrumpCard_ScorePlus3|apply +3|
|[3309](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3309)|TrumpCard_ScoreMinus1|apply -1|
|[3331](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3331)|HealBlock|fresh < 96 → 96/256 → Expert_HealBlock_TryScorePlus1|
|[3335](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3335)|HealBlock_TryScorePlus1|fresh < 25 → 25/256 → Expert_HealBlock_End|
|[3336](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3336)|HealBlock_TryScorePlus1|apply +1|
|[3352](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3352)|WringOut_CheckSpeed|apply +1|
|[3355](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3355)|WringOut_ScorePlus1|apply +1|
|[3358](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3358)|WringOut_TryScorePlus1|fresh < 25 → 25/256 → Expert_WringOut_End|
|[3359](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3359)|WringOut_TryScorePlus1|apply +1|
|[3363](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3363)|WringOut_ScoreMinus1|apply -1|
|[3372](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3372)|PowerTrick|branch → −2|
|[3375](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3375)|PowerTrick_LikelyScorePlus1|fresh < 96 → 96/256 → Expert_PowerTrick_End|
|[3376](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3376)|PowerTrick_LikelyScorePlus1|apply +1|
|[3380](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3380)|PowerTrick_CoinFlipScorePlus1|fresh < 128 → 128/256 → Expert_PowerTrick_End|
|[3381](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3381)|PowerTrick_CoinFlipScorePlus1|apply +1|
|[3385](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3385)|PowerTrick_UnlikelyScorePlus1|fresh < 164 → 164/256 → Expert_PowerTrick_End|
|[3386](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3386)|PowerTrick_UnlikelyScorePlus1|apply +1|
|[3437](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3437)|GastroAcid|fresh < 64 → 64/256 → Expert_GastroAcid_End|
|[3438](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3438)|GastroAcid|apply +1|
|[3440](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3440)|GastroAcid|fresh < 128 → 128/256 → Expert_GastroAcid_ContinueHPCheck|
|[3441](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3441)|GastroAcid|apply -1|
|[3445](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3445)|GastroAcid_ContinueHPCheck|apply -1|
|[3447](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3447)|GastroAcid_ContinueHPCheck|apply -1|
|[3451](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3451)|GastroAcid_ScoreMinus1|apply -1|
|[3455](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3455)|GastroAcid_TryScorePlus1|fresh < 40 → 40/256 → Expert_GastroAcid_End|
|[3456](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3456)|GastroAcid_TryScorePlus1|apply +1|
|[3483](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3483)|LuckyChant|fresh < 64 → 64/256 → Expert_LuckyChant_ScorePlus1|
|[3487](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3487)|LuckyChant_ScorePlus1|apply +1|
|[3491](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3491)|LuckyChant_ScoreMinus1|apply -1|
|[3502](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3502)|MeFirst_TryScorePlus1|fresh < 32 → 32/256 → Expert_MeFirst_CheckLastUsedMove|
|[3503](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3503)|MeFirst_TryScorePlus1|apply +1|
|[3508](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3508)|MeFirst_CheckLastUsedMove|fresh < 128 → 128/256 → Expert_MeFirst_End|
|[3509](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3509)|MeFirst_CheckLastUsedMove|apply +1|
|[3512](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3512)|MeFirst_TryScorePlus1AndEnd|fresh < 64 → 64/256 → Expert_MeFirst_End|
|[3513](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3513)|MeFirst_TryScorePlus1AndEnd|apply +1|
|[3517](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3517)|MeFirst_ScoreMinus2|apply -2|
|[3527](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3527)|Copycat|fresh < 128 → 128/256 → Expert_Copycat_End|
|[3528](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3528)|Copycat|apply +2|
|[3532](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3532)|Copycat_TryScorePlus2|fresh < 32 → 32/256 → Expert_Copycat_End|
|[3533](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3533)|Copycat_TryScorePlus2|apply +2|
|[3540](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3540)|Copycat_CheckMoveEncouraged|fresh < 80 → 80/256 → Expert_Copycat_End|
|[3541](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3541)|Copycat_CheckMoveEncouraged|apply -1|
|[3633](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3633)|PowerSwap_TryScorePlus5|fresh < 128 → 128/256 → Expert_PowerSwap_TryScorePlus4|
|[3634](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3634)|PowerSwap_TryScorePlus5|apply +5|
|[3638](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3638)|PowerSwap_TryScorePlus4|fresh < 128 → 128/256 → Expert_PowerSwap_TryScorePlus3|
|[3639](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3639)|PowerSwap_TryScorePlus4|apply +4|
|[3643](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3643)|PowerSwap_TryScorePlus3|fresh < 128 → 128/256 → Expert_PowerSwap_TryScorePlus2|
|[3644](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3644)|PowerSwap_TryScorePlus3|apply +3|
|[3648](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3648)|PowerSwap_TryScorePlus2|fresh < 128 → 128/256 → Expert_PowerSwap_TryScorePlus1|
|[3649](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3649)|PowerSwap_TryScorePlus2|apply +2|
|[3653](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3653)|PowerSwap_TryScorePlus1|fresh < 128 → 128/256 → Expert_PowerSwap_CheckSpAttack_End|
|[3654](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3654)|PowerSwap_TryScorePlus1|apply +1|
|[3697](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3697)|GuardSwap_TryScorePlus5|fresh < 128 → 128/256 → Expert_GuardSwap_TryScorePlus4|
|[3698](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3698)|GuardSwap_TryScorePlus5|apply +5|
|[3702](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3702)|GuardSwap_TryScorePlus4|fresh < 128 → 128/256 → Expert_GuardSwap_TryScorePlus3|
|[3703](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3703)|GuardSwap_TryScorePlus4|apply +4|
|[3707](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3707)|GuardSwap_TryScorePlus3|fresh < 128 → 128/256 → Expert_GuardSwap_TryScorePlus2|
|[3708](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3708)|GuardSwap_TryScorePlus3|apply +3|
|[3712](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3712)|GuardSwap_TryScorePlus2|fresh < 128 → 128/256 → Expert_GuardSwap_TryScorePlus1|
|[3713](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3713)|GuardSwap_TryScorePlus2|apply +2|
|[3717](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3717)|GuardSwap_TryScorePlus1|fresh < 128 → 128/256 → Expert_GuardSwap_End|
|[3718](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3718)|GuardSwap_TryScorePlus1|apply +1|
|[3737](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3737)|Punishment_TryScorePlus4|fresh < 128 → 128/256 → Expert_Punishment_TryScorePlus3|
|[3738](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3738)|Punishment_TryScorePlus4|apply +4|
|[3741](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3741)|Punishment_TryScorePlus3|fresh < 128 → 128/256 → Expert_Punishment_TryScorePlus2|
|[3742](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3742)|Punishment_TryScorePlus3|apply +3|
|[3745](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3745)|Punishment_TryScorePlus2|fresh < 128 → 128/256 → Expert_Punishment_TryScorePlus1|
|[3746](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3746)|Punishment_TryScorePlus2|apply +2|
|[3749](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3749)|Punishment_TryScorePlus1|fresh < 128 → 128/256 → Expert_Punishment_End|
|[3750](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3750)|Punishment_TryScorePlus1|apply +1|
|[3763](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3763)|LastResort_ScoreMinus1|apply -1|
|[3767](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3767)|LastResort_ScorePlus1|apply +1|
|[3774](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3774)|WorrySeed|apply +1|
|[3778](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3778)|WorrySeed_CheckUserHP|fresh < 128 → 128/256 → Expert_WorrySeed_TryScorePlus1|
|[3779](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3779)|WorrySeed_CheckUserHP|apply +1|
|[3782](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3782)|WorrySeed_TryScorePlus1|fresh < 64 → 64/256 → Expert_WorrySeed_End|
|[3783](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3783)|WorrySeed_TryScorePlus1|apply +1|
|[3793](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3793)|SuckerPunch|fresh < 64 → 64/256 → Expert_SuckerPunch_End|
|[3794](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3794)|SuckerPunch|apply +1|
|[3798](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3798)|SuckerPunch_ScoreMinus1|apply -1|
|[3804](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3804)|ToxicSpikes|fresh < 128 → 128/256 → Expert_ToxicSpikes_End|
|[3805](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3805)|ToxicSpikes|apply +1|
|[3811](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3811)|ToxicSpikes_TryScorePlus1|fresh < 64 → 64/256 → Expert_ToxicSpikes_End|
|[3812](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3812)|ToxicSpikes_TryScorePlus1|apply +1|
|[3833](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3833)|HeartSwap_CheckUserStages|fresh < 50 → 50/256 → Expert_HeartSwap_End|
|[3837](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3837)|HeartSwap_ScorePlus2|apply +1|
|[3840](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3840)|HeartSwap_ScorePlus1|apply +1|
|[3844](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3844)|HeartSwap_ScoreMinus2|apply -2|
|[3851](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3851)|AquaRing|fresh < 128 → 128/256 → Expert_AquaRing_End|
|[3852](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3852)|AquaRing|apply +1|
|[3865](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3865)|MagnetRise_InitialScorePlus1|apply +1|
|[3872](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3872)|MagnetRise_CheckOpponentTyping|fresh < 128 → 128/256 → Expert_MagnetRise_End|
|[3875](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3875)|MagnetRise_ScorePlus1|apply +1|
|[3898](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3898)|Defog_ScreenScrubbingCheckHazards|apply +1|
|[3907](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3907)|Defog_ScoreMinus2AndEnd|apply -2|
|[3911](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3911)|Defog_TryScoreMinus1|fresh < 128 → 128/256 → Expert_Defog_CheckUserHPAndOpponentEvasion|
|[3912](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3912)|Defog_TryScoreMinus1|apply -1|
|[3920](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3920)|Defog_TryScoreMinus2|fresh < 50 → 50/256 → Expert_Defog_CheckOpponentHP|
|[3921](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3921)|Defog_TryScoreMinus2|apply -2|
|[3925](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3925)|Defog_CheckOpponentHP|apply -2|
|[3939](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3939)|TrickRoom_CheckSpeed|apply -1|
|[3943](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3943)|TrickRoom_TryScorePlus3|fresh < 64 → 64/256 → Expert_TrickRoom_End|
|[3944](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3944)|TrickRoom_TryScorePlus3|apply +3|
|[3955](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3955)|Blizzard|apply +1|
|[3959](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3959)|Blizzard_TryScoreMinus3|fresh < 50 → 50/256 → Expert_Blizzard_End|
|[3960](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3960)|Blizzard_TryScoreMinus3|apply -3|
|[3968](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3968)|Captivate|apply -1|
|[3970](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3970)|Captivate|apply -1|
|[3974](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3974)|Captivate_CheckLowStatStage|fresh < 50 → 50/256 → Expert_Captivate_CheckOpponentHP|
|[3975](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3975)|Captivate_CheckLowStatStage|apply -2|
|[3979](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3979)|Captivate_CheckOpponentHP|apply -2|
|[3984](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3984)|Captivate_CheckOpponentLastMove|fresh < 64 → 64/256 → Expert_Captivate_End|
|[3985](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3985)|Captivate_CheckOpponentLastMove|apply -1|
|[3991](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3991)|StealthRock|fresh < 128 → 128/256 → Expert_StealthRock_End|
|[3992](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3992)|StealthRock|apply +1|
|[3998](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3998)|StealthRock_TryScorePlus1|fresh < 64 → 64/256 → Expert_StealthRock_End|
|[3999](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L3999)|StealthRock_TryScorePlus1|apply +1|
|[4016](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4016)|RecoilMove_ScorePlus1|apply +1|
|[4024](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4024)|HealingWish|fresh < 192 → 192/256 → Expert_HealingWish_End|
|[4025](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4025)|HealingWish|branch → −5|
|[4029](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4029)|HealingWish_HappyPath|fresh < 192 → 192/256 → Expert_HealingWish_CheckUserAtLowHP|
|[4030](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4030)|HealingWish_HappyPath|apply +1|
|[4032](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4032)|HealingWish_HappyPath|fresh < 192 → 192/256 → Expert_HealingWish_CheckPartyMemberDamage|
|[4033](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4033)|HealingWish_HappyPath|apply +1|
|[4040](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4040)|HealingWish_TryScorePlus1|fresh < 128 → 128/256 → Expert_HealingWish_CheckUserAtLowHP|
|[4041](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4041)|HealingWish_TryScorePlus1|apply +1|
|[4045](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4045)|HealingWish_CheckUserAtLowHP|fresh < 128 → 128/256 → Expert_HealingWish_End|
|[4046](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4046)|HealingWish_CheckUserAtLowHP|apply +1|
|[4050](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4050)|HealingWish_TryScoreMinus1|fresh < 50 → 50/256 → Expert_HealingWish_End|
|[4051](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4051)|HealingWish_TryScoreMinus1|apply -1|
|[4058](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4058)|HoneClaws|fresh < 50 → 50/256 → Expert_HoneClaws_CheckHP|
|[4059](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4059)|HoneClaws|apply -2|
|[4063](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4063)|HoneClaws_CheckHP|apply -2|
|[4078](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4078)|GuardSplit|fresh < 50 → 50/256 → Expert_GuardSplit_CheckTargetStatStages|
|[4079](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4079)|GuardSplit|apply +1|
|[4084](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4084)|GuardSplit_CheckTargetStatStages|fresh < 50 → 50/256 → Expert_GuardSplit_CheckSpecies|
|[4085](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4085)|GuardSplit_CheckTargetStatStages|apply +1|
|[4098](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4098)|GuardSplit_CheckBattleStyle|branch → −10|
|[4102](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4102)|GuardSplit_TryScorePlus1|fresh < 50 → 50/256 → Expert_GuardSplit_End|
|[4103](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4103)|GuardSplit_TryScorePlus1|apply +1|
|[4107](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4107)|GuardSplit_ScoreMinus1|apply -1|
|[4174](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4174)|PowerSplit|fresh < 50 → 50/256 → Expert_PowerSplit_CheckTargetStatStages|
|[4175](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4175)|PowerSplit|apply +1|
|[4180](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4180)|PowerSplit_CheckTargetStatStages|fresh < 50 → 50/256 → Expert_PowerSplit_CheckSpecies|
|[4181](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4181)|PowerSplit_CheckTargetStatStages|apply +1|
|[4194](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4194)|PowerSplit_CheckBattleStyle|branch → −10|
|[4198](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4198)|PowerSplit_TryScorePlus1|fresh < 50 → 50/256 → Expert_PowerSplit_End|
|[4199](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4199)|PowerSplit_TryScorePlus1|apply +1|
|[4203](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4203)|PowerSplit_ScoreMinus1|apply -1|
|[4277](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4277)|Telekinesis|fresh < 50 → 50/256 → Expert_Telekinesis_CheckHP|
|[4278](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4278)|Telekinesis|apply -2|
|[4282](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4282)|Telekinesis_CheckHP|fresh < 50 → 50/256 → Expert_Telekinesis_CheckEvasionStage|
|[4283](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4283)|Telekinesis_CheckHP|apply -2|
|[4287](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4287)|Telekinesis_CheckEvasionStage|fresh < 50 → 50/256 → Expert_Telekinesis_End|
|[4288](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4288)|Telekinesis_CheckEvasionStage|apply +1|
|[4303](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4303)|MagicRoom_TryScorePlus1|fresh < 128 → 128/256 → Expert_MagicRoom_End|
|[4304](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4304)|MagicRoom_TryScorePlus1|apply +1|
|[4320](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4320)|SmackDown_TryScorePlus1|fresh < 64 → 64/256 → Expert_SmackDown_End|
|[4321](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4321)|SmackDown_TryScorePlus1|apply +1|
|[4338](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4338)|StormThrow_TryScorePlus1|fresh < 64 → 64/256 → Expert_StormThrow_End|
|[4339](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4339)|StormThrow_TryScorePlus1|apply +1|
|[4350](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4350)|QuiverDance|fresh < 50 → 50/256 → Expert_QuiverDance_End|
|[4351](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4351)|QuiverDance|apply -1|
|[4355](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4355)|QuiverDance_TryScorePlus1|fresh < 50 → 50/256 → Expert_QuiverDance_End|
|[4356](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4356)|QuiverDance_TryScorePlus1|apply +1|
|[4373](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4373)|ElectroBall|fresh < 70 → 70/256 → Expert_ElectroBall_End|
|[4374](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4374)|ElectroBall|apply +1|
|[4378](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4378)|ElectroBall_ScoreMinus1|apply -1|
|[4391](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4391)|FlameCharge|fresh < 50 → 50/256 → Expert_FlameCharge_End|
|[4392](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4392)|FlameCharge|apply -1|
|[4396](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4396)|FlameCharge_TryScorePlus1|fresh < 50 → 50/256 → Expert_FlameCharge_End|
|[4397](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4397)|FlameCharge_TryScorePlus1|apply +1|
|[4405](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4405)|AcidSpray|apply -1|
|[4408](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4408)|AcidSpray_TryScoreMinus1|fresh < 128 → 128/256 → Expert_AcidSpray_End|
|[4409](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4409)|AcidSpray_TryScoreMinus1|apply -1|
|[4418](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4418)|Entrainment|fresh < 128 → 128/256 → Expert_Entrainment_End|
|[4419](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4419)|Entrainment|apply +1|
|[4439](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4439)|ChipAway|fresh < 128 → 128/256 → Expert_ChipAway_End|
|[4440](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4440)|ChipAway|apply +1|
|[4451](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4451)|ClearSmog|fresh < 50 → 50/256 → Expert_ClearSmog_End|
|[4452](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4452)|ClearSmog|apply -1|
|[4456](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4456)|ClearSmog_TryScorePlus1|fresh < 50 → 50/256 → Expert_ClearSmog_End|
|[4457](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4457)|ClearSmog_TryScorePlus1|apply +1|
|[4493](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4493)|StoredPower_TryScorePlus1|fresh < 50 → 50/256 → Expert_StoredPower_End|
|[4494](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4494)|StoredPower_TryScorePlus1|apply +1|
|[4502](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4502)|QuickGuard|apply -1|
|[4505](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4505)|QuickGuard_TryScorePlus1|fresh < 128 → 128/256 → Expert_QuickGuard_End|
|[4506](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4506)|QuickGuard_TryScorePlus1|apply +1|
|[4520](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4520)|ShellSmash_ScoreMinus1|apply -1|
|[4534](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4534)|ShiftGear|fresh < 50 → 50/256 → Expert_ShiftGear_End|
|[4535](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4535)|ShiftGear|apply -1|
|[4539](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4539)|ShiftGear_TryScorePlus1|fresh < 50 → 50/256 → Expert_ShiftGear_End|
|[4540](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4540)|ShiftGear_TryScorePlus1|apply +1|
|[4548](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4548)|Incinerate|fresh < 50 → 50/256 → Expert_Incinerate_End|
|[4549](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4549)|Incinerate|apply +1|
|[4559](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4559)|Growth|fresh < 50 → 50/256 → Expert_Growth_End|
|[4560](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4560)|Growth|apply -1|
|[4572](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4572)|Acrobatics_TryScoreMinus1|fresh < 50 → 50/256 → Expert_Acrobatics_End|
|[4573](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4573)|Acrobatics_TryScoreMinus1|apply -1|
|[4577](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4577)|Acrobatics_TryScorePlus1|fresh < 50 → 50/256 → Expert_Acrobatics_End|
|[4578](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4578)|Acrobatics_TryScorePlus1|apply +1|
|[4593](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4593)|ReflectType_TryScoreMinus1|fresh < 50 → 50/256 → Expert_ReflectType_End|
|[4594](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4594)|ReflectType_TryScoreMinus1|apply -1|
|[4598](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4598)|ReflectType_TryScorePlus1|fresh < 50 → 50/256 → Expert_ReflectType_End|
|[4599](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4599)|ReflectType_TryScorePlus1|apply +1|
|[4629](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4629)|FinalGambit|fresh < 50 → 50/256 → Expert_FinalGambit_End|
|[4632](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4632)|FinalGambit_ScoreMinus2|apply -2|
|[4651](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4651)|WorkUp|fresh < 100 → 100/256 → Expert_WorkUp_ScorePlus2|
|[4652](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4652)|WorkUp|apply -1|
|[4657](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4657)|WorkUp_CheckSpAttackStage|fresh < 100 → 100/256 → Expert_WorkUp_ScorePlus2|
|[4658](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4658)|WorkUp_CheckSpAttackStage|apply -1|
|[4664](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4664)|WorkUp_CheckFullHP|fresh < 128 → 128/256 → Expert_WorkUp_CheckHP|
|[4667](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4667)|WorkUp_ScorePlus2|apply +2|
|[4672](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4672)|WorkUp_CheckHP|fresh < 40 → 40/256 → Expert_WorkUp_End|
|[4675](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4675)|WorkUp_ScoreMinus2|apply -2|
|[4685](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4685)|Glaciate|apply -1|
|[4689](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4689)|Glaciate_TryScorePlus2|fresh < 70 → 70/256 → Expert_Glaciate_End|
|[4690](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4690)|Glaciate_TryScorePlus2|apply +2|
|[4699](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4699)|ScoreMinus1|apply -1|
|[4703](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4703)|ScoreMinus2|apply -2|
|[4707](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4707)|ScoreMinus3|apply -3|
|[4711](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4711)|ScoreMinus5|apply -5|
|[4715](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4715)|ScoreMinus6|apply -6|
|[4719](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4719)|ScoreMinus8|apply -8|
|[4723](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4723)|ScoreMinus10|apply -10|
|[4727](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4727)|ScoreMinus12|apply -12|
|[4731](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4731)|ScoreMinus30|apply -30|
|[4735](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4735)|ScorePlus1|apply +1|
|[4739](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4739)|ScorePlus2|apply +2|
|[4743](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4743)|ScorePlus3|apply +3|
|[4747](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4747)|ScorePlus5|apply +5|
|[4751](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/expert.s#L4751)|ScorePlus10|apply +10|

### Bit 3 · CONFIRMED [setup_first_turn.s](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/setup_first_turn.s)

|Line|Context|Local operation or branch destination|
|---|---|---|
|[12](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/setup_first_turn.s#L12)|Main|fresh < 80 → 80/256 → SetupFirstTurn_Terminate|
|[13](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/setup_first_turn.s#L13)|Main|apply +2|

### Bit 4 · CONFIRMED [target_hp.s](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/target_hp.s)

|Line|Context|Local operation or branch destination|
|---|---|---|
|[11](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/target_hp.s#L11)|Main|fresh < 128 → 128/256 → TargetHP_StatusMove_Below25Percent|
|[12](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/target_hp.s#L12)|Main|apply +1|
|[16](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/target_hp.s#L16)|StatusMove_Below25Percent|fresh < 128 → 128/256 → Terminate|
|[17](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/target_hp.s#L17)|StatusMove_Below25Percent|apply +1|
|[23](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/target_hp.s#L23)|DamagingMove|apply +1|

### Bit 5 · CONFIRMED [fusion_moves.s](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/fusion_moves.s)

|Line|Context|Local operation or branch destination|
|---|---|---|
|[15](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/fusion_moves.s#L15)|FirstTurn|branch → +10|
|[16](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/fusion_moves.s#L16)|FirstTurn|branch → +10|
|[20](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/fusion_moves.s#L20)|ScorePlus10|apply +10|

### Bit 6 · CONFIRMED [baton_pass.s](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/baton_pass.s)

|Line|Context|Local operation or branch destination|
|---|---|---|
|[13](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/baton_pass.s#L13)|Main|fresh < 80 → 80/256 → BatonPass_Terminate|
|[22](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/baton_pass.s#L22)|EvalMove|fresh < 20 → 20/256 → BatonPass_Terminate|
|[23](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/baton_pass.s#L23)|EvalMove|apply +3|
|[27](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/baton_pass.s#L27)|SetupAtHighHP|branch → +5|
|[28](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/baton_pass.s#L28)|SetupAtHighHP|branch → −10|
|[29](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/baton_pass.s#L29)|SetupAtHighHP|branch → +1|
|[33](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/baton_pass.s#L33)|EvalProtect|branch → −2|
|[34](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/baton_pass.s#L34)|EvalProtect|apply +2|
|[44](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/baton_pass.s#L44)|EvalBatonPass|branch → −2|
|[45](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/baton_pass.s#L45)|EvalBatonPass|branch → +3|
|[46](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/baton_pass.s#L46)|EvalBatonPass|branch → +2|
|[47](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/baton_pass.s#L47)|EvalBatonPass|branch → +1|
|[48](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/baton_pass.s#L48)|EvalBatonPass|branch → +3|
|[49](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/baton_pass.s#L49)|EvalBatonPass|branch → +2|
|[50](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/baton_pass.s#L50)|EvalBatonPass|branch → +1|
|[57](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/baton_pass.s#L57)|ScoreMinus1|apply -1|
|[61](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/baton_pass.s#L61)|ScoreMinus2|apply -2|
|[65](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/baton_pass.s#L65)|ScoreMinus3|apply -3|
|[69](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/baton_pass.s#L69)|ScoreMinus5|apply -5|
|[73](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/baton_pass.s#L73)|ScoreMinus6|apply -6|
|[77](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/baton_pass.s#L77)|ScoreMinus8|apply -8|
|[81](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/baton_pass.s#L81)|ScoreMinus10|apply -10|
|[85](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/baton_pass.s#L85)|ScoreMinus12|apply -12|
|[89](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/baton_pass.s#L89)|ScoreMinus30|apply -30|
|[93](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/baton_pass.s#L93)|ScorePlus1|apply +1|
|[97](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/baton_pass.s#L97)|ScorePlus2|apply +2|
|[101](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/baton_pass.s#L101)|ScorePlus3|apply +3|
|[105](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/baton_pass.s#L105)|ScorePlus5|apply +5|
|[109](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/baton_pass.s#L109)|ScorePlus10|apply +10|

### Bit 7 · CONFIRMED [tag_strategy.s](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s)

|Line|Context|Local operation or branch destination|
|---|---|---|
|[31](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L31)|TryScoreMinus1|fresh < 64 → 64/256 → TagStrategy_ScoreMove|
|[32](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L32)|TryScoreMinus1|apply -1|
|[38](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L38)|TryScoreMinus2|fresh < 64 → 64/256 → TagStrategy_ScoreMove|
|[39](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L39)|TryScoreMinus2|apply -2|
|[47](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L47)|ScoreMove|fresh < 128 → 128/256 → TagStrategy_CheckBeforeScoring|
|[48](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L48)|ScoreMove|apply +1|
|[52](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L52)|TryScorePlus1|fresh < 50 → 50/256 → TagStrategy_CheckBeforeScoring|
|[53](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L53)|TryScorePlus1|apply +1|
|[67](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L67)|TryPrioritizingDoubleEffective|fresh < 100 → 100/256 → TagStrategy_CheckSpecialScoring|
|[68](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L68)|TryPrioritizingDoubleEffective|apply +1|
|[72](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L72)|TryPrioritizingQuadEffective|fresh < 64 → 64/256 → TagStrategy_CheckSpecialScoring|
|[73](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L73)|TryPrioritizingQuadEffective|apply +1|
|[120](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L120)|RainDance_SelfScorePlus2|apply +2|
|[134](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L134)|RainDance_PartnerScorePlus2|apply +2|
|[153](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L153)|SunnyDay_SelfScorePlus2|apply +2|
|[157](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L157)|SunnyDay_SelfScoreMinus2|apply -2|
|[162](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L162)|SunnyDay_SelfHasSolarPower|apply +1|
|[165](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L165)|SunnyDay_SelfTryScoreMinus2|fresh < 128 → 128/256 → TagStrategy_SunnyDay_CheckPartner|
|[166](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L166)|SunnyDay_SelfTryScoreMinus2|apply -2|
|[184](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L184)|SunnyDay_PartnerScorePlus2|apply +2|
|[188](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L188)|SunnyDay_PartnerScoreMinus2|apply -2|
|[193](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L193)|SunnyDay_PartnerHasSolarPower|apply +1|
|[196](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L196)|SunnyDay_PartnerTryScoreMinus2|fresh < 128 → 128/256 → TagStrategy_SunnyDay_End|
|[197](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L197)|SunnyDay_PartnerTryScoreMinus2|apply -2|
|[210](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L210)|Hail_SelfScorePlus2|apply +2|
|[221](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L221)|Hail_PartnerScorePlus2|apply +2|
|[236](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L236)|Sandstorm_SelfScorePlus2|apply +2|
|[249](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L249)|Sandstorm_PartnerScorePlus2|apply +2|
|[264](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L264)|Gravity_SelfScoreMinus5|apply -5|
|[276](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L276)|Gravity_PartnerScoreMinus5|apply -5|
|[288](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L288)|Gravity_TargetTryScorePlus3|fresh < 64 → 64/256 → TagStrategy_Gravity_CheckTargetPartner|
|[289](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L289)|Gravity_TargetTryScorePlus3|apply +3|
|[301](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L301)|Gravity_TargetPartnerTryScorePlus3|fresh < 64 → 64/256 → TagStrategy_Gravity_End|
|[302](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L302)|Gravity_TargetPartnerTryScorePlus3|apply +3|
|[309](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L309)|TrickRoom|branch → −30|
|[310](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L310)|TrickRoom|branch → −30|
|[311](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L311)|TrickRoom|branch → −30|
|[321](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L321)|TrickRoom_SelfMovesFirst|branch → −30|
|[322](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L322)|TrickRoom_SelfMovesFirst|branch → −30|
|[327](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L327)|TrickRoom_SelfMovesSecond|branch → −30|
|[333](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L333)|TrickRoom_SelfMovesThird|fresh < 64 → 64/256 → TagStrategy_TrickRoom_ScoreMinus5|
|[334](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L334)|TrickRoom_SelfMovesThird|apply +5|
|[340](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L340)|TrickRoom_SelfMovesLast|fresh < 64 → 64/256 → TagStrategy_TrickRoom_ScoreMinus5|
|[341](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L341)|TrickRoom_SelfMovesLast|apply +5|
|[345](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L345)|TrickRoom_ScoreMinus5|apply -5|
|[354](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L354)|FollowMe|fresh < 64 → 64/256 → TagStrategy_FollowMe_End|
|[355](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L355)|FollowMe|branch → −5|
|[376](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L376)|FollowMe_TryScoreMinus1|fresh < 64 → 64/256 → TagStrategy_FollowMe_End|
|[377](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L377)|FollowMe_TryScoreMinus1|apply -1|
|[381](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L381)|FollowMe_TryScoreMinus2|fresh < 64 → 64/256 → TagStrategy_FollowMe_End|
|[382](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L382)|FollowMe_TryScoreMinus2|apply -2|
|[386](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L386)|FollowMe_TryScorePlus1|fresh < 64 → 64/256 → TagStrategy_FollowMe_End|
|[387](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L387)|FollowMe_TryScorePlus1|apply +1|
|[391](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L391)|FollowMe_TryScorePlus2|fresh < 64 → 64/256 → TagStrategy_FollowMe_End|
|[392](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L392)|FollowMe_TryScorePlus2|apply +2|
|[396](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L396)|FollowMe_TryScorePlus3|fresh < 64 → 64/256 → TagStrategy_FollowMe_End|
|[397](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L397)|FollowMe_TryScorePlus3|apply +3|
|[417](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L417)|PartnerKnowsHelpingHand_CheckMove|shared < 128 → 128/256 → TagStrategy_PartnerKnowsHelpingHand_End|
|[418](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L418)|PartnerKnowsHelpingHand_CheckMove|apply +3|
|[429](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L429)|Unused_2|branch → −5|
|[430](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L430)|Unused_2|apply +1|
|[431](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L431)|Unused_2|branch → +2|
|[435](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L435)|Earthquake|branch → +2|
|[437](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L437)|Earthquake|branch → +2|
|[439](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L439)|Earthquake|branch → +2|
|[441](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L441)|Earthquake|branch → −10|
|[443](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L443)|Earthquake|branch → −10|
|[445](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L445)|Earthquake|branch → −10|
|[447](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L447)|Earthquake|branch → −10|
|[448](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L448)|Earthquake|branch → −3|
|[458](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L458)|FutureSight_CheckSelfSpeed|branch → −3|
|[466](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L466)|FutureSight_SelfMovesThird|branch → −3|
|[467](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L467)|FutureSight_SelfMovesThird|branch → −3|
|[468](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L468)|FutureSight_SelfMovesThird|fresh < 128 → 128/256 → TagStrategy_FutureSight_End|
|[470](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L470)|FutureSight_SelfMovesThird|branch → −3|
|[475](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L475)|FutureSight_SelfMovesSecond|branch → −3|
|[476](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L476)|FutureSight_SelfMovesSecond|fresh < 128 → 128/256 → TagStrategy_FutureSight_End|
|[478](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L478)|FutureSight_SelfMovesSecond|branch → −3|
|[482](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L482)|FutureSight_SelfMovesFirst|fresh < 128 → 128/256 → TagStrategy_FutureSight_End|
|[484](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L484)|FutureSight_SelfMovesFirst|branch → −3|
|[492](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L492)|SkillSwap|branch → +5|
|[493](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L493)|SkillSwap|branch → +5|
|[494](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L494)|SkillSwap|branch → +5|
|[495](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L495)|SkillSwap|branch → +5|
|[497](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L497)|SkillSwap|branch → +2|
|[498](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L498)|SkillSwap|branch → +2|
|[499](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L499)|SkillSwap|branch → +2|
|[500](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L500)|SkillSwap|branch → +2|
|[501](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L501)|SkillSwap|branch → +2|
|[502](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L502)|SkillSwap|branch → +2|
|[503](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L503)|SkillSwap|branch → +2|
|[513](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L513)|TargetProtectedByLightningRod|apply -1|
|[516](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L516)|TargetProtectedByLightningRod|apply -8|
|[520](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L520)|PartnerHasLightningRod|branch → −10|
|[526](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L526)|SpreadElectricMove|branch → +3|
|[528](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L528)|SpreadElectricMove|branch → +3|
|[530](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L530)|SpreadElectricMove|branch → −10|
|[532](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L532)|SpreadElectricMove|branch → −10|
|[536](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L536)|SpreadElectricMove|branch → +3|
|[537](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L537)|SpreadElectricMove|apply -3|
|[546](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L546)|CheckWaterMove|apply -1|
|[550](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L550)|CheckPartnerStormDrain|branch → −10|
|[557](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L557)|SpreadWaterMove|branch → +3|
|[559](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L559)|SpreadWaterMove|branch → +3|
|[561](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L561)|SpreadWaterMove|branch → −10|
|[563](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L563)|SpreadWaterMove|branch → −10|
|[564](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L564)|SpreadWaterMove|apply -3|
|[574](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L574)|FlashFireScorePlus1|apply +1|
|[582](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L582)|SpreadFireMove|branch → −3|
|[584](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L584)|SpreadFireMove|branch → +3|
|[586](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L586)|SpreadFireMove|branch → −10|
|[588](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L588)|SpreadFireMove|branch → −10|
|[590](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L590)|SpreadFireMove|branch → −10|
|[592](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L592)|SpreadFireMove|branch → −10|
|[593](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L593)|SpreadFireMove|apply -3|
|[599](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L599)|WideGuard|fresh < 50 → 50/256 → TagStrategy_WideGuard_CheckTargetMove|
|[609](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L609)|WideGuard_ScoreMinus4|apply -4|
|[613](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L613)|WideGuard_TryScorePlus2|fresh < 80 → 80/256 → TagStrategy_WideGuard_End|
|[614](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L614)|WideGuard_TryScorePlus2|apply +2|
|[639](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L639)|Round|shared < 128 → 128/256 → TagStrategy_Round_ScoreMinus1|
|[640](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L640)|Round|apply +3|
|[644](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L644)|Round_ScoreMinus1|apply -1|
|[657](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L657)|AllySwitch_CheckFirstTurn|fresh < 128 → 128/256 → TagStrategy_AllySwitch_End|
|[658](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L658)|AllySwitch_CheckFirstTurn|apply +2|
|[660](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L660)|AllySwitch_CheckFirstTurn|fresh < 128 → 128/256 → TagStrategy_AllySwitch_End|
|[661](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L661)|AllySwitch_CheckFirstTurn|apply -1|
|[698](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L698)|Bestow|branch → −10|
|[702](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L702)|Quash|branch → −10|
|[704](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L704)|Quash|branch → −10|
|[707](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L707)|Quash|branch → −10|
|[710](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L710)|Quash_TryScorePlus1|shared < 128 → 128/256 → TagStrategy_Quash_End|
|[711](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L711)|Quash_TryScorePlus1|apply +1|
|[722](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L722)|CircleThrow_PartnerKnowsAfterYou|branch → −10|
|[724](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L724)|CircleThrow_PartnerKnowsAfterYou|branch → −10|
|[725](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L725)|CircleThrow_PartnerKnowsAfterYou|branch → −10|
|[726](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L726)|CircleThrow_PartnerKnowsAfterYou|shared < 128 → 128/256 → TagStrategy_CircleThrow_End|
|[727](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L727)|CircleThrow_PartnerKnowsAfterYou|apply +3|
|[733](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L733)|CircleThrow_ScoreMinus40|apply -40|
|[747](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L747)|ScoreMinus30|branch → −30|
|[760](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L760)|CheckPartnerFlashFireActive|fresh < 150 → 150/256 → TagStrategy_ScoreMinus30|
|[761](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L761)|CheckPartnerFlashFireActive|branch → +1|
|[775](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L775)|CheckPartnerMotorDrive|fresh < 160 → 160/256 → TagStrategy_CheckElectricAbsorption_End|
|[777](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L777)|CheckPartnerMotorDrive|branch → +1|
|[784](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L784)|CheckPartnerVoltAbsorb|fresh < 150 → 150/256 → TagStrategy_ScoreMinus30|
|[785](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L785)|CheckPartnerVoltAbsorb|branch → −10|
|[792](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L792)|PartnerVoltAbsorb_75PercentHP|fresh < 64 → 64/256 → ScorePlus1|
|[796](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L796)|PartnerVoltAbsorb_50PercentHP|fresh < 128 → 128/256 → ScorePlus1|
|[800](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L800)|PartnerVoltAbsorb_LessThan50PercentHP|fresh < 192 → 192/256 → ScorePlus1|
|[818](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L818)|PartnerWaterAbsorb|fresh < 150 → 150/256 → TagStrategy_ScoreMinus30|
|[819](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L819)|PartnerWaterAbsorb|branch → −10|
|[826](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L826)|PartnerWaterAbsorb_75PercentHP|fresh < 64 → 64/256 → ScorePlus1|
|[830](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L830)|PartnerWaterAbsorb_50PercentHP|fresh < 128 → 128/256 → ScorePlus1|
|[834](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L834)|PartnerWaterAbsorb_LessThan50PercentHP|fresh < 192 → 192/256 → ScorePlus1|
|[860](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L860)|PartnerSkillSwap|branch → +10|
|[861](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L861)|PartnerSkillSwap|branch → +10|
|[872](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L872)|PartnerSkillSwap_GiveLevitate|branch → −10|
|[874](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L874)|PartnerSkillSwap_GiveLevitate|branch → −8|
|[876](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L876)|PartnerSkillSwap_GiveLevitate|branch → −8|
|[878](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L878)|PartnerSkillSwap_GiveLevitate|branch → −5|
|[879](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L879)|PartnerSkillSwap_GiveLevitate|branch → −5|
|[881](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L881)|PartnerSkillSwap_GiveLevitate|branch → −5|
|[882](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L882)|PartnerSkillSwap_GiveLevitate|branch → −5|
|[883](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L883)|PartnerSkillSwap_GiveLevitate|branch → −2|
|[885](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L885)|PartnerSkillSwap_GiveLevitate|branch → +3|
|[887](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L887)|PartnerSkillSwap_GiveLevitate|branch → +3|
|[912](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L912)|PartnerSkillSwap_ScorePlus3|branch → +3|
|[915](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L915)|PartnerSkillSwap_GiveInsomnia|branch → −8|
|[916](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L916)|PartnerSkillSwap_GiveInsomnia|branch → +3|
|[919](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L919)|PartnerSkillSwap_GiveOwnTempo|branch → −8|
|[920](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L920)|PartnerSkillSwap_GiveOwnTempo|branch → +3|
|[925](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L925)|PartnerRolePlay|fresh < 128 → 128/256 → TagStrategy_PartnerScoreMinus30|
|[930](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L930)|PartnerRolePlay_TryScorePlus1|fresh < 50 → 50/256 → TagStrategy_PartnerRolePlay_End|
|[931](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L931)|PartnerRolePlay_TryScorePlus1|apply +1|
|[973](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L973)|PartnerWillOWisp|branch → +5|
|[993](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L993)|PartnerPoisonStatus|branch → +5|
|[996](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L996)|PartnerUsingHelpingHand|branch → −30|
|[1000](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L1000)|PartnerUsingHelpingHand|apply -1|
|[1004](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L1004)|PartnerUsingHelpingHand_TryScorePlus2|shared < 128 → 128/256 → TagStrategy_PartnerUsingHelpingHand_End|
|[1005](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L1005)|PartnerUsingHelpingHand_TryScorePlus2|apply +3|
|[1023](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L1023)|PartnerSwagger_TryScorePlus3|apply +3|
|[1188](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L1188)|PartnerTrick_TryScorePlus3|shared < 128 → 128/256 → TagStrategy_PartnerTrick_End|
|[1189](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L1189)|PartnerTrick_TryScorePlus3|apply +3|
|[1203](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L1203)|PartnerGastroAcid_ScorePlus5|apply +5|
|[1218](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L1218)|PartnerAcupressure|fresh < 128 → 128/256 → TagStrategy_PartnerAcupressure_CheckHP|
|[1221](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L1221)|PartnerAcupressure_TryScorePlus2|fresh < 80 → 80/256 → TagStrategy_PartnerAcupressure_CheckHP|
|[1222](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L1222)|PartnerAcupressure_TryScorePlus2|apply +2|
|[1226](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L1226)|PartnerAcupressure_ScoreMinus1|apply -1|
|[1233](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L1233)|PartnerAfterYou|branch → −10|
|[1235](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L1235)|PartnerAfterYou|branch → −10|
|[1236](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L1236)|PartnerAfterYou|branch → −10|
|[1248](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L1248)|PartnerAfterYou_CheckTargetMoves|fresh < 50 → 50/256 → TagStrategy_PartnerAfterYou_End|
|[1249](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L1249)|PartnerAfterYou_CheckTargetMoves|apply -2|
|[1253](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L1253)|PartnerAfterYou_TryScorePlus3|shared < 128 → 128/256 → TagStrategy_PartnerAfterYou_End|
|[1254](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L1254)|PartnerAfterYou_TryScorePlus3|apply +3|
|[1281](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L1281)|PartnerHealPulse_TryScorePlus3|shared < 128 → 128/256 → TagStrategy_PartnerHealPulse_ScoreMinus1|
|[1282](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L1282)|PartnerHealPulse_TryScorePlus3|apply +3|
|[1286](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L1286)|PartnerHealPulse_ScoreMinus1|apply -1|
|[1290](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L1290)|PartnerScoreMinus30|apply -30|
|[1294](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L1294)|ScoreMinus1|apply -1|
|[1298](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L1298)|ScoreMinus2|apply -2|
|[1302](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L1302)|ScoreMinus3|apply -3|
|[1306](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L1306)|ScoreMinus5|apply -5|
|[1310](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L1310)|ScoreMinus6|apply -6|
|[1314](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L1314)|ScoreMinus8|apply -8|
|[1318](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L1318)|ScoreMinus10|apply -10|
|[1322](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L1322)|ScoreMinus12|apply -12|
|[1326](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L1326)|ScoreMinus30|apply -30|
|[1330](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L1330)|ScorePlus1|apply +1|
|[1334](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L1334)|ScorePlus2|apply +2|
|[1338](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L1338)|ScorePlus3|apply +3|
|[1342](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L1342)|ScorePlus5|apply +5|
|[1346](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/tag_strategy.s#L1346)|ScorePlus10|apply +10|

### Bit 8 · CONFIRMED [check_hp.s](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/check_hp.s)

|Line|Context|Local operation or branch destination|
|---|---|---|
|[25](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/check_hp.s#L25)|TryScoreMinus2|fresh < 50 → 50/256 → CheckHP_Target|
|[26](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/check_hp.s#L26)|TryScoreMinus2|apply -2|
|[46](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/check_hp.s#L46)|Target_TryScoreMinus2|fresh < 50 → 50/256 → CheckHP_Terminate|
|[47](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/check_hp.s#L47)|Target_TryScoreMinus2|apply -2|

### Bit 9 · CONFIRMED [weather.s](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/weather.s)

|Line|Context|Local operation or branch destination|
|---|---|---|
|[39](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/weather.s#L39)|ScorePlus5|apply +5|

### Bit 10 · CONFIRMED [harassment.s](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/harassment.s)

|Line|Context|Local operation or branch destination|
|---|---|---|
|[9](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/harassment.s#L9)|Main|fresh < 128 → 128/256 → Harassment_Terminate|
|[10](https://github.com/fuddlesworth/pokebw2/blob/main/res/trainers/ai/harassment.s#L10)|Main|apply +2|





