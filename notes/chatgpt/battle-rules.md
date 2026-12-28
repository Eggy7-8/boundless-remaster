# Black 2 battle reference

CONFIRMED means documented in the linked source, not tested against Boundless. Each label covers its paragraph or following list. All divisions written // floor nonnegative results. Tests use synthetic inputs.

## Stats and action order

**CONFIRMED** [Stat formulas and Speed](https://bulbapedia.bulbagarden.net/wiki/Stat) · [Black 2 calculations](https://github.com/fuddlesworth/pokebw2/blob/main/src/battle/server/server_calculation.c). For level L, set x = (2×base + IV + EV//4)×L//100. Ordinary HP = x+L+10. Other stats = (x+5)×nature//100 with nature 90, 100 or 110. For stage s clamped to −6…6, use ratio R(k,s) = (k+max(s,0))/(k+max(−s,0)). Multiply then floor at k=2 for combat stats. Black 2 narrows the numerator product to u16 before division.

**CONFIRMED** [Accuracy](https://bulbapedia.bulbagarden.net/wiki/Stat) · [Black 2 calculations](https://github.com/fuddlesworth/pokebw2/blob/main/src/battle/server/server_calculation.c). For an ordinary check without other modifiers, s = clamp(user accuracy stage − target evasion stage, −6, 6). Threshold = min(100, floor(move accuracy × R(3,s))). Hit on 1…100 ≤ threshold. Some moves bypass the check. Ability and item modifiers can alter this baseline.

**CONFIRMED** [Priority](https://bulbapedia.bulbagarden.net/wiki/Priority) · [Speed](https://bulbapedia.bulbagarden.net/wiki/Stat). Switching and bag actions normally precede attacks. Pursuit can intercept a switch. Higher move priority first, then higher effective Speed, random ties. Trick Room reverses Speed within a bracket. Quick Claw and similar effects can override that ordering. Mid-turn Speed changes normally affect the next turn.

**CONFIRMED** [Black 2 calculations](https://github.com/fuddlesworth/pokebw2/blob/main/src/battle/server/server_calculation.c) · [critical rules](https://bulbapedia.bulbagarden.net/wiki/Critical_hit). Critical stages 0…4 use denominators 16, 8, 4, 3, 2. Roll zero from 0…denominator−1. Ignore negative offensive stages, positive defensive stages and screens on a crit. Keep burn.

## Ordinary damage in execution order

**CONFIRMED** [Black 2 calculations](https://github.com/fuddlesworth/pokebw2/blob/main/src/battle/server/server_calculation.c) for base damage, stage ratios, weather and FixedRound. [BW disassembly and trigger tables](https://www.smogon.com/bw/articles/bw_complete_damage_formula) for sequence, modifier order and constants. **GUESS** Boundless retains this sequence. Use wide intermediates for the ordinary ranges below. Special fixed-damage moves have separate paths.

1. Use effective power P, offensive A and defensive D (physical pair or special pair). For each modifier group start m=4096. Chain each factor f in trigger order with m=(m×f+2048)//4096. Apply a completed group with F(x,m)=(x×m+2047)//4096. Chaining rounds halves up, application rounds halves down. Keep power, attack, defense and final groups separate.
2. Base d = (((2×L//5+2)×P×A)//D)//50+2.
3. For multiple live targets apply F(d,3072). Count targets before misses and immunities.
4. Apply F for weather. Sun boosts Fire and rain boosts Water with 6144. Opposite combinations use 2048. Neutral uses 4096.
5. Double d on a critical hit. Then d=d×(100−r)//100, r uniform 0…15.
6. Same-type attack bonus uses F(d,6144), or F(d,8192) with Adaptability. Otherwise unchanged.
7. Multiply both defensive type factors, then apply the net factor with integer division for resistance. Immunity ends with zero. For physical damage by a burned attacker without Guts, d=d//2.
8. Set d=max(1,d), then apply F(d,final group). Life Orb alone uses 5324. Do not combine these steps into one floating-point product.

## Major status

**CONFIRMED** [Status conditions, Gen V sections](https://bulbapedia.bulbagarden.net/wiki/Status_condition) · [burn handling](https://www.smogon.com/bw/articles/bw_complete_damage_formula). Ordinary cases without mitigating effects follow.

- Burn and regular poison cost 1/8 max HP per turn. Burn also affects damage above. Bad poison starts at 1/16 and rises by another 1/16 per tick. Switching resets its counter.
- Paralysis quarters Speed and blocks 25% of move attempts. Freeze normally blocks moves with a 20% thaw chance each turn. Some moves thaw the user or target.
- Ordinary sleep uses a 2–4 turn count including the wake turn. The user can act on waking. In Gen V switching out resets the original sleep counter.

## Experience per defeated opponent

**CONFIRMED** [Black 2 calculations](https://github.com/fuddlesworth/pokebw2/blob/main/src/battle/server/server_calculation.c) · [Black 2 battle flow](https://github.com/fuddlesworth/pokebw2/blob/main/src/battle/server/server_flow_sub.c) (AddExpAndEVs, ScaleExpGainedByLevel) · [root precision](https://bulbapedia.bulbagarden.net/wiki/Experience) · [Pass Powers](https://github.com/fuddlesworth/pokebw2/blob/main/src/system/player/player_pass_power.c).

1. Defeated level L includes abs(levelDiff) only if the battle setup difference is negative. Pool = base yield × L // 5. For trainer battles then multiply by 15 and divide by 10, flooring.
2. If any conscious Exp. Share holders exist, reserve pool//2 for them. Divide the remainder among conscious participants. Floor each pool division, minimum 1 per eligible recipient. Add both awards before scaling if eligible twice.
3. For recipient level U, define Q(n)=floor(n² × sqrt(n)), rounding the root first to nearest 1/4096, ties up. Award = share × Q(2L+10) // Q(L+U+10) + 1. Use a 64-bit product. Cap at the recipient’s level-100 EXP threshold.
4. Apply trade via F with 6144 or 6963 for foreign-language trade, then Lucky Egg via F with 6144, then active Pass Power percentage using integer division by 100. Cap at 100,000.

## Catching

**CONFIRMED** [Black 2 battle flow](https://github.com/fuddlesworth/pokebw2/blob/main/src/battle/server/server_flow_sub.c) (CheckBallCapture and helpers) · [fixed point](https://github.com/fuddlesworth/pokebw2/blob/main/lib/nitro/include/nitro/fx.h) · [Pass Powers](https://github.com/fuddlesworth/pokebw2/blob/main/src/system/player/player_pass_power.c) · [capture explanation](https://www.dragonflycave.com/mechanics/gen-v-capturing). Here numbers represent real values on a 1/4096 grid. M(a,b) rounds a product to that grid, half up. Down truncates to the grid. Master Ball succeeds immediately.

1. With max HP H, current HP h, catch rate C and ball multiplier B, compute a=M(3H−2h,G), then b=Down(M(a×C,B)/(3H)). Apply X=Down(M(b,S)×passPercent/100). Default 100%. S=2.5 asleep/frozen, 1.5 poisoned/burned/paralyzed, otherwise 1.
2. For caught counts 0–30 / 31–150 / 151–300 / 301–450 / 451–600 / 601+, dark grass G numerators over 4096 are 1229 / 2048 / 2867 / 3277 / 3686 / 4096. Else G=1. Corresponding critical factors P are 0 / 0.5 / 1 / 1.5 / 2 / 2.5.
3. At P=0 skip the critical roll. Otherwise critical if a draw 0…255 is below floor(M(min(X,255),P)/6). X≥255 then guarantees capture. Else Y=floor(65536 / sqrt(sqrt(255/X))). Use Nitro FX_Div and FX_Sqrt at each division and root. Require one draw for critical or three normally, each 0…65535 strictly below Y. Stop on failure.
4. B defaults to 1. Great 1.5, Ultra 2, Net 3 for Water/Bug, Repeat 3 if caught, Quick 5 at turnCount 0, Timer min(4,1+turnCount×1229/4096). Nest below level 30 uses Down(min(40,41−level)/10). Dive 3.5 for fishing or terrain 6. Dusk 3.5 on backgrounds 4/5 or qualifying backgrounds at night/midnight.

## Attack chart

**CONFIRMED** [Black 2 calculations](https://github.com/fuddlesworth/pokebw2/blob/main/src/battle/server/server_calculation.c) and [type charts](https://bulbapedia.bulbagarden.net/wiki/Type/Type_chart) for Gen V and later Fairy interactions separately. **GUESS** for Boundless — add only Fairy interactions, retaining Gen V Steel resistance to Ghost and Dark. For the modern variant remove Steel from those two half-damage cells. Unlisted defenders take 1×. Remove Fairy everywhere for vanilla.

|Attack|2×|½×|0×|
|---|---|---|---|
|Normal|—|Rock, Steel|Ghost|
|Fighting|Normal, Rock, Steel, Ice, Dark|Flying, Poison, Bug, Psychic, Fairy|Ghost|
|Flying|Fighting, Bug, Grass|Rock, Steel, Electric|—|
|Poison|Grass, Fairy|Poison, Ground, Rock, Ghost|Steel|
|Ground|Poison, Rock, Steel, Fire, Electric|Bug, Grass|Flying|
|Rock|Flying, Bug, Fire, Ice|Fighting, Ground, Steel|—|
|Bug|Grass, Psychic, Dark|Fighting, Flying, Poison, Ghost, Steel, Fire, Fairy|—|
|Ghost|Ghost, Psychic|Steel, Dark|Normal|
|Steel|Rock, Ice, Fairy|Steel, Fire, Water, Electric|—|
|Fire|Bug, Steel, Grass, Ice|Rock, Fire, Water, Dragon|—|
|Water|Ground, Rock, Fire|Water, Grass, Dragon|—|
|Grass|Ground, Rock, Water|Flying, Poison, Bug, Steel, Fire, Grass, Dragon|—|
|Electric|Flying, Water|Grass, Electric, Dragon|Ground|
|Psychic|Fighting, Poison|Steel, Psychic|Dark|
|Ice|Flying, Ground, Grass, Dragon|Steel, Fire, Water, Ice|—|
|Dragon|Dragon|Steel|Fairy|
|Dark|Ghost, Psychic|Fighting, Steel, Dark, Fairy|—|
|Fairy|Fighting, Dragon, Dark|Poison, Steel, Fire|—|

## Ten worked checks

CONFIRMED arithmetic derived from the linked rules in each section. Unspecified modifiers are neutral. Test 10 uses the GUESS chart.

|#|Rule and inputs|Intermediate values → expected|
|---|---|---|
|1|Stats, base 80, IV 31, EV 252, L50|254×50//100=127 → HP 187, boosted non-HP 132×110//100=145|
|2|Stages, 101 Attack, −2|101×2//4 → 50|
|3|Accuracy 95, user +1, target +3|s=−2, 95×3//5=57 → 57 hits, 58 misses|
|4|Order, priority 0 Speed 140 vs priority 0 Speed 80 paralyzed|80/4=20 → 140 first normally, 20 first in Trick Room|
|5|Damage L50 P80 A120 D100, r=15, STAB|22×80×120//100//50+2=44 → 37 → 55 (55.5 rounds down)|
|6|Same base 44, spread, sun Fire, critical, r=15, STAB, 2×, physical burn, Life Orb|33 → 49 → 98 → 83 → 124 → 248 → 124 → 161|
|7|Trainer EXP yield 51, L=U=10, two participants, one also holds Share|102 → 153. Holder pool 76, remaining 77//2=38. Equal levels → 115 holder, 39 other|
|8|Wild EXP yield 50, L=13, U=2, solo|130×Q(36)//Q(25)+1 = 130×7776//3125+1 → 324|
|9|Catch H32 h31 C45, ordinary ball, no status, 0 caught, normal grass|X=34×45/96=15.9375, 255/X=16 → Y=32768. Draws 0,32767,32768 fail on third|
|10|GUESS chart, 60 pre-type damage, Fairy into Fighting/Dragon|60×2×2 → 240. Dragon against Fairy → 0|

## Unconfirmed

- **GUESS** Boundless’s Fairy matchups, new species and moves, modified battle hooks, EXP and catch overrides remain unknown.
- **GUESS** Full Black 2 parity for BW trigger ordering, overflow extremes, special moves, status exceptions, stacked accuracy effects, RNG sequence and platform-specific FX division/root edge cases is unverified.
