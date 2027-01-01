"""Make the travel test region from three extracted Driftveil maps.

Scene file IDs use block 99. The runner resolves local entry IDs through
the scene's file IDs. Shared ranges and their file IDs stay plain because
Find reads those IDs directly. Shared text also has a block 99 alias for
explicit 16-bit text references. Shared entry tables expose the scripts used here.
"""

import base64
import json
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BLOCK = 99 * 100_000
TOWN, CENTER, HOUSE = 62, 65, 93
DESK = 252  # 253 is reserved for the version swapper.
FORM = str.maketrans({"A": "H", "V": "H", "I": "i"})
ENDS = {2, 5, 29, 30}
BRANCHES = {4, 30, 31, 32}


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def assemble(commands, *entries):
    by_name = {name: (int(op), form) for op, (name, form) in commands.items()}
    body = bytearray()
    starts, labels, jumps = [], {}, []
    for entry in entries:
        starts.append(len(body))
        for instruction in entry:
            if isinstance(instruction, str):
                labels[instruction] = len(body)
                continue
            name, *args = instruction
            op, form = by_name[name]
            if args and isinstance(args[-1], str):
                assert op in BRANCHES
                jumps.append((len(body) + struct.calcsize("<H" + form.translate(FORM)), args[-1]))
                args[-1] = 0
            body.extend(struct.pack("<H" + form.translate(FORM), op, *args))
    for end, label in jumps:
        struct.pack_into("<i", body, end - 4, labels[label] - end)
    header = 4 * len(starts) + 2
    return b"".join(struct.pack("<i", header + start - 4 * (i + 1))
                    for i, start in enumerate(starts)) + b"\x13\xfd" + body


def decode(data, commands):
    starts = []
    p = 0
    while data[p:p + 2] != b"\x13\xfd":
        starts.append(p + 4 + struct.unpack_from("<i", data, p)[0])
        p += 4
    first = p + 2
    todo, decoded = starts.copy(), {}
    while todo:
        p = todo.pop()
        while p not in decoded:
            assert first <= p < len(data), p
            op, = struct.unpack_from("<H", data, p)
            fmt = "<" + commands[str(op)][1].translate(FORM)
            args = struct.unpack_from(fmt, data, p + 2)
            end = p + 2 + struct.calcsize(fmt)
            decoded[p] = op, args, end
            if op in BRANCHES:
                todo.append(end + args[-1])
            if op in ENDS:
                break
            p = end
    last = first
    for p, (_, _, end) in sorted(decoded.items()):
        assert p >= last, p
        last = end
    return starts, decoded.values()


def person(id_, sprite, x, z, script):
    return dict(id=id_, sprite=sprite, x=x, z=z, script=script, facing=1,
                ways=[], walks=False, sight=0, area=[0, 0], hidden=0)


def make_scenes(data):
    places = {zone: data["scenes"][str(zone)] for zone in (TOWN, CENTER, HOUSE)}
    door_ids = {zone: {old: new for new, old in enumerate(
        i for i, door in enumerate(scene["doors"]) if door["to"] in places)}
        for zone, scene in places.items()}
    for zone, scene in places.items():
        scene["doors"] = [
            dict(door, to=BLOCK + door["to"], door=door_ids[door["to"]][door["door"]])
            for door in scene["doors"] if door["to"] in places
        ]
        for key in ("beside", "first", "then", "when", "triggers"):
            scene[key] = []
        scene["people"] = [p for p in scene["people"] if p["script"] == 2100]
        if zone != CENTER:
            scene["signs"] = []
        scene["blocked"] = [row.translate(str.maketrans({'"': ".", ":": ".", ",": "."}))
                            for row in scene["blocked"]]
        for key in ("zone", "text", "script"):
            scene[key] += BLOCK
    places[TOWN]["people"] = [person(DESK, 16, 22, 53, 1)]
    places[HOUSE]["people"] = [person(0, 34, 7, 10, 1), person(1, 360, 9, 10, 2)]
    return dict(data, scenes={str(scene["zone"]): scene for scene in places.values()})


def make_story(source, scenes, table):
    commands = table["commands"]
    assert commands == source["commands"]
    lines = {
        TOWN: ["The desk is not open yet."],
        CENTER: [],
        HOUSE: ["Take this level 5 Lillipup with you.",
                "You already have my gift.",
                "Champion: Shall I grant you global access?",
                "Champion: Global access is now open.",
                "Champion: Come back whenever you are ready."],
    }
    message = lambda number: ("SystemMessage", number, 0)
    halt = ("VMHalt",)
    entries = {
        TOWN: [(message(0), halt)],
        CENTER: [(halt,)],
        HOUSE: [
            (("FlagGet", 0xF100, 0x8000),
             ("WorkCmpConst", 0x8000, 1), ("VMJumpIf", 1, "given"),
             ("PokemonPartyAddNPokemon", 0x8000, 504, 5, 0, 0, 0),
             ("FlagSet", 0xF100), message(0), halt, "given", message(1), halt),
            (message(2), ("YesNoWindow", 0x8000), ("ActorMessageClose",),
             ("WorkCmpConst", 0x8000, 0), ("VMJumpIf", 5, "declined"),
             ("FlagSet", 0xF101), message(3), halt, "declined", message(4), halt),
        ],
    }
    scripts, texts = {}, {}
    for zone, code in entries.items():
        scene = scenes[str(BLOCK + zone)]
        scripts[str(scene["script"])] = base64.b64encode(assemble(commands, *code)).decode("ascii")
        texts[str(scene["text"])] = [[line] for line in lines[zone]]

    shared = []
    for first, last, file, bank in source["shared"]:
        needed = sorted({2100, 2108, 10090, 10382}.intersection(range(first, last + 1)))
        if not needed:
            continue
        shared.append([needed[0], needed[-1], file, bank])
        data = base64.b64decode(source["scripts"][str(file)])
        header = bytearray()
        for index, script in enumerate(range(needed[0], needed[-1] + 1)):
            p = (script - first) * 4
            target = p + 4 + struct.unpack_from("<i", data, p)[0] if script in needed else len(data)
            header.extend(struct.pack("<i", target - 4 * (index + 1)))
        header.extend(b"\x13\xfd")
        # Keep the original offsets of commands and movement lists.
        data = bytes(header) + data[len(header):] + b"\x02\x00"
        scripts[str(file)] = base64.b64encode(data).decode("ascii")
        texts[str(bank)] = texts[str(BLOCK + bank)] = source["texts"][str(bank)]
    return dict(source, scripts=scripts, texts=texts, shared=shared)


def check(scenes, story, game):
    scripts = {int(file): decode(base64.b64decode(code, validate=True), story["commands"])
               for file, code in story["scripts"].items()}
    texts = {int(bank): lines for bank, lines in story["texts"].items()}

    def entry(script, file):
        if script < 1000:
            assert 0 < script <= len(scripts[file][0]), (script, file)
        else:
            first, _, file, bank = next(row for row in story["shared"] if row[0] <= script <= row[1])
            assert script - first < len(scripts[file][0]) and bank in texts

    banks = {s["script"]: s["text"] for s in scenes.values()}
    banks.update((file, bank) for _, _, file, bank in story["shared"])
    for file, (_, instructions) in scripts.items():
        for op, args, _ in instructions:
            if op in (28, 33):
                entry(args[0], file)
            if op in (52, 53, 56, 58, 67, 74) and args[0] < 0x4000:
                assert args[0] < len(texts[banks[file]]), (file, op, args)
            if op in (60, 61, 72, 73):
                bank = banks[file] if args[0] == 1024 else args[0]
                for line in args[1:3] if op in (72, 73) else args[1:2]:
                    assert line < len(texts[bank]), (file, op, args)

    for key, scene in scenes.items():
        assert int(key) == scene["zone"]
        assert scene["script"] in scripts and scene["text"] in texts
        for index, door in enumerate(scene["doors"]):
            back = scenes[str(door["to"])]["doors"][door["door"]]
            assert (back["to"], back["door"]) == (scene["zone"], index)
        for event in scene["people"] + scene["signs"]:
            entry(event["script"], scene["script"])
        if any("P" in row for row in scene["blocked"]):
            entry(10090, scene["script"])
    for key in ("start", "rest", "port"):
        zone, x, z = game[key]
        scene = scenes[str(zone)]
        assert 0 <= x < scene["w"] and 0 <= z < scene["h"]
        assert scene["blocked"][z][x] in '.:",', (key, x, z)
        assert all((x, z) != (p["x"], p["z"]) for p in scene["people"])
        assert all(not (d["x"] <= x < d["x"] + d["w"] and d["z"] <= z < d["z"] + d["h"])
                   for d in scene["doors"])
    assert any(p["id"] == game["desk"] for p in scenes[str(game["port"][0])]["people"])


def main():
    source = ROOT / "extracted" / "game"
    scenes = make_scenes(read(source / "scenes.json"))
    story = make_story(read(source / "story.json"), scenes["scenes"],
                       read(ROOT / "convert" / "commands.json"))
    game = dict(game=250, start=[BLOCK + TOWN, 18, 52], rest=[BLOCK + CENTER, 7, 12],
                port=[BLOCK + TOWN, 22, 54], desk=DESK)
    check(scenes["scenes"], story, game)
    output = source.with_name("standin")
    output.mkdir(exist_ok=True)
    for name, data in (("scenes", scenes), ("story", story), ("game", game)):
        (output / (name + ".json")).write_text(json.dumps(data, ensure_ascii=False) + "\n",
                                                encoding="utf-8")
    print("Stand-in files passed their checks.")


if __name__ == "__main__":
    main()
