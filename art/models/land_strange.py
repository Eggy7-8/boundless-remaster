"""Rules for the Strange House: the hall (map677 + 678 and its later states 680, 683, 684, 760), the library (679, 681), the girl's room as it was (682) and the four torn ones (761-764).
Each room is built as one, by hand, from the old piece's measures. The floor is the calm, lighter part; what blocks is darker. The moon stands in the windows behind the camera."""
from land_rooms import *
from land_relief import tinted
P_ = lambda c: tinted('plaster', c)
W_ = lambda c: 'wood__' + c
C_ = lambda c: 'carpet__' + c
PAPER, PAPER2, LATH, LATH2 = P_('c8c4ae'), P_('aeaa98'), P_('7c776e'), 'wood__4e4038'
SKIRT, SKIRT2 = W_('7a6450'), W_('a08c70')
OAK, OAK2, DARK, BLACK = W_('9a6a2e'), W_('b98a42'), W_('4c3022'), 'flat__0b0c12'
BOARDS = [W_(c) for c in ('a67a66', 'ae8570', 'a0745f', 'b08a72')]; BED = W_('4a3630'); HOLE, HOLE2 = 'flat__23212b', W_('40383a'); RIM = [W_('5e483e'), W_('66504a')]
MOON, MOON2 = 'beam__9cb8f0', 'beam__c4d6ff'
full = lambda p: 1

# ---- parts
def blot(m, P, z, mat, M=None, **k):
    """A flat patch with corners P; on the floor at height z, or by M on a wall (x along, y up, z towards the room)."""
    P = P if area(P) > 0 else P[::-1]; bm = bmesh.new(); bm.faces.new([bm.verts.new((*p, z)) for p in P]); bmesh.ops.triangulate(bm, faces=bm.faces[:]); m.add(bm, mat, M=M, smooth=False, **k)
def ragged(x0, y0, x1, y1, seed, n=14, bite=.22):
    """A torn shape in the box, in steps of a few pixels, as drawn by hand."""
    r = random.Random(seed); cx, cy, a, b = (x0 + x1)/2, (y0 + y1)/2, (x1 - x0)/2, (y1 - y0)/2; g = lambda v: round(v*16)/16
    return [(g(cx + a*q*math.cos(t)), g(cy + b*q*math.sin(t))) for t, q in ((2*math.pi*i/n, r.uniform(1 - bite*2, 1)) for i in range(n))]
def upright(a, b): M, L = along(a, b); return M @ Matrix.Rotation(math.radians(90), 4, 'X'), L      # (x, y, z) -> along the wall, up, out into the room
def panel(m, a, b, low, top, th=.25, mat=PAPER, skirt=True, rail=True, lines=True, holes=()):
    """A piece of wall from a to b (room on the right); low and top: one height, or one for each end. holes: (x, width, height) of openings that start at the floor."""
    M, L = along(a, b); l0, l1 = low if isinstance(low, tuple) else (low, low); t0, t1 = top if isinstance(top, tuple) else (top, top); at = lambda p, q, x: p + (q - p)*x/L; lo, hi = (lambda x: at(l0, l1, x)), (lambda x: at(t0, t1, x))
    X = [0]
    for x, w, h in holes: X += [x - w/2, x + w/2]
    X.append(L)
    for i in range(0, len(X), 2):
        x0, x1 = X[i], X[i+1]
        if x1 - x0 < .02: continue
        n = max(1, round((x1 - x0)/1.6))
        for j in range(n): p, q = x0 + (x1 - x0)*j/n, x0 + (x1 - x0)*(j + 1)/n; m.prism([(p, lo(p)), (q, lo(q)), (q, hi(q)), (p, hi(p))], 0, th, mat, 0, M=M)
        if skirt:
            for z0, z1, o, c in ((0, .34, .05, SKIRT), (.34, .44, .07, SKIRT2)): m.prism([(x0 - .02, lo(x0) + z0), (x1 + .02, lo(x1) + z0), (x1 + .02, lo(x1) + z1), (x0 - .02, lo(x0) + z1)], -o, .02, c, .012, M=M)
    for x, w, h in holes:
        x0, x1, z = x - w/2, x + w/2, lo(x) + h; m.prism([(x0, z), (x1, z), (x1, hi(x1)), (x0, hi(x0))], 0, th, mat, 0, M=M)
        for p, q in ((x0 - .01, x0 + .10), (x1 - .10, x1 + .01)): m.box((p, -.05, lo(x)), (q, 1.0, z), DARK, .015, M=M)
        m.box((x0, -.04, z - .08), (x1, 1.0, z + .02), DARK, .015, M=M); m.box((x0, .98, lo(x) - .02), (x1, 1.02, z), BLACK, 0, M=M); m.box((x0, 0, lo(x) - .06), (x1, 1, lo(x) - .004), BLACK, 0, M=M)
        m.cyl((x0 - .22, -.16, z + .28), (x1 + .22, -.16, z + .28), .24, OAK, 10, .02, M=M)      # the carved beam over every door
        for c in (x0 - .24, x1 + .24): m.cyl((c - .05, -.16, z + .28), (c + .05, -.16, z + .28), .27, OAK2, 10, .02, M=M)
        m.box((x0 - .05, -.14, z + .0), (x1 + .05, .02, z + .10), DARK, .012, M=M)
    if rail: m.prism([(-.02, t0 - .16), (L + .02, t1 - .16), (L + .02, t1), (-.02, t0)], -.06, .02, SKIRT2, .014, M=M)
    if lines:      # the boards under the paint: whole dark lines, a light one beside them
        z = max(l0, l1) + .44 + .42; end = min(t0, t1) - .2
        while z < end:
            for i in range(0, len(X), 2):
                x0, x1 = X[i], X[i+1]
                if x1 - x0 > .1: m.quad([(x0, -.004, z), (x1, -.004, z), (x1, -.004, z + .032), (x0, -.004, z + .032)], PAPER2, M=M)
            for x, w, h in holes:
                if z > lo(x) + h + .6: m.quad([(x - w/2, -.004, z), (x + w/2, -.004, z), (x + w/2, -.004, z + .032), (x - w/2, -.004, z + .032)], PAPER2, M=M)
            z += .5
def scar(m, a, b, x, z, w, h, seed):
    """Plaster fallen off a wall: ragged edge, grey ground, the laths behind it."""
    M, L = upright(a, b); P = ragged(x - w/2, z - h/2, x + w/2, z + h/2, seed, 16); blot(m, grow(P if area(P) > 0 else P[::-1], .05), .007, PAPER2, M); blot(m, P, .010, LATH, M); r = random.Random(seed)
    k = z - h/2 + .12
    while k < z + h/2 - .1:
        s = math.sqrt(max(0, 1 - ((k - z)/(h/2))**2))*w*.34; m.box((x - s*r.uniform(.6, 1), k, .008), (x + s*r.uniform(.6, 1), k + .07, .022), LATH2, 0, M=M); k += .17
def web(m, p, dx, dy, size=.8):
    """A cobweb in a corner under the ceiling: threads down the two walls and across."""
    p = V(p); E = [V((dx, 0, 0)), V((dx*.8, 0, -.5)), V((dx*.5, dy*.5, -.5)), V((0, dy*.8, -.5)), V((0, dy, 0))]; c = 'flat__b8bcc4'
    for e in E: m.cyl(p, p + e*size, .007, c, 3, 0)
    for k in (.35, .62, .88):
        for a, b in zip(E, E[1:]): q = p + (a + b)*.5*size*k*.86; m.cyl(p + a*size*k, q, .006, c, 3, 0); m.cyl(q, p + b*size*k, .006, c, 3, 0)
def frieze(m, path, z0, z1, **k):
    """The band of lozenges, pale and dark in turn, one a metre."""
    sweep(m, path, [(0, z0), (.25, z0), (.25, z1), (0, z1)], P_('8a7c5c'), **k); sweep(m, path, [(-.06, z0 - .04), (.1, z0 - .04), (.1, z0 + .09), (-.06, z0 + .09)], W_('8a6e3c'), soft=.015, **k); sweep(m, path, [(-.08, z1 - .09), (.33, z1 - .09), (.33, z1 + .09), (-.08, z1 + .09)], W_('54402e'), soft=.02, **k); i = 0
    for a, b in zip(path, path[1:]):
        M, L = upright(a, b); n = max(1, round(L/1.0)); w = L/n; mid = (z0 + z1)/2; h = (z1 - z0)/2 - .13
        if L < .6: i += 1; continue
        for j in range(n):
            x = (j + .5)*w; c, d = (P_('b8b08e'), P_('8c7a40')) if (i + j) % 2 else (P_('6e5f42'), P_('33322c')); blot(m, rect(x - w/2 + .04, mid - h, x + w/2 - .04, mid + h), .008, c, M); blot(m, [(x - w*.34, mid), (x, mid - h*.84), (x + w*.34, mid), (x, mid + h*.84)], .014, d, M)
        i += n
def portrait(m, a, b, x, z, tilt, w=1.5, h=1.78, seed=1):
    """A portrait nobody can be made out on any more, in a frame of light and dark blocks."""
    M, L = along(a, b); M = M @ Matrix.Translation((x, -.02, z)) @ Matrix.Rotation(math.radians(tilt), 4, 'Y'); f = .17
    m.box((-w/2 + .05, -.05, -h/2 + .05), (w/2 - .05, .02, h/2 - .05), P_('b4ab90'), 0, M=M)
    for k in range(2):
        for s in (-1, 1):
            n = 7 if k else 6; l = h if k else w
            for i in range(n):
                p, q = -l/2 + l*i/n, -l/2 + l*(i + 1)/n; c = OAK2 if (i + k) % 2 else DARK
                if k: m.box((s*(w/2 - f/2) - f/2, -.11, p), (s*(w/2 - f/2) + f/2, .0, q), c, .012, M=M)
                elif -w/2 + f*.5 < (p + q)/2 < w/2 - f*.5: m.box((max(p, -w/2 + f), -.10, s*(h/2 - f/2) - f/2), (min(q, w/2 - f), 0, s*(h/2 - f/2) + f/2), c, .012, M=M)
    U = M @ Matrix.Rotation(math.radians(90), 4, 'X'); blot(m, [(-.44, -.62), (.44, -.62), (.40, -.22), (.20, -.02), (.26, .22), (.16, .46), (-.10, .50), (-.24, .30), (-.20, .0), (-.40, -.24)], .056, P_('857a6e'), U); blot(m, [(-.10, .08), (.14, .10), (.16, .34), (-.06, .40), (-.16, .24)], .060, P_('6c6460'), U); blot(m, ragged(-.5, -.1, .0, .6, seed, 9), .062, P_('a39a84'), U)
    for s in (-1, 1): m.cyl((s*.30, -.03, h/2 - .05), (0, -.02, h/2 + .34), .012, DARK, 4, 0, M=M)
def banner(m, a, b, x, z0, z1, w, tears=1):
    """The torn blue hanging: gold border, three black and white lozenges, rags at its foot."""
    M, L = upright(a, b); blue, blue2, gold, ink, white = C_('3e4488'), C_('2c3068'), C_('a89058'), C_('16161e'), C_('a8a898'); h = z1 - z0; r = random.Random(5); foot = []; n = 9
    for i in range(n): q = x - w/2 + w*i/n; d = (.05, .75, .30, .95, .20, .10, .55, .15, 1.15)[i] if tears > 0 else (1.15, .15, .55, .10, .20, .95, .30, .75, .05)[i]; foot += [(q, z0 + d), (q + w/n*.8, z0 + d + r.uniform(0, .1))]
    P = foot + [(x + w/2, z1), (x - w/2, z1)]; bm = bmesh.new(); f = bm.faces.new([bm.verts.new((*p, .03)) for p in P]); e = bmesh.ops.extrude_face_region(bm, geom=[f]); bmesh.ops.translate(bm, vec=(0, 0, .035), verts=[v for v in e['geom'] if isinstance(v, bmesh.types.BMVert)]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bmesh.ops.triangulate(bm, faces=bm.faces[:]); m.add(bm, blue2, M=M, smooth=False)
    low = z0 + 1.25; blot(m, rect(x - w/2 + .07, low, x + w/2 - .07, z1 - .08), .070, gold, M); blot(m, rect(x - w/2 + .16, low + .09, x + w/2 - .16, z1 - .17), .073, blue, M); N = 3; s = (z1 - .2 - low - .1)/N
    for i in range(N):
        c = low + .1 + s*(i + .5)
        for k, col, d in ((1, white, .076), (.84, ink, .079), (.60, blue, .082), (.26, white, .085)): blot(m, [(x - w*.38*k, c), (x, c - s*.47*k), (x + w*.38*k, c), (x, c + s*.47*k)], d, col, M)
    m.cyl((x - w/2 - .16, z1 + .02, .09), (x + w/2 + .16, z1 + .02, .09), .055, OAK, 8, .01, M=M); [m.ball((x + s*(w/2 + .2), z1 + .02, .09), .09, OAK2, n=1, smooth=False, M=M) for s in (-1, 1)]
def niche(m, a, b, x0, x1, z, h, plates, seed):
    """A shelf in the wall: a worm-eaten board on brackets in front of a dark recess, a few plates still on it."""
    M, L = along(a, b); m.box((x0, -.012, z), (x1, .0, z + h), W_('2e2622'), 0, M=M)
    for p, q in (((x0 - .07, z - .05), (x0 + .03, z + h + .07)), ((x1 - .03, z - .05), (x1 + .07, z + h + .07)), ((x0, z + h), (x1, z + h + .09))): m.box((p[0], -.05, p[1]), (q[0], .02, q[1]), SKIRT2, .012, M=M)
    m.prism([(x0, -.02), (x1, -.02), (x1, -.50), (x1 - .5, -.57), (x1 - 1.2, -.57), (x1 - 1.5, -.46), (x1 - 2.1, -.57), (x0 + .9, -.57), (x0 + .35, -.52), (x0, -.22)], z - .02, z + .14, OAK, .02, axis='z', M=M)
    for x in (x0 + .5, (x0 + x1)/2, x1 - .5): m.prism([(0, z - .02), (-.42, z - .02), (-.06, z - .44), (0, z - .44)], x - .05, x + .05, DARK, .012, axis='x', M=M)
    for x, y, up in plates:
        T = M @ Matrix.Translation((x, y, z + .14)) @ (Matrix.Translation((0, 0, .36)) @ Matrix.Rotation(math.radians(76), 4, 'X') if up else Matrix.Identity(4)); m.lathe([(.16, 0), (.38, .045), (.38, .065), (.17, .03), (0, .03)], (0, 0, 0), 'flat__b06038', 14, M=T, smooth=False); m.lathe([(.25, .046), (.20, .040), (0, .036)], (0, 0, 0), 'flat__c87c4c', 14, M=T, smooth=False)
def boardfloor(m, regions, z, mats=BOARDS, bed=BED, w=.5, l=2.0, seed=1):
    for P in regions: slab(m, P, z - .06, z - .03, bed, 0)
    pave(m, regions, z, boards(w, l, mats, seed=seed), .012, .016, .04)
def broken(m, x0, y0, x1, y1, z, seed):
    """Boards gone: the dark under the floor, a grey heap of rubble, splinters at the edge. It can be walked over, so it stays flat."""
    P = ragged(x0, y0, x1, y1, seed, 16, .16); P = P if area(P) > 0 else P[::-1]; blot(m, grow(P, .07), z + .002, W_('6a5046')); blot(m, P, z + .005, HOLE); cx, cy = (x0 + x1)/2, (y0 + y1)/2; Q = [(cx + (p[0] - cx)*.66 + .05, cy + (p[1] - cy)*.60 - .05) for p in P]; blot(m, Q, z + .008, HOLE2); r = random.Random(seed)
    for i in range(5): t = r.uniform(0, 6.28); c = (cx + math.cos(t)*(x1 - x0)*.34, cy + math.sin(t)*(y1 - y0)*.32); m.box((c[0] - r.uniform(.05, .13), c[1] - .05, z), (c[0] + r.uniform(.05, .13), c[1] + .05, z + .03), r.choice((HOLE2, RIM[0], RIM[1])), .008)
def dust(m, x, y, w, d, z, seed):
    """A drift of dust: one shade lighter than the boards, never on the way through."""
    r = random.Random(seed); blot(m, ragged(x - w/2, y - d/2, x + w/2, y + d/2, seed, 15, .2), z + .003, W_('a48f80'))
    for i in range(9): a, b, c = x + r.uniform(-.6, .6)*w, y + r.uniform(-.6, .6)*d, r.choice((.03, .05, .08)); blot(m, rect(a - c, b - .03, a + c, b + .03), z + .006, W_('b4a292'))
def moonlight(m, x0, y0, x1, y1, z, rows=2):
    """The windows' panes on the floor: two across; one of them is cracked."""
    w, h = (x1 - x0)/2, (y1 - y0)/rows
    for i in range(2):
        for j in range(rows):
            a, b, c, d = x0 + i*w + .09, y0 + j*h + .09, x0 + (i + 1)*w - .09, y0 + (j + 1)*h - .09; blot(m, rect(a, b, c, d), z + .020, MOON, sway=full); blot(m, rect(a + .09, b + .09, c - .09, d - .09), z + .026, MOON2, sway=full)
def beam3(m, a, b, w, h, mat, bevel=.02, lift=0):
    """A straight bar with a cut section from a to b, also up a slope."""
    a, b = [V(p) + V((0, 0, lift)) for p in (a, b)]; d = b - a; flat = d.xy.length; M = Matrix.Translation(a) @ Matrix.Rotation(math.atan2(d.y, d.x), 4, 'Z') @ Matrix.Rotation(-math.atan2(d.z, flat), 4, 'Y'); m.box((-.02, -w/2, 0), (d.length + .02, w/2, h), mat, bevel, M=M)
def balustrade(m, P, step=.5, end=(True, True)):
    """Turned dark posts with a light inlay under a broad worn handrail (its top .74 over the floor)."""
    for a, b in zip(P, P[1:]):
        a, b = V(a), V(b); L = (b - a).xy.length; n = max(1, round(L/step)); beam3(m, a, b, .25, .13, OAK, .025, .60); beam3(m, a, b, .15, .05, OAK2, .01, .725); beam3(m, a, b, .16, .07, DARK, .012, .02)
        for i in range(n):
            p = a.lerp(b, (i + .5)/n); m.box(p + V((-.075, -.075, 0)), p + V((.075, .075, .62)), DARK, .015); m.box(p + V((-.045, -.085, .16)), p + V((.045, .085, .48)), OAK2, .01); m.box(p + V((-.085, -.045, .16)), p + V((.085, .045, .48)), OAK2, .01)
    for p, e in zip((P[0], P[-1]), end):
        if e: p = V(p); m.box(p + V((-.16, -.16, -.02)), p + V((.16, .16, .86)), DARK, .025); m.box(p + V((-.20, -.20, .80)), p + V((.20, .20, .90)), OAK, .03); m.ball(p + V((0, 0, .99)), .13, OAK2, n=1, smooth=False)
def rug_rings(m, P, z, rings, lift=.012):
    """A torn carpet of bands, one in the other."""
    P = P if area(P) > 0 else P[::-1]; cx, cy = sum(p[0] for p in P)/len(P), sum(p[1] for p in P)/len(P); slab(m, P, z - .02, z + lift, C_(rings[0]), 0)
    for i, c in enumerate(rings[1:]): k = 1 - (i + 1)/len(rings)*.95; blot(m, [(cx + (p[0] - cx)*k, cy + (p[1] - cy)*k) for p in P], z + lift + .003*(i + 1), C_(c))

# ---- the hall
GREYS = ('3c3e46', '7c4444', 'a09890', '6c645e', 'a09890', '77706a', '46484e', '6c6a5c', '48665a', 'a09890')
LOW = -.12; MID = 2.88; HIGH = 3.88; TOP = 6.88; END = 7.88
def hall(land):
    """Both halves are one room 36 m wide; 677 holds it up to x = 16, 678 the rest (it stands 32 m further east)."""
    east = land.name in ('map678', 'map684', 'map760'); later = land.name in ('map680', 'map683', 'map684', 'map760'); yw = 2.0 if later else 1.69; ye = 2.0 if later else 1.56; m = On(land.m, Matrix.Translation((-32, 0, 0))) if east else land.m
    lower = [rect(-15.44, -12, -11.19, -9), rect(-11.19, -12, -10.75, -2.5), rect(-10.75, -12, -9, -5.5), rect(-10.75, -3.5, -9, -2.5), rect(-9, -12, -6.81, -2.5), rect(-11, -13, -6.81, -12), rect(-6.81, -13, -5.81, -3.5), rect(-5.81, -14, .19, -4.5), rect(.19, -14, 4.81, -8), rect(4.81, -14, 10.81, -4.5), rect(10.81, -13, 11.81, -3.5), rect(11.81, -13, 14, -2.5), rect(14, -12, 15.75, -5.5), rect(14, -3.5, 15.75, -2.5), rect(15.75, -12, 16, -2.5)]
    front = [(-15.12, -12), (-15.12, -13), (-10.5, -13), (-10.5, -14), (-5.5, -14), (-5.5, -15), (.3, -15), (.3, -14), (-5.81, -14), (-5.81, -13), (-11, -13), (-11, -12)]
    if not east:
        boardfloor(m, lower, LOW)
        for P in ([rect(-15.12, -13, -11, -12), rect(-10.5, -14, -5.81, -13), rect(-5.5, -15, 0, -14), rect(5, -15, 10.5, -14), rect(10.81, -14, 15.5, -13), rect(14, -13, 16, -12)]): pave(m, [P], LOW + .004, boards(.5, 1.0, RIM, seed=3), .012, .016); slab(m, P, LOW - .5, LOW - .03, BED, 0)      # the dark border under the windows
        stone = [(.45, -16), (4.55, -16), (4.55, -13.4), (5.06, -12.6), (5.06, -11), (4.2, -9.95), (.8, -9.95), (-.06, -11), (-.06, -12.6), (.45, -13.4)]; slab(m, grow(stone, .48), LOW - .5, LOW + .012, P_('8c8470'), .012); border(m, grow(stone, .48), .16, LOW, LOW + .03, P_('a89e86')); pave(m, [stone], LOW + .022, squares(1.0, [P_(c) for c in ('b0a684', 'a89e7e', 'b6ac8c')], pick=lambda i, j: i*2 + j*5), .016, .014)
        for x, y, s in ((3.1, -14.6, 3), (1.3, -12.2, 4), (4.0, -11.6, 5)): blot(m, ragged(x - .42, y - .38, x + .42, y + .38, s, 10), LOW + .026, P_('7d8488')); m.quad([(x - .42, y + .1, LOW + .028), (x - .95, y + .52, LOW + .028), (x - .92, y + .55, LOW + .028), (x - .40, y + .16, LOW + .028)], P_('7a7058'))
        for k, B in enumerate(((-13.5, -10.3, -12.1, -9.3), (-10.3, -12.9, -7.6, -12.1), (10.2, -12.0, 12.4, -9.9), (6.0, -13.9, 8.4, -13.2), (-4.6, -6.6, -2.9, -5.8), (9.0, -5.6, 10.2, -4.9))): broken(m, B[0], B[1], B[2], B[3], LOW, 20 + k)
        boardfloor(m, [rect(-15.44, -6, -11.19, yw), rect(-11.19, -2.5, -9, yw), rect(14, -2.5, 16, ye)], MID, seed=7); boardfloor(m, [rect(-8, -2.5, -7.19, yw), rect(-7.19, -2.5, 12.19, 2.5), rect(-6.81, -3.5, 11.81, -2.5), rect(-5.81, -4.5, 10.81, -3.5), rect(.19, -5, 4.81, -4.5), rect(-1.18, 2.5, 6.2, 3.5), rect(12.19, -2.5, 13, ye)], HIGH, seed=11)
        for k, B in enumerate(((-15.3, -1.2, -14.0, .3, MID), (-5.9, -1.3, -4.4, .6, HIGH), (5.3, -2.4, 7.6, -1.1, HIGH))): broken(m, *B, 30 + k)
        # the steps
        solid = lambda x0, x1, y0, y1, z0, z1, n, t=m: (stairs(t, x0, x1, y0, y1, z0, z1, n, W_('a87c3c'), W_('5a3420'), W_('c49a54')), t.prism([(y0 + .06, z0 - .1), (y1, z0 - .1), (y1, z1 - .1)], x0, x1, DARK, 0, axis='x'))
        solid(.60, 4.40, -8, -5, LOW, HIGH, 9); solid(-15.44, -11.72, -9, -6, LOW, MID, 7)
        for x in (.19, 4.40): m.prism([(-8, LOW), (-5, LOW), (-5, HIGH), (-8, LOW + .06)], x, x + .41, DARK, .01, axis='x')
        m.prism([(-9, LOW), (-6, LOW), (-6, MID), (-9, LOW + .06)], -11.74, -11.19, DARK, .01, axis='x')
        solid(-yw, 2.5, -9, -8, MID, HIGH, 3, On(m, place(0, 0, 0, -90))); solid(-2.5, ye, -14, -13, MID, HIGH, 3, On(m, place(0, 0, 0, 90)))
        # walls under the gallery
        panel(m, (-11.19, -9), (-11.19, -6), LOW, (LOW + .1, MID), skirt=False, lines=False); panel(m, (-11.19, -6), (-11.19, -2.5), LOW, MID); panel(m, (-11.19, -2.5), (-9, -2.5), LOW, MID); panel(m, (-9, -2.5), (-8, -2.5), LOW, (MID, HIGH), lines=False); panel(m, (-8, -2.5), (-6.81, -2.5), LOW, HIGH); panel(m, (-6.81, -2.5), (-6.81, -3.5), LOW, HIGH); panel(m, (-6.81, -3.5), (-5.81, -3.5), LOW, HIGH); panel(m, (-5.81, -3.5), (-5.81, -4.5), LOW, HIGH)
        panel(m, (-5.81, -4.5), (.19, -4.5), LOW, HIGH, holes=((3.31, 1.62, 2.38),)); panel(m, (.19, -4.5), (.19, -5), LOW, HIGH, lines=False); panel(m, (.19, -5), (.19, -8), LOW, (HIGH, LOW + .1), skirt=False, lines=False)
        panel(m, (4.81, -8), (4.81, -5), LOW, (LOW + .1, HIGH), skirt=False, lines=False); panel(m, (4.81, -5), (4.81, -4.5), LOW, HIGH, lines=False); panel(m, (4.81, -4.5), (10.81, -4.5), LOW, HIGH, holes=((2.69, 1.62, 2.38),)); panel(m, (10.81, -4.5), (10.81, -3.5), LOW, HIGH); panel(m, (10.81, -3.5), (11.81, -3.5), LOW, HIGH); panel(m, (11.81, -3.5), (11.81, -2.5), LOW, HIGH); panel(m, (11.81, -2.5), (13, -2.5), LOW, HIGH); panel(m, (13, -2.5), (14, -2.5), LOW, (HIGH, MID), lines=False); panel(m, (14, -2.5), (16, -2.5), LOW, MID)
        # the dark band along the gallery's edge
        for L, z in (([(-11.19, -6), (-11.19, -2.5), (-9, -2.5)], MID), ([(-8, -2.5), (-6.81, -2.5), (-6.81, -3.5), (-5.81, -3.5), (-5.81, -4.5), (.19, -4.5), (.19, -5)], HIGH), ([(4.81, -5), (4.81, -4.5), (10.81, -4.5), (10.81, -3.5), (11.81, -3.5), (11.81, -2.5), (13, -2.5)], HIGH), ([(14, -2.5), (16, -2.5)], MID)): sweep(m, L, [(-.04, z - .10), (.42, z - .05), (.42, z + .014), (-.04, z + .014)], RIM[0])
        # walls of the house
        for a, b, lo in (((-15.12, -13), (-15.12, -12), LOW), ((-15.44, -12), (-15.44, -9), LOW), ((-15.44, -9), (-15.44, -6), (LOW, MID)), ((-15.44, -6), (-15.44, yw), MID), ((-15.44, yw), (-9, yw), MID), ((-9, yw), (-8, yw), (MID, HIGH)), ((-8, yw), (-7.19, yw), HIGH), ((-7.19, yw), (-7.19, 2.5), HIGH), ((-1.18, 2.5), (-1.18, 3.5), HIGH), ((6.2, 3.5), (6.2, 2.5), HIGH), ((12.19, 2.5), (12.19, ye), HIGH), ((12.19, ye), (13, ye), HIGH), ((13, ye), (14, ye), (HIGH, MID)), ((14, ye), (16, ye), MID)): panel(m, a, b, lo, TOP, rail=False, lines=abs(a[0] - b[0]) + abs(a[1] - b[1]) > 1.05)
        for a, b, hole in (((-7.19, 2.5), (-1.18, 2.5), 2.69), ((-1.18, 3.5), (6.2, 3.5), 3.69), ((6.2, 2.5), (12.19, 2.5), 3.32)): panel(m, a, b, HIGH, TOP, rail=False, holes=((hole, 1.62, 2.31),))
        frieze(m, [(-15.12, -13), (-15.12, -12), (-15.44, -12), (-15.44, yw), (-7.19, yw), (-7.19, 2.5), (-1.18, 2.5), (-1.18, 3.5), (6.2, 3.5), (6.2, 2.5), (12.19, 2.5), (12.19, ye), (16, ye)], TOP, END)
        for a, b, x, z, w, h, s in (((-15.44, yw), (-9, yw), 1.0, 5.0, 1.5, 2.1, 1), ((-1.18, 3.5), (6.2, 3.5), .8, 5.7, 1.1, 1.5, 2), ((-11.19, -2.5), (-9, -2.5), 1.15, 1.5, 1.7, 1.3, 3), ((4.81, -4.5), (10.81, -4.5), 4.9, 1.9, 1.7, 1.9, 4), ((-15.44, -12), (-15.44, -9), .8, 2.1, 1.0, 1.8, 6), ((-7.19, 2.5), (-1.18, 2.5), .8, 5.9, .9, 1.0, 7), ((14, ye), (16, ye), .9, 5.5, 1.4, 1.9, 8)): scar(m, a, b, x, z, w, h, s)
        for p, dx, dy in (((-15.40, yw - .04, TOP - .05), 1, -1), ((-7.15, 2.46, TOP - .05), 1, -1), ((6.16, 3.46, TOP - .05), -1, -1), ((-11.15, -2.54, MID - .2), 1, -1), ((10.77, -4.54, HIGH - .2), -1, -1), ((.15, -4.54, HIGH - .2), -1, -1)): web(m, p, dx, dy)
        # furniture that stays
        balustrade(m, [(-11.62, -9, LOW), (-11.62, -6, MID), (-11.62, -2, MID), (-9, -2, MID), (-8, -2, HIGH), (-6.31, -2, HIGH), (-6.31, -3, HIGH), (-5.25, -3, HIGH), (-5.25, -4, HIGH), (-3.95, -4, HIGH)], end=(True, False)); balustrade(m, [(-2.4, -4, HIGH), (.40, -4, HIGH), (.40, -5, HIGH), (.40, -8, LOW)], end=(False, True)); balustrade(m, [(4.60, -8, LOW), (4.60, -5, HIGH), (4.60, -4, HIGH), (9.4, -4, HIGH)], end=(True, False)); balustrade(m, [(10.85, -3, HIGH), (11.56, -3, HIGH), (11.56, -2, HIGH), (13, -2, HIGH), (14, -2, MID), (16, -2, MID)], end=(False, False))
        for x, y, z, t, l in ((-3.75, -4.0, HIGH + .05, 24, .7), (-2.9, -3.75, HIGH + .05, -60, .45), (9.9, -3.9, HIGH + .05, 30, 1.1), (10.5, -3.45, HIGH + .05, -30, .5)): m.box((-l/2, -.07, 0), (l/2, .07, .10), OAK if l > .6 else DARK, .02, M=place(x, y, z, t))      # the broken pieces lie where they fell
        niche(m, (-15.44, -6), (-15.44, yw), 1.88, 6.46, 4.96, 1.10, ((3.35, -.30, False), (4.2, -.34, True)) if not later else ((3.35, -.30, False),), 1)
        slab(m, arc(-14.9, 1.0, .46, 20, 250, 10), MID, MID + .03, 'flat__b06038', .01); slab(m, arc(-14.5, .6, .40, 200, 330, 8), MID, MID + .03, 'flat__c87c4c', .01)      # a plate in two halves under the shelf
        banner(m, (-15.44, -12), (-15.44, yw), 2.63, 3.3, 9.22 - 2.5, 2.85)
        if later: portrait(m, (-15.44, yw), (-9, yw), 3.22, 4.28, 17, seed=3); blot(m, ragged(2.5, 4.34, 4.3, 6.1, 9, 16, .1), .012, P_('8a8578'), upright((-15.44, yw), (-9, yw))[0])
        else: portrait(m, (-15.44, yw), (-9, yw), 3.5, 5.17, -3)
        portrait(m, (11.81, -2.5), (16, -2.5), 1.37 - .0, 2.14, 10 if later else 2, seed=6)
        rug_rings(m, [(-9.32, -11.86), (-9.1, -11.64), (-7.49, -11.57), (-7.4, -11.78), (-4.46, -11.65), (-4.83, -10.38), (-4.87, -9.18), (-4.32, -7.16), (-6.35, -7.22), (-7.57, -6.99), (-7.83, -7.71), (-8.3, -8.16), (-9.08, -8.75), (-8.86, -10.17)], LOW, GREYS)
        rug_rings(m, [(8.01, -10.69), (12.52, -10.69), (12.52, -8.19), (12.27, -8.19), (12.73, -5.98), (13.01, -5.69), (10.51, -5.69), (10.38, -7.59), (8.83, -8.19), (8.01, -9.18)], LOW, GREYS)
        fold = bmesh.new(); Z = [(8.01, -9.18, LOW + .04), (8.83, -8.19, LOW + .22), (10.38, -7.59, LOW + .22), (10.51, -5.69, LOW + .04)]; Y = [(8.55, -9.45, LOW + .06), (9.25, -8.75, LOW + .30), (10.72, -8.1, LOW + .30), (10.95, -5.69, LOW + .06)]; A, B = [[fold.verts.new(p) for p in q] for q in (Z, Y)]; [fold.faces.new((A[i], B[i], B[i+1], A[i+1])) for i in range(3)]; fold.normal_update(); [f.normal_flip() for f in fold.faces if f.normal.z < 0]; m.add(fold, C_('5c5650'), smooth=False)      # its corner is turned over
        moonlight(m, -7.1, -12.05, -3.65, -9.4, LOW); moonlight(m, 8.65, -12.05, 12.1, -9.4, LOW); moonlight(m, .75, -12.15, 4.25, -8.3, LOW + .02, 3)
        for x, y, w, d, z, s in ((-14.6, -11.4, 1.3, .9, LOW, 41), (-7.9, -3.2, 1.6, .9, LOW, 42), (13.4, -3.1, 1.6, .7, LOW, 43), (-11.0, 1.1, 1.8, .7, MID, 44), (10.9, 2.0, 1.9, .7, HIGH, 45), (-6.3, 2.0, 1.3, .6, HIGH, 46), (-5.1, -12.9, 1.4, .8, LOW, 47)): dust(m, x, y, w, d, z, s)
    else:
        boardfloor(m, [rect(16, -12, 16.19, -2.5), rect(16.19, -12, 20.5, -9)], LOW); P = rect(16, -13, 20.19, -12); pave(m, [P], LOW + .004, boards(.5, 1.0, RIM, seed=3), .012, .016); slab(m, P, LOW - .5, LOW - .03, BED, 0)
        boardfloor(m, [rect(16.19, -6, 20.5, ye), rect(16, -2.5, 16.19, ye)], MID, seed=7); broken(m, 18.9, -3.7, 20.3, -1.6, MID, 35)
        stairs(m, 16.74, 20.5, -9, -6, LOW, MID, 7, W_('a87c3c'), W_('5a3420'), W_('c49a54')); m.prism([(-8.94, LOW - .1), (-6, LOW - .1), (-6, MID - .1)], 16.74, 20.5, DARK, 0, axis='x'); m.prism([(-9, LOW), (-6, LOW), (-6, MID), (-9, LOW + .06)], 16.19, 16.74, DARK, .01, axis='x')
        panel(m, (16, -2.5), (16.19, -2.5), LOW, MID, lines=False); panel(m, (16.19, -2.5), (16.19, -6), LOW, MID); panel(m, (16.19, -6), (16.19, -9), LOW, (MID, LOW + .1), skirt=False, lines=False); sweep(m, [(16, -2.5), (16.19, -2.5), (16.19, -6)], [(-.04, MID - .10), (.42, MID - .05), (.42, MID + .014), (-.04, MID + .014)], RIM[0])
        for a, b, lo in (((16, ye), (20.5, ye), MID), ((20.5, ye), (20.5, -6), MID), ((20.5, -6), (20.5, -9), (MID, LOW)), ((20.5, -9), (20.5, -12), LOW), ((20.19, -12), (20.19, -13), LOW)): panel(m, a, b, lo, TOP, rail=False)
        frieze(m, [(16, ye), (20.5, ye), (20.5, -12), (20.19, -12), (20.19, -13)], TOP, END); scar(m, (20.5, -6), (20.5, -12), 4.9, 2.2, 1.1, 1.7, 12); scar(m, (16, ye), (20.5, ye), 3.7, 5.6, 1.0, 1.3, 13); web(m, (20.46, ye - .04, TOP - .05), -1, -1)
        balustrade(m, [(16, -2, MID), (16.5, -2, MID), (16.5, -6, MID), (16.5, -9, LOW)], end=(False, True)); niche(m, (20.5, ye), (20.5, -6), ye - .46, ye + 4.12, 4.85, 1.10, ((1.9 + ye, -.34, False),), 2); banner(m, (20.5, ye), (20.5, -12), ye + 9.37, 3.3, 9.22 - 2.5, 2.85, -1)
        dust(m, 19.6, .9, 1.4, .8, MID, 48); dust(m, 19.6, -11.3, 1.2, .8, LOW, 49)

# ---- the library
SHELF, SHELF2, SHELF3 = W_('5c2e1e'), W_('74402a'), W_('3a2018'); BOOKS = ('3e5560', '4c6a72', '5a3226', '2e3e4a', '6e5a3c', '3c4a3e', '7a4a34')
def volumes(m, x0, x1, y0, y1, z, h, seed):
    """Books as somebody left them: gaps, a few that lean, one or two that lie."""
    r = random.Random(seed); x = x0 + .03
    while x < x1 - .1:
        k = r.random()
        if k < .10: x += r.uniform(.15, .40); continue
        if k < .16 and x < x1 - .5:
            for i in range(r.randint(1, 3)): m.box((x, y0 + .03, z + i*.075), (x + r.uniform(.30, .40), y1, z + i*.075 + .065), F(r.choice(BOOKS)), 0)
            x += .46; continue
        w = r.uniform(.07, .13); t = h*r.uniform(.66, .92); c = r.choice(BOOKS); M = Matrix.Translation((x, 0, z)) @ Matrix.Rotation(r.choice((0, 0, 0, 0, .16)), 4, 'Y'); m.box((0, y0 + r.uniform(0, .05), 0), (w - .012, y1, t), F(c), 0, M=M)
        if w > .09: m.box((-.001, y0 - .004 + .0, t*.68), (w - .011, y0 + .05, t*.76), F(tone(c, 1.5)), 0, M=M)
        x += w
def fallen(m, x, y, z, turn, c, open_=False, lean=0):
    T = place(x, y, z, turn) @ Matrix.Rotation(math.radians(lean), 4, 'X')
    if open_:
        for s in (-1, 1): m.box((0 if s > 0 else -.38, -.27, .0), (.38 if s > 0 else 0, .27, .035), F(c), .008, M=T @ Matrix.Rotation(-s*.16, 4, 'Y')); m.box((.02 if s > 0 else -.34, -.24, .03), (.34 if s > 0 else -.02, .24, .075), P_('b4ab94'), .006, M=T @ Matrix.Rotation(-s*.16, 4, 'Y'))
    else: m.box((-.30, -.22, 0), (.30, .22, .028), F(c), .006, M=T); m.box((-.28, -.20, .025), (.29, .20, .105), P_('b4ab94'), .004, M=T); m.box((-.30, -.22, .10), (.30, .22, .13), F(c), .006, M=T); m.box((-.315, -.22, 0), (-.275, .22, .13), F(tone(c, .8)), .006, M=T)
def library(land):
    m = land.m; B = [rect(-15.12, 0, 15.12, 9.5), rect(-13.75, 9.5, 13.75, 10.1)]; boardfloor(m, B, LOW, [W_(c) for c in ('a8806a', 'b08c74', 'a27a62', 'b4907a')], seed=5)
    for a, b in (((-15.12, 0), (-15.12, 9.5)), ((-15.12, 9.5), (-13.75, 9.5)), ((-13.75, 9.5), (-13.75, 10.75)), ((-13.75, 10.75), (13.75, 10.75)), ((13.75, 10.75), (13.75, 9.5)), ((13.75, 9.5), (15.12, 9.5)), ((15.12, 9.5), (15.12, 0))): panel(m, a, b, LOW, 4.9, lines=math.dist(a, b) < 20, skirt=math.dist(a, b) < 20)
    W = [(-15.12, 0), (-15.12, 9.5), (-13.75, 9.5), (-13.75, 10.75), (13.75, 10.75), (13.75, 9.5), (15.12, 9.5), (15.12, 0)]; coping(m, W, 4.9, W_('4a362c'), -.09, .33, .18, .03)
    # the wall of books: eight bays, a deep lower part with a slanting top, three shelves and carved cornices above
    X = [-13.5 + 3.375*i for i in range(9)]; y0, y1 = 9.62, 10.62
    for i, x in enumerate(X): m.box((x - .13, y0, LOW), (x + .13, y1, 1.0), SHELF, .02); m.prism([(y0, 1.0), (10.0, 1.75), (y1, 1.75), (y1, 1.0)], x - .13, x + .13, SHELF, .015, axis='x'); m.box((x - .13, 10.0, 1.7), (x + .13, y1, 4.84), SHELF, .02); m.box((x - .07, 9.985, 1.95), (x + .07, 10.02, 4.5), SHELF2, .01); m.box((x - .17, 9.93, 4.62), (x + .17, y1, 4.9), SHELF2, .025)
    for i, (a, b) in enumerate(zip(X, X[1:])):
        a += .13; b -= .13; m.box((a, 10.55, LOW), (b, y1, 4.84), SHELF3, 0); m.box((a, y0 + .04, LOW), (b, 10.5, .10), SHELF3, .01)
        for j, (z, h, y) in enumerate(((.10, .62, 9.76), (.86, .62, 9.90), (1.72, .62, 10.12), (2.52, .62, 10.12), (3.32, .62, 10.12))):
            m.box((a, y - .05, z - .06), (b, 10.56, z), SHELF2, .012); volumes(m, a, b, y, 10.5, z, h, i*17 + j)
            k = 7; w = (b - a)/k; [m.prism([(a + q*w, z + h + .12), (a + (q + 1)*w, z + h + .12), (a + (q + 1)*w, z + h + .05), (a + (q + .5)*w, z + h - .03), (a + q*w, z + h + .05)], y - .06, y - .01, SHELF, .006) for q in range(k)]
        m.box((a, 9.98, 4.10), (b, 10.56, 4.20), SHELF2, .015); m.box((a, 10.0, 4.55), (b, y1, 4.84), SHELF, .02)
    # six low shelves in the room
    for x in (-7, 0, 7):
        for y in (3.5, 6.5):
            o = On(m, place(x, y, LOW)); i = int(x + y*3); o.box((-1.81, 0, 0), (1.81, 1.0, .14), SHELF3, .015)
            for s in (-1.69, 1.69): o.box((s - .12, 0, 0), (s + .12, 1.0, 1.80), SHELF, .02)
            o.box((-1.6, .88, .1), (1.6, .98, 1.8), SHELF3, 0); o.box((-1.86, -.05, 1.74), (1.86, 1.05, 1.87), SHELF2, .025); o.box((-1.70, .12, 1.865), (1.70, .88, 1.875), SHELF, 0)
            for j, (z, h) in enumerate(((.14, .66), (.98, .62))): o.box((-1.6, .03, z - .05), (1.6, .9, z), SHELF2, .01); volumes(o, -1.57, 1.57, .10, .84, z, h, i*5 + j)
            w = 3.14/6; [o.prism([(-1.57 + q*w, .93), (-1.57 + (q + 1)*w, .93), (-1.57 + (q + 1)*w, .86), (-1.57 + (q + .5)*w, .78), (-1.57 + q*w, .86)], .0, .05, SHELF, .006) for q in range(6)]
    for k, (x, y, z, t, c, o, l) in enumerate(((-12.85, 9.2, LOW, 60, '5a3226', False, 0), (-12.2, 9.1, LOW + .02, 28, '4c6a72', True, 0), (-6.3, 9.5, LOW + .12, 4, '5a3226', False, 62), (-5.45, 9.45, LOW + .12, 12, '3e5560', False, 62), (-3.95, 9.55, LOW, 45, '7a4a34', False, 0), (-8.0, 3.95, 1.76, 45, '5a3226', False, 0), (-.6, 6.9, 1.76, 45, '5a3226', False, 0), (-.56, 6.85, 1.89, 28, '4c6a72', False, 0), (-1.15, 3.1, LOW + .12, 14, '5a3226', False, 62), (7.3, 3.95, 1.76, 30, '4c6a72', True, 0), (7.75, 3.95, 1.76, 45, '7a4a34', False, 0), (9.6, 9.6, LOW + .12, -14, '5a3226', False, 62), (12.95, 9.35, LOW, 45, '3e5560', True, 0))): fallen(m, x, y, z, t, c, o, l)
    for k, B in enumerate(((-14.4, 5.2, -12.6, 6.3), (3.0, 3.9, 5.1, 5.1), (12.6, 6.4, 14.7, 7.6), (-10.6, .9, -8.3, 1.9), (1.0, .8, 3.0, 1.8))): broken(m, *B, LOW, 60 + k)
    scar(m, (-15.12, 0), (-15.12, 9.5), 2.0, 2.0, 1.9, 2.2, 21); scar(m, (15.12, 9.5), (15.12, 0), 1.6, 2.2, 1.8, 2.0, 22); web(m, (-15.08, 9.46, 4.75), 1, -1); web(m, (15.08, 9.46, 4.75), -1, -1)
    for x in (-14.43, 14.43):      # three small pictures one over the other
        for j in range(3): z = 1.72 + j*.62; M = place(x, 9.5, z, 0) @ Matrix.Rotation((.10, 0, -.14)[j], 4, 'Y'); m.box((-.24, -.06, -.22), (.24, 0, .22), W_('8a8470'), .015, M=M); m.box((-.16, -.07, -.14), (.16, -.02, .14), P_('5c584e'), .006, M=M)
    moonlight(m, -5.9, .2, -2.5, 2.9, LOW); moonlight(m, 4.3, .2, 7.7, 2.9, LOW)
    for x, y, w, d, s in ((-14.3, 8.9, 1.2, .8, 51), (14.3, 1.0, 1.1, 1.4, 52), (-4.9, 8.4, 1.5, .6, 53), (4.2, 8.6, 2.0, .6, 54)): dust(m, x, y, w, d, LOW, s)
    sweep(m, [(15.3, 0), (-15.3, 0)][::-1], [(-.3, LOW - .5), (.0, LOW - .5), (.0, LOW + .012), (-.3, LOW + .012)], W_('4a362c'))

# ---- the girl's room: whole and blue in the dream, red and torn in the four others
def zigzag(m, M, L, z, h, step, mat, up=.03):
    n = round(L/step); w = L/n; t = .045
    for i in range(n):
        for a, b in (((i*w, z), ((i + .5)*w, z + h)), (((i + .5)*w, z + h), ((i + 1)*w, z))): blot(m, [(a[0], a[1] - t), (b[0], b[1] - t), (b[0], b[1] + t), (a[0], a[1] + t)], up, mat, M)
def chamber(land):
    whole = land.name == 'map682'; flip = land.name in ('map762', 'map764'); m = land.m; x0, x1, y0, yb = -15.25, -1.75, 3.02, 15.81 if whole else 15.75; top = 3.25 if whole else 3.0
    cloth, edge, band, line, gold, dark = [C_(c) for c in (('3c4c98', '28346a', '4658ac', 'd4d4cc', 'c8b060', '241c2c') if whole else ('7e4a50', '54323a', '983a40', 'c4bcac', 'b89a58', '2c1a1c'))]; oak, oak2 = (W_('a87630'), W_('c8964a')) if whole else (W_('846432'), W_('a07c40'))
    mats = [W_(c) for c in (('c49460', 'cc9e6a', 'bc8c58', 'd0a470') if whole else ('9c8462', 'a48c6a', '947c5a', 'aa9270'))]; boardfloor(m, [rect(x0, y0, x1, yb), rect(-9.95, 2.15, -7.05, y0)], LOW, mats, W_('5c4430' if whole else '463a2e'), .5, 1.6, 3)
    for a, b in (((x0, y0), (x0, yb)), ((x0, yb), (x1, yb)), ((x1, yb), (x1, y0))):
        M, L = upright(a, b); m.box((0, LOW, -.25), (L, top, 0), edge, 0, M=M); n = round(L/4.4); w = L/n
        for i in range(n):      # the cloth is hung in fields with a round shoulder at each end
            p, q = i*w + .10, (i + 1)*w - .10; r = .55
            for z, zz, s in ((LOW + .10, .66, .30), (1.47, top - .1, r)): blot(m, [(p, z), (q, z)] + [(q - s + s*math.cos(t), zz - s + s*math.sin(t)) for t in (0, .5, 1.0, 1.57)] + [(p + s - s*math.cos(t), zz - s + s*math.sin(t)) for t in (1.57, 1.0, .5, 0)], .008, cloth, M)
        for z, zz, c, o in ((.70, 1.43, band, .02), (.70, .80, gold, .030), (.82, .86, line, .026), (1.32, 1.43, dark, .032)): m.box((0, z, 0), (L, zz, o), c, 0, M=M)
        zigzag(m, M, L, .94, .28, .5, line, .024); m.box((0, LOW, 0), (L, LOW + .09, .05), DARK, .012, M=M)
    # carved beams: one along the back, a round one over each side
    m.box((x0, 15.38, 2.10 if whole else 1.88), (x1, yb + .25, top + .0), oak, .03); m.box((x0, 15.33, top - .22), (x1, yb + .3, top + .02), oak2, .03); m.box((x0, 15.35, 2.10 if whole else 1.88), (x1, 15.5, 2.22 if whole else 2.0), oak2, .02); n = 9; w = (x1 - x0)/n; z = (top + (2.10 if whole else 1.88))/2 - .04
    for i in range(n): x = x0 + (i + .5)*w; k = 1.25 if i == n//2 else .9; m.prism([(x - .42*k, z), (x - .18*k, z - .14*k), (x + .18*k, z - .14*k), (x + .42*k, z), (x + .18*k, z + .14*k), (x - .18*k, z + .14*k)], 15.34, 15.42, oak2, .015); m.box((x - .07, 15.32, z - .07), (x + .07, 15.4, z + .07), DARK, .012)
    for x in (x0 + .22, x1 - .22): m.cyl((x, y0 - .05, top + .24), (x, yb + .2, top + .24), .25, oak, 10, .02); [m.cyl((x, y - .06, top + .24), (x, y + .06, top + .24), .28, oak2, 10, .02) for y in (y0 + .1, 6.2, 9.4, 12.6)]
    coping(m, [(x0, y0), (x0, yb), (x1, yb), (x1, y0)], top + .02, W_('3a2c28'), .0, .33, .2, .03)
    # the mat at the door, the sill
    m.box((-9.70, 2.50, LOW), (-7.30, 3.48, LOW + .06), C_('332c2c'), .015); m.box((-9.51, 2.56, LOW), (-7.49, 3.42, LOW + .085), C_('a89868' if not whole else 'c0ac78'), .012); z = LOW + .088
    for k, c in ((.88, '6e6454'), (.62, 'a89868'), (.34, '6e6454')): blot(m, [(-8.5 - .95*k, 2.99), (-8.5, 2.99 - .40*k), (-8.5 + .95*k, 2.99), (-8.5, 2.99 + .40*k)], z + (1 - k)*.01, C_(c))
    for a, b in (((x0 - .2, y0), (-9.95, y0)), ((-9.95, y0), (-9.95, 2.15)), ((-9.95, 2.15), (-7.05, 2.15)), ((-7.05, 2.15), (-7.05, y0)), ((-7.05, y0), (x1 + .2, y0))): sweep(m, [a, b], [(-.22, LOW - .5), (0, LOW - .5), (0, LOW + .012), (-.22, LOW + .012)], W_('3a2c28'))
    if whole:      # the carpet with the crescent moon
        z = LOW; R = lambda d: rect(-12 + d, 8 + d, -5 - d, 13 - d); slab(m, R(0), z - .02, z + .03, C_('4c7c9c'), .012); blot(m, R(.16), z + .033, C_('5a8c84')); blot(m, R(.24), z + .036, C_('d0d0b4')); blot(m, R(.68), z + .039, C_('84846a')); blot(m, R(.94), z + .042, C_('c4b860')); blot(m, R(1.02), z + .045, C_('8c8c6c')); blot(m, R(1.34), z + .048, C_('c4b860')); blot(m, R(1.44), z + .051, C_('96987a'))
        for x in [-11.5 + i for i in range(7)]: [blot(m, rect(x - .16, y - .13, x + .16, y + .13), z + .040, C_('8c8478')) for y in (8.46, 12.54)]
        for y in [9.2 + i*1.3 for i in range(3)]: [blot(m, rect(x - .13, y - .16, x + .13, y + .16), z + .040, C_('8c8478')) for x in (-11.54, -5.46)]
        disc(m, -8.5, 10.5, 1.02, z + .054, C_('dccf70'), n=28); disc(m, -8.38, 10.62, .84, z + .058, C_('96907c'), n=28); return
    X = (lambda x: -17 - x) if flip else (lambda x: x); S = lambda P: [(X(x), y) for x, y in P]; z = LOW
    rug_ = [(-12.53, 13.38), (-12.53, 7.62), (-8.5, 7.62), (-6.77, 7.9), (-5.2, 8.2), (-4.6, 8.9), (-4.47, 9.39), (-4.47, 10.08), (-4.75, 10.3), (-4.62, 10.9), (-4.9, 11.5), (-4.47, 12.56), (-4.47, 13.38)]; slab(m, S(rug_), z - .02, z + .03, C_('26262c'), 0); low = lambda x: 7.9 + max(0, x + 9.5)*.13; I = (-12.2, -4.95); N = 24
    def stripe(t0, t1, c, o, a=I[0], b=I[1]):
        """Bands across the carpet; towards the torn corner they bend with the cloth."""
        L = [(a + (b - a)*i/8) for i in range(9)]; y = lambda x, t: low(x) + (13.08 - low(x))*t; blot(m, S([(x, y(x, t0)) for x in L] + [(x, y(x, t1)) for x in L[::-1]]), z + o, C_(c))
    stripe(0, 1, 'b0a48e', .034)
    for t0 in (.02, .43, .84):
        stripe(t0, t0 + .14, '1e1a20', .038)
        for i in range(12): a = I[0] + .15 + i*.60; stripe(t0 + .005, t0 + .135, '7c3038', .042, a, a + .30)
    for t in (.21, .30, .37, .62, .71, .78): stripe(t, t + .035, '8c404a', .038)
    f = bmesh.new(); A = [f.verts.new(p) for p in ((X(-6.2), 7.98, z + .04), (X(-5.25), 8.55, z + .40), (X(-4.85), 8.75, z + .40), (X(-4.45), 9.5, z + .04), (X(-4.75), 8.15, z + .05))]; [f.faces.new([A[i] for i in q]) for q in ((0, 4, 1), (1, 4, 2), (2, 4, 3))]; B_ = [f.faces.new([A[i] for i in q]) for q in ((0, 1, 2, 3),)]; f.normal_update(); [g.normal_flip() for g in f.faces if g.normal.z < 0]; m.add(f, C_('3a363c'), smooth=False)      # the corner that stands up
    blot(m, S(ragged(-10.6, 8.2, -8.0, 9.6, 71, 13)), z + .046, C_('4a2c30')); blot(m, S(ragged(-7.3, 11.3, -5.6, 12.6, 72, 12)), z + .046, C_('54383a'))
    a, b = ((x0, y0), (x0, yb)) if not flip else ((x1, yb), (x1, y0)); M, L = upright(a, b); u = (lambda y: y - y0) if not flip else (lambda y: yb - y)
    for P, k in ((ragged(u(8.0) - 1.1, -.06, u(8.0) + 1.1, .66, 81), 0), (ragged(u(5.6) - .7, 1.6, u(5.6) + .8, 2.7, 82), 0)): blot(m, grow(P if area(P) > 0 else P[::-1], .05), .034, edge, M); blot(m, P, .037, LATH, M)
    M, L = upright((x0, yb), (x1, yb)); c = 11.05 if not flip else L - 11.05; P = ragged(c - 1.0, 1.10, c + 1.0, 1.84, 83, 15); blot(m, grow(P if area(P) > 0 else P[::-1], .05), .036, edge, M); blot(m, P, .040, LATH, M); [m.box((c - .6, 1.26 + i*.2, .04), (c + .55, 1.33 + i*.2, .055), LATH2, 0, M=M) for i in range(2)]
    for x, y, w, d, s in ((-14.3, 6.3, 1.1, 1.0, 91), (-12.9, 4.6, 1.2, .6, 92), (-3.0, 9.6, 1.0, .8, 93), (-10.6, 3.5, 1.2, .5, 94), (-3.4, 14.5, 1.6, .7, 95)): dust(m, X(x), y, w, d, z, s)
    for i, (x, y, l) in enumerate(((-13.6, 9.8, 1.1), (-10.9, 6.4, 1.4), (-3.3, 6.9, .9), (-6.3, 5.0, 1.2))): x = X(x); blot(m, [(x - l/2, y), (x - l*.1, y + .05), (x + l/2, y - .02), (x + l*.2, y - .05), (x - l*.3, y - .03)], z + .004, W_('5a4838'))      # cracks along the boards
    web(m, (x0 + .05, 15.3, top - .05), 1, -1, .9); web(m, (x1 - .05, 15.3, top - .05), -1, -1, .9); moonlight(m, X(-9.9) if not flip else X(-6.4), 4.2, X(-6.4) if not flip else X(-9.9), 6.9, z)
def house(land):
    (hall if land.name in ('map677', 'map678', 'map680', 'map683', 'map684', 'map760') else library if land.name in ('map679', 'map681') else chamber)(land)
def cornice(land, slot, F):
    if land.name not in ('map682', 'map979'): sys.modules['terrain'].keep(land, slot, F)      # there the room has it already
RULES = [(r'in66_\w+', once(house)), (r'm_h06_kabe', cornice)]
