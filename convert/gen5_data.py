"""Pure Black 2 member decoders. Run this module for synthetic self-tests.
ChatGPT's, from notes/chatgpt; every record of Boundless reads right with it (data.py checks), after one change in parse_trainer.

CONFIRMED paths and layouts, including the struct formats below
https://github.com/fuddlesworth/pokebw2/blob/main/docs/data.md
Source links on each decoder cover every field. Policy here is strict validation
of vanilla framing, retaining numeric IDs, zero slots and unknown flag bits.
"""
from struct import Struct, unpack_from, pack


def _size(data, expected):
    if len(data) != expected:
        raise ValueError("expected %d bytes, got %d" % (expected, len(data)))


def parse_personal(data: bytes) -> dict:
    """CONFIRMED a/0/1/6 https://github.com/fuddlesworth/pokebw2/blob/main/tools/data/species_data.py"""
    layout = Struct("<6B2BBBH3H10BHHBBHHH4I5I")
    _size(data, layout.size)
    x = layout.unpack(data)
    names = "hp attack defense speed special_attack special_defense".split()
    return dict(stats=dict(zip(names, x[:6])), types=x[6:8], catch_rate=x[8],
                evolution_stage=x[9], ev_word=x[10],
                ev_yields={n: (x[10] >> (2*i)) & 3 for i, n in enumerate(names)},
                underground=bool(x[10] & 4096), held_items=x[11:14],
                gender_ratio=x[14], hatch=x[15], friendship=x[16], growth=x[17],
                egg_groups=x[18:20], abilities=x[20:23], flee=x[23],
                first_form=x[24], sprite_offset=x[25], form_count=x[26],
                color=x[27] & 63, asymmetric=bool(x[27] & 64),
                palette_forms=bool(x[27] & 128), base_exp=x[28],
                height=x[29], weight=x[30], machine_words=x[31:35],
                tutor_words=x[35:40])


def parse_learnset(data: bytes) -> dict:
    """CONFIRMED a/0/1/8 https://github.com/fuddlesworth/pokebw2/blob/main/tools/data/species_data.py"""
    if len(data) % 4 or data[-4:] != b"\xff"*4:
        raise ValueError("missing or misaligned terminator")
    rows = []
    for i in range(0, len(data)-4, 4):
        move, level = unpack_from("<HH", data, i)
        if move == level == 65535:
            raise ValueError("data after terminator")
        rows.append(dict(move=move, level=level))
    return dict(entries=rows)


def parse_evolutions(data: bytes) -> list:
    """a/0/1/9: seven of kind, number, species. Form: -1 keeps the one it has; Boundless names others in the upper bits, one too high."""
    _size(data, 42)
    rows = [unpack_from("<HHH", data, i) for i in range(0, 42, 6)]
    return [dict(method=m, param=p, species=s & 2047, form=(s >> 11)-1) for m, p, s in rows if m and s]


def parse_move(data: bytes) -> dict:
    """CONFIRMED a/0/2/1 https://github.com/fuddlesworth/pokebw2/blob/main/tools/data/move_data.py"""
    layout = Struct("<6BbBH6BHbbB3B3b3B2sI")
    _size(data, layout.size)
    x = layout.unpack(data)
    if x[-2] != b"SS":
        raise ValueError("unexpected move marker")
    out = dict(zip(("type quality category power accuracy pp priority hits condition "
                    "chance duration min_turns max_turns crit_stage flinch effect "
                    "drain heal target").split(), x[:19]))
    out.update(min_hits=x[7] & 15, max_hits=x[7] >> 4, flags=x[-1],
               stat_changes=[dict(stat=x[i], stages=x[i+3], chance=x[i+6])
                             for i in range(19, 22)])
    return out


def parse_trainer(data: bytes) -> dict:
    """CONFIRMED a/0/9/1 https://github.com/fuddlesworth/pokebw2/blob/main/tools/data/trainer_data.py"""
    _size(data, 20)
    x = unpack_from("<4B4HIBBH", data)
    if x[0] > 3:
        raise ValueError("unknown team format")
    return dict(kind=x[0], trainer_class=x[1], style=x[2], count=x[3],
                items=x[4:8], ai_flags=x[8], heals=x[9],  # 0 or 1; Boundless also has 2 on 218 trainers, meaning not known
                money=x[10], reward=x[11])


def parse_team(data: bytes, kind: int, count: int) -> dict:
    """CONFIRMED a/0/9/2 https://github.com/fuddlesworth/pokebw2/blob/main/tools/data/trainer_data.py

    Pass kind and count from parse_trainer for the matching member.
    """
    if kind not in range(4) or count < 0:
        raise ValueError("invalid team metadata")
    stride = (8, 16, 10, 18)[kind]
    _size(data, stride*count)
    party = []
    for p in range(0, len(data), stride):
        difficulty, ga, level, pad, species, form = unpack_from("<4BHH", data, p)
        if pad:
            raise ValueError("nonzero party padding")
        mon = dict(difficulty=difficulty, gender=ga & 15, ability=ga >> 4,
                   level=level, species=species, form=form)
        q = p+8
        if kind & 2:
            mon["item"] = unpack_from("<H", data, q)[0]
            q += 2
        if kind & 1:
            mon["moves"] = unpack_from("<4H", data, q)
        party.append(mon)
    return dict(party=party)


def parse_encounters(data: bytes) -> dict:
    """CONFIRMED a/1/2/7 https://github.com/fuddlesworth/pokebw2/blob/main/tools/data/encounter_data.py"""
    if len(data) not in (232, 928):
        raise ValueError("expected one or four seasonal blocks")
    seasons = ["all_year"] if len(data) == 232 else "spring summer autumn winter".split()
    names = "grass dark_grass shaking_grass surf rippling_surf fishing rippling_fishing".split()
    result = {}
    for s, season in enumerate(seasons):
        start = s*232
        groups = {}
        p = start+8
        for i, name in enumerate(names):
            slots = []
            for _ in range(12 if i < 3 else 5):
                word, low, high = unpack_from("<HBB", data, p)
                slots.append(dict(species=word & 2047, form=word >> 11,
                                  min_level=low, max_level=high))
                p += 4
            groups[name] = dict(rate=data[start+i], slots=slots)
        result[season] = dict(flags=data[start+7], groups=groups)
    return result


def _self_test():
    p = parse_personal(bytes(range(76)))
    assert p["stats"]["speed"] == 3 and p["base_exp"] == 0x2322
    assert p["tutor_words"][-1] == 0x4b4a4948
    end = b"\xff"*4
    assert parse_learnset(end)["entries"] == []
    assert parse_learnset(pack("<HH", 890, 7)+end)["entries"] == [dict(move=890, level=7)]
    move = bytearray(36)
    move[6:8] = b"\xfe\x52"
    move[24] = 255
    move[30:32] = b"SS"
    m = parse_move(bytes(move))
    assert (m["priority"], m["max_hits"], m["stat_changes"][0]["stages"]) == (-2, 5, -1)
    for k in range(4):
        t = parse_trainer(bytes([k, 8, 1, 2])+bytes(16))
        row = pack("<4BHH", 31, 0x21, 9, 0, 1200, 3)
        if k & 2:
            row += pack("<H", 501)
        if k & 1:
            row += pack("<4H", 810, 0, 0, 0)
        mon = parse_team(row*2, t["kind"], t["count"])["party"][1]
        assert mon["ability"] == 2 and mon["species"] == 1200
        assert mon.get("item") == (501 if k & 2 else None)
        assert mon.get("moves") == ((810, 0, 0, 0) if k & 1 else None)
    block = bytes(228)+pack("<HBB", (17 << 11)+1555, 4, 8)
    assert "all_year" in parse_encounters(block)
    last = parse_encounters(bytes(696)+block)["winter"]["groups"]["rippling_fishing"]
    assert last["slots"][-1] == dict(species=1555, form=17, min_level=4, max_level=8)
    for fn, args in [(parse_personal, (bytes(75),)), (parse_learnset, (end*2,)),
                     (parse_learnset, (bytes(4),)), (parse_move, (bytes(36),)),
                     (parse_trainer, (bytes(19),)), (parse_team, (bytes(8), 3, 1)),
                     (parse_encounters, (block*2,))]:
        try:
            fn(*args)
        except ValueError:
            continue
        raise AssertionError(fn.__name__)


if __name__ == "__main__":
    _self_test()

