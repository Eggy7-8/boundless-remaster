#!/usr/bin/env python3
"""Analyze Boundless battle engine coverage against ROM data and Gen 6+ rules.

Reads the rules in Source/Remaster (Battle*.h, Battle*.cpp), extracted/battle/battle.json, extracted/data/,
notes/chatgpt/{move-effects.json,abilities-items.md}, and
notes/gemini/modern/{modern-moves.json,modern-abilities.json}.
Writes extracted/battle/coverage.json and verifies all counts and hand-checked moves.
"""

from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
BATTLE_JSON = ROOT / "extracted" / "battle" / "battle.json"
MOVES_JSON = ROOT / "extracted" / "data" / "moves.json"
POKEMON_JSON = ROOT / "extracted" / "data" / "pokemon.json"
BATTLE_H = ROOT / "Source" / "Remaster" / "Battle.h"
BATTLE_CPP = ROOT / "Source" / "Remaster" / "Battle.cpp"
EFFECTS_H = ROOT / "Source" / "Remaster" / "BattleEffects.h"
RULES = [BATTLE_H, BATTLE_CPP, *(ROOT / "Source" / "Remaster" / f for f in ("BattleField.cpp", "BattleAbility.cpp"))]
MOVE_EFFECTS_JSON = ROOT / "notes" / "chatgpt" / "move-effects.json"
ABILITIES_ITEMS_MD = ROOT / "notes" / "chatgpt" / "abilities-items.md"
MODERN_MOVES_JSON = ROOT / "notes" / "gemini" / "modern" / "modern-moves.json"
MODERN_ABILITIES_JSON = ROOT / "notes" / "gemini" / "modern" / "modern-abilities.json"
OUT_JSON = ROOT / "extracted" / "battle" / "coverage.json"

# Exclude placeholder slot 0, Egg/Bad Egg/Pokestar props (650..684), empty legacy
# form slots (700..701), non-Pokemon table slot 709, and blank slots (1086..1221).
EXCLUDED_POKEMON_IDS = set(range(650, 685)) | {0, 700, 701, 709} | set(range(1086, 1222))

RIGHT_GROUPS = {
    "plainOrRecordOnly",
    "plain_damage",
    "stat_drop",
    "stat_boost",
    "stat_drop_hit",
    "self_stat_drop_hit",
    "self_stat_boost_hit",
    "status_hit",
    "flinch_hit",
    "recoil",
    "high_crit",
    "fast",
    "ignore_accuracy",
    "heal",
    "drain",
    "fang",
    "multi_hit",
    "spicy_extract",
    "struggle",
}

PARTLY_MOVES: dict[int, tuple[str, str]] = {
    222: ("magnitude", "Works, but does not reach one underground: Dig is not made"),
    383: ("copycat", "Copies only moves this battle can carry out"),
    542: ("storm", "Works, but does not hit one in the air: Fly is not made"),
    722: ("ignore_abilities", "Ignores Abilities, missing the higher of Attack and Sp. Atk"),
    464: ("user_species_gate", "Inflicts sleep, missing Gen 7+ Darkrai-only user restriction"),
    111: ("curl", "Raises Defense +1, missing 2x power flag for Rollout and Ice Ball"),
    659: ("weather_heal", "Heals 50% max HP, missing 2/3 healing in Sandstorm"),
    355: ("roost", "Heals 50% max HP, missing temporary removal of Flying type until end of turn"),
    256: ("spend_stock", "Heals 25% max HP unconditionally, missing Stockpile count gate and 25/50/100% scaling"),
    791: ("side_heal", "Heals user 25% max HP, missing ally heal in doubles and Heal Block gate"),
    41: ("per_hit_secondary", "Hits twice, but 20% poison rolls once after loop instead of per hit"),
    742: ("per_hit_secondary", "Hits twice, but 30% flinch rolls once after loop instead of per hit"),
    799: ("multi_hit_stage", "Hits 2-5 times, missing Def -1 and Spe +1 after last hit (stats=[] in ROM)"),
    860: ("multi_hit_per_hit_acc", "Hits 10x on one accuracy roll instead of per-hit accuracy checks"),
    87: ("storm", "Deals damage + 30% paralysis, missing hitting one in the air: Fly is not made"),
    547: ("relic_song", "Deals damage + 10% sleep, missing Meloetta Aria/Pirouette form change"),
    621: ("hyperspace_fury", "Deals damage + Def -1, missing Hoopa-Unbound gate and Protect/Substitute bypass"),
    783: ("aura_wheel", "Deals damage + Spe +1, missing Morpeko Hangry Mode Dark-type switch"),
    801: ("shell_side_arm", "Deals special damage + 20% poison, missing physical/contact switch when higher damage"),
    807: ("turn_stat_rise_punish", "Burns 100% unconditionally instead of only if target raised a stat this turn"),
    239: ("air_double", "20% flinch works, missing 2x damage and hitting Fly/Bounce/Sky Drop"),
    173: ("sleep_gate", "30% flinch works when awake, missing sleep-only requirement (currently blocked by sleep)"),
}

RIGHT_ABILITIES = (
    "Drizzle, Speed Boost, Battle Armor, Sturdy, Damp, Limber, Sand Veil, Static, Volt Absorb, Water Absorb, Oblivious, Cloud Nine, Compoundeyes, Insomnia, "
    "Color Change, Immunity, Flash Fire, Shield Dust, Own Tempo, Intimidate, Shadow Tag, Rough Skin, Wonder Guard, Levitate, Effect Spore, Synchronize, "
    "Clear Body, Lightningrod, Serene Grace, Swift Swim, Chlorophyll, Trace, Huge Power, Poison Point, Inner Focus, Magma Armor, Water Veil, Magnet Pull, "
    "Soundproof, Rain Dish, Sand Stream, Pressure, Thick Fat, Early Bird, Flame Body, Run Away, Keen Eye, Hyper Cutter, Truant, Hustle, Cute Charm, Shed "
    "Skin, Guts, Marvel Scale, Liquid Ooze, Overgrow, Blaze, Torrent, Swarm, Rock Head, Drought, Arena Trap, Vital Spirit, White Smoke, Pure Power, Shell "
    "Armor, Air Lock, Tangled Feet, Motor Drive, Rivalry, Steadfast, Snow Cloak, Anger Point, Heatproof, Simple, Dry Skin, Download, Iron Fist, Poison "
    "Heal, Adaptability, Skill Link, Hydration, Solar Power, Quick Feet, Normalize, Sniper, Magic Guard, No Guard, Stall, Technician, Leaf Guard, Klutz, "
    "Mold Breaker, Super Luck, Aftermath, Anticipation, Forewarn, Unaware, Tinted Lens, Filter, Slow Start, Scrappy, Storm Drain, Ice Body, Solid Rock, "
    "Snow Warning, Frisk, Reckless, Bad Dreams, Sheer Force, Contrary, Unnerve, Defiant, Defeatist, Weak Armor, Heavy Metal, Light Metal, Multiscale, Toxic "
    "Boost, Flare Boost, Moody, Overcoat, Poison Touch, Regenerator, Big Pecks, Sand Rush, Wonder Skin, Analytic, Infiltrator, Mummy, Moxie, Justified, "
    "Rattled, Magic Bounce, Sap Sipper, Prankster, Sand Force, Iron Barbs, Victory Star, Turboblaze, Teravolt, Flower Veil, Protean, Fur Coat, Bulletproof, "
    "Competitive, Strong Jaw, Refrigerate, Sweet Veil, Gale Wings, Mega Launcher, Tough Claws, Pixilate, Gooey, Aerilate, Stamina, Water Compaction, "
    "Merciless, Stakeout, Water Bubble, Steelworker, Berserk, Slush Rush, Long Reach, Liquid Voice, Triage, Galvanize, Corrosion, Comatose, Queenly "
    "Majesty, Innards Out, Fluffy, Dazzling, Soul-Heart, Tangling Hair, Beast Boost, Full Metal Body, Shadow Shield, Prism Armor, Neuroforce, Intrepid "
    "Sword, Dauntless Shield, Libero, Cotton Down, Mirror Armor, Steam Engine, Punk Rock, Sand Spit, Ice Scales, Screen Cleaner, Steely Spirit, Wandering "
    "Spirit, Pastel Veil, Transistor, Dragon's Maw, Chilling Neigh, Grim Neigh, As One, Lingering Aroma, Thermal Exchange, Anger Shell, Purifying Salt, "
    "Well-Baked Body, Wind Rider, Rocky Payload, Wind Power, Electromorphosis, Good as Gold, Orichalcum Pulse, Sharpness, Supreme Overlord, Toxic Debris, "
    "Armor Tail, Earth Eater, Mycelium Might, Mind's Eye, Supersweet Syrup, Toxic Chain, Dragonize, Spicy Spray, Eelevate, Fire Mane, Aura Guard, Stench, "
    "Deadeye, Boiler, Quicksand, Stun Shock, Soul Engine, Underdog, Molten Core, Thunder Fist, Storm Commander, Endless Nightmare "
).strip().split(", ")
ENGINE_ABILITY_STATUS: dict[str, tuple[str, str]] = {
    **{name: ("right", "") for name in RIGHT_ABILITIES},
    "Natural Cure": ("partly", "Cures on switching; missing the end of a battle"),
    "Unburden": ("partly", "Doubles Speed once its item is used up; missing items that are taken away (Knock Off, Thief)"),
    "Cheek Pouch": ("partly", "Heals 1/3 more with an Oran Berry; other Berries are not eaten yet"),
    "Ripen": ("partly", "Doubles an Oran Berry; other Berries are not eaten yet"),
    "Aroma Veil": ("partly", "Blocks Attract; Taunt, Encore, Disable, Torment and Heal Block are not made"),
    "Guard Dog": ("partly", "Answers Intimidate; being forced out is not made"),
    "One Blow": ("partly", "Strengthens contact moves; Protect is not made"),
    "Rapid Flow": ("partly", "Fast in rain; Protect is not made"),
    "Canopy": ("partly", "Negates weather; Grassy Terrain is not made"),
}
# names in the rules that only say what cannot be changed, copied or passed on
UNCHANGEABLE = {"Multitype", "RKS System", "Stance Change", "Schooling", "Shields Down", "Disguise", "Battle Bond", "Power Construct", "Zen Mode", "Ice Face", "Gulp Missile", "Zero to Hero",
                "Tera Shift", "Tera Shell", "Teraform Zero", "Illusion", "Imposter", "Forecast", "Flower Gift"}


def norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", s.lower())


def gate_lists() -> dict[str, set[int]]:
    """The effect numbers in FBattle::Made()'s three lists, read from the code itself."""
    numbers = {k: int(v) for k, v in re.findall(r"(\w+) = (\d+)", EFFECTS_H.read_text(encoding="utf-8").split("namespace No")[0])}
    cpp = BATTLE_CPP.read_text(encoding="utf-8")
    body = cpp[cpp.index("bool FBattle::Made("):]
    body = body[: body.index("\n}")]
    return {n: {numbers[x] for x in re.findall(r"Fx::(\w+)", re.search(n + r"\[\] = \{(.*?)\}", body, re.S)[1])} for n in ("Charged", "Own", "Hits")}


GATE = gate_lists()


def engine_passes_use(i: int, m: dict) -> bool:
    """Mirror of FBattle::Made() in Source/Remaster/Battle.cpp."""
    quality, condition, effect = m["quality"], m["condition"], m["effect"]
    if (m["flags"] & 2 and effect not in GATE["Charged"]) or i in (912, 575):
        return False
    if i == 165:
        return True
    if m["category"] > 0:
        extra = condition <= 5 or (quality == 4 and condition in (6, 8) and m["chance"] > 0) or i == 827 or effect == 36
        return effect in GATE["Hits"] or (quality in (0, 4, 6, 7, 8) and m["power"] >= 2 and extra)
    if effect in GATE["Own"] or i == 816:
        return True
    if condition == 6:
        return quality in (1, 5)
    return condition <= 5 and 1 <= quality <= 3


# groups of the notes that the rules now carry out whole; a move stays out by being in PARTLY_MOVES
MADE_GROUPS = """aqua_ring attract aurora_veil belly_drum bind charge_attack charge_boost charge_boost_attack confuse confuse_boost confuse_hit counter crash curse defog dire_claw electro electro_shot endeavor final_gambit
fixed focus_energy gyro halve halve_current_hp haze heavy helping_hand hidden_power hp_cost_omni_boost identify ingrain level low_hp lucky_chant magnet_rise memento metal_burst mist ohko party_cure psych_up psywave
punishment recharge reflect_type refresh rest role_play safeguard screen seed self_trap_boost set_ability shell_smash side_heal skill_swap skull_bash sleep_gate soak solar spikes spite splash split sport stealth_rock
sticky_web suppress swap_stage tailwind target_hp toxic_spikes trap tri trump_card weather weight_bp yawn acrobatics assurance body_press brine clear_smog explode facade fainted_count_scale fell_stinger first_strike_double
first_turn_priority foul_play friendship fury hex high_hp ignore_abilities ignore_stages mind_blown_recoil payback poltergeist rampage revelation_dance revenge spare special_defense_override spin status_cure_hit
stored_power sucker_punch thunderclap synchronoise target_burn_cure_hit trap_hit venoshock weather_ball super_effective_mod bad_poison blizzard captivate charge drain_status electric_status first_turn forced_crit growth
hazard_hit heal_pulse lighten minimize mortal_spin multi_hit_escalate omni_boost_hit powder_status status_double stomp thaw thaw_status_hit tidy_up triple_kick weather_heal""".split()
MADE_MOVES = {280, 706}  # Brick Break and Psychic Fangs, not Raging Bull, whose type is its form's


def verify_battle_cpp_sync() -> None:
    """Every Ability the rules name exists in the ROM and is judged here, and the other way round."""
    cpp = "\n".join(p.read_text(encoding="utf-8") for p in RULES)
    names = {a for a in json.loads(BATTLE_JSON.read_text(encoding="utf-8"))["abilities"] if a and not a.startswith("-")}
    found = set()
    for args in re.findall(r"\b(?:Has|Any|Guards|If)\((.*?)\)(?:[ ;,)&|?]|$)", cpp, re.M):
        found |= set(re.findall(r'TEXT\("([A-Z][^"]*)"', args))
    # tables: { TEXT("Name"), ... with the name first in its row
    found |= {t for t in re.findall(r'TEXT\("([A-Z][^"]*)"', cpp) if t in names}
    strange = {f for f in found if f not in names} - {"Air Balloon", "Safety Goggles", "Oran Berry", "Master Ball", "Ultra Ball", "Great Ball"}
    assert not strange, f"no such Ability in the ROM: {strange}"
    judged = set(ENGINE_ABILITY_STATUS) | UNCHANGEABLE
    assert found & names == judged, f"judged here, but not in the rules or the other way round: {(found & names) ^ judged}"


def parse_abilities_md(path: Path) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("|") and not line.startswith("|#") and not line.startswith("|---"):
            parts = [p.strip() for p in line.split("|")[1:-1]]
            if len(parts) >= 6 and parts[0].isdigit():
                out[norm(parts[1])] = {
                    "id": int(parts[0]),
                    "name": parts[1],
                    "event": parts[2],
                    "effect": parts[3],
                    "gates": parts[4],
                }
    return out


def describe_group_missing(group: str, params: dict, fail: list, status: str, m: dict) -> str:
    bits = []
    if status == "nothing":
        bits.append(f"Not made: the battle says so")
    else:
        bits.append("Deals plain damage only")
    if params:
        bits.append("rule=" + json.dumps(params, ensure_ascii=False))
    if fail:
        bits.append("fail=" + ",".join(fail))
    return "; ".join(bits)


def build_coverage() -> dict:
    verify_battle_cpp_sync()

    battle = json.loads(BATTLE_JSON.read_text(encoding="utf-8"))
    moves_raw = json.loads(MOVES_JSON.read_text(encoding="utf-8"))
    pokemon_raw = json.loads(POKEMON_JSON.read_text(encoding="utf-8"))
    me = json.loads(MOVE_EFFECTS_JSON.read_text(encoding="utf-8"))
    mm = json.loads(MODERN_MOVES_JSON.read_text(encoding="utf-8"))
    ma = json.loads(MODERN_ABILITIES_JSON.read_text(encoding="utf-8"))
    ai_md = parse_abilities_md(ABILITIES_ITEMS_MD)

    assert len(battle["moves"]) == len(moves_raw), "moves.json length mismatch with battle.json"
    assert len(battle["pokemon"]) == len(pokemon_raw), "pokemon.json length mismatch with battle.json"

    me_by_num: dict[int, tuple[str, dict, dict]] = {}
    for gname, ginfo in me["groups"].items():
        for mv in ginfo["moves"]:
            me_by_num[mv["number"]] = (gname, ginfo, mv)
    me_plain = set(me["plainOrRecordOnly"])

    mm_by_norm: dict[str, tuple[str, dict, dict]] = {}
    for gname, ginfo in mm["groups"].items():
        for mv in ginfo["moves"]:
            mm_by_norm[norm(mv["name"])] = (gname, ginfo, mv)
    mm_by_norm["electerrain"] = mm_by_norm["electricterrain"]

    ma_norm = {norm(k): (k, v) for k, v in ma.items()}

    real_pokes = [
        (i, p)
        for i, p in enumerate(battle["pokemon"])
        if i not in EXCLUDED_POKEMON_IDS and p is not None
    ]

    learners_all: dict[int, set[int]] = defaultdict(set)
    learners_25: dict[int, set[int]] = defaultdict(set)
    lowest_lvl: dict[int, int] = {}
    ab_learners: dict[int, set[int]] = defaultdict(set)

    for pi, p in real_pokes:
        for mv_id, lvl in p["learns"]:
            learners_all[mv_id].add(pi)
            if lvl <= 25:
                learners_25[mv_id].add(pi)
            if mv_id not in lowest_lvl or lvl < lowest_lvl[mv_id]:
                lowest_lvl[mv_id] = lvl
        for ab_id in p["abilities"]:
            if ab_id > 0:
                ab_learners[ab_id].add(pi)

    moves_out = []
    active_move_counts: Counter[str] = Counter()
    all_move_counts: Counter[str] = Counter()
    group_buckets: dict[str, list[dict]] = defaultdict(list)

    for i, m in enumerate(battle["moves"]):
        name = m["name"]
        if not name or name.startswith("-"):
            all_move_counts["nothing"] += 1
            moves_out.append({
                "number": i,
                "name": name,
                "unused": True,
                "status": "nothing",
                "missing": "Unused ROM move slot",
                "effect_group": "unused",
                "source": "battle.json",
                "learners": 0,
                "learners_le_25": 0,
                "lowest_level": None,
            })
            continue

        if i < 560:
            if i in me_by_num:
                raw_group, ginfo, _ = me_by_num[i]
                params, fail = ginfo.get("params", {}), ginfo.get("fail", [])
                source = "notes/chatgpt/move-effects.json"
            else:
                assert i in me_plain, f"Move {i} ({name}) missing from move-effects.json"
                raw_group, params, fail = "plainOrRecordOnly", {}, []
                source = "notes/chatgpt/move-effects.json"
        else:
            raw_group, ginfo, _ = mm_by_norm[norm(name)]
            params, fail = ginfo.get("params", {}), ginfo.get("fail", [])
            source = "notes/gemini/modern/modern-moves.json"

        group = "shell_smash" if i == 504 else raw_group
        passes = engine_passes_use(i, m)

        if not passes:
            status = "nothing"
            missing = describe_group_missing(group, params, fail, status, m)
        elif i in PARTLY_MOVES:
            status = "partly"
            group, missing = PARTLY_MOVES[i]
        elif group in RIGHT_GROUPS or group in MADE_GROUPS or i in MADE_MOVES or (group == "quake" and i == 523):
            status = "right"
            missing = ""
            if group == "quake" and i == 523:
                group = "plainOrRecordOnly"
        else:
            status = "plain"
            missing = describe_group_missing(group, params, fail, status, m)

        # Unify thaw_status_hit into thaw for actionable programmer grouping
        if group == "thaw_status_hit":
            group = "thaw"

        n_all = len(learners_all[i])
        n_25 = len(learners_25[i])
        low = lowest_lvl.get(i)

        entry = {
            "number": i,
            "name": name,
            "unused": False,
            "status": status,
            "missing": missing,
            "effect_group": group,
            "source": source,
            "learners": n_all,
            "learners_le_25": n_25,
            "lowest_level": low,
        }
        moves_out.append(entry)
        active_move_counts[status] += 1
        all_move_counts[status] += 1
        if status != "right":
            group_buckets[group].append(entry)

    # Abilities
    abilities_out = []
    active_ab_counts: Counter[str] = Counter()
    all_ab_counts: Counter[str] = Counter()
    missing_abilities = []

    for i, name in enumerate(battle["abilities"]):
        if not name or name.startswith("-"):
            all_ab_counts["nothing"] += 1
            abilities_out.append({
                "number": i,
                "name": name,
                "unused": True,
                "status": "nothing",
                "missing": "Unused ROM ability slot",
                "source": "battle.json",
                "pokemon_count": 0,
            })
            continue

        kn = norm(name)
        if i in (266, 267):
            source = "notes/gemini/modern/modern-abilities.json"
            ma_key = "As One (Glastrier)" if i == 266 else "As One (Spectrier)"
            effect_desc = ma[ma_key]["effect"]
        elif kn in ai_md and i < 165:
            source = "notes/chatgpt/abilities-items.md"
            effect_desc = ai_md[kn]["effect"]
        elif kn in ma_norm:
            source = "notes/gemini/modern/modern-abilities.json"
            effect_desc = ma_norm[kn][1]["effect"]
        elif kn in ai_md:
            source = "notes/chatgpt/abilities-items.md"
            effect_desc = ai_md[kn]["effect"]
        else:
            source = "extracted/battle/battle.json (abilitysaid)"
            effect_desc = battle["abilitysaid"][i] if i < len(battle["abilitysaid"]) else ""

        if name in ENGINE_ABILITY_STATUS:
            status, missing = ENGINE_ABILITY_STATUS[name]
        else:
            status = "nothing"
            missing = effect_desc

        p_cnt = len(ab_learners[i])
        entry = {
            "number": i,
            "name": name,
            "unused": False,
            "status": status,
            "missing": missing,
            "source": source,
            "pokemon_count": p_cnt,
        }
        abilities_out.append(entry)
        active_ab_counts[status] += 1
        all_ab_counts[status] += 1
        if status != "right":
            missing_abilities.append(entry)

    # Top 40 effect groups by Pokemon learning <= 25 (tie-break: total learners, group name)
    group_rows = []
    for gname, entries in group_buckets.items():
        p25 = set()
        pall = set()
        for e in entries:
            p25 |= learners_25[e["number"]]
            pall |= learners_all[e["number"]]
        sources = sorted({e["source"] for e in entries})
        group_rows.append({
            "group": gname,
            "learners_le_25": len(p25),
            "learners_all": len(pall),
            "sources": sources,
            "moves": [{"number": e["number"], "name": e["name"], "status": e["status"]} for e in entries],
        })
    group_rows.sort(key=lambda r: (-r["learners_le_25"], -r["learners_all"], r["group"]))
    for idx, r in enumerate(group_rows, 1):
        r["rank"] = idx

    missing_abilities.sort(key=lambda a: (-a["pokemon_count"], a["number"]))
    top_30_abilities = [
        {"rank": idx, **{k: a[k] for k in ("number", "name", "status", "pokemon_count", "source", "missing")}}
        for idx, a in enumerate(missing_abilities[:30], 1)
    ]

    return {
        "summary": {
            "pokemon_counted": len(real_pokes),
            "excluded_pokemon_slots": sorted(EXCLUDED_POKEMON_IDS),
            "moves": {
                "total_slots": len(battle["moves"]),
                "active": sum(active_move_counts.values()),
                "unused": len(battle["moves"]) - sum(active_move_counts.values()),
                "active_by_status": dict(active_move_counts),
                "all_by_status": dict(all_move_counts),
            },
            "abilities": {
                "total_slots": len(battle["abilities"]),
                "active": sum(active_ab_counts.values()),
                "unused": len(battle["abilities"]) - sum(active_ab_counts.values()),
                "active_by_status": dict(active_ab_counts),
                "all_by_status": dict(all_ab_counts),
            },
            "non_right_effect_groups": len(group_rows),
            "top_40_effect_groups": group_rows[:40],
            "top_30_abilities": top_30_abilities,
        },
        "moves": moves_out,
        "abilities": abilities_out,
    }


def run_checks(cov: dict) -> None:
    battle = json.loads(BATTLE_JSON.read_text(encoding="utf-8"))
    moves = cov["moves"]
    abilities = cov["abilities"]

    # 1. Every move and ability classified exactly once
    assert len(moves) == len(battle["moves"]) == 920
    assert [m["number"] for m in moves] == list(range(len(moves)))
    assert all(m["status"] in ("right", "partly", "plain", "nothing") for m in moves)

    assert len(abilities) == len(battle["abilities"]) == 414
    assert [a["number"] for a in abilities] == list(range(len(abilities)))
    assert all(a["status"] in ("right", "partly", "nothing") for a in abilities)

    # 2. Counts add up
    sm = cov["summary"]["moves"]
    active_m = [m for m in moves if not m["unused"]]
    unused_m = [m for m in moves if m["unused"]]
    assert len(active_m) == sm["active"] == 758
    assert len(unused_m) == sm["unused"] == 162
    assert sm["active"] + sm["unused"] == sm["total_slots"] == 920
    assert sum(sm["active_by_status"].values()) == sm["active"]
    assert sum(sm["all_by_status"].values()) == sm["total_slots"]
    for st in ("right", "partly", "plain", "nothing"):
        assert sm["active_by_status"].get(st, 0) == sum(1 for m in active_m if m["status"] == st)
        assert sm["all_by_status"].get(st, 0) == sum(1 for m in moves if m["status"] == st)

    sa = cov["summary"]["abilities"]
    active_a = [a for a in abilities if not a["unused"]]
    unused_a = [a for a in abilities if a["unused"]]
    assert len(active_a) == sa["active"] == 326
    assert len(unused_a) == sa["unused"] == 88
    assert sa["active"] + sa["unused"] == sa["total_slots"] == 414
    assert sum(sa["active_by_status"].values()) == sa["active"]
    assert sum(sa["all_by_status"].values()) == sa["total_slots"]
    for st in ("right", "partly", "nothing"):
        assert sa["active_by_status"].get(st, 0) == sum(1 for a in active_a if a["status"] == st)
        assert sa["all_by_status"].get(st, 0) == sum(1 for a in abilities if a["status"] == st)

    # 3. Ten hand-picked moves verified by hand against Battle.cpp
    by_name = {m["name"]: m for m in active_m}
    hand_picked = {
        "Tackle": "right",
        "Growl": "right",
        "Ember": "right",
        "Leech Seed": "right",
        "Protect": "nothing",
        "Substitute": "nothing",
        "Fury Swipes": "right",
        "SolarBeam": "right",
        "Counter": "right",
        "Stealth Rock": "right",
    }
    for mname, expected in hand_picked.items():
        actual = by_name[mname]["status"]
        assert actual == expected, f"{mname}: got {actual}, expected {expected}"


def main() -> None:
    cov = build_coverage()
    run_checks(cov)
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(cov, indent=2, ensure_ascii=False), encoding="utf-8")
    sm = cov["summary"]["moves"]
    sa = cov["summary"]["abilities"]
    print(f"Wrote {OUT_JSON}")
    print(
        f"Moves: {sm['active']} active ({sm['active_by_status']}), "
        f"{sm['unused']} unused = {sm['total_slots']}"
    )
    print(
        f"Abilities: {sa['active']} active ({sa['active_by_status']}), "
        f"{sa['unused']} unused = {sa['total_slots']}"
    )
    print("Checks passed: 920 moves, 414 abilities, counts sum, 10 hand-picked moves verified.")


if __name__ == "__main__":
    main()
