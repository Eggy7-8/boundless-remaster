"""Village Bridge and Route 11: the pairs of small houses on the bridge (o15_243), its lamps with two lanterns (o15_286 four, o15_303 one), and the copies of things made elsewhere (SAME).
  convert/blend.sh art/models/village_bridge.py [names]      without names: everything and the copies"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from drift_parts import *
import undella
SAME = {'o15_1': 'o52_1', 'o15_152': 'o52_152', 'o15_155': 'o55_155', 'o15_156': 'o52_156', 'o15_260': 'o52_260',
        'o13_1': 'o52_1', 'o13_112': 'o5_112', 'o13_134': 'o5_134', 'o13_153': 'o52_153', 'o13_154': 'o9_154', 'o13_258': 'o9_258', 'o13_54': 'o53_54', 'o13_55': 'o53_55'}
CREAM, MORTAR, FRAME, DARK = [stone(c) for c in ('d8d0a8', 'ccc298', 'e0d8b6', 'c2b68e')], 'brick__c8b894', wood('5a4426'), wood('3a2c1a')
SHINGLE, EDGE, SIDE = [wood(c) for c in ('8a5420', '7a4618', '9a6228', '84501e')], wood('94601f'), [wood(c) for c in ('8c5a28', '7e4e22', '96622e')]
def small_house(m, o, door):
    """o: where its middle lies towards the south. Walls 3.92 wide, 3 deep, the front at o - 2; the roof has a flat middle with slats and a chequer of shingles and pale slabs."""
    f, b = o - 2.0, o + 1.0; W = 1.96; top = lambda x: 2.62 if abs(x) > W else 3.62 - max(0, abs(x) - .62)*.746
    gable = [(-W, 2.55), (W, 2.55), (W, top(W - .01)), (.62, 3.6), (-.62, 3.6), (-W, top(W - .01))]
    first = len(m.bm.verts)
    if door:
        for s in (-1, 1): m.box((min(s*.57, s*W), f, .1), (max(s*.57, s*W), b, 2.56), MORTAR, 0)
        m.box((-.58, f, 2.06), (.58, b, 2.56), MORTAR, 0)
    else: m.box((-W, f, .1), (W, b, 2.56), MORTAR, 0)
    m.prism(gable, f, b, MORTAR, 0); m.bent.update((i, (None, (1, 1, 1))) for i in range(first, len(m.bm.verts)))      # big faces: shade in their few corners would spread over all of them
    if door: portal(m, 0, f, 1.14, .25, 2.02, FRAME, .5, .13)
    X = (-1.515, 1.485) if door else (-.97, .97); holes = [hole(x, .96, .79, .80) for x in X] + ([(-.72, 0, .72, 2.18)] if door else [])
    blocks(m, -W + .02, W - .02, .36, 3.6, f, CREAM, holes, (.50, .27), .035, .03, seed=3 + door, odd=.06, shape=lambda x, z: z < top(x) - .03); m.box((-W - .05, f - .06, .1), (W + .05 if not door else -.71, b + .05, .38), stone('6e6456'), .03)
    if door: m.box((.71, f - .06, .1), (W + .05, b + .05, .38), stone('6e6456'), .03)
    for x in X: m.window(x, .98, .70, .72, f - .03, frame=FRAME, glass=pane('c4c8ea'), bars=(2, 2), edge=.075, sill=True)
    for s in (-1, 1):      # the sides: boards between corner posts
        T, L = edge_of((W, f), (W, b)) if s > 0 else edge_of((-W, b), (-W, f)); house_parts.boards(m, .16, L - .16, .38, 2.6, 0, SIDE, high=.24, out=.03, M=T, seed=5)
        for y in (f - .03, b - .17): m.box((min(s*(W - .14), s*(W + .05)), y, .1), (max(s*(W - .14), s*(W + .05)), y + .2, 2.7), DARK, .02)
    y0, y1 = f - .2, b + .2; e, E, r, R = 2.47, 2.90, .69, 3.98      # the roof: eaves, ridge
    for s in (-1, 1):
        P = [(s*e, E - .42), (s*e, E - .04), (s*r, R - .04), (s*r, R - .46)]; m.prism(P, y0 + .05, y1 - .05, wood('4a3418'), .02)
        for k in range(3):
            a, c = y0 + .07 + (y1 - y0 - .14)*k/3, y0 + .07 + (y1 - y0 - .14)*(k + 1)/3; Q = [(s*e, c, E), (s*e, a, E), (s*r, a, R), (s*r, c, R)] if s < 0 else [(s*e, a, E), (s*e, c, E), (s*r, c, R), (s*r, a, R)]
            pale = (k % 2 == 0) == (s < 0); tiles(m, *Q, CREAM if pale else SHINGLE, (.26, .22) if pale else (.34, .30), .05, seed=k + 7*s)
        for y in (y0, y1 - .1): m.prism([(s*(e + .02), E - .46), (s*(e + .02), E + .05), (s*r, R + .05), (s*r, R - .46)], y, y + .1, wood('6e4216'), .02)
    for y in (y0, y1 - .1): m.box((-r, y, R - .46), (r, y + .1, R + .05), wood('6e4216'), .02)
    m.box((-r, y0 + .05, R - .46), (r, y1 - .05, R - .03), wood('5c3a16'), 0)
    for s in (-1, 1): m.box((s*r - .07, y0, R - .05), (s*r + .07, y1, R + .07), EDGE, .02, turn=True)
    for y in (y0 + .02, y1 - .14): m.box((-r, y, R - .04), (r, y + .12, R + .06), EDGE, .02)
    n = 11
    for i in range(n): y = y0 + .2 + (y1 - y0 - .4)*i/n; m.box((-r + .07, y + .03, R - .05), (r - .07, y + (y1 - y0 - .4)/n - .05, R + .03), SHINGLE[i % 2*2], .018)
def houses(m): small_house(m, 0, True); small_house(m, -14, False)
IRON, IRON2 = metal('3c3c38'), metal('55544c')
def lamp(m, x, y):
    """One post, two lanterns at different heights. Only the glass shines, and only in the evening (window)."""
    M = put(x, y); m.box((-.75, -.75, .05), (.75, .75, .24), stone('b8b494'), .03, M=M); m.box((-.56, -.56, .2), (.56, .56, .33), stone('948c72'), .03, M=M); hull(m, [(a*.26, b*.26, .3) for a in (-1, 1) for b in (-1, 1)] + [(a*.14, b*.14, 1.5) for a in (-1, 1) for b in (-1, 1)], IRON, .02, M=M)
    m.box((-.32, -.32, .3), (.32, .32, .46), IRON2, .02, M=M); m.box((-.18, -.18, 1.46), (.18, .18, 1.58), IRON2, .02, M=M); m.cyl((0, 0, 1.5), (0, 0, 2.9), .07, IRON, 8, .01, M=M); m.box((-.11, -.11, 2.1), (.11, .11, 2.18), IRON2, .015, M=M)
    for x0, z in ((-.5, 3.36), (.5, 4.44)):
        s = 1 if x0 > 0 else -1; m.tube([(0, 0, 2.88), (s*.36, 0, 2.88), (s*.47, 0, 2.94), (x0, 0, 3.06), (x0, 0, z + .06)], .06, IRON, 8, M=M, smooth=False); q = lambda r, h: [(x0 + a*r, b*r, h) for a in (-1, 1) for b in (-1, 1)]
        hull(m, q(.22, z) + q(.36, z + .07) + q(.36, z + .17) + q(.28, z + .24), IRON, .015, M=M); hull(m, q(.24, z + .24) + q(.29, z + .98), 'window__ffeec0', 0, M=M)
        for a in (-1, 1):
            for b in (-1, 1): beam_(m, (x0 + a*.27, b*.27, z + .2), (x0 + a*.32, b*.32, z + 1.0), .05, IRON, M)
        hull(m, q(.44, z + .98) + q(.44, z + 1.06) + q(.27, z + 1.34) + q(.27, z + 1.38), IRON2, .02, M=M); m.box((x0 - .10, -.10, z + 1.36), (x0 + .10, .10, z + 1.49), IRON, .02, M=M)
def beam_(m, a, b, t, mat, M): a, b = V(a), V(b); d = b - a; m.box((-t/2, -t/2, 0), (t/2, t/2, d.length), mat, .008, M=M @ Matrix.Translation(a) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4())
import house_parts
def lamps4(m): [lamp(m, x, y) for x in (0, 15) for y in (0, -7)]
THINGS = dict(o15_243=houses, o15_286=lamps4, o15_303=lambda m: lamp(m, 0, 0))
if __name__ == '__main__':
    if '--' not in sys.argv or not sys.argv[sys.argv.index('--') + 1:]: undella.SAME = SAME; undella.same(); print(len(SAME), 'copies')
    run(THINGS)
