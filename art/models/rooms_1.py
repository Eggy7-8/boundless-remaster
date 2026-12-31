"""Things of the Pokemon Center: convert/blend.sh art/models/rooms_1.py [names]"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from room_parts import *
f = lambda c: 'flat__' + c
WHITE, LILAC, GREY, MID, DARK, NAVY, NAVY2, RED, RED2, YELLOW = f('e9e9f0'), f('d0d1de'), f('a2a3b0'), f('7c7e8a'), f('454752'), f('34405c'), f('46567a'), f('c9432e'), f('d9543a'), f('eccb62')

def computer(m):
    slab(m, rounded(rect(-.34, -.29, .34, .36), .08), .02, .09, NAVY, .02); m.cyl((0, .10, .06), (0, .10, .5), .13, NAVY2, 14); m.lathe([(.20, 0), (.20, .03), (.13, .08)], (0, .10, .08), NAVY, 16)
    side = [(-.24, .46), (.40, .46), (.44, .62), (.44, 2.02), (.02, 2.02), (-.02, 1.16), (-.27, .90), (-.27, .56)]; m.prism(side, -.44, .44, WHITE, .035, axis='x'); m.prism([(-.29, .44), (.41, .44), (.43, .56), (-.31, .56)], -.47, .47, DARK, .03, axis='x')
    m.prism([(-.05, 1.95), (.47, 1.95), (.47, 2.12), (.36, 2.24), (.04, 2.24), (-.08, 2.10)], -.50, .50, NAVY2, .04, axis='x'); m.box((-.46, -.055, 1.93), (.46, .1, 1.975), GREY, .012)
    lean = Matrix.Translation((0, -.005, 1.56)) @ Matrix.Rotation(math.radians(-2.7), 4, 'X')      # the screen, set into a dark frame
    m.box((-.37, -.045, -.335), (.37, .03, .335), f('262a38'), .035, M=lean); m.box((-.30, -.052, -.265), (.30, 0, .265), f('2c6f86'), .01, M=lean); m.box((-.27, -.056, .13), (.27, 0, .235), f('6cc4d8'), .004, M=lean)
    for i in range(3): m.box((-.24, -.056, -.03 - i*.085), (.24 - .09*i, 0, .02 - i*.085), f('4c9fb4'), .004, M=lean)
    desk = Matrix.Translation((0, -.145, 1.03)) @ Matrix.Rotation(math.radians(46), 4, 'X'); m.box((-.37, -.17, -.02), (.37, .15, .014), f('383a4a'), .02, M=desk)      # the slope with keys
    for i in range(3): m.box((-.31 + i*.12, -.10, .0), (-.22 + i*.12, -.01, .04), f('4cb4dc'), .012, M=desk)
    m.cyl((.19, -.05, 0), (.19, -.05, .045), .075, f('d850a8'), 18, .012, M=desk); m.box((-.31, .05, .0), (.05, .09, .024), GREY, .006, M=desk); m.box((-.30, -.30, .64), (.30, -.25, .84), LILAC, .02); m.box((-.16, -.31, .71), (.16, -.26, .745), DARK, .008)
    for s in (-1, 1): m.cyl((s*.42, .22, 1.52), (s*.60, .22, 1.52), .26, LILAC, 20, .03, r2=.20); m.cyl((s*.58, .22, 1.52), (s*.625, .22, 1.52), .13, GREY, 18, .015)
def bottle(m, x, y, z, c, cap, M=None): m.lathe([(.035, 0), (.05, .01), (.05, .10), (.03, .13), (.022, .15)], (x, y, z), f(c), 10, M=M); m.lathe([(.028, .145), (.028, .185), (0, .19)], (x, y, z), f(cap), 8, M=M)
def pokeball(m, x, y, z, r=.055, top='d2452f', M=None):
    k = dict(M=M); h = [(r*math.cos(t), r + r*math.sin(t)) for t in (math.radians(a) for a in range(-90, 91, 15))]; m.lathe(h[:7], (x, y, z), f('ececf0'), 14, **k); m.lathe(h[6:], (x, y, z), f(top), 14, **k); m.lathe([(r*.98, r*.90), (r*1.03, r*.92), (r*1.03, r*1.08), (r*.98, r*1.10)], (x, y, z), f('34363e'), 14, **k); m.cyl((x, y - r*.9, z + r), (x, y - r*1.12, z + r), r*.26, f('f2f2f4'), 10, .003, **k)
def shop_shelf(m):
    x0, x1 = -.62, .88; m.box((x0 - .02, -.14, 0), (x1 + .02, .5, .14), f('3f6472'), .025)
    for x in (x0, x1 - .06): m.prism([(-.12, .12), (.48, .12), (.48, .98), (.10, .98), (-.12, .74)], x, x + .06, WHITE, .018, axis='x')
    m.box((x0, .42, .1), (x1, .48, .98), LILAC, .01); m.box((x0, .06, .90), (x1, .49, 1.0), WHITE, .03); m.box((x0 + .06, -.10, .12), (x1 - .06, .44, .19), GREY, .012); m.box((x0 + .06, .0, .52), (x1 - .06, .44, .56), GREY, .012); m.box((x0 + .06, -.012, .51), (x1 - .06, .004, .58), f('dfe3ea'), .006)
    m.prism([(.05, .80), (.10, .80), (.10, .97), (.085, .97)], x0 + .03, x1 - .03, WHITE, .008, axis='x')
    for i, c in enumerate(('4cb0d8', 'ecd060', '4cb0d8')): m.box((x0 + .12 + i*.46, .055, .83), (x0 + .44 + i*.46, .10, .925), f(c), .008)
    r = random.Random(2)
    for i in range(10): bottle(m, x0 + .15 + i*.135, .10 + .01*(i % 2), .19, ('8c6cc0', 'd86c50', '4c9cd0')[i//4 % 3], 'e8e8ec'); bottle(m, x0 + .15 + i*.135, .27, .19, ('8c6cc0', 'd86c50', '4c9cd0')[i//4 % 3], 'e8e8ec')
    for i in range(9): pokeball(m, x0 + .17 + i*.147, .11, .56, .058, ('d2452f', 'd2452f', 'd2452f', '3a78c0', '3a78c0', '3a78c0', '4a4c58', '4a4c58', '4a4c58')[i]); pokeball(m, x0 + .17 + i*.147, .25, .56, .058, ('d2452f', 'd2452f', 'd2452f', '3a78c0', '3a78c0', '3a78c0', '4a4c58', '4a4c58', '4a4c58')[i])
def hexagon(rx, ry, flat=.5): return [(-rx, 0), (-rx*flat, -ry), (rx*flat, -ry), (rx, 0), (rx*flat, ry), (-rx*flat, ry)]
def healer(m):
    """The healing machine: a six-sided tub with a shining plate for the balls, and the monitor at its back."""
    def ring(rows, mat, soft=0):
        bm = bmesh.new(); W = [[bm.verts.new((x, y, z)) for x, y in rounded(hexagon(rx, ry), .10, 3)] for rx, ry, z in rows]; n = len(W[0])
        for a, b in zip(W, W[1:]):
            for i in range(n): bm.faces.new((a[i-1], a[i], b[i], b[i-1]))
        bm.faces.new(W[0][::-1]); bm.faces.new(W[-1]); m.add(bm, mat, .02 if soft else 0)
    b = f('9a9ca8'); b2 = f('b6b8c2'); d = f('5a5c68')
    ring([(.96, .82, .10), (.96, .82, .22)], DARK, 1); ring([(.90, .76, .2), (1.02, .88, .50), (1.27, 1.12, .82), (1.31, 1.16, .90)], b, 0); ring([(1.31, 1.16, .88), (1.31, 1.16, 1.02), (1.27, 1.12, 1.08), (1.08, .93, 1.08), (1.02, .87, 1.0), (.86, .72, .93)], b2)
    H = lambda k, z0, z1, c: slab(m, rounded(hexagon(k, k*.87), .05, 3), z0, z1, c, .012); H(.84, .90, .945, d); H(.72, .92, .962, f('2f9a68')); H(.52, .94, .974, f('44c47e')); H(.24, .95, .986, f('86e8c0'))
    for i in range(6):      # a dish for every ball
        a = math.radians(30 + 60*i); x, y = .60*math.cos(a), .52*math.sin(a); m.lathe([(.105, 0), (.105, .02), (.08, .03), (.06, .012), (0, .008)], (x, y, .958), f('d4d8de'), 18)
    front = Matrix.Translation((0, -1.05, .84)) @ Matrix.Rotation(math.radians(-52), 4, 'X') @ Matrix.Translation((0, 0, 0))
    m.box((-.52, -1.20, .86), (.52, -1.05, 1.00), b, .03)
    for i, c in enumerate(('d85a78', '4cb0dc', '4cb0dc', '4cb0dc')): m.box((-.40 + i*.21, -1.225, .895), (-.25 + i*.21, -1.18, .965), f(c), .014)
    m.box((-.42, -.86, .24), (.42, -.78, .56), f('84868f'), .03); m.box((-.32, -.885, .30), (.32, -.80, .48), DARK, .015)
    for i in range(4): m.box((-.28, -.90, .325 + i*.038), (.28, -.86, .345 + i*.038), MID, .004)
    m.box((-.46, .84, .85), (.46, 1.10, 1.76), b, .05); m.box((-.30, .80, 1.05), (.30, .9, 1.62), MID, .02)
    P = [(-.92, 1.90), (-.74, 1.70), (.74, 1.70), (.92, 1.90), (.92, 2.46), (.72, 2.68), (-.72, 2.68), (-.92, 2.46)]; m.prism(P, .80, 1.12, b2, .05); m.prism(P, .92, 1.16, b, .03); Q = [(x*.80, (z - 2.19)*.70 + 2.19) for x, z in P]; m.prism(Q, .775, .85, DARK, .015); m.prism([(x*.92, (z - 2.19)*.86 + 2.19) for x, z in Q], .765, .80, f('2f7a86'), .008)
    m.tube([(-.60, .755, 2.15), (-.34, .755, 2.15), (-.26, .755, 2.32), (-.14, .755, 1.98), (-.04, .755, 2.24), (.03, .755, 2.15), (.58, .755, 2.15)], .016, f('8ce8d0'), 6)
    for s in (-1, 1): m.tube([(s*.62, .95, 1.74), (s*.80, .86, 1.45), (s*.96, .70, 1.10)], .045, DARK, 10)
def chair(m):
    m.box((-.31, -.30, .04), (.31, .30, .13), DARK, .03); m.cyl((0, 0, .1), (0, 0, .30), .10, MID, 14); cushion(m, (-.37, -.37, .28), (.37, .34, .50), RED, .07); cushion(m, (-.31, -.32, .44), (.31, .24, .54), RED2, .045)
    m.prism([(.22, .34), (.37, .30), (.46, .76), (.42, .86), (.32, .86), (.24, .52)], -.36, .36, RED, .06, axis='x', segments=3)
def table(m):
    O = lambda w, l: rounded(rect(-w, -l, w, l), [w*.85]*4, 10); slab(m, O(.36, .72), .02, .16, DARK, .02); slab(m, O(.28, .62), .14, .64, MID, .01); slab(m, O(.50, .88), .62, .80, WHITE, .04); slab(m, O(.42, .80), .78, .812, f('c4c8d2'), .008)
    m.lathe([(.05, 0), (.055, .09), (.045, .09), (.04, .02), (0, .02)], (.14, .42, .812), f('f0ece0'), 14); m.box((-.24, -.42, .812), (.02, -.08, .835), f('4c88b8'), .006); m.box((-.22, -.36, .83), (.05, -.06, .852), f('e0b058'), .006, M=around(14, -.1, -.2))
def rack(m):
    """Magazines on a leaning stand, three rows."""
    m.box((-.88, -.50, 0), (.88, .50, .13), DARK, .025)
    for s in (-1, 1): m.prism([(-.48, .10), (.46, .10), (.46, 2.06), (.24, 2.09), (.13, 2.04)], s*.82 - .06, s*.82 + .06, LILAC, .03, axis='x')
    m.prism([(-.36, .10), (.42, .10), (.42, 2.0), (.24, 2.0)], -.78, .78, f('8d8f9c'), .01, axis='x'); slope = math.degrees(math.atan2(.60, 1.9)); C = (('6c9a3c', '4c88a0'), ('3c74c0', 'c84c40'), ('e0a040', '5c8a3c'))
    for r in range(3):
        z = .24 + (2 - r)*.60; y = -.36 + .60*(z - .10)/1.9; m.box((-.77, y - .15, z - .05), (.77, y + .10, z - .005), WHITE, .012); m.box((-.77, y - .165, z - .05), (.77, y - .135, z + .07), f('c4c6d2'), .012); T = Matrix.Translation((0, y - .02, z)) @ Matrix.Rotation(math.radians(-slope), 4, 'X')
        for i in range(4):
            x = -.55 + i*.367; c = C[r][i//2]
            for k in range(2): m.box((x - .145 + k*.012, -.035 + k*.03, 0), (x + .145 + k*.012, -.012 + k*.03, .43), f(c if k == 0 else 'e4e0d4'), .006, M=T)
            m.box((x - .11, -.042, .30), (x + .11, -.03, .39), f('f0ead8'), .003, M=T); m.box((x - .11, -.042, .10), (x + .06, -.03, .24), f('f4d488' if (r + i) % 2 else 'a8d0e0'), .003, M=T)
def lift(m):
    """The lift's shaft: eight corners, a roof with a red dome, two glass wings that meet in front; through them one sees down the shaft."""
    z0, zf, zt = -1.25, 2.25, 4.89; O = lambda r, k=1: [(r*math.cos(math.radians(22.5 + 45*i)), .28 + r*k*math.sin(math.radians(22.5 + 45*i))) for i in range(8)]
    path = [(-.84, -.50), (-1.10, .02), (-1.0, .78), (-.55, 1.20), (.55, 1.20), (1.0, .78), (1.10, .02), (.84, -.50)]      # from the front's left corner round the back to its right one
    sweep(m, path, [(0, z0), (.10, z0), (.10, 4.45), (0, 4.45)], LILAC); 
    for a, b, c, t in ((2.30, 2.44, DARK, .03), (2.52, 2.86, WHITE, .025), (3.55, 3.72, YELLOW, .012), (.6, .78, YELLOW, .012), (4.2, 4.36, WHITE, .02), (1.7, 1.9, DARK, .02)): sweep(m, path, [(-t, a), (.10 + t, a), (.10 + t, b), (-t, b)], c, soft=.012)
    fl, fr = path[0], path[-1]
    for x, y in (fl, fr): m.box((x - .13, y - .16, 2.20), (x + .13, y + .10, 4.47), WHITE, .045); m.box((x - .15, y - .18, 2.18), (x + .15, y + .12, 2.36), GREY, .02)
    tip = (0, fl[1] - .22)
    for a, b in ((fl, tip), (tip, fr)):      # wings
        M, L = along(a, b); k = dict(M=M, bevel=.014); z = 2.40
        m.box((.08, -.01, z), (L - .01, .05, z + .12), GREY, **k); m.box((.08, -.01, 4.20), (L - .01, .05, 4.32), GREY, **k); m.box((.08, -.015, z), (.17, .055, 4.32), GREY, **k); m.box((L - .10, -.015, z), (L - .01, .055, 4.32), GREY, **k); m.box((.12, .015, z + .05), (L - .05, .03, 4.27), 'glass', M=M, bevel=0)
        m.quad([(.24, .008, 2.62), (.33, .008, 2.62), (.45, .008, 4.1), (.36, .008, 4.1)], 'window', M=M); m.box((L - .13 if a is fl else .17, -.045, 3.1), (L - .10 if a is fl else .20, -.01, 3.5), DARK, .008, M=M)
        m.box((.02, -.03, 4.30), (L, .10, 4.50), WHITE, .02, M=M); m.box((0, -.03, 2.22), (L, .10, 2.38), MID, .015, M=M)
    slab(m, O(1.27), 4.44, 4.62, LILAC, .03); slab(m, O(1.20), 4.60, 4.74, WHITE, .05); m.lathe([(.86, 0), (.86, .05), (.82, .10), (.66, .19), (.36, .25), (0, .265)], (0, .28, 4.70), RED, 28); m.lathe([(.92, 0), (.92, .045), (.86, .06)], (0, .28, 4.70), GREY, 28)
    slab(m, O(1.0), z0, -.99, DARK, .02); slab(m, O(.6), -1.0, -.96, MID, .02)
def lift_floor(m): O = lambda r: [(r*math.cos(math.radians(22.5 + 45*i)), .125 + r*math.sin(math.radians(22.5 + 45*i))) for i in range(8)]; slab(m, O(.87), 2.22, 2.33, MID, .025); slab(m, O(.66), 2.3, 2.35, GREY, .012); slab(m, O(.32), 2.32, 2.372, MID, .012)
def globe(m):
    """The globe over its bowl. Land and ice are cut out along smooth coasts (from the old picture's map) and stand out a little."""
    import numpy as np
    im = bpy.data.images.load(ROOT + '/extracted/textures/i1_globe01s_a_3o.png'); w, h = im.size; px = np.array(im.pixels[:]).reshape(h, w, 4); r, g, b = px[..., 0], px[..., 1], px[..., 2]; ice = ((abs(r - b) < .18) & (r > .5)).astype(float); land = ((g > b*1.0) | (ice > 0)).astype(float)
    def soft(a):
        for _ in range(2): a = (np.roll(a, 1, 1) + np.roll(a, -1, 1) + 2*a)/4; q = np.pad(a, ((1, 1), (0, 0)), 'edge'); a = (q[:-2] + q[2:] + 2*a)/4
        return a
    F = [soft(land), soft(soft(ice))]; C = V((0, 0, 2.03)); R = .955
    def at(a, p): u = (math.atan2(p.y, p.x)/(2*math.pi) + .25 + .52) % 1*w - .5; v = min(max((math.asin(max(-1, min(1, p.z)))/math.pi + .5)*h - .5, 0), h - 1.001); i, j = math.floor(u), int(v); s, t = u - i, v - j; return (a[j, i % w]*(1-s) + a[j, (i+1) % w]*s)*(1-t) + (a[j+1, i % w]*(1-s) + a[j+1, (i+1) % w]*s)*t
    tilt = Matrix.Rotation(math.radians(18), 3, 'Y'); m.ball(C, R, f('2f5cae'), n=4); src = bmesh.new(); bmesh.ops.create_icosphere(src, subdivisions=6, radius=1)
    for a, c, rise in ((F[0], '62b050', .014), (F[1], 'dfe3e6', .022)):
        val = {v: at(a, v.co) - .5 for v in src.verts}; bm = bmesh.new(); made = {}
        def node(p): k = tuple(round(x, 5) for x in p); return made.setdefault(k, None) or made.__setitem__(k, bm.verts.new(tilt @ (p.normalized()*(R + rise)) + C)) or made[k]
        def low(p): return bm.verts.new(tilt @ (p.normalized()*(R - .01)) + C)
        for t in src.faces:
            vs = list(t.verts)
            if max(val[v] for v in vs) <= 0: continue
            P = []; cut = []
            for i in range(3):
                p, q = vs[i-1], vs[i]; s, e = val[p], val[q]
                if (s > 0) != (e > 0): x = p.co.lerp(q.co, s/(s - e)) if s > e else q.co.lerp(p.co, e/(e - s)); P.append(x); cut.append((len(P) - 1, s > 0))
                if e > 0: P.append(q.co)
            N = [node(p) for p in P]; N = [n for i, n in enumerate(N) if n is not N[i-1]]
            if len(N) < 3: continue
            try: bm.faces.new(N)
            except ValueError: continue
            if len(cut) == 2: out = [x for x, s in cut if s][0]; back = [x for x, s in cut if not s][0]; A, B = P[out], P[back]; q = [node(A), low(A), low(B), node(B)]; bm.faces.new(q) if q[0] is not q[3] else None
        bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(.0), verts=bm.verts, edges=bm.edges); m.add(bm, f(c))
    src.free(); O = lambda k: arc(0, -.125, k, 22.5, 382.5, 8, k)[:-1]
    bm = bmesh.new(); rows = [(.60, .05), (.64, .10), (.62, .30)]; m.lathe([(.60, 0), (.65, .03), (.65, .16), (.60, .22)], (0, -.125, .06), WHITE, 8, start=22.5, smooth=False); bm.free()
    m.lathe([(.60, .20), (.62, .24), (.46, .78), (.52, .82), (.52, .92), (.42, .92), (.36, .62), (0, .55)], (0, -.125, .06), f('2090a4'), 8, start=22.5, smooth=False); m.lathe([(.415, .905), (.355, .62), (0, .56)], (0, -.125, .065), f('e0a030'), 8, start=22.5, smooth=False)
    for i in range(8):
        T = Matrix.Translation((0, -.125, 0)) @ Matrix.Rotation(math.radians(45*i), 4, 'Z') @ Matrix.Translation((0, -.50, .56)) @ Matrix.Rotation(math.radians(-16.5), 4, 'X'); m.box((-.12, -.012, -.11), (.12, .03, .11), f('4cb8c8'), .012, M=T); m.box((-.07, -.026, -.06), (.07, .02, .06), YELLOW, .012, M=T)
    m.cyl((0, -.05, .6), (0, 0, 1.12), .05, GREY, 12)
THINGS = dict(i1_0=computer, i1_13=shop_shelf, i1_19=plant, i1_34=healer, i1_36=chair, i1_37=table, i1_54=rack, i1_99=lift, i1_113=lift_floor, i1_127=globe)
if __name__ == '__main__': make(THINGS)
