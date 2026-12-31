"""Rules for small towns: Aspertia, Floccesy, the school yard, Virbank's docks."""
from terrain import *
from land_relief import *
def stone_post(land, slot, F):
    for g, lo, hi in groups(F, .05):
        c = (lo + hi)/2; m = land.m; w = 'plaster__d8d8d4'; at = lambda r, a, b: ((c.x - r, c.y - r, a), (c.x + r, c.y + r, b)); m.box(*at(.155, lo.z, lo.z + .12), w, .02); m.box(*at(.12, lo.z + .1, hi.z - .22), w, .02); m.box(*at(.155, hi.z - .24, hi.z - .15), w, .02); m.lathe([(.20, hi.z - .15 - lo.z), (0, hi.z - lo.z)], (c.x, c.y, lo.z), w, 4, start=45, smooth=False)
RULES = [
    (r'C12_tile\w*', lambda l, s, F: l.faces(F, painted(s), True) if painted(s) else relief(l, s, F, depth=.014, merge=6)), (r'C12_ight|out36_ight', copies('hd_lamp', .3)), (r'C12_saku02', stone_post), (r'c12_post01', copies('hd_post')), (r'c12_step|c13kaidan', steps()),
    (r'out_65_saku', fence('metal_painted__b8d0d0', 'metal_painted__f0f8f8', every=1.0, post=.14, rails=((.97, .13), (.08, .07)), fill='bars', gap=.2, bar=.05)), (r'out65_zimen1', ground(tinted('dirt_path', 'cda366'))), (r'out65_zimen2', ground(tinted('dirt_path', 'ba9167'))), (r'out_65_sen2?', ground('flat__f0e6d4', up=.006)), (r'out65_pl_2', reliefs(mat=tinted('planks', '7a5030'))),
    (r'ont_65_yane', ground(tinted('roof_tiles', 'd85a20'))), (r'c13_gawa01', kerb(tinted('plaster', 'aba79e'), 'plaster__b8b4a8')), (r'c13michi2b', ground('michi02b__a0a0a0')), (r'c13_saku01', fence('metal_painted__6a5a50', 'metal_painted__9a8470', every=1.5, post=.10, rails=((.97, .08), (.5, .05)))), (r'10_soil_a', drop), (r'10_soil', ground(tinted('dirt_path', '765f44'))),
    (r't02_ki_sita', reliefs(depth=.04, merge=12))]
