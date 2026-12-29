#!/usr/bin/env python3
"""Validate modern-moves.json, modern-abilities.json, and balls.json."""

import json
from pathlib import Path

VALID_EVIDENCE = {"CONFIRMED", "GUESS"}
EXPECTED_BALLS = {
    "Fast Ball",
    "Level Ball",
    "Lure Ball",
    "Heavy Ball",
    "Love Ball",
    "Friend Ball",
    "Moon Ball",
    "Sport Ball",
    "Park Ball",
}


def has_nonempty_source(value: object) -> bool:
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, list):
        return len(value) > 0 and all(isinstance(item, str) and item.strip() for item in value)
    return False


def check_moves(path: Path) -> tuple[int, int, int, int]:
    data = json.loads(path.read_text(encoding="utf-8"))
    groups = data.get("groups")
    assert isinstance(groups, dict) and len(groups) > 0, "modern-moves.json must have non-empty groups"

    move_names: list[str] = []
    confirmed = 0
    guess = 0

    for gname, group in groups.items():
        assert isinstance(gname, str) and gname.strip(), "Group key must be non-empty string"
        assert group.get("evidence") in VALID_EVIDENCE, f"Group {gname} missing valid evidence"
        assert has_nonempty_source(group.get("source")), f"Group {gname} missing source"
        assert isinstance(group.get("params"), dict), f"Group {gname} missing params dict"
        assert isinstance(group.get("fail"), list), f"Group {gname} missing fail list"
        moves = group.get("moves")
        assert isinstance(moves, list) and len(moves) > 0, f"Group {gname} must have non-empty moves list"

        for move in moves:
            name = move.get("name")
            assert isinstance(name, str) and name.strip(), f"Move in {gname} missing English name"
            assert "number" not in move, f"Move {name} should key by English name, not number"
            assert move.get("evidence") in VALID_EVIDENCE, f"Move {name} missing valid evidence"
            assert has_nonempty_source(move.get("source")), f"Move {name} missing source"
            move_names.append(name)
            if move["evidence"] == "CONFIRMED":
                confirmed += 1
            else:
                guess += 1

    assert len(move_names) == len(set(move_names)), "Duplicate move names found in modern-moves.json"
    meta = data.get("check", {})
    assert meta.get("count") == len(move_names), "check.count mismatch in modern-moves.json"
    assert meta.get("groupCount") == len(groups), "check.groupCount mismatch in modern-moves.json"
    return len(groups), len(move_names), confirmed, guess


def check_abilities(path: Path) -> tuple[int, int, int]:
    data = json.loads(path.read_text(encoding="utf-8"))
    assert isinstance(data, dict) and len(data) > 0, "modern-abilities.json must be a non-empty object"

    confirmed = 0
    guess = 0
    seen: set[str] = set()

    for name, entry in data.items():
        assert isinstance(name, str) and name.strip(), "Ability name key must be non-empty string"
        assert name not in seen, f"Duplicate ability name: {name}"
        seen.add(name)
        for field in ("trigger", "effect"):
            assert isinstance(entry.get(field), str) and entry[field].strip(), f"{name} missing {field}"
        assert isinstance(entry.get("numbers"), dict), f"{name} missing numbers dict"
        assert isinstance(entry.get("exceptions"), list), f"{name} missing exceptions list"
        assert entry.get("evidence") in VALID_EVIDENCE, f"{name} missing valid evidence"
        assert has_nonempty_source(entry.get("source")), f"{name} missing source"
        if entry["evidence"] == "CONFIRMED":
            confirmed += 1
        else:
            guess += 1

    return len(seen), confirmed, guess


def check_balls(path: Path) -> tuple[int, int, int]:
    data = json.loads(path.read_text(encoding="utf-8"))
    balls = data.get("balls")
    assert isinstance(balls, dict) and len(balls) > 0, "balls.json must have non-empty balls object"
    assert set(balls.keys()) == EXPECTED_BALLS, f"Unexpected ball set: {set(balls.keys()) ^ EXPECTED_BALLS}"

    confirmed = 0
    guess = 0
    for name, entry in balls.items():
        assert isinstance(entry.get("original"), dict), f"{name} missing original behavior"
        assert isinstance(entry.get("latest"), dict), f"{name} missing latest behavior"
        assert entry.get("evidence") in VALID_EVIDENCE, f"{name} missing valid evidence"
        assert has_nonempty_source(entry.get("source")), f"{name} missing source"
        if entry["evidence"] == "CONFIRMED":
            confirmed += 1
        else:
            guess += 1

    return len(balls), confirmed, guess


def main() -> None:
    root = Path(__file__).resolve().parent
    groups_n, moves_n, moves_conf, moves_guess = check_moves(root / "modern-moves.json")
    ab_n, ab_conf, ab_guess = check_abilities(root / "modern-abilities.json")
    ball_n, ball_conf, ball_guess = check_balls(root / "balls.json")

    print(f"modern-moves.json: {moves_n} moves in {groups_n} groups (CONFIRMED={moves_conf}, GUESS={moves_guess})")
    print(f"modern-abilities.json: {ab_n} abilities (CONFIRMED={ab_conf}, GUESS={ab_guess})")
    print(f"balls.json: {ball_n} balls (CONFIRMED={ball_conf}, GUESS={ball_guess})")


if __name__ == "__main__":
    main()
