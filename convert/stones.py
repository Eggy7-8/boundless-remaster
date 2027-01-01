"""The floating stones of Chargestone Cave, from overlay 107 and the tiles -> extracted/game/stones.json, zone -> {stones: [[x, z]], crystals: [[x, z]]}, with the narrow beams of raised walkways, zone -> {beams: [[x, z]]}, and the stones' model -> extracted/meshes/stone.glb.
python convert/stones.py <rom>      after aspertia.py, before the import"""
import json, struct
import aspertia as A
from nds import overlays

CODE, TABLE, CRYSTAL = 0x21EEC80, 0x21EF358, 0x10032      # where overlay 107 and its table lie in memory; a solid electric crystal
BEAM, WALKWAYS = 190, [337]      # Route 7
MODEL = 78      # of the field's effects: the one the overlay lets float. d6stone01-05 among the cave's props are never placed

def tiles(zone, kind, mask):
    """Where a zone has this kind of tile, on any floor; from the zone's own corner."""
    zoned, w, h = struct.unpack_from('<IHH', m := A.N['matrix'][A.header(zone)[2]]); cells = struct.unpack_from('<%dI' % (w*h), m, 8); owner = struct.unpack_from('<%dI' % (w*h), m, 8 + 4*w*h) if zoned else [zone]*(w*h)
    mine = [i for i in range(w*h) if owner[i] == zone and cells[i] != 0xFFFFFFFF]; x0, z0 = min(i % w for i in mine), min(i//w for i in mine); out = set()
    for i in mine:
        for ground in A.sections(A.N['land'][cells[i]])[1:-1]:
            n, k = struct.unpack_from('<HH', ground); out |= {((i % w - x0)*32 + t % n, (i//w - z0)*32 + t//n) for t in range(n*k) if A.U32(ground, 8 + t*8) & mask == kind}
    return sorted(out)

if __name__ == '__main__':
    code = list(overlays(A.rom))[107]; found = {}
    for i in range(3):
        zone, n, at = struct.unpack_from('<3I', code, TABLE - CODE + i*12)
        found[zone] = dict(stones=[[x, z] for x, _, z in struct.iter_unpack('<3i', code[at - CODE:at - CODE + n*12])], crystals=tiles(zone, CRYSTAL, 0x1FFFF))
    assert {z: len(v['stones']) for z, v in found.items()} == {195: 12, 196: 5, 197: 3} and (11, 39) in found[195]['crystals']
    for zone in WALKWAYS: found[zone] = dict(beams=tiles(zone, BEAM, 0xFFFF)); assert found[zone]['beams']
    (A.OUT/'game'/'stones.json').write_text(json.dumps(found, separators=(',', ':')), 'utf8')
    A.save_model('stone', A.N['effects'][MODEL], False)
    path = A.OUT/'materials.json'; path.write_text(json.dumps({**json.loads(path.read_text()), **A.materials}, indent=1))
    print({z: [len(q) for q in v.values()] for z, v in found.items()}, list(A.materials))
