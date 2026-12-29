#!/usr/bin/env python3
"""Analyze Boundless battle engine coverage against ROM data and Gen 6+ rules.

Reads Battle.h / Battle.cpp, extracted/battle/battle.json, extracted/data/,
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
    92: ("bad_poison", "Inflicts regular poison instead of escalating bad poison (and misses Poison-type never-miss)"),
    305: ("bad_poison", "Inflicts regular poison instead of escalating bad poison (ROM has 30% chance vs Gen 6+ 50%)"),
    919: ("bad_poison", "Inflicts regular poison instead of escalating bad poison"),
    77: ("powder_status", "Inflicts poison, missing Gen 6+ Grass-type / Overcoat / Safety Goggles powder immunity"),
    78: ("powder_status", "Inflicts paralysis, missing Gen 6+ Grass-type / Overcoat / Safety Goggles powder immunity"),
    79: ("powder_status", "Inflicts sleep, missing Gen 6+ Grass-type / Overcoat / Safety Goggles powder immunity"),
    147: ("powder_status", "Inflicts sleep, missing Gen 6+ Grass-type / Overcoat / Safety Goggles powder immunity"),
    464: ("user_species_gate", "Inflicts sleep, missing Gen 7+ Darkrai-only user restriction"),
    86: ("electric_status", "Inflicts paralysis, missing Ground-type immunity check on status moves"),
    74: ("growth", "Raises Atk and Sp. Atk +1, missing +2 boost in harsh sunlight"),
    107: ("minimize", "Raises Evasion +2, missing minimized flag (2x damage and bypass accuracy for Stomp/etc.)"),
    111: ("curl", "Raises Defense +1, missing 2x power flag for Rollout and Ice Ball"),
    268: ("charge", "Raises Sp. Def +1, missing 2x power boost on user's next Electric move"),
    445: ("captivate", "Lowers Sp. Atk -2, missing opposite-gender and Oblivious checks"),
    475: ("lighten", "Raises Speed +2, missing -100 kg weight reduction"),
    882: ("tidy_up", "Raises Atk and Speed +1, missing clearing Substitutes and entry hazards on both sides"),
    234: ("weather_heal", "Heals 50% max HP, missing weather scaling (2/3 Sun, 1/4 Rain/Sand/Hail)"),
    235: ("weather_heal", "Heals 50% max HP, missing weather scaling (2/3 Sun, 1/4 Rain/Sand/Hail)"),
    236: ("weather_heal", "Heals 50% max HP, missing weather scaling (2/3 Sun, 1/4 Rain/Sand/Hail)"),
    659: ("weather_heal", "Heals 50% max HP, missing 2/3 healing in Sandstorm"),
    355: ("roost", "Heals 50% max HP, missing temporary removal of Flying type until end of turn"),
    256: ("spend_stock", "Heals 25% max HP unconditionally, missing Stockpile count gate and 25/50/100% scaling"),
    505: ("heal_pulse", "Heals 50% of USER HP instead of target HP (Quality 3 ignores Target==0)"),
    791: ("side_heal", "Heals user 25% max HP, missing ally heal in doubles and Heal Block gate"),
    41: ("per_hit_secondary", "Hits twice, but 20% poison rolls once after loop instead of per hit"),
    742: ("per_hit_secondary", "Hits twice, but 30% flinch rolls once after loop instead of per hit"),
    799: ("multi_hit_stage", "Hits 2-5 times, missing Def -1 and Spe +1 after last hit (stats=[] in ROM)"),
    813: ("multi_hit_escalate", "Hits 3x at flat 20 BP on one accuracy roll instead of per-hit accuracy and 20/40/60 BP"),
    860: ("multi_hit_per_hit_acc", "Hits 10x on one accuracy roll instead of per-hit accuracy checks"),
    480: ("forced_crit", "CritStage 6 clamps to 4 (50% crit) instead of guaranteed 100% critical hit"),
    524: ("forced_crit", "CritStage 6 clamps to 4 (50% crit) instead of guaranteed 100% critical hit"),
    817: ("forced_crit", "CritStage 6 clamps to 4 (50% crit) instead of guaranteed 100% critical hit"),
    818: ("forced_crit", "Hits 3x with 50% crit per hit instead of guaranteed 100% critical hits"),
    870: ("forced_crit", "Never-miss works, but CritStage 6 clamps to 4 (50% crit) instead of 100% crit"),
    59: ("blizzard", "Deals damage + 10% freeze, missing 100% accuracy in Hail/Snow"),
    87: ("storm", "Deals damage + 30% paralysis, missing 100% acc in Rain, 50% acc in Sun, and hitting Fly/Bounce"),
    172: ("thaw", "Deals damage + 10% burn, missing thawing frozen target (and user)"),
    221: ("thaw", "Deals damage + 50% burn, missing thawing frozen target (and user)"),
    394: ("thaw", "Deals damage + 1/3 recoil + 10% burn, missing thawing frozen target (and user)"),
    503: ("thaw", "Deals damage + 30% burn, missing thawing frozen target"),
    592: ("thaw", "Deals damage + 30% burn, missing thawing frozen target"),
    780: ("thaw", "Deals damage + 10% burn, missing thawing frozen target"),
    815: ("thaw", "Deals damage + 30% burn, missing thawing frozen target"),
    547: ("relic_song", "Deals damage + 10% sleep, missing Meloetta Aria/Pirouette form change"),
    573: ("super_effective_mod", "Deals damage + 10% freeze, missing 2x super-effective vs Water"),
    621: ("hyperspace_fury", "Deals damage + Def -1, missing Hoopa-Unbound gate and Protect/Substitute bypass"),
    783: ("aura_wheel", "Deals damage + Spe +1, missing Morpeko Hangry Mode Dark-type switch"),
    801: ("shell_side_arm", "Deals special damage + 20% poison, missing physical/contact switch when higher damage"),
    807: ("turn_stat_rise_punish", "Burns 100% unconditionally instead of only if target raised a stat this turn"),
    839: ("status_double", "Deals damage + 50% poison, missing 2x power when target is poisoned"),
    844: ("status_double", "Deals damage + 30% burn, missing 2x power when target has a major status"),
    866: ("mortal_spin", "Deals damage + 100% poison, missing clearing user hazards, Bind, and Leech Seed"),
    902: ("drain_status", "Drains 50% damage, skips 20% burn and target thaw because Quality==8 != 4"),
    138: ("sleep_gate", "Drains 50% damage even on awake targets instead of failing unless target is asleep"),
    246: ("omni_boost_hit", "Deals damage, but 10% Stat==8 omni-boost reads/writes Stage[Who][8] out of bounds"),
    318: ("omni_boost_hit", "Deals damage, but 10% Stat==8 omni-boost reads/writes Stage[Who][8] out of bounds"),
    466: ("omni_boost_hit", "Deals damage, but 10% Stat==8 omni-boost reads/writes Stage[Who][8] out of bounds"),
    252: ("first_turn", "Priority +3 and 100% flinch work, missing first-active-turn-only restriction"),
    23: ("stomp", "30% flinch works, missing 2x damage and never-miss vs Minimize"),
    537: ("stomp", "30% flinch works, missing 2x damage and never-miss vs Minimize"),
    239: ("air_double", "20% flinch works, missing 2x damage and hitting Fly/Bounce/Sky Drop"),
    173: ("sleep_gate", "30% flinch works when awake, missing sleep-only requirement (currently blocked by sleep)"),
    167: ("triple_kick", "Hits 3x at flat 10 BP on one accuracy roll instead of per-hit accuracy and 10/20/30 BP"),
    830: ("hazard_hit", "High-crit works, missing setting Stealth Rock on target's side"),
    845: ("hazard_hit", "High-crit works, missing setting a layer of Spikes on target's side"),
}

ENGINE_ABILITY_STATUS: dict[str, tuple[str, str]] = {
    "Water Absorb": ("right", ""),
    "Limber": ("right", ""),
    "Static": ("right", ""),
    "Shield Dust": ("right", ""),
    "Poison Point": ("right", ""),
    "Early Bird": ("right", ""),
    "Run Away": ("right", ""),
    "Overgrow": ("right", ""),
    "Blaze": ("right", ""),
    "Torrent": ("right", ""),
    "Vital Spirit": ("right", ""),
    "Big Pecks": ("right", ""),
    "Natural Cure": ("partly", "Cures status on voluntary switch-out; missing cure on battle end / forced exit / wild exit"),
    "Keen Eye": ("partly", "Blocks foe accuracy drops; missing Gen 6+ ignoring target evasion boosts"),
    "Unburden": ("partly", "Doubles Speed on eating Oran Berry; missing other consumed/lost items and clearing on item regain"),
    "Mold Breaker": ("partly", "Ignores the 6 breakable abilities currently in Battle.cpp; missing entry banner and unimplemented breakable abilities"),
    "Cheek Pouch": ("partly", "Heals extra 1/3 max HP on eating Oran Berry; missing all other Berries and Heal Block gate"),
}


def norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", s.lower())


def engine_passes_use(m: dict) -> bool:
    """Exact mirror of FBattle::Use() gate in Source/Remaster/Battle.cpp."""
    b_plain = m["quality"] in (0, 4, 6, 7, 8)
    b_strikes = m["category"] > 0
    if m["condition"] > 5 or m["condition"] < 0 or (m["flags"] & 6):
        return False
    if b_strikes:
        return b_plain and m["power"] >= 2
    return 1 <= m["quality"] <= 3


def verify_battle_cpp_sync() -> None:
    """Verify Battle.cpp still has the exact Use() gate and Has() abilities modeled here."""
    cpp = BATTLE_CPP.read_text(encoding="utf-8")
    h = BATTLE_H.read_text(encoding="utf-8")
    gate_fragment = (
        "const bool bPlain = V.Quality == 0 || V.Quality == 4 || (V.Quality >= 6 && V.Quality <= 8), "
        "bStrikes = V.Category > 0;\n"
        "\tif (V.Condition > 5 || V.Condition < 0 || V.Flags & 6 || "
        "(bStrikes ? !bPlain || V.Power < 2 : V.Quality < 1 || V.Quality > 3))"
    )
    assert gate_fragment.replace("\n", "\r\n") in cpp or gate_fragment in cpp, "Battle.cpp Use() gate changed!"
    found_abilities = set(re.findall(r'Has\([^,]+,\s*TEXT\("([^"]+)"\)\)', cpp + "\n" + h))
    expected_abilities = set(ENGINE_ABILITY_STATUS) | {"Overgrow", "Blaze", "Torrent"}
    # Note: Overgrow/Blaze/Torrent are in Pinch[][2] array passed as P[0], not literal Has(..., TEXT("..."))
    literal_expected = set(ENGINE_ABILITY_STATUS) - {"Overgrow", "Blaze", "Torrent"}
    assert found_abilities == literal_expected, f"Battle.cpp Has() mismatch: {found_abilities ^ literal_expected}"
    for pinch in ("Overgrow", "Blaze", "Torrent"):
        assert f'TEXT("{pinch}")' in cpp, f"Missing {pinch} in Battle.cpp"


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


def gate_reason(m: dict) -> str:
    reasons = []
    if m["flags"] & 2:
        reasons.append("charge-turn flag (Flags & 2)")
    if m["flags"] & 4:
        reasons.append("recharge-turn flag (Flags & 4)")
    if m["condition"] > 5 or m["condition"] < 0:
        reasons.append(f"Condition={m['condition']} (>5)")
    if m["category"] > 0:
        if m["quality"] not in (0, 4, 6, 7, 8):
            reasons.append(f"Quality={m['quality']}")
        if m["power"] < 2:
            reasons.append(f"Power={m['power']} (<2)")
    else:
        if not (1 <= m["quality"] <= 3):
            reasons.append(f"Quality={m['quality']}")
    return ", ".join(reasons)


def describe_group_missing(group: str, params: dict, fail: list, status: str, m: dict) -> str:
    bits = []
    if status == "nothing":
        bits.append(f"Rejected by Use() ({gate_reason(m)})")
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
        passes = engine_passes_use(m)

        if not passes:
            status = "nothing"
            if i == 504:
                missing = "Rejected by Use() (Quality=13); raises Atk/SpA/Spe +2 and lowers Def/SpD -1"
            else:
                missing = describe_group_missing(group, params, fail, status, m)
        elif i in PARTLY_MOVES:
            status = "partly"
            group, missing = PARTLY_MOVES[i]
        elif group in RIGHT_GROUPS or (group == "quake" and i == 523):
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
        "Leech Seed": "nothing",
        "Protect": "nothing",
        "Substitute": "nothing",
        "Fury Swipes": "right",
        "SolarBeam": "nothing",
        "Counter": "nothing",
        "Stealth Rock": "nothing",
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
