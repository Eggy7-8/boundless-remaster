"""Where one way goes over another (Virbank's pipes and bridges): the second floor of the ROM's pieces of map -> extracted/game/over.json, zone -> [[x, z, tile, height]].
python convert/overpass.py <rom>      after aspertia.py"""
import json, struct, sys
import aspertia as A, dragons

def over(zone):
    H = A.header(zone); m = A.N['matrix'][H[2]]; zoned, mw, mh = struct.unpack_from('<IHH', m); cells = struct.unpack_from('<%dI' % (mw*mh), m, 8)
    owner = struct.unpack_from('<%dI' % (mw*mh), m, 8 + 4*mw*mh) if zoned else [zone]*(mw*mh); mine = [i for i in range(mw*mh) if owner[i] == zone and cells[i] != 0xFFFFFFFF]
    x0, z0 = min(i % mw for i in mine), min(i//mw for i in mine); out = []
    for i in mine:
        _, *floors, _ = A.sections(A.N['land'][cells[i]])
        if len(floors) < 2: continue
        w, _, low = A.tiles_of(floors[0]); _, _, high = A.tiles_of(floors[1])
        out += [[(i % mw - x0)*32 + k % w, (i//mw - z0)*32 + k//w, *b] for k, (a, b) in enumerate(zip(low, high)) if b[0] not in '#P' and abs(a[1] - b[1]) > .6]      # at one height it is no second floor: the way out of Virbank Complex
    if zone == 255: out = [[x, z, '.', y] for (x, z), (y, free) in sorted(A.castelia.Rails(A.rom, zone).high.items()) if free]      # Village Bridge
    if zone == 121: out = dragons.floors(A.rom)      # Opelucid's Gym: the stair to the dragon and the floors of its upper levels
    return out

if __name__ == '__main__':
    scenes = json.loads((A.OUT/'game'/'scenes.json').read_text('utf8'))['scenes']
    found = {z: o for z in scenes if int(z) != A.castelia.GYM and (o := over(int(z)))}      # Burgh's Gym has its own two floors, in castelia.py
    (A.OUT/'game'/'over.json').write_text(json.dumps(found, separators=(',', ':')), 'utf8'); print({z: len(o) for z, o in found.items()})
