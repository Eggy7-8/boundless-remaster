"""Opelucid City's buildings (o12_*) and the department store beside it (o13_100).
Black 2 (b) and White 2 (w) have the same masses on the same ground: steel with lines of light, or old mossy stone. The frozen ones are the same building under frost, with one set of ice parts laid over it.
  convert/blend.sh art/models/opelucid.py [names]"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from room_parts import *
import terrain as T
from land_relief import beam
S_, f_ = (lambda c: 'metal_painted__' + c), (lambda c: 'flat__' + c); LINE = 'lamp__2aa4b0'; BLACK = f_('14161e'); up = V((0, 0, 1))

# ---- shapes
def rct(x0, y0, x1, y1): return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
def mix(P, Q, t): return [(a + (c - a)*t, b + (d - b)*t) for (a, b), (c, d) in zip(P, Q)]
def shell(m, P, z0, Q, z1, mat, skip=None):
    """Walls from the outline P (counter-clockwise) at z0 to Q at z1. mat: one, or a list of bands from below to above."""
    mats = [mat] if isinstance(mat, str) else mat; n = len(mats)
    for k, c in enumerate(mats):
        A, B = mix(P, Q, k/n), mix(P, Q, (k + 1)/n); a, b = z0 + (z1 - z0)*k/n, z0 + (z1 - z0)*(k + 1)/n
        for i in range(len(P)):
            if i != skip and math.dist(A[i-1], A[i]) + math.dist(B[i-1], B[i]) > .02: m.quad([(*A[i-1], a), (*A[i], a), (*B[i], b), (*B[i-1], b)], c, smooth=False)
def belt(m, P, z0, z1, out, mat, bevel=.025): slab(m, grow(P, out), z0, z1, mat, bevel)
def ribs(m, P, z0, Q, z1, w, mat, out=.02, pick=None):
    for i, (p, q) in enumerate(zip(P, Q)):
        if pick is None or pick(i): beam(m, (*p, z0), (*q, z1), w, mat, bevel=.012)
def sides(P, z0, Q, z1, least=.5):
    """Every wall: (M, width below, width above, height up the slope); M: x along it from its middle, y into it, z up."""
    for i in range(len(P)):
        a, b, c, d = V((*P[i-1], z0)), V((*P[i], z0)), V((*Q[i-1], z1)), V((*Q[i], z1)); w = (b - a).length
        if w < least: continue
        x = (b - a).normalized(); o = (a + b)/2; z = ((c + d)/2 - o); h = z.length; z = z/h; y = z.cross(x).normalized(); M = Matrix((x, y, z)).transposed().to_4x4(); M.translation = o; yield M, w, (d - c).length, h
def spread(w, n): return [w*((i + .5)/n - .5) for i in range(n)]
def ring(m, M, O, N, y0, y1, mat, bevel=.015):
    """A frame between an outer and an inner line of (x, z), open below."""
    for i in range(len(O) - 1): m.prism([O[i], O[i+1], N[i+1], N[i]], y0, y1, mat, bevel, M=M)
def arch(w, h, n=6, r=None):
    """(x, z) from the left foot over a round head to the right foot."""
    r = r or w/2; return [(-w/2, 0)] + [(-w/2*math.cos(math.pi*i/n), h - r + r*math.sin(math.pi*i/n)) for i in range(n + 1)] + [(w/2, 0)]

# ---- what the two cities are made of
class Steel:
    wall, deep, pale, trim, teal, roof = S_('5688a6'), S_('355e7c'), S_('86b0c2'), S_('b4d4dc'), S_('58b4bc'), S_('6f9cb0')
    def foot(s, m, P, z):
        belt(m, P, z, z + .16, .05, s.trim); belt(m, P, z + .15, z + .21, .01, LINE, 0); belt(m, P, z + .20, z + .30, .03, s.teal)
    def cornice(s, m, P, z0, z1): belt(m, P, z0, z0 + (z1 - z0)*.55, .05, s.teal); belt(m, P, z0 + (z1 - z0)*.5, z1, .11, s.trim)
    def window(s, m, M, x, z, w, h):
        """A wide opening with cut corners, its glass set back."""
        c = min(w, h)*.28; O = [(x - w/2 - .09, z - h/2 + c - .05), (x - w/2 + c - .05, z - h/2 - .09), (x + w/2 - c + .05, z - h/2 - .09), (x + w/2 + .09, z - h/2 + c - .05), (x + w/2 + .09, z + h/2 - c + .05), (x + w/2 - c + .05, z + h/2 + .09), (x - w/2 + c - .05, z + h/2 + .09), (x - w/2 - .09, z + h/2 - c + .05)]
        N = [(x - w/2, z - h/2 + c), (x - w/2 + c, z - h/2), (x + w/2 - c, z - h/2), (x + w/2, z - h/2 + c), (x + w/2, z + h/2 - c), (x + w/2 - c, z + h/2), (x - w/2 + c, z + h/2), (x - w/2, z + h/2 - c)]
        m.prism(O, -.03, .02, s.deep, 0, M=M); m.prism(N, -.045, .02, 'window', 0, M=M); ring(m, M, O + O[:1], N + N[:1], -.11, .0, s.trim, 0)
    def door(s, m, x, y, back, dark):
        """The porch: a five-cornered arch; dark behind the door."""
        M = place(x, 0); O = [(-.88, .25), (-1.0, 1.25), (-.81, 2.19), (0, 2.5), (.81, 2.19), (1.0, 1.25), (.88, .25)]; N = [(-.52, .25), (-.60, 1.25), (-.42, 1.98), (0, 2.04), (.42, 1.98), (.60, 1.25), (.52, .25)]
        m.prism(N, dark, back + .02, BLACK, 0, M=M); ring(m, M, O, N, y, back, s.pale, .03); g = lambda k: [(a[0] + (b[0] - a[0])*k, a[1] + (b[1] - a[1])*k) for a, b in zip(O, N)]; ring(m, M, g(.30), g(.42), y - .02, y + .05, LINE, 0); m.box((x - .9, y - .02, .2), (x + .9, back, .262), s.trim, .01)
class Stone:
    wall, deep, pale, trim, teal, roof = 'lacu_block__c8c0a8', 'lacu_block__a09880', 'lacu_block__d8d0b8', 'plaster__aca48e', 'plaster__8a8470', 'roof_tiles__a07c70'
    def foot(s, m, P, z):
        belt(m, P, z, z + .22, .07, s.trim); belt(m, P, z + .22, z + .32, .03, s.teal); s.moss(m, grow(P, .07), z + .22, 5)
    def moss(s, m, P, z, seed, much=.55):
        r = random.Random(seed + len(P)); 
        for a, b in zip(P, P[1:] + P[:1]):
            L = math.dist(a, b)
            for i in range(int(L*much) + (r.random() < L*much % 1)):
                t = r.uniform(.05, .95); w = r.uniform(.12, .34); d = ((b[0] - a[0])/L, (b[1] - a[1])/L); p = (a[0] + d[0]*t*L, a[1] + d[1]*t*L); M = Matrix(((d[0], -d[1], 0, p[0]), (d[1], d[0], 0, p[1]), (0, 0, 1, z), (0, 0, 0, 1))); h = r.uniform(.05, .16); m.prism([(-w/2, .02), (w/2, .02), (w/2, -.03), (w*.3, -.03), (w*.25, -h), (w*.05, -h), (0, -.05), (-w*.3, -.04), (-w*.32, -h*.6), (-w/2, -h*.5)], -.015, .10, f_(r.choice(('6a8450', '7a945a', '5c7648'))), 0, M=M)
    def cornice(s, m, P, z0, z1): belt(m, P, z0, z0 + (z1 - z0)*.5, .05, s.teal); belt(m, P, z0 + (z1 - z0)*.45, z1, .13, s.trim); s.moss(m, grow(P, .13), z1, round(z1*7))
    def window(s, m, M, x, z, w, h):
        """A round-headed window in a stone frame, a sill below."""
        O, N = [[(x + a, z - h/2 + b) for a, b in arch(p, q)] for p, q in ((w + .22, h + .11), (w, h))]; m.prism(N, -.035, .02, 'window', 0, M=M); ring(m, M, O, N, -.12, .0, s.trim, .01); m.box((x - w/2 - .16, -.16, z - h/2 - .10), (x + w/2 + .16, 0, z - h/2), s.pale, .015, M=M); m.box((x - .05, -.145, z + h/2 - .02), (x + .05, 0, z + h/2 + .17), s.pale, .01, M=M)
    def door(s, m, x, y, back, dark):
        m.box((x - .62, dark, .25), (x + .62, back + .02, 2.1), BLACK, 0)
        for k in (-1, 1): m.box((x + k*.79 - .23, y, .25), (x + k*.79 + .23, back, 2.10), s.wall, .03); m.box((x + k*.79 - .28, y - .05, .25), (x + k*.79 + .28, back, .55), s.trim, .025); m.box((x + k*.79 - .28, y - .05, 1.92), (x + k*.79 + .28, back, 2.12), s.trim, .025)
        m.box((x - 1.1, y - .03, 2.10), (x + 1.1, back, 2.38), s.pale, .03); m.box((x - 1.16, y - .08, 2.36), (x + 1.16, back, 2.5), s.trim, .03); m.box((x - .16, y - .07, 2.08), (x + .16, back, 2.40), s.trim, .02); m.box((x - .9, y - .02, .2), (x + .9, back, .262), s.trim, .01); s.moss(m, rct(x - 1.16, y - .08, x + 1.16, back), 2.5, 3, .9)
STEEL, STONE = Steel(), Stone()

# ---- the houses
G12 = lambda k=1, c=(0, 0): [(c[0] + x*k, c[1] + y*k) for x, y in ((-3.25, -2), (-2.75, -3), (-1.75, -3.5), (1.75, -3.5), (2.75, -3), (3.25, -2), (3.25, 2), (2.75, 3), (1.75, 3.5), (-1.75, 3.5), (-2.75, 3), (-3.25, 2))]
def dome(m, s=STEEL):
    """Twelve-sided: a dark bowl, a belt of windows, a dome in three pale tones with ribs."""
    A, B, C = G12(), G12(.855), G12(.62); s.foot(m, A, .25); shell(m, A, .5, B, 1.25, s.pale); belt(m, B, 1.18, 1.32, .05, s.trim); shell(m, B, 1.3, A, 3.0, [s.deep, s.deep, S_('3f6f8e')]); ribs(m, B, 1.3, A, 2.95, .09, s.wall)
    belt(m, A, 2.92, 3.06, .07, s.trim); belt(m, A, 3.06, 3.11, .03, LINE, 0); shell(m, A, 3.05, A, 4.7, s.wall); ribs(m, A, 3.05, A, 4.7, .13, s.pale)
    for M, w, _, h in sides(A, 3.1, A, 4.7):
        for x in spread(w, max(1, round(w/.9))): m.box((x - .36, -.05, .36), (x + .36, .0, 1.24), s.pale, .02, M=M); s.window(m, M, x, .80, .44, .42)
    belt(m, A, 4.66, 4.84, .10, s.trim); shell(m, A, 4.84, C, 6.25, [S_('48a4cc'), S_('68bcdc'), S_('8cd0e8')]); ribs(m, A, 4.84, C, 6.25, .11, s.trim)
    for t in (1/3, 2/3): belt(m, mix(A, C, t), 4.84 + 1.41*t - .025, 4.84 + 1.41*t + .035, .015, s.pale, 0)
    belt(m, C, 6.2, 6.34, .06, s.trim); shell(m, C, 6.34, G12(.24), 6.62, S_('bcd4e4')); belt(m, G12(.24), 6.58, 6.72, .04, s.pale); belt(m, G12(.18), 6.7, 6.75, 0, LINE, 0)
def tower(m, s):
    """The stepped house: four corner blocks round a hall, two storeys of windows, a head that grows wider, a glass (or tiled) roof."""
    P = [(-2.5, -3), (-.75, -3), (-.5, -2.5), (1.5, -2.5), (1.75, -3), (3.5, -3), (3.5, -1.25), (3, -1), (3, 1), (3.5, 1.25), (3.5, 3), (1.75, 3), (1.5, 2.5), (-.5, 2.5), (-.75, 3), (-2.5, 3), (-2.5, 1.25), (-2, 1), (-2, -1), (-2.5, -1.25)]
    s.foot(m, P, .25); shell(m, P, .5, P, 3.0, [s.deep, s.wall, s.wall, s.wall]); belt(m, P, 1.02, 1.12, .035, s.teal); s.cornice(m, P, 2.88, 3.25); s.door(m, .5, -2.94, -2.44, -2.56)
    for M, w, _, h in sides(P, .25, P, 3.0, 1.6):
        if abs(w - 2) < .05 and M.translation.y < -2: continue      # the hall's front is the door's
        if s is STEEL: s.window(m, M, 0, 1.72, .78, .34)
        else: [s.window(m, M, x, 1.55, .34, .80) for x in (-.36, .36)]
    a, b, c = rct(-2, -2.5, 3, 2.5), rct(-1.5, -2, 2.5, 2), rct(-1, -1.5, 2, 1.5); shell(m, a, 3.25, b, 3.75, s.pale); belt(m, b, 3.68, 3.80, .05, s.trim); shell(m, b, 3.78, c, 4.75, s.wall); s.cornice(m, c, 4.62, 4.84); shell(m, c, 4.8, b, 6.6, s.wall)
    for X, z0, Y, z1, rows, n in ((b, 3.78, c, 4.7, (.50,), 4), (c, 4.84, b, 6.6, (.50, 1.16) if s is STEEL else (.82,), 4)):
        for M, w, w1, h in sides(X, z0, Y, z1):
            for z in rows:
                ww = w + (w1 - w)*z/h - .24; k = round(ww/.84)
                for x in spread(ww, k): s.window(m, M, x, z, .52 if s is STEEL else .40, .17 if s is STEEL else (.52 if z < .6 else .92))
    ribs(m, c, 4.84, b, 6.6, .12, s.trim); s.cornice(m, b, 6.55, 6.85); e, t = rct(-1.3, -1.8, 2.3, 1.8), rct(0, -.5, 1, .5); belt(m, e, 6.8, 6.90, .0, s.deep); shell(m, e, 6.90, t, 7.58, 'window' if s is STEEL else s.roof); ribs(m, e, 6.90, t, 7.58, .11, s.trim)
    for k in (.33, .66): belt(m, mix(e, t, k), 6.90 + .68*k - .03, 6.90 + .68*k + .03, .02, s.trim, 0) if s is STEEL else None
    belt(m, t, 7.5, 7.68, .06, s.trim)
    if s is STEEL: belt(m, rct(.18, -.32, .82, .32), 7.66, 7.75, 0, s.deep, .01); belt(m, rct(.32, -.18, .68, .18), 7.70, 7.76, 0, LINE, 0)
    else: m.ball((.5, 0, 7.62), .30, s.pale, (1, 1, .48), n=2, smooth=False)
def hat(m, s):
    """A house with a broad, heavy upper storey over a waist."""
    A, B = rct(-3, -2.69, 3, 3.19), rct(-2.36, -2.34, 2.36, 2.97); s.foot(m, A, .25); A1 = mix(A, B, .09); shell(m, A1, .5, B, 2.72, [s.deep, s.wall, s.wall]); belt(m, mix(A, B, .36), 1.18, 1.27, .03, s.teal); s.cornice(m, B, 2.66, 3.0); s.door(m, 0, -2.94, -2.3, -2.62)
    for M, w, w1, h in sides(A1, .5, B, 2.72):
        front = M.translation.y < -2
        for x in ((-1.72, 1.72) if front else spread(w - .8, 3)): s.window(m, M, x, 1.25, *((.70, .32) if s is STEEL else (.46, .86)))
    C, D = rct(-2.0, -2.06, 2.0, 2.69), rct(-1.75, -1.81, 1.75, 2.44); shell(m, mix(B, C, .35), 3.0, C, 3.5, s.pale); shell(m, C, 3.5, D, 4.95, s.deep)
    for M, w, w1, h in sides(C, 3.5, D, 4.95):
        for x in spread(w - .3, 4): m.box((x - .34, -.05, .10), (x + .34, .02, .75), s.wall, .02, M=M) if s is STEEL else ring(m, M, [(x + a, b) for a, b in arch(.84, .98)], [(x + a, b) for a, b in arch(.60, .84)], -.10, 0, s.trim, .01)
    E, H = rct(-3, -2.69, 3, 3.19), rct(-2.5, -2.31, 2.5, 2.69); belt(m, E, 4.80, 4.97, .0, s.teal); s is STEEL and belt(m, E, 4.96, 5.01, -.02, LINE, 0); shell(m, mix(E, H, .1), 4.97, H, 6.2, s.wall); ribs(m, mix(E, H, .1), 4.97, H, 6.2, .14, s.trim)
    for M, w, w1, h in sides(mix(E, H, .1), 4.97, H, 6.2):
        n = 4
        for i, x in enumerate(spread(w - .5, n)): s.window(m, M, x, .62, *((.74, .34) if s is STEEL else (.52, .70)))
        for x in spread(w - .5, n)[:-1]: x += (w - .5)/n/2; m.box((x - .05, -.05, 0), (x + .05, .02, h), s.teal if s is STEEL else s.pale, .012, M=M)
    s.cornice(m, H, 6.10, 6.38); I = rct(-2.1, -1.91, 2.1, 2.29); belt(m, I, 6.36, 6.40, 0, s.deep, 0); belt(m, rct(-1.9, -1.71, 1.9, 2.09), 6.38, 6.42, 0, s.roof if s is STEEL else 'op_cobble__e0dcd0', 0)
def hexa(m, s):
    """The small six-sided house."""
    A = [(-.75, -1.19), (1.75, -1.19), (2.5, .69), (1.5, 2.19), (-.5, 2.19), (-1.5, .69)]; top = lambda k: [(.5 + (x - .5)*k, .44 + (y - .44)*k) for x, y in A]; s.foot(m, A, .25); shell(m, A, .5, A, 2.7, [s.deep, s.wall, s.wall] if s is STONE else [s.deep, s.deep, s.wall], skip=1); m.box((-.75, -1.19, .3), (-.12, -.9, 2.7), s.wall, 0); m.box((1.12, -1.19, .3), (1.75, -.9, 2.7), s.wall, 0); m.box((-.13, -1.19, 2.04), (1.13, -.9, 2.7), s.wall, 0); belt(m, A, 2.02, 2.12, .03, s.teal) if s is STEEL else None
    s.cornice(m, A, 2.60, 2.90); shell(m, A, 2.9, A, 5.1, s.wall); ribs(m, A, 2.9, A, 5.1, .14, s.trim); s.door(m, .5, -1.44, -.92, -.96)
    for M, w, _, h in sides(A, 2.9, A, 5.1):
        for x in spread(w - .16, 2 if w > 1.9 else 2):
            if s is STEEL: m.box((x - .42, -.04, .36), (x + .42, 0, 1.84), s.pale, .02, M=M); [s.window(m, M, x, z, .50, .17) for z in (.68, 1.10, 1.52)]
            else: s.window(m, M, x, 1.10, .50, 1.06)
    if s is STONE:
        for M, w, _, h in list(sides(A, .5, A, 2.7))[2:]: [s.window(m, M, x, 1.15, .36, .72) for x in spread(w - .2, 2)]
    s.cornice(m, A, 5.02, 5.34)
    for k, (a, b) in enumerate(((1, .70), (.70, .40), (.40, .12))): z = 5.34 + k*.36; shell(m, top(a), z, top(b), z + .36, (s.roof if s is STONE and k else s.pale) if s is STONE else [s.teal, s.pale, S_('8cd0e8')][k]); belt(m, top(b), z + .31, z + .40, .03, s.trim)
    belt(m, top(.12), 6.38, 6.5, .02, LINE if s is STEEL else s.pale, 0); ribs(m, top(1), 5.36, top(.40), 6.08, .09, s.trim)
class Plain:
    """A Model whose boxes and shapes have sharp edges."""
    def __init__(s, m): s.m = m
    def __getattr__(s, k):
        f = getattr(s.m, k); return (lambda *a, **q: f(*a[:4 if k == 'prism' else 3], **{**q, 'bevel': 0})) if k in ('box', 'prism') else f
def blocks(m, s, dz=0):
    """Two blocks of flats, each in two steps: the city's wall of houses. Sixteen of them stand in the city: no bevels but on the rims."""
    m = Plain(m)
    for (x0, y0, x1, y1), z0, z1, base in (((-5, -3, 0, 3), .5, 4, 1), ((-4.5, -2.5, -.5, 2.5), 4, 6, 0), ((.5, -2.5, 5, 2.5), .5, 3, 1), ((1, -2, 4.5, 2), 3, 6, 0)):
        P = rct(x0, y0, x1, y1); z0 += dz; z1 += dz
        if base: s.foot(m, P, z0)
        shell(m, P, z0 + (.28 if base else 0), P, z1 - .1, s.wall if s is STEEL else s.wall); floors = round((z1 - z0 - (.5 if s is STEEL and base else 0))/1.0); low = z0 + (.34 if base else .12); H = (z1 - .22 - low)/floors
        for M, w, _, h in sides(P, low, P, z1 - .22):
            if M.translation.y > y1 - .01: continue      # nobody sees their backs
            n = round(w/1.2); X = spread(w - .16, n)
            for k in range(floors):
                z = (k + .5)*H
                for x in X:
                    if s is STEEL: m.box((x - .46, -.045, z - H*.44), (x + .46, 0, z + H*.40), s.pale, .03, M=M); [m.box((x - .36, -.10, z + H*.14 + a), (x + .36, 0, z + H*.14 + b), s.trim, 0, M=M) for a, b in ((-.15, -.085), (.085, .15))]; [m.box((x + a, -.10, z + H*.14 - .085), (x + b, 0, z + H*.14 + .085), s.trim, 0, M=M) for a, b in ((-.36, -.29), (.29, .36))]; m.quad([tuple(M @ V((x + a, -.055, z + H*.14 + b))) for a, b in ((-.29, -.085), (.29, -.085), (.29, .085), (-.29, .085))], 'window', smooth=False)
                    else: m.prism([(x + a, z - H*.34 + b) for a, b in arch(.40, H*.62, 4)], -.01, .02, f_('2a2c34') if (k*3 + round(x*5)) % 4 else 'window', 0, M=M); ring(m, M, [(x + a, z - H*.34 + b) for a, b in arch(.62, H*.74, 4)], [(x + a, z - H*.34 + b) for a, b in arch(.40, H*.62, 4)], -.07, 0, s.trim, 0)
                if k: m.box((-w/2, -.05, k*H - .04), (w/2, .0, k*H + .05), s.teal if s is STEEL else s.trim, .01, M=M)
            for x in [-w/2 + .08 + (w - .16)*i/n for i in range(n + 1)]: m.box((x - .07, -.075, 0), (x + .07, 0, h), s.wall if s is STEEL else s.pale, .012, M=M)
        belt(m, P, z1 - .22, z1 - .08, .03, s.teal); belt(m, P, z1 - .10, z1, .06, s.trim)
        if not base:
            Q = grow(P, -.34); belt(m, Q, z1 - .02, z1 + .008, 0, s.deep if s is STEEL else 'op_cobble__e0dcd0', 0)
            if s is STEEL: belt(m, grow(P, -.55), z1, z1 + .016, 0, s.wall, 0); [m.box((Q[0][0] + .5, y - .09, z1), (Q[1][0] - .5, y + .09, z1 + .05), S_('84c4c8'), .01) for y in (-.9, -.3, .3, .9)]
            else: s.moss(m, grow(P, .06), z1, 8)
def leaf_door(m):
    """The sliding door: pale glass with a blue band. The same cut as the arch; 10 cm further out, before the houses' walls."""
    m = On(m, Matrix.Translation((0, -.10, 0))); P = [(-.44, .25), (.44, .25), (.56, 1.25), (.38, 1.94), (-.38, 1.94), (-.56, 1.25)]; c = (0, 1.1); g = lambda k: [(x*k, c[1] + (z - c[1])*k) for x, z in P]
    m.prism(P, -.06, -.0, S_('6ab4d4'), .012); m.prism(g(.82), -.075, -.04, S_('9cd4e8'), .008); m.box((-.50, -.085, .88), (.50, -.03, 1.08), S_('1c8cb8'), .01); m.box((-.012, -.09, .27), (.012, -.03, 1.92), S_('2c5c78'), 0)

# ---- the Gym: an old tower with two stone dragons grown out of it
def hull(m, P, mat, bevel=.03, M=None):
    bm = bmesh.new(); [bm.verts.new(p) for p in P]; r = bmesh.ops.convex_hull(bm, input=bm.verts[:]); bmesh.ops.delete(bm, geom=list({g for g in r['geom_interior'] + r['geom_unused'] if isinstance(g, bmesh.types.BMVert)}), context='VERTS'); bmesh.ops.dissolve_limit(bm, angle_limit=.02, verts=bm.verts[:], edges=bm.edges[:]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); m.add(bm, mat, bevel, M=M, smooth=False)
def dragon(m, side, pal):
    """One dragon, in axes of its own: f forward from the tower's middle, s to the side, z up."""
    stone, dark, pale, horn, eye = pal; d = math.sqrt(.5); M = Matrix(((side*d, -d, 0, .5), (-d, -side*d, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1))); two = lambda L: [(f, k*s, z) for f, s, z in L for k in (-1, 1)]; k = dict(M=M)
    rings = [(.25, 3.55, .55, 2.35, 1.00), (1.4, 3.85, .62, 2.5, 1.08), (2.5, 3.98, .61, 2.5, 1.06), (3.6, 3.78, .58, 2.4, .96), (4.7, 3.42, .54, 2.2, .84), (5.5, 3.34, .55, 2.1, .74), (6.5, 3.35, .55, 2.1, .58)]
    for a, b in zip(rings, rings[1:]): hull(m, two([(a[1], a[2], a[0]), ((a[1] + a[3])/2 + .15, a[4]*1.02, a[0]), (a[3], a[4], a[0]), (b[1], b[2], b[0]), ((b[1] + b[3])/2 + .15, b[4]*1.02, b[0]), (b[3], b[4], b[0])]), stone, .025, M)
    for i in range(11):      # belly plates
        z = .42 + i*.44; j = max(q for q in range(len(rings)) if rings[q][0] <= z); a, b = rings[j], rings[min(j + 1, 6)]; t = (z - a[0])/max(.01, b[0] - a[0]); f, s = a[1] + (b[1] - a[1])*t, (a[2] + (b[2] - a[2])*t)*.92; hull(m, two([(f - .1, s, z), (f + .10, s*.86, z + .03), (f + .03, s, z + .36), (f - .1, s, z + .36)]), pale, .02, M)
    hull(m, two([(4.06, 1.20, 5.55), (4.87, .62, 5.52), (5.02, .50, 6.0), (4.31, .86, 6.62), (3.97, 1.10, 6.34), (3.48, .88, 6.22), (3.53, .28, 6.88), (3.45, .5, 5.43), (4.32, .70, 5.02), (3.0, .5, 6.3)]), stone, .04, M)       # skull
    hull(m, two([(4.55, .74, 5.10), (4.87, .52, 5.70), (4.45, .60, 5.9), (6.02, .60, 4.30), (6.06, .42, 4.52), (5.40, .74, 4.42), (5.80, .50, 4.06), (4.9, .78, 4.75)]), stone, .035, M)     # snout
    hull(m, two([(4.35, .62, 4.92), (4.5, .60, 4.70), (5.66, .46, 3.86), (5.74, .30, 3.66), (5.30, .34, 3.50), (4.25, .52, 4.45)]), dark, .03, M)       # lower jaw
    for i in range(5):      # teeth
        t = i/4; f, s, z = 4.95 + .80*t, .68 - .17*t, 4.52 - .44*t
        for q in (-1, 1): hull(m, [(f - .07, q*s, z), (f + .07, q*s, z - .05), (f, q*(s - .09), z), (f - .05, q*(s - .01), z - .24)], 'flat__d8d4c4', 0, M)
    for q in (-1, 1):
        hull(m, [(4.95, q*.34, 5.86), (5.12, q*.50, 5.98), (4.42, q*1.16, 6.28), (4.20, q*1.20, 6.14), (4.28, q*.90, 6.66), (4.98, q*.36, 6.16)], dark, .025, M)     # brow
        hull(m, [(4.90, q*.50, 5.84), (4.86, q*.56, 5.58), (4.48, q*1.02, 5.62), (4.42, q*1.06, 5.98), (4.6, q*.70, 5.8)], BLACK, 0, M); hull(m, [(4.905, q*.64, 5.82), (4.87, q*.66, 5.66), (4.66, q*.93, 5.68), (4.64, q*.95, 5.86), (4.6, q*.7, 5.75)], eye, 0, M)
        hull(m, [(4.2, q*1.02, 5.55), (4.45, q*1.02, 5.50), (4.0, q*1.38, 5.42), (3.55, q*1.46, 5.62), (3.8, q*1.0, 5.95), (3.7, q*.95, 5.2)], dark, .025, M)       # cheek fin
        hull(m, [(5.92, q*.34, 4.62), (6.10, q*.30, 4.50), (6.06, q*.50, 4.44), (5.86, q*.52, 4.56), (5.9, q*.40, 4.74)], dark, .015, M); m.ball((6.09, q*.38, 4.46), .05, BLACK, n=1, M=M)
        B, E = V((3.72, q*.78, 6.35)), V((3.40, q*2.35, 8.63)); C = V((3.55, q*1.35, 7.30)); c = lambda t: B*(1 - t)**2 + C*2*t*(1 - t) + E*t*t; n = 7        # the horn, a little bent, with rings
        for i in range(n):
            a, b = c(i/n), c((i + 1)/n); D = (c(min(1, i/n + .02)) - c(max(0, i/n - .02))).normalized(); D2 = (c(min(1, (i + 1)/n)) - c((i + .9)/n)).normalized(); r0, r1 = .36*(1 - i/n)**.8 + .02, .36*(1 - (i + 1)/n)**.8 + .012; X, X2 = D.cross(V((1, 0, 0))).normalized(), D2.cross(V((1, 0, 0))).normalized(); Y, Y2 = D.cross(X), D2.cross(X2); ring_ = lambda o, x, y, r: [o + x*r*math.cos(math.radians(60*h)) + y*r*math.sin(math.radians(60*h)) for h in range(6)]
            hull(m, ring_(a, X, Y, r0) + ring_(b, X2, Y2, r1), horn, 0, M)
            if i < 5: hull(m, ring_(a, X, Y, r0*1.14) + ring_(a + D*.09, X, Y, r0*1.08), dark, .01, M)
    for i in range(6):      # a crest down the neck
        f, z = 3.62 - i*.24, 6.78 - i*.05; hull(m, [(f + .16, .06, z), (f + .16, -.06, z), (f - .16, .06, z), (f - .16, -.06, z), (f - .14, 0, z + .34)], dark, 0, M)
def dragons(m, light):
    """light: the side (-1 left, 1 right) whose dragon is the pale one."""
    o = lambda a, b, z: [(.5 - a, b), (.5 - a, -b)]; O = lambda x, y, x2, y2: [(.5 - x2, -y2), (.5 + x2, -y2), (.5 + x, -y), (.5 + x, y), (.5 + x2, y2), (.5 - x2, y2), (.5 - x, y), (.5 - x, -y)]; A, B, C = O(2.62, 1.12, 1.12, 2.62), O(2.0, .88, .88, 2.0), O(1.75, .75, .75, 1.75); g, gd, gp = 'lacu_block__74767c', 'lacu_block__4e5058', 'plaster__8e9096'
    belt(m, A, .2, .5, .06, gp); shell(m, A, .3, B, 6.5, g); ribs(m, A, .3, B, 6.4, .20, gp); belt(m, mix(A, B, .46), 3.05, 3.25, .05, gp); belt(m, B, 6.35, 6.62, .10, gp); belt(m, B, 6.6, 6.74, .02, gd); belt(m, C, 6.72, 7.0, .22, gp)
    at = lambda k: [(.5 + (x - .5)*k, y*k) for x, y in grow(C, .10)]; n = 7
    for i in range(n): a, b = 1 - i/n, 1 - (i + 1)/n; shell(m, at(a*1.0 + .05), 7.0 + 4*i/n - .05, at(max(.03, b + .0)), 7.0 + 4*(i + 1)/n, 'roof_tiles__70747c' if i % 2 else 'roof_tiles__80848c')
    m.cyl((.5, 0, 10.7), (.5, 0, 11), .05, gp, 6, 0)
    M = Matrix.Translation((.5, 0, 0)); y = -2.34; m.prism([(a, 3.55 + b) for a, b in arch(1.5, 1.95)], y, y + .5, 'window', 0, M=M); ring(m, M, [(a, 3.55 + b) for a, b in arch(1.96, 2.18)], [(a, 3.55 + b) for a, b in arch(1.5, 1.95)], y - .12, y + .5, gp, .02); [m.box((x - .035, y - .06, 3.55), (x + .035, y + .1, 5.35), gp, .01, M=M) for x in (-.36, 0, .36)]; m.box((-1.1, y - .2, 3.40), (1.1, y + .4, 3.56), gp, .03, M=M); m.box((-.75, y - .07, 4.40), (.75, y + .1, 4.47), gp, .01, M=M)
    P = [(-.81, .25), (-.81, 2.5), (0, 2.88), (.81, 2.5), (.81, .25)]; N = [(-.56, .25), (-.56, 2.1), (0, 2.42), (.56, 2.1), (.56, .25)]; m.prism(N, -3.55, -2.2, BLACK, 0, M=M); ring(m, M, P, N, -4.0, -2.2, 'lacu_block__b0aca0', .03); ring(m, M, [(x*1.1, z if z < 1 else z + .10) for x, z in P], [(x*.94, z if z < 1 else z - .04) for x, z in P], -4.06, -3.86, 'plaster__c4beb0', .02); m.box((-.9, -4.05, .2), (.9, -2.4, .262), gp, .01, M=M)
    pale = ('lacu_block__a4a8b0', 'lacu_block__80848e', 'plaster__c0c2c8', 'plaster__ccccc8', 'lamp__58b8e0'); dark = ('lacu_block__50525c', 'lacu_block__383a44', 'plaster__6c6e78', 'plaster__7c7e88', 'lamp__d05048')
    for s in (-1, 1): dragon(m, s, pale if s == light else dark)
    T = Matrix(((1, 0, 0, 2.5), (0, .872, .49, -4.12), (0, -.49, .872, 1.12), (0, 0, 0, 1)))       # the Gym's stone
    hull(m, [(x, y, z) for x in (2.0, 3.0) for y, z in ((-4.12, .2), (-4.12, 1.12), (-3.25, 1.62), (-3.25, .2))], gd, .03); F = Matrix(((1, 0, 0, 2.5), (0, .867, -.498, -3.69), (0, .498, .867, 1.385), (0, 0, 0, 1))); m.prism(rct(-.43, -.43, .43, .43), 0, .03, S_('b8bcc4'), .01, axis='z', M=F)
    disc(m, -.08, .04, .27, .055, f_('c83c3c'), 20, 200, 18, .03, .15, M=F); disc(m, -.08, .04, .09, .06, f_('5a5e68'), M=F, n=12); m.prism([(-.24, -.10), (.10, -.06), (.36, .30), (.16, -.33), (.06, -.18)], .025, .06, f_('5a5e68'), 0, axis='z', M=F)

# ---- the department store on the way to Route 9
def mall(m):
    PK, PK2, RED, RED2, GR, BAND, BR = 'plaster__dc9484', 'plaster__b87468', S_('b03c4c'), S_('8c2c3c'), S_('7c8494'), S_('4c5868'), 'metal_painted__7c5a4c'; U = [(-3.75, -3.5), (-1.69, -3.5), (-1.69, -1.0), (1.69, -1.0), (1.69, -3.5), (3.75, -3.5), (3.75, 1.88), (-3.75, 1.88)]; L, R = rct(-3.75, -3.5, -1.69, 1.88), rct(1.69, -3.5, 3.75, 1.88)
    for W in (L, R):
        belt(m, W, .12, .25, .06, 'plaster__9c98a0'); belt(m, W, .25, .78, .0, RED); belt(m, W, .78, .86, .03, RED2)
        for z in (.86, 3.25, 5.62):      # a band of windows, and two bands of wall over it
            belt(m, W, z, z + .78, -.05, BAND, 0); belt(m, W, z + .76, z + .88, .05, PK2)
            for M, w, _, h in sides(W, z, W, z + .78):
                if M.translation.y > 1.8 or abs(M.translation.x) < 1.8 and z < 1: continue
                n = round(w/.86)
                for x in spread(w, n): m.box((x - .28, .03, .08), (x + .28, .09, .70), 'window', 0, M=M); [m.box((x + s*.43 - .05, -.0, .0), (x + s*.43 + .05, .08, .78), PK, .01, M=M) for s in (-1, 1)]; m.box((x - .30, .015, .36), (x + .30, .08, .40), BAND, 0, M=M)
            top = {.86: 3.25, 3.25: 5.62, 5.62: 7.25}[z]; belt(m, W, z + .86, top, 0, PK); 
            for q in ((z + .86 + top)/2,): belt(m, W, q - .05, q + .05, .025, PK2)
        belt(m, W, 7.18, 7.28, .05, PK2)
    for i, (y, z) in enumerate(((-2.25, 2.80), (-1.06, 3.99), (.13, 5.18))):     # the stepped glass hall: sloping panes, upright panes
        m.box((-1.7, y, z - .9), (1.7, 1.8, z + 1.2), PK, .02); m.box((-1.7, y - .05, z + 1.10), (1.7, y + .2, z + 1.24), PK2, .02)
        for x in (-1.12, 0, 1.12):
            m.box((x - .46, y - .05, z + .16), (x + .46, y, z + 1.02), BAND, .02); [m.box((x + a - .17, y - .065, z + b), (x + a + .17, y, z + b + .33), 'window', 0) for a in (-.21, .21) for b in (.23, .62)]
        y0 = y - 1.06; hull(m, [(x, a, b) for x in (-1.69, 1.69) for a, b in ((y0, z - .0), (y, z + .14), (y, z - .6), (y0, z - .6))], PK2, .01); S = V((0, y - y0, .14)).normalized(); F = Matrix(((1, 0, 0, 0), (0, S.y, -S.z, y0), (0, S.z, S.y, z), (0, 0, 0, 1)))
        for x in (-1.12, 0, 1.12): m.box((x - .46, .14, .0), (x + .46, .94, .05), BAND, .01, M=F); [m.box((x + a - .18, b, .03), (x + a + .18, b + .32, .065), 'window', 0, M=F) for a in (-.21, .21) for b in (.20, .57)]
    m.box((-1.7, .15, 6.2), (1.7, 1.86, 7.25), PK, .02)
    belt(m, U, 7.25, 7.36, .02, PK2); V2 = grow(U, -.12); belt(m, V2, 7.34, 7.56, 0, 'metal_painted__8c909c', 0)
    for a, b in zip(V2, V2[1:] + V2[:1]):
        d = V((b[0] - a[0], b[1] - a[1], 0)); n = V((d.y, -d.x, 0)).normalized(); e = d.normalized()*.0; p, q = V((*a, 7.49)) - d.normalized()*.02, V((*b, 7.49)) + d.normalized()*.02; beam(m, p, q, .14, RED, .34, .015); beam(m, p + up*.17, q + up*.17, .18, PK, .05, .01)
    for x in (-2.72, 2.72):
        for y in (-2.50, .98):
            slab(m, rct(x - .50, y - .46, x + .50, y + .46), 7.5, 7.62, BAND, .02); hull(m, [(x + a*k, y + b*k*.92, z) for a in (-1, 1) for b in (-1, 1) for k, z in ((.46, 7.6), (.36, 7.90))], GR, .02); [m.box((x + a - .125, y + b - .11, 7.88), (x + a + .125, y + b + .11, 7.925), S_('5c9cd8'), .01) for a in (-.15, .15) for b in (-.14, .14)]
    for y in (-.3, .3, .9): m.box((-1.5, y - .03, 7.56), (1.5, y + .03, 7.58), GR, 0)
    for x in (-1.37, 1.37): m.box((x - .32, -4.0, .2), (x + .32, -2.9, 2.35), PK, .03); m.box((x - .35, -4.03, .2), (x + .35, -2.9, .62), 'plaster__9c98a0', .02); m.box((x - .335, -4.015, 1.30), (x + .335, -2.9, 1.40), PK2, .01)
    m.box((-1.06, -3.1, .2), (1.06, -2.9, 2.4), BLACK, 0); m.box((-1.06, -3.9, .2), (1.06, -3.0, .262), 'plaster__9c98a0', .01)
    hull(m, [(x*k, y, z) for x in (-1, 1) for k, y, z in ((1.56, -4.12, 2.33), (1.69, -4.0, 2.33), (1.69, -2.31, 2.33), (1.56, -4.12, 2.70), (1.69, -4.0, 2.70), (1.60, -3.9, 2.86), (1.69, -2.31, 2.86))], RED, .02); m.box((-1.60, -4.14, 2.30), (1.60, -2.6, 2.38), PK, .01); [m.box((x - .2, -4.15, 2.47), (x + .2, -4.10, 2.63), 'lamp__d87828', .015) for x in (-.52, .52)]
    for x in (-2.72, 2.72): m.box((x - .9, -3.96, .12), (x + .9, -3.5, .30), 'plaster__9c98a0', .02); m.box((x - .80, -3.88, .28), (x + .80, -3.56, .36), f_('5c8c40'), .02); [m.ball((x + i*.26, -3.72, .38), .14, f_(('5c8c40', '74a04c')[i % 2]), (1, .8, .8), n=1, smooth=False) for i in range(-3, 4)]
    roof = [(-3.75, 6.9), (-.55, 8.0), (.55, 8.0), (3.75, 6.9)]; m.prism([(-3.75, .12)] + roof + [(3.75, .12)], 1.86, 3.48, BR, .02); [m.box((x - .06, 3.44, .12), (x + .06, 3.52, 6.9), 'metal_painted__60443c', .01) for x in (-3.4, -2, -.6, .6, 2, 3.4)]
    for x0, z0, x1, z1 in ((-3.8, 6.92, -.5, 8.05), (3.8, 6.92, .5, 8.05)):
        hull(m, [(x0, y, z0) for y in (1.84, 3.52)] + [(x1, y, z1) for y in (1.84, 3.52)] + [(x0, y, z0 - .1) for y in (1.84, 3.52)] + [(x1, y, z1 - .1) for y in (1.84, 3.52)], 'metal_painted__8c6a58', .01)
        for t in (0, .25, .5, .75, 1): beam(m, (x0 + (x1 - x0)*t, 1.82, z0 + (z1 - z0)*t + .01), (x0 + (x1 - x0)*t, 3.54, z0 + (z1 - z0)*t + .01), .07, 'metal_painted__60443c', bevel=0)
    m.box((-.58, 1.80, 7.3), (.58, 3.54, 8.07), GR, .03)

# ---- ice, laid over the same houses
ICE = ('op_gem__ffffff', 'op_gem__d4ecff', 'op_gem__a4d0f0', 'op_gem__7cb0dc'); RIM, SNOW, FROST = 'flat__e4f4fc', 'op_snow__ffffff', 'op_ice__d4e8f4'; SUN = V((-.45, -.55, .70)).normalized()
def crystal(m, base, tip, r, n=6, cut=.30, rim=True, turn=.3):
    """A clear six-sided stem with an oblique point: every face one flat tone, pale edges where the light comes from."""
    a, b = V(base), V(tip); d = (b - a).normalized(); x = d.cross(V((.2, 1, .1))).normalized(); y = d.cross(x); L = (b - a).length; h = L*(1 - cut); at = lambda i, q, z: a + d*z + (x*math.cos(turn + 2*math.pi*i/n) + y*math.sin(turn + 2*math.pi*i/n))*q
    A = [at(i, r*.72, 0) for i in range(n)]; B = [at(i, r*(1.0 if i % 2 else .94), h + r*.30*math.cos(2*math.pi*i/n + turn*3)) for i in range(n)]; top = b + x*r*.10; mid = (a + b)/2
    def face(P, k):
        q = (P[1] - P[0]).cross(P[2] - P[0]); q = q.normalized() if q.length else up; c = sum(P, V((0, 0, 0)))/len(P)
        if q.dot(c - a - d*(c - a).dot(d)) < 0: P = P[::-1]; q = -q
        g = q.dot(SUN); m.quad([tuple(p) for p in P], ICE[min(3, max(0, int((.95 - g)*2.0 + k)))], smooth=False)
    for i in range(n): j = (i + 1) % n; face([A[i], A[j], B[j], B[i]], .25); face([B[i], B[j], top], -.35)
    if rim:
        w = max(.018, r*.045); [beam(m, B[i], top, w, RIM, bevel=0) for i in range(n)]; [beam(m, B[i], B[(i + 1) % n], w, RIM, bevel=0) for i in range(n)]
        for i in range(n):
            if (B[i] - mid - d*(B[i] - mid).dot(d)).normalized().dot(SUN) > -.1: beam(m, A[i].lerp(B[i], .35), B[i], w*.8, RIM, bevel=0)
def cluster(m, at, lean, big, seed, n=4, low=None):
    """One tall crystal and some small ones round its foot, all leaning outward."""
    r = random.Random(seed); o = V(at); L = V(lean); crystal(m, o, o + L, big, turn=r.random())
    for i in range(n): t = 2*math.pi*(i + r.random()*.5)/n; q = V((math.cos(t), math.sin(t), 0)); p = o + q*big*.75; crystal(m, p, p + (L*.5 + q*L.length*.22)*r.uniform(.55, 1), big*r.uniform(.34, .52), rim=i % 2 == 0, turn=r.random())
def frost(m, P, out=.5, z=.13, seed=1):
    """A crust of ice round the foot: an uneven outline, a low step."""
    r = random.Random(seed); P = [(P[i-1][0] + (P[i][0] - P[i-1][0])*t, P[i-1][1] + (P[i][1] - P[i-1][1])*t) for i in range(len(P)) for t in ((.25, .5, .75, 1) if math.dist(P[i-1], P[i]) > 2 else (1,))]; c = (sum(p[0] for p in P)/len(P), sum(p[1] for p in P)/len(P))
    def line(k): return [(p[0] + (p[0] - c[0])/max(.1, math.dist(p, c))*u, p[1] + (p[1] - c[1])/max(.1, math.dist(p, c))*u) for p in P for u in (k*r.uniform(.55, 1.0),)]
    slab(m, line(out), .0, z, FROST, .03); slab(m, line(out*.45), .0, z + .16, SNOW, .05)
def icicles(m, P, z, seed, step=.34, long=.5, out=.0):
    r = random.Random(seed)
    for a, b in zip(P, P[1:] + P[:1]):
        L = math.dist(a, b); n = int(L/step)
        for i in range(n):
            if r.random() < .35: continue
            t = (i + r.uniform(.2, .8))/n; h = long*r.uniform(.3, 1)*(1.3 if i % 4 == 0 else .8); q = .03 + h*.09; x, y = a[0] + (b[0] - a[0])*t, a[1] + (b[1] - a[1])*t; w = [(x + q*math.cos(k*2.094), y + q*math.sin(k*2.094), z) for k in range(3)]; [m.quad([w[k-1], w[k], (x, y, z - h)][::-1], ICE[(k + i) % 3], smooth=False) for k in range(3)]
def cap(m, P, z, seed, thick=.10, out=.10, long=.45): belt(m, P, z, z + thick, out, SNOW, min(.04, thick*.4)); icicles(m, grow(P, out - .03), z + .01, seed, long=long)
def pane(m, x, y0, y1, z0, z1, w=.56): m.box((x - w, y0, z0), (x + w, y1, z1), ICE[1], .06); [beam(m, (x + a, y0 - .01, z0 + b), (x + c, y0 - .01, z0 + d), .03, RIM, bevel=0) for a, b, c, d in ((-.4, .3, .1, 1.0), (.1, 1.0, -.1, 1.5), (.1, 1.0, .42, 1.2))]
def raised(m, dz): return On(m, Matrix.Translation((0, 0, dz)))
def ice_dome(m):
    dome(raised(m, .125)); A = G12(); frost(m, A, .6); cap(m, A, 4.92, 3, .09, .12); shell(m, G12(.655), 6.44, G12(.25), 6.80, SNOW); A2, B2 = grow(A, .05), grow(G12(.855), .05); shell(m, A2, .62, mix(A2, B2, .8), 1.28, SNOW); cap(m, mix(A, G12(.62), 1/3), 5.42, 4, .07, .04, .3)
    cluster(m, (-2.5, -1.7, 4.3), (-1.0, -.7, 2.2), .40, 1, 4); cluster(m, (2.4, -1.0, 4.9), (1.3, -.7, 2.7), .46, 2, 5); cluster(m, (-1.9, -3.1, .1), (-.5, -.6, 1.5), .30, 3, 4); cluster(m, (3.1, -1.6, .1), (.6, -.4, 1.3), .28, 4, 3)
def ice_tower(s):
    def build(m):
        tower(m, s); P = rct(-2.5, -3, 3.5, 3); frost(m, P, .55); cap(m, rct(-2.5, -2.5, 3.5, 2.5), 3.25, 5, .07, .13); cap(m, rct(-1.5, -2, 2.5, 2), 6.84, 6, .08, .14, .6); e, t = rct(-1.34, -1.84, 2.34, 1.84), rct(-.04, -.54, 1.04, .54); shell(m, e, 6.94, mix(e, t, .62), 7.36, SNOW); shell(m, rct(-2.06, -2.56, 3.06, 2.56), 3.30, mix(rct(-2.06, -2.56, 3.06, 2.56), rct(-1.56, -2.06, 2.56, 2.06), .7), 3.66, SNOW); pane(m, .5, -2.87, -2.5, .25, 2.06, .58)
        cluster(m, (1.9, -2.6, 1.6), (1.0, -.5, 2.3), .44, 7, 5); cluster(m, (2.6, 2.0, 2.4), (1.5, 1.2, 1.9), .40, 8, 3); cluster(m, (-2.3, -2.9, .1), (-.5, -.5, 1.6), .30, 9, 4)
    return build
def ice_hat(s):
    def build(m):
        hat(m, s); frost(m, rct(-3, -2.69, 3, 3.19), .5); cap(m, rct(-2.36, -2.34, 2.36, 2.97), 3.0, 11, .22, .22, .6); cap(m, rct(-2.5, -2.31, 2.5, 2.69), 6.37, 12, .09, .14, .6); pane(m, 0, -2.80, -2.5, .25, 2.06, .58); icicles(m, rct(-3, -2.69, 3, 3.19), 4.82, 13, long=.7)
        cluster(m, (-2.2, -2.2, 2.9), (-.7, -.7, 1.5), .34, 14, 4); cluster(m, (2.6, -2.6, .1), (.5, -.5, 1.5), .32, 15, 4); cluster(m, (1.7, 1.4, 6.3), (.5, .2, 1.3), .30, 16, 3)
    return build
def ice_hexa(s):
    def build(m):
        hexa(m, s); A = [(-.75, -1.19), (1.75, -1.19), (2.5, .69), (1.5, 2.19), (-.5, 2.19), (-1.5, .69)]; top = lambda k: [(.5 + (x - .5)*k, .44 + (y - .44)*k) for x, y in A]; frost(m, A, .5); cap(m, A, 2.89, 21, .07, .14); cap(m, A, 5.33, 22, .08, .14, .6); cap(m, top(.70), 5.72, 23, .06, .05, .25); belt(m, top(.40), 6.1, 6.17, .05, SNOW); pane(m, .5, -1.34, -1.1, .25, 2.06, .58)
        cluster(m, (1.9, -.9, 2.8), (.7, -.5, 1.6), .32, 24, 4); cluster(m, (-1.2, -.6, .1), (-.5, -.5, 1.3), .27, 25, 4)
    return build
def ice_blocks(s):
    def build(m):
        blocks(m, s, -.25); [cap(m, rct(*P), z, k, .08, .07, .45) for k, (P, z) in enumerate((((-4.5, -2.5, -.5, 2.5), 5.77), ((1, -2, 4.5, 2), 5.77)))]; [belt(m, rct(*P), z, z + .07, .07, SNOW, .03) for P, z in (((-5, -3, 0, 3), 3.74), ((.5, -2.5, 5, 2.5), 2.74))]; crystal(m, (-3.9, -2.7, 3.7), (-4.5, -3.2, 5.0), .26); crystal(m, (4.3, -2.1, 2.7), (4.9, -2.6, 4.1), .28)
    return build
def ice_dragons(light):
    def build(m):
        dragons(m, light); frost(m, [(-2.9, -2.9), (-.9, -3.7), (1.9, -3.7), (3.9, -2.9), (3.6, 1.3), (1.7, 2.7), (-.7, 2.7), (-2.6, 1.3)], .6); pane(m, .5, -3.86, -3.5, .25, 2.2, .55); C = [(-.25, -1.75), (1.25, -1.75), (2.25, -.75), (2.25, .75), (1.25, 1.75), (-.25, 1.75), (-1.25, .75), (-1.25, -.75)]; cap(m, C, 6.99, 31, .09, .26, .6)
        cluster(m, (-2.6, -2.7, .1), (-.8, -.7, 2.0), .40, 32, 5); cluster(m, (3.9, -2.2, .1), (.9, -.5, 1.7), .36, 33, 4); cluster(m, (1.6, -.9, 7.6), (1.0, -.4, 1.7), .34, 34, 3); cluster(m, (-1.0, -.9, 7.2), (-.9, -.5, 1.3), .28, 35, 3)
    return build
def big_ice(m):
    """The great crystals that grew through the streets."""
    frost(m, [(2*math.cos(t), 2*math.sin(t)) for t in (2*math.pi*i/12 for i in range(12))], .7, .5); s = .1
    for a, b, r in (((.5, .2, s), (2.4, .7, 8.12), .88), ((-.3, .7, s), (-.66, 2.02, 5.23), .58), ((.1, -.5, s), (.56, -.6, 4.12), .50), ((1.2, .1, s), (2.83, .1, 3.03), .44), ((1.2, 1.0, s), (3.01, 2.4, 2.85), .40), ((-.9, -.5, s), (-1.9, -1.2, 2.9), .40), ((.9, -1.1, s), (1.5, -2.1, 2.1), .32), ((-.5, -1.2, s), (-.9, -2.0, 1.7), .28), ((-1.3, .5, s), (-2.3, .9, 1.8), .30), ((1.6, -.5, s), (2.5, -1.1, 1.5), .24)): crystal(m, a, b, r, cut=.26, turn=a[0]*3 + .2)
THINGS = {'o12_135': dome, 'o12_137': lambda m: tower(m, STEEL), 'o12_138': lambda m: tower(m, STONE), 'o12_139': lambda m: hat(m, STEEL), 'o12_140': lambda m: hat(m, STONE), 'o12_141': lambda m: hexa(m, STEEL), 'o12_142': lambda m: hexa(m, STONE), 'o12_144': lambda m: blocks(m, STEEL), 'o12_145': lambda m: blocks(m, STONE), 'o12_143': lambda m: dragons(m, -1), 'o12_158': lambda m: dragons(m, 1), 'o12_263': leaf_door, 'o13_100': mall,
          'o12_336': ice_dome, 'o12_338': ice_tower(STEEL), 'o12_339': ice_tower(STONE), 'o12_340': ice_hat(STEEL), 'o12_341': ice_hat(STONE), 'o12_342': ice_hexa(STEEL), 'o12_343': ice_hexa(STONE), 'o12_344': ice_blocks(STEEL), 'o12_345': ice_blocks(STONE), 'o12_346': ice_dragons(-1), 'o12_392': ice_dragons(1), 'o12_347': big_ice}
if __name__ == '__main__': make(THINGS)
