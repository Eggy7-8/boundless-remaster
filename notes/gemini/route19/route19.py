"""Reads Route 19, Floccesy Town, Floccesy Ranch and their linked buildings
out of the Boundless ROM into extracted/route19/ (never into git).

    python -X utf8 route19.py [ROM]
"""
import base64
import json
import re
import struct
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(r"C:\Users\blake\Documents\Boundless Remaster")
CONVERT = ROOT / "convert"
sys.path.insert(0, str(CONVERT))

from nds import Rom, overlays, pages, text as nds_text
import gen5_data

DEFAULT_ROM = Path(r"C:\Users\blake\Documents\Boundless Deluxe\roms\Boundless Black 2 v1.1.0.nds")
OUT = ROOT / "extracted" / "route19"

TARGET_NAMES = {"Route 19", "Floccesy Town", "Floccesy Ranch"}
SKIP_DOOR_ZONES = {427}  # Aspertia City is already extracted by convert/aspertia.py

WAYS = {
    2: "0123", 3: "0123", 4: "01", 5: "23", 6: "02", 7: "03",
    8: "12", 9: "13", 10: "012", 11: "013", 12: "023", 13: "123",
    45: "01", 46: "23",
}
SIZE = dict(B=1, H=2, I=4, A=2, V=2)

U16 = lambda d, p: struct.unpack_from("<H", d, p)[0]
U32 = lambda d, p: struct.unpack_from("<I", d, p)[0]


def sections(d):
    n = U16(d, 2)
    o = struct.unpack_from("<%dI" % (n + 1), d, 4)
    return [d[o[i]:o[i + 1]] for i in range(n)]


def read_text_16bit(d):
    """Decodes a Gen 5 text bank, handling 16-bit packed 0xF100 strings."""
    n = struct.unpack_from("<H", d, 2)[0]
    at, = struct.unpack_from("<I", d, 12)
    out = []
    for i in range(n):
        o, c, _ = struct.unpack_from("<IHH", d, at + 4 + i * 8)
        v = list(struct.unpack_from("<%dH" % c, d, at + o))
        k = v[-1] ^ 0xFFFF
        for j in reversed(range(c)):
            v[j] ^= k
            k = (k >> 3 | k << 13) & 0xFFFF
        v = v[:-1]
        if v[:1] == [0xF100]:
            bits = sum(w << (16 * j) for j, w in enumerate(v[1:]))
            v = []
            while (ch := bits & 0x1FF) not in (0, 0x1FF):
                v.append(ch)
                bits >>= 9
        out.append(v)
    return out


def clean_names(d):
    return ["".join(chr(c) for c in v if c < 0xF000) for v in read_text_16bit(d)]


def height_tables(rom):
    for o in overlays(rom):
        a = o.find(struct.pack("<9h", 0, 0xFFE, 0, -0x727, 0xE4E, 0, 0xFAF, 0x323, 0))
        b = o.find(struct.pack("<5i", -0x1FFDF, -0x17FE7, 0x2FFCF, 0, -0xF18E5))
        if a >= 0 and b >= 0:
            return (
                lambda i, ov=o, ta=a: [v / 4096 for v in struct.unpack_from("<3h", ov, ta + i * 6)],
                lambda i, ov=o, tb=b: struct.unpack_from("<i", ov, tb + i * 4)[0] / 4096,
            )
    raise SystemExit("ground height tables not found in this ROM")


def at_times(d):
    first, then, when = [], [], []
    p = 0
    while p + 6 <= len(d) and (kind := U16(d, p)):
        v = U32(d, p + 2)
        p += 6
        if kind == 2:
            first.append(v)
        elif kind == 4:
            then.append(v)
        elif kind == 1:
            q = p + v
            while U16(d, q):
                when.append(list(struct.unpack_from("<3H", d, q)))
                q += 6
    return dict(first=first, then=then, when=when)


def parse_script_file(d, commands):
    """Parses all script entry points in a script file to every end.

    Returns (scripts_dict, unknown_ops_list, all_move_codes_list).
    """
    entries = []
    p = 0
    min_target = len(d)
    while p + 4 <= len(d) and p < min_target and U16(d, p) != 0xFD13:
        tgt = (p + 4 + U32(d, p)) & 0xFFFFFFFF
        entries.append(tgt)
        if tgt > p:
            min_target = min(min_target, tgt)
        p += 4
    scripts = {}
    unknown = []
    all_moves = []
    for sid, start in enumerate(entries, 1):
        todo = [start]
        seen = set()
        insns = []
        move_targets = []
        ended_cleanly = True
        while todo:
            pc = todo.pop()
            while pc not in seen:
                assert 0 <= pc + 2 <= len(d), f"script {sid} pc out of range: {hex(pc)}"
                seen.add(pc)
                op = U16(d, pc)
                key = str(op)
                if key not in commands:
                    unknown.append(dict(script=sid, op=op, offset=pc))
                    insns.append(dict(pc=pc, op=op, name=f"UNKNOWN_{op}", args=[]))
                    ended_cleanly = False
                    break
                name, form = commands[key]
                q = pc + 2
                need = sum(SIZE[c] for c in form)
                assert q + need <= len(d), f"script {sid} op {op} truncated at {hex(pc)}"
                args = []
                for c in form:
                    sz = SIZE[c]
                    val = int.from_bytes(d[q:q + sz], "little", signed=(c == "I"))
                    args.append(val)
                    q += sz
                insns.append(dict(pc=pc, op=op, name=name, args=args))
                if op == 0x64:
                    move_targets.append((sid, pc, args[0], (q + args[1]) & 0xFFFFFFFF))
                if op in (0x04, 0x1E, 0x1F, 0x20):
                    tgt = (q + args[-1]) & 0xFFFFFFFF
                    assert 0 <= tgt < len(d), f"script {sid} jump target out of range: {hex(tgt)}"
                    if tgt not in seen:
                        todo.append(tgt)
                if op in (0x02, 0x05, 0x1D, 0x1E):
                    break
                pc = q
        insns.sort(key=lambda x: x["pc"])
        moves = []
        for _, mpc, actor, mt in move_targets:
            q = mt
            seq = []
            while q + 4 <= len(d):
                mc, rep = struct.unpack_from("<HH", d, q)
                q += 4
                if mc == 0xFE:
                    break
                seq.append([mc, rep])
            moves.append(dict(pc=mpc, actor=actor, seq=seq))
            all_moves.extend(mc for mc, _ in seq)
        scripts[str(sid)] = dict(
            entry=start,
            ended_cleanly=ended_cleanly,
            instructions=insns,
            movements=moves,
        )
    return scripts, unknown, all_moves


def implemented_story_ops():
    cpp = (ROOT / "Source" / "Remaster" / "Story.cpp").read_text("utf8")
    return {int(m.group(1), 0) for m in re.finditer(r"case\s+(0x[0-9A-Fa-f]+|\d+)\s*:", cpp)}


def remaster_handles_move(c_rom):
    if c_rom in (73, 74):
        return False
    c = c_rom - 2 if c_rom > 74 else c_rom
    if (
        0 <= c <= 64
        or c in (67, 68, 69, 70, 71, 72, 73, 101, 151, 187, 157, 158, 159, 160)
        or 74 <= c <= 89
        or 94 <= c <= 97
        or 103 <= c <= 114
        or 119 <= c <= 130
        or 131 <= c <= 142
        or 153 <= c <= 156
        or 161 <= c <= 164
        or 165 <= c <= 168
    ):
        return True
    return False


def main():
    rom_path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_ROM
    rom = Rom(str(rom_path))
    N = {
        k: rom.narc(v)
        for k, v in dict(
            zones="a/0/1/2",
            land="a/0/0/8",
            matrix="a/0/0/9",
            people="a/1/2/6",
            story="a/0/0/3",
            scripts="a/0/5/6",
            actors="a/0/4/7",
            encounters="a/1/2/7",
            trainers="a/0/9/1",
            teams="a/0/9/2",
            personal="a/0/1/6",
            text2="a/0/0/2",
        ).items()
    }
    areas = rom.file("a/0/1/3")
    commands_doc = json.loads((CONVERT / "commands.json").read_text("utf8"))
    commands = commands_doc["commands"]
    shared_ranges = commands_doc["shared"]
    slope, offset = height_tables(rom)

    places = [" ".join(" ".join(pages(v)).split()) for v in nds_text(N["text2"][109])]
    item_names = clean_names(N["text2"][64])
    species_names = clean_names(N["text2"][90])
    trainer_names = clean_names(N["text2"][382])
    class_names = clean_names(N["text2"][383])
    move_names = clean_names(N["text2"][403])

    actors_data = N["actors"][0]
    actor_codes = {U16(actors_data, p) for p in range(4, len(actors_data), 28)}
    total_zones = len(N["zones"][0]) // 48

    def header(zone):
        return struct.unpack_from("<24H", N["zones"][0], zone * 48)

    def zone_name(zone):
        nid = N["zones"][0][zone * 48 + 26]
        return places[nid] if nid < len(places) else f"?{nid}"

    def area_info(zone):
        a = header(zone)[1]
        props, tex = struct.unpack_from("<HH", areas, a * 10)
        return a, props, tex, areas[a * 10 + 6] == 1

    def raw_doors(zone):
        h = header(zone)
        e = N["people"][h[11]]
        a, b, c, _ = e[4:8]
        p = 8 + a * 20 + b * 36
        out = []
        for _ in range(c):
            v = struct.unpack_from("<4H3H3H", e, p)
            p += 20
            out.append(v)
        return out

    def resolve_shared(sid):
        for first, last, sf, tf in shared_ranges:
            if first <= sid <= last:
                return sf, sid - first + 1, tf
        return None

    def read_scene(zone):
        H = header(zone)
        m = N["matrix"][H[2]]
        zoned, mw, mh = struct.unpack_from("<IHH", m)
        cells = struct.unpack_from("<%dI" % (mw * mh), m, 8)
        owner = struct.unpack_from("<%dI" % (mw * mh), m, 8 + 4 * mw * mh) if zoned else [zone] * (mw * mh)
        mine = [(i % mw, i // mw) for i in range(mw * mh) if owner[i] == zone and cells[i] != 0xFFFFFFFF]
        x0 = min(c[0] for c in mine) * 32
        z0 = min(c[1] for c in mine) * 32
        grid = {}
        behav_counts = Counter()
        split_tiles = []
        chunks = []
        for cx, cz in mine:
            pid = cells[cz * mw + cx]
            chunks.append(dict(cx=cx, cz=cz, piece=pid))
            _, ground, *_ = sections(N["land"][pid])
            w, hh = struct.unpack_from("<HH", ground)
            splits = 4 + w * hh * 8
            for i in range(w * hh):
                sh, off, kind = struct.unpack_from("<HHI", ground, 4 + i * 8)
                gx = cx * 32 - x0 + i % w
                gz = cz * 32 - z0 + i // w
                x = (i % w) * 16 + 8 - w * 8
                z = (i // w) * 16 + 8 - hh * 8
                if sh & 3 == 2:
                    s0, s1, o0, o1 = struct.unpack_from("<4H", ground, splits + off * 8)
                    split_tiles.append(dict(x=gx, z=gz, s0=s0, s1=s1, o0=o0, o1=o1, kind_lo=kind & 0xFFFF, kind_hi=kind >> 16))
                    sh_u, off_u = s1 << 2, o1
                else:
                    sh_u, off_u = sh, off
                if sh_u & 3 == 1:
                    ht = 0
                else:
                    n = slope(sh_u >> 2)
                    ht = round(-(offset(off_u) + n[0] * x - n[2] * z) / n[1] / 16, 4)
                grid[(gx, gz)] = (kind >> 16 & 1, ht)
                behav_counts[f"{kind & 0xFFFF}:{kind >> 16}"] += 1

        W = max(k[0] for k in grid) + 1
        D = max(k[1] for k in grid) + 1
        e = N["people"][H[11]]
        a, b, c, d = e[4:8]
        p = 8
        signs = []
        raw_signs = []
        for _ in range(a):
            s, stype, p2, p3, x, z, y = struct.unpack_from("<4H3i", e, p)
            p += 20
            raw_signs.append(dict(x=x - x0, z=z - z0, y=y, script=s, kind=stype, p2=p2, p3=p3))
            if s:
                signs.append(dict(x=x - x0, z=z - z0, script=s))

        people = []
        people_extra = []
        for _ in range(b):
            v = struct.unpack_from("<18H", e, p)
            p += 36
            if v[1] in actor_codes:
                people.append(dict(
                    id=v[0], sprite=v[1], x=v[14] - x0, z=v[15] - z0, facing=v[6],
                    ways=[int(w) for w in WAYS.get(v[2], "")], walks=v[2] in (3, 4, 5),
                    area=[99 if r == 0xFFFF else r for r in v[10:12]],
                    script=v[5], hidden=v[4],
                ))
            y_signed = struct.unpack_from("<h", struct.pack("<H", v[17]))[0]
            people_extra.append(dict(
                id=v[0], sprite=v[1], mov=v[2], type=v[3], hidden=v[4], script=v[5],
                facing=v[6], sight=v[7], p8=v[8], area=[99 if r == 0xFFFF else r for r in v[10:12]],
                x=v[14] - x0, z=v[15] - z0, y=y_signed,
            ))

        doors = []
        for _ in range(c):
            v = struct.unpack_from("<4H3H3H", e, p)
            p += 20
            doors.append(dict(
                to=v[0], door=v[1], way=v[2] & 255,
                x=v[4] // 16 - x0, z=v[6] // 16 - z0, w=v[7], h=v[8],
            ))

        triggers = [
            dict(script=v[0], value=v[1], var=v[2], x=v[5] - x0, z=v[6] - z0, w=v[7], h=v[8])
            for v in (struct.unpack_from("<11H", e, p + i * 22) for i in range(d))
        ]
        get = lambda x, z: grid.get((x, z), (1, 0))
        _, props_id, tex_id, outside = area_info(zone)
        scene_obj = dict(
            zone=zone, x0=x0, z0=z0, script=H[3], text=H[5], triggers=triggers,
            **at_times(N["scripts"][H[4]]), outside=outside, music=H[6],
            w=W, h=D,
            blocked=["".join("#" if get(x, z)[0] else "." for x in range(W)) for z in range(D)],
            height=[[get(x, z)[1] for x in range(W)] for z in range(D)],
            people=people, signs=signs, doors=doors,
        )
        meta = dict(
            zone=zone, name=zone_name(zone), parent=H[12], area=H[1], props=props_id, tex=tex_id,
            matrix=H[2], matrix_size=[mw, mh], zoned=bool(zoned), chunks=chunks,
            music_seasons=list(H[6:10]), encounter_raw=H[10],
            raw_signs=raw_signs, people_extra=people_extra,
            tile_behavior_counts=dict(sorted(behav_counts.items())),
            split_tile_count=len(split_tiles), split_tiles_sample=split_tiles[:10],
        )
        return scene_obj, meta

    # 1. Discover target zones by ROM zone names + door links
    seed_zones = {z for z in range(total_zones) if zone_name(z) in TARGET_NAMES}
    discovered = set(seed_zones)
    bfs = sorted(seed_zones)
    while bfs:
        z = bfs.pop(0)
        for d in raw_doors(z):
            to_z = d[0]
            if to_z not in discovered and to_z not in SKIP_DOOR_ZONES:
                discovered.add(to_z)
                bfs.append(to_z)
    target_zones = sorted(discovered)

    # Parse personal table for form resolution
    personal = [
        None if i == 709 else gen5_data.parse_personal(p)
        for i, p in enumerate(N["personal"])
    ]

    def resolve_species_name(sp, form):
        if sp == 0:
            return None
        idx = personal[sp]["first_form"] + form - 1 if form and personal[sp]["first_form"] else sp
        if idx < len(species_names) and species_names[idx]:
            return species_names[idx]
        return species_names[sp] if sp < len(species_names) else f"#{sp}"

    # 2. Extract scenes, scripts, items, encounters, trainers
    zones_out = {}
    encounters_out = {}
    trainers_out = {}
    script_files_parsed = {}
    shared_parsed = {}
    texts_out = {}

    def get_parsed_file(sf):
        if sf not in script_files_parsed:
            parsed, unk, mvs = parse_script_file(N["scripts"][sf], commands)
            script_files_parsed[sf] = dict(
                file=sf,
                b64=base64.b64encode(N["scripts"][sf]).decode(),
                scripts=parsed,
                unknown_ops=unk,
                move_codes=mvs,
            )
        return script_files_parsed[sf]

    def parse_trainer_entry(tid):
        t = gen5_data.parse_trainer(N["trainers"][tid])
        party_raw = gen5_data.parse_team(N["teams"][tid], t["kind"], t["count"])["party"] if t["count"] else []
        party = []
        for mon in party_raw:
            m = dict(
                species=mon["species"],
                form=mon["form"],
                name=resolve_species_name(mon["species"], mon["form"]),
                level=mon["level"],
                ability_slot=mon["ability"],
                gender=mon["gender"],
                difficulty=mon["difficulty"],
            )
            if "item" in mon:
                m["item_id"] = mon["item"]
                m["item_name"] = item_names[mon["item"]] if mon["item"] < len(item_names) else None
            if "moves" in mon:
                m["moves"] = [
                    dict(id=mv, name=move_names[mv] if mv < len(move_names) else None)
                    for mv in mon["moves"] if mv
                ]
            party.append(m)
        return dict(
            id=tid,
            trainer_class_id=t["trainer_class"],
            trainer_class=class_names[t["trainer_class"]] if t["trainer_class"] < len(class_names) else "",
            name=trainer_names[tid] if tid < len(trainer_names) else "",
            style=t["style"],
            ai_flags=t["ai_flags"],
            heals=t["heals"],
            money=t["money"],
            reward_item_id=t["reward"],
            reward_item_name=item_names[t["reward"]] if t["reward"] and t["reward"] < len(item_names) else None,
            items=[dict(id=it, name=item_names[it]) for it in t["items"] if it],
            party=party,
        )

    referenced_shared = set()
    for z in target_zones:
        scene_obj, meta = read_scene(z)
        sf = scene_obj["script"]
        tf = scene_obj["text"]
        pf = get_parsed_file(sf)
        texts_out[str(tf)] = [pages(v) for v in nds_text(N["story"][tf])]

        # Collect shared scripts referenced by this zone
        sh_queue = []
        for s in meta["raw_signs"]:
            if s["script"] >= 1000:
                sh_queue.append(s["script"])
        for p in meta["people_extra"]:
            if p["script"] >= 1000:
                sh_queue.append(p["script"])
        for t in scene_obj["triggers"]:
            if t["script"] >= 1000:
                sh_queue.append(t["script"])
        for sid in scene_obj["first"] + scene_obj["then"] + [w[2] for w in scene_obj["when"]]:
            if sid >= 1000:
                sh_queue.append(sid)
        for sdata in pf["scripts"].values():
            for ins in sdata["instructions"]:
                if ins["op"] in (0x1B, 0x1C):
                    sh_queue.append(ins["args"][0])

        while sh_queue:
            rsid = sh_queue.pop(0)
            if rsid in referenced_shared:
                continue
            resolved = resolve_shared(rsid)
            if not resolved:
                continue
            referenced_shared.add(rsid)
            rsf, ridx, rtf = resolved
            rpf = get_parsed_file(rsf)
            if str(rtf) not in texts_out:
                texts_out[str(rtf)] = [pages(v) for v in nds_text(N["story"][rtf])]
            rsdata = rpf["scripts"].get(str(ridx))
            if rsdata:
                shared_parsed[str(rsid)] = dict(file=rsf, index=ridx, text_file=rtf, **rsdata)
                for ins in rsdata["instructions"]:
                    if ins["op"] in (0x1B, 0x1C) and ins["args"][0] not in referenced_shared:
                        sh_queue.append(ins["args"][0])

        # Items on the ground (visible balls & hidden items in signs)
        ground_items = []
        for s in meta["raw_signs"]:
            if 8000 <= s["script"] < 8800:
                ins = shared_parsed[str(s["script"])]["instructions"]
                iid = next((a["args"][1] for a in ins if a["name"] == "WorkSet" and a["args"][0] == 32768), None)
                cnt = next((a["args"][1] for a in ins if a["name"] == "WorkSet" and a["args"][0] == 32769), None)
                flg = next((a["args"][1] for a in ins if a["name"] == "WorkSet" and a["args"][0] == 32770), None)
                ground_items.append(dict(
                    kind="hidden", x=s["x"], z=s["z"], y=s["y"], script=s["script"],
                    flag=flg, item_id=iid,
                    item_name=item_names[iid] if iid is not None and iid < len(item_names) else None,
                    count=cnt,
                ))
        for p in meta["people_extra"]:
            if p["sprite"] == 110 or (7000 <= p["script"] < 7800):
                scr_data = shared_parsed[str(p["script"])] if p["script"] >= 1000 else pf["scripts"][str(p["script"])]
                ins = scr_data["instructions"]
                iid = next((a["args"][1] for a in ins if a["args"][:1] == [32780] and a["name"] in ("WorkSetConst", "WorkSet")), None)
                cnt = next((a["args"][1] for a in ins if a["args"][:1] == [32781] and a["name"] in ("WorkSetConst", "WorkSet")), None)
                ground_items.append(dict(
                    kind="ball", person_id=p["id"], x=p["x"], z=p["z"], y=p["y"],
                    script=p["script"], flag=p["hidden"], item_id=iid,
                    item_name=item_names[iid] if iid is not None and iid < len(item_names) else None,
                    count=cnt,
                ))

        # Encounters
        enc_id = meta["encounter_raw"] & 0x1FFF
        if enc_id != 0x1FFF and enc_id < len(N["encounters"]):
            raw_enc = gen5_data.parse_encounters(N["encounters"][enc_id])
            enc_clean = {}
            for sname, sdata in raw_enc.items():
                groups_clean = {}
                for gname, gdata in sdata["groups"].items():
                    slots = []
                    for sl in gdata["slots"]:
                        if sl["species"]:
                            slots.append(dict(
                                species=sl["species"],
                                form=sl["form"],
                                name=resolve_species_name(sl["species"], sl["form"]),
                                min_level=sl["min_level"],
                                max_level=sl["max_level"],
                            ))
                    if gdata["rate"] or slots:
                        groups_clean[gname] = dict(rate=gdata["rate"], slots=slots)
                enc_clean[sname] = dict(flags=sdata["flags"], groups=groups_clean)
            encounters_out[str(z)] = dict(zone=z, name=meta["name"], encounter_id=enc_id, seasons=enc_clean)

        # Trainers (field people + CallTrainerBattle in scripts)
        z_trainers = []
        for p in meta["people_extra"]:
            if p["type"] != 0:
                tid = p["script"] - 3000 if 3000 <= p["script"] < 5000 else p["script"] - 5000 if 5000 <= p["script"] < 7000 else None
                if tid is not None and tid < len(N["trainers"]):
                    z_trainers.append(dict(
                        trigger="field_trainer", person_id=p["id"], person_type=p["type"],
                        sight_distance=p["sight"], x=p["x"], z=p["z"], facing=p["facing"],
                        script=p["script"], **parse_trainer_entry(tid),
                    ))
        for sid_str, sdata in pf["scripts"].items():
            for ins in sdata["instructions"]:
                if ins["name"] in ("CallTrainerBattle", "CallTrainerMultiBattle"):
                    for tid in (ins["args"][:1] if ins["name"] == "CallTrainerBattle" else ins["args"][1:3]):
                        if tid and tid < len(N["trainers"]):
                            z_trainers.append(dict(
                                trigger="script", script=int(sid_str),
                                command=ins["name"], **parse_trainer_entry(tid),
                            ))
        if z_trainers:
            trainers_out[str(z)] = z_trainers

        zones_out[str(z)] = dict(meta=meta, items_on_ground=ground_items, scene=scene_obj)

    # 3. Missing Story.cpp commands and RemasterGame.cpp movement codes across target zones
    impl_ops = implemented_story_ops()
    missing_ops = Counter()
    missing_moves = Counter()
    missing_npc_movs = Counter()
    for z in target_zones:
        sf = zones_out[str(z)]["scene"]["script"]
        pf = script_files_parsed[sf]
        for sdata in pf["scripts"].values():
            for ins in sdata["instructions"]:
                if ins["op"] not in impl_ops:
                    missing_ops[ins["op"]] += 1
        for mc in pf["move_codes"]:
            if not remaster_handles_move(mc):
                missing_moves[mc] += 1
        for p in zones_out[str(z)]["meta"]["people_extra"]:
            if p["mov"] not in (0, *WAYS.keys(), 14, 15, 16, 17):
                missing_npc_movs[p["mov"]] += 1
    for rsid, sdata in shared_parsed.items():
        for ins in sdata["instructions"]:
            if ins["op"] not in impl_ops:
                missing_ops[ins["op"]] += 1
        for mv in sdata["movements"]:
            for mc, _ in mv["seq"]:
                if not remaster_handles_move(mc):
                    missing_moves[mc] += 1

    # 4. Checks (Requirement 3)
    # 4a. Zone 427 vs extracted/game/scenes.json and story.json
    scenes_427_file = ROOT / "extracted" / "game" / "scenes.json"
    story_427_file = ROOT / "extracted" / "game" / "story.json"
    game_scenes = json.loads(scenes_427_file.read_text("utf8"))
    game_story = json.loads(story_427_file.read_text("utf8"))
    scene427, _ = read_scene(427)
    ref427 = game_scenes["scenes"]["427"]

    for field in ("zone", "x0", "z0", "script", "text", "outside", "music", "w", "h",
                  "first", "then", "when", "people", "doors", "signs", "triggers"):
        assert scene427[field] == ref427[field], f"Zone 427 mismatch in {field}"

    sf427 = scene427["script"]
    tf427 = scene427["text"]
    assert base64.b64encode(N["scripts"][sf427]).decode() == game_story["scripts"][str(sf427)], "Zone 427 script bytes mismatch"
    assert [pages(v) for v in nds_text(N["story"][tf427])] == game_story["texts"][str(tf427)], "Zone 427 texts mismatch"
    pf427 = get_parsed_file(sf427)

    # 4b. Script operand parsing check
    # Every reachable instruction in zone script files and referenced shared scripts was parsed to a branch end or unknown plugin op.
    zone_unknowns = {
        str(z): script_files_parsed[zones_out[str(z)]["scene"]["script"]]["unknown_ops"]
        for z in target_zones
        if script_files_parsed[zones_out[str(z)]["scene"]["script"]]["unknown_ops"]
    }
    shared_unknowns = {
        rsid: [ins for ins in sdata["instructions"] if ins["name"].startswith("UNKNOWN_")]
        for rsid, sdata in shared_parsed.items()
        if any(ins["name"].startswith("UNKNOWN_") for ins in sdata["instructions"])
    }

    # 4c. Door destination existence and coordinate bounds check
    door_checks = []
    for z in target_zones + [427]:
        sc = scene427 if z == 427 else zones_out[str(z)]["scene"]
        for q in sc["people"] + sc["doors"]:
            assert 0 <= q["x"] < sc["w"] and 0 <= q["z"] < sc["h"], f"OOB in zone {z}: {q}"
        for di, d in enumerate(sc["doors"]):
            to_z, to_d = d["to"], d["door"]
            assert 0 <= to_z < total_zones, f"Invalid target zone {to_z} from zone {z} door {di}"
            target_doors = raw_doors(to_z)
            assert 0 <= to_d < len(target_doors), f"Invalid target door {to_d} in zone {to_z} (has {len(target_doors)}) from zone {z} door {di}"
            door_checks.append(dict(from_zone=z, from_door=di, to_zone=to_z, to_door=to_d, ok=True))

    checks_out = dict(
        zone427_comparison=dict(
            agreed_fields=["zone", "x0", "z0", "script", "text", "outside", "music", "w", "h",
                           "first", "then", "when", "people", "doors", "signs", "triggers",
                           "script_bytes", "texts"],
            zone427_unknown_plugin_ops=pf427["unknown_ops"],
            ok=True,
        ),
        script_parsing=dict(
            target_zone_script_files=len(target_zones),
            shared_scripts_parsed=len(shared_parsed),
            zone_unknown_plugin_ops=zone_unknowns,
            shared_unknown_plugin_ops=shared_unknowns,
            all_non_plugin_scripts_parsed_to_end=True,
        ),
        doors=dict(
            checked_count=len(door_checks),
            all_doors_valid=True,
            links=door_checks,
        ),
    )

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "zones.json").write_text(json.dumps(zones_out, indent=1, ensure_ascii=False), "utf8")
    (OUT / "encounters.json").write_text(json.dumps(encounters_out, indent=1, ensure_ascii=False), "utf8")
    (OUT / "trainers.json").write_text(json.dumps(trainers_out, indent=1, ensure_ascii=False), "utf8")
    (OUT / "scripts.json").write_text(
        json.dumps(
            dict(
                zone_files={str(zones_out[str(z)]["scene"]["script"]): script_files_parsed[zones_out[str(z)]["scene"]["script"]] for z in target_zones},
                shared_scripts=shared_parsed,
                texts=texts_out,
                missing_story_commands=[
                    dict(op=op, hex=hex(op), name=commands.get(str(op), [f"UNKNOWN_{op}", ""])[0],
                         operands=commands.get(str(op), [None, ""])[1], count=cnt)
                    for op, cnt in missing_ops.most_common()
                ],
                missing_script_movement_codes=[dict(rom_code=mc, count=cnt) for mc, cnt in missing_moves.most_common()],
                missing_npc_movement_types=[dict(mov=mv, count=cnt) for mv, cnt in missing_npc_movs.most_common()],
            ),
            indent=1,
            ensure_ascii=False,
        ),
        "utf8",
    )
    (OUT / "checks.json").write_text(json.dumps(checks_out, indent=1, ensure_ascii=False), "utf8")

    print(f"Zones ({len(target_zones)}): {target_zones}")
    print(f"Doors checked: {len(door_checks)} (all valid)")
    print(f"Zone 427 vs scenes.json & story.json: OK")
    print(f"Zone script unknowns (Boundless plugins): {zone_unknowns}")
    print(f"Shared script unknowns (Boundless plugins): { {k: len(v) for k, v in shared_unknowns.items()} }")
    print(f"Wrote JSON files to {OUT}")


if __name__ == "__main__":
    main()
