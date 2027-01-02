"""Rules for Lacunosa Town (map83): a town of pale stone on three levels, walls with a coping, blue rails, a street of big cobbles."""
from terrain import *
from land_relief import *
from land_build import solids
from land_things import manhole
from land_bridge import flights, skirt
from land_mistralton import only
HERE = ('map83',); WALL = tinted('lacu_block', 'b6b4a8'); COPE = tinted('plaster', 'cfcfbc'); SHADE = tinted('plaster', '7e8070')
def walls(land, slot, F):
    """Plain walls of big blocks; the undersides of the arch are smooth and dark."""
    side = [f for f in F if abs(f.n.z) < .6]; land.faces(side, WALL); land.faces([f for f in F if f not in side], SHADE); skirt(land, F, SHADE)
def coping(land, slot, F):
    """The parapets' tops and the kerbs: by measure, the light band highest."""
    relief(land, slot, F, depth=.035, merge=6, calm=.12, thick=.05); skirt(land, F, SHADE)
def rails(land, slot, F):
    """Stone bars below, a dark blue handrail above."""
    def pick(c, x, y, f): r, g, b = (int(c[i:i + 2], 16) for i in (0, 2, 4)); return tinted('metal_painted', '3c5676') if b > r + 12 else tinted('metal_painted', '5c6c84') if max(r, g, b) < 70 else tinted('plaster', 'c2c2ae')
    solids(pick=pick, bevel=.02)(land, slot, F)
def lane(land, slot, F):
    """Route 12's way: short, light grass; the meadow hangs over its border. The border's own faces (michi03a) belong to it too: another file's rule is asked for them first, so the lane lies just above."""
    side = [f for s, G in land.S.items() if key(s) == 'michi03a' for f in G]; land.faces(F + side, 'grass_path', up=.012)
    for a, b, out in edges(side): lip(land, a + V((0, 0, .03)), b + V((0, 0, .03)), out, .03, .05, .16, 'grass__c8dcc0')
def downs(land, slot, F):
    """The low hills: their slopes darker than what lies, the turf of the upper edge hangs over."""
    slope = [f for f in F if f.n.z < .9]; land.faces(slope, 'grass__a4c4a0'); land.faces([f for f in F if f.n.z >= .9], 'grass')
    for a, b, out in edges(slope):
        if abs(a.z - b.z) < .05: o = V((out.x, out.y, 0)).normalized(); lip(land, a, b, o, .16, .06, .12)
WAY = ('map81', 'map82', 'map193')
RULES = [
    (r'michi03b', only(WAY, lane)), (r'yamagrs01', only(WAY, downs)),
    (r'tg_02', ground('lacu_slab')), (r'tg_michi02b', ground('lacu_cobble')), (r'tg_michi02a', kerb('lacu_cobble', tinted('plaster', '8a9292'), .14, .03)), (r'tg_saido', walls), (r'sio_fe02_r', only(HERE, coping)), (r'tg_kabe3', reliefs(depth=.10, merge=7)),
    (r'tg_mizo', reliefs(depth=.03, merge=6, thick=.03)), (r'tg_stair', flights(tinted('plaster', '8f8f7e'), tinted('plaster', 'c8c8b4'))), (r'tg_tesu2', rails), (r'kn_c_yuka4', manhole)]
