"""Mistralton's own things: the Gym, a hangar (o9_157), and what stands in the cargo office and the homes (i35_*, i0_16).
  convert/blend.sh art/models/mistralton.py [names]"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from drift_parts import *
import terrain; from land_mistralton import bird
import rooms_7, rooms_39, rooms_66, house_parts

def hangar(m):
    """Axis at x = .5. Arched roof of blue sheets in strips, grey pillars, folding blue doors that stand open in the middle, low wings on both sides."""
    X = lambda x: x + .5; grey, pale, dark, navy = metal('7f838b'), metal('a9adb4'), metal('4d5159'), metal('1d4558'); A = [(-4, 3.74), (-3.4, 3.80), (-2.75, 4.24), (-2.1, 4.64), (-1.45, 4.92), (0, 5.16), (1.45, 4.92), (2.1, 4.64), (2.75, 4.24), (3.4, 3.80), (4, 3.74)]
    # the hall: side and back walls, the dark inside, the gable
    for s in (-1, 1): m.box((X(s*3.42) - .12, -3.05, .2), (X(s*3.42) + .12, 3.2, 3.8), grey, .02)
    m.box((X(-3.4), 3.02, .2), (X(3.4), 3.2, 3.8), grey, .02); m.prism([(X(x), z - .04) for x, z in A[1:-1]], 3.05, 3.2, grey, .01); m.prism([(X(x), z - .04) for x, z in A[1:-1]], -3.06, -2.9, pale, .01)
    for x in (-1.9, -.65, .65, 1.9): m.box((X(x) - .07, -3.13, 3.7), (X(x) + .07, -3.0, 4.9 - abs(x)*.16), dark, .015)
    m.box((X(-2.7), -2.0, .2), (X(2.7), -1.9, 3.8), 'flat__14161c', 0); m.box((X(-2.7), -3.2, .14), (X(2.7), -1.9, .21), 'flat__3a3c44', 0)
    # the roof: three rows of sheets, a seam between them, a navy edge all round
    tone_ = lambda x: '5d93b8' if abs(x) < 1.5 else '4681a6' if abs(x) < 2.6 else '376c8e'
    for (x0, z0), (x1, z1) in zip(A, A[1:]):
        for k in range(3):
            y0 = -3.22 + k*2.16; n = 2 if x1 - x0 > 1.2 else 1
            for i in range(n): a, b = (x0 + (x1 - x0)*t/n for t in (i, i + 1)); za, zb = (z0 + (z1 - z0)*t/n for t in (i, i + 1)); e = .03; m.prism([(X(a + e), za), (X(b - e), zb), (X(b - e), zb + .09), (X(a + e), za + .09)], y0 + .03, y0 + 2.13, metal(tone_((a + b)/2)), .018); m.quad([(X(a + (b - a)*.18), y0 + .2, za + (zb - za)*.18 + .094), (X(a + (b - a)*.36), y0 + .2, za + (zb - za)*.36 + .094), (X(a + (b - a)*.36), y0 + 1.95, za + (zb - za)*.36 + .094), (X(a + (b - a)*.18), y0 + 1.95, za + (zb - za)*.18 + .094)], metal('72a6c8' if abs(a + b) < 3 else '5088ac' if abs(a + b) < 5.2 else '4078a0'))
    m.prism([(X(x), z + .03) for x, z in A] + [(X(x), z - .16) for x, z in A[::-1]], -3.2, 3.24, navy, 0)
    for y0, y1 in ((-3.30, -3.16), (3.2, 3.28)): m.prism([(X(x), z + .12) for x, z in A] + [(X(x), z - .22) for x, z in A[::-1]], y0, y1, navy, .02)
    # pillars, the beam with its lamps, the sign
    for s in (-1, 1):
        x = X(s*3.36); m.box((x - .40, -3.57, .2), (x + .40, -2.9, 3.74), grey, .03); m.box((x - .44, -3.59, .2), (x + .44, -2.88, .95), pale, .03)
        for d in (-.22, 0, .22): m.box((x + d - .06, -3.59, 1.05), (x + d + .06, -3.5, 3.6), dark if d else pale, .01)
    m.box((X(-2.98), -3.34, 3.02), (X(2.98), -3.0, 3.74), metal('28586e'), .03)
    for z in (3.08, 3.62): m.box((X(-2.98), -3.38, z), (X(2.98), -3.3, z + .07), metal('3f7c96'), .012)
    for x in (-2.33, -1.3, 1.11, 2.1): disc(m, (X(x), -3.33, 3.44), .19, .05, navy); disc(m, (X(x), -3.37, 3.44), .12, .05, light('ffd873'))
    m.box((X(-.58), -3.50, 2.98), (X(.58), -3.28, 4.12), metal('4a97a8'), .03); m.box((X(-.50), -3.52, 3.06), (X(.50), -3.45, 4.04), metal('2a5864'), .01); bird(m, .86, put(X(0), -3.52, 3.55), metal('86cfe0'), metal('86cfe0'), metal('86cfe0'), .035)
    # the folding doors: leaves in a zigzag, each with three sunk fields
    for s in (-1, 1):
        u, v = sorted((X(s*.84), X(s*2.98))); m.box((u, -2.88, .2), (v, -2.84, 3.1), 'flat__14161c', 0)
        xs = [.82 + i*.43 for i in range(5)] + [2.96]
        for i, (a, b) in enumerate(zip(xs, xs[1:])):
            ya, yb = (-3.12, -2.92) if i % 2 else (-2.92, -3.12); P, Q = ((X(a), ya), (X(b), yb)) if s > 0 else ((X(-b), yb), (X(-a), ya)); T, L = edge_of(P, Q); c = '2b49b4' if (i % 2 == 0) == (s > 0) else '2340a0'; m.box((0, 0, .24), (L, .06, 3.04), metal('1b2f80'), .012, M=T)
            for z0, z1 in ((.30, .78), (.84, 1.92), (1.98, 2.98)): m.box((.05, -.025, z0), (L - .05, .02, z1), metal(c), .014, M=T)
    m.box((X(-2.95), -3.16, .17), (X(2.95), -2.86, .25), steel, .012)
    # wings
    for s in (-1, 1):
        a, b = sorted((X(s*3.5), X(s*5.16))); m.box((a + .14, -2.44, .18), (b - .14, 2.3, 2.05), grey, .02); m.box((a, -2.6, .82), (a + .1, 2.5, 2.1), grey, .01) if s > 0 else m.box((b - .1, -2.6, .82), (b, 2.5, 2.1), grey, .01); m.box((a, -2.66, .18), (b, 2.56, .82), pale, .02); W = ((a + .1, -2.6), (b - .02, -2.6)) if s > 0 else ((a + .02, -2.6), (b - .1, -2.6)); band(m, *W, .95, 1.25, 2, dark, 'window'); E_ = ((b, -2.5), (b, 2.4)) if s > 0 else ((a, 2.4), (a, -2.5)); band(m, *E_, .95, 1.25, 7, dark, 'window')
        R = [(X(s*3.42), 2.86), (X(s*5.41), 2.12)]; P = [(R[0][0], R[0][1]), (R[1][0], R[1][1]), (R[1][0], R[1][1] - .16), (R[0][0], R[0][1] - .16)]; m.prism(P, -2.9, 3.13, navy, .02)
        for k in range(4):
            for q in range(2): t0, t1 = q/2 + .03, (q + 1)/2 - .02; y = -2.86 + k*1.5; L = lambda t: (R[0][0] + (R[1][0] - R[0][0])*t, R[0][1] + (R[1][1] - R[0][1])*t); p, q_ = L(t0), L(t1); m.prism([p, q_, (q_[0], q_[1] + .05), (p[0], p[1] + .05)], y, y + 1.44, metal('5a93b6' if q else '4681a6'), .014)
    x, y = X(-4.6), -2.9      # the aerial on the western wing
    m.box((x - .22, y + .25, 2.3), (x + .22, y + .69, 2.46), pale, .02); m.cyl((x, y + .47, 2.4), (x, y + .47, 3.25), .045, dark, 8, 0); m.cyl((x, y + .47, 3.2), (x, y + .47, 3.55), .055, metal('e8b428'), 8, 0)
    # the board before it
    for x in (3.02, 3.98): m.box((x - .05, -4.36, .15), (x + .05, -4.26, .7), wood('8a6a44'), .012)
    m.box((2.88, -4.37, .46), (4.13, -4.25, 1.25), wood('b08c50'), .02); m.box((2.97, -4.39, .54), (4.04, -4.33, 1.17), wood('e6c478'), .01); text_lines(m, 3.07, 3.94, .62, 1.09, -4.395, wood('7a5c3c'))

def notice(m):
    """The timetable of the flights: a blue board, three green lamps, quiet lines."""
    b = lambda a, c, k, e=.008: m.box(a, c, 'flat__' + k, e)
    b((-.81, -.12, 1.06), (.81, -.06, 2.94), '3f84c8', .02); b((-.70, -.135, 1.16), (.70, -.11, 2.84), '5c9fe4')
    for i in range(3): x = -.46 + i*.46; b((x - .17, -.15, 2.52), (x + .17, -.12, 2.74), '7cc860'); b((x - .02, -.157, 2.63), (x + .15, -.14, 2.73), 'f0e070', .004)
    b((-.60, -.15, 1.24), (.60, -.12, 2.40), 'dcebf8')
    for j in range(3):
        for i, w in enumerate((.26, .18, .30)): x = -.48 + (0, .36, .62)[i]; b((x, -.158, 1.44 + j*.32), (x + w, -.145, 1.53 + j*.32), 'a4acb8' if (i + j) % 2 else '8c96a4', .002)

C39 = {k: rooms_7.bound(f, a, b) for k, (f, a, b) in rooms_39.items.items() if k in (8, 19, 20)}
THINGS = dict(o9_157=hangar, i35_2=rooms_66.SAME['tv'], i35_8=C39[8], i35_19=C39[19], i35_20=C39[20], i35_22=notice, i35_92=rooms_7.parcel, i0_16=rooms_66.THINGS['i66_16'])
# ---- what Wind.cpp moves (convert/wind.py says where): names, pivots and measures are the old ones
HUBS = [(1.497, -.877), (11.5, -.865), (21.488, -.877)]
def fan_wall(m):
    """The hall's north wall with three great round openings; the blades turn in them."""
    wall_, panel, rim, dark = metal('4a4e57'), metal('626771'), metal('8c929c'), 'flat__0c0e13'
    m.box((-8, 3.2, -11), (31, 3.3, 5), dark, 0)
    for x0, x1 in ((-7, -3.5), (26.5, 30)): m.box((x0, .91, -11), (x1, 1.0, 5), wall_, 0)
    for cx, cz in HUBS:
        X0, X1 = 11.5 + 10*round((cx - 11.5)/10) - 5, 11.5 + 10*round((cx - 11.5)/10) + 5; A = sorted({2*pi*i/48 for i in range(48)} | {atan2(z - cz, x - cx) % (2*pi) for x in (X0, X1) for z in (-11, 5)}); bm = bmesh.new()
        def far(a): c, s = cos(a), sin(a); k = min((((X1 if c > 0 else X0) - cx)/c if abs(c) > 1e-6 else 99), (((5 if s > 0 else -11) - cz)/s if abs(s) > 1e-6 else 99)); return cx + c*k, cz + s*k
        R = [(bm.verts.new((cx + 4.4*cos(a), .91, cz + 4.4*sin(a))), bm.verts.new((far(a)[0], .91, far(a)[1]))) for a in A]
        for p, q in zip(R, R[1:] + R[:1]): bm.faces.new((p[0], p[1], q[1], q[0]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.normal_update()
        if sum(f.normal.y for f in bm.faces) > 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
        m.add(bm, wall_, smooth=False); T = put(cx, 0, cz, OUT_S)
        m.lathe([(4.50, -1.0), (4.50, -.84), (4.44, -.77), (4.28, -.77), (4.22, -.84), (4.22, -2.0)], (0, 0, 0), rim, 40, M=T, turn_by=359.99, smooth=False); m.lathe([(4.22, -1.98), (4.22, -3.2)], (0, 0, 0), metal('3a3e47'), 40, M=T @ Matrix.Diagonal((1, 1, 1, 1)), turn_by=359.99, smooth=False)
        for i in range(15): x = cx - 3.9 + i*.557; h = sqrt(max(0, 4.2**2 - (x - cx)**2)); m.box((x - .09, 3.05, cz - h), (x + .09, 3.2, cz + h), metal('262a33'), 0)
        for a in (30, 90, 150): m.box((-4.22, 2.80, -.13), (4.22, 2.98, .13), metal('454a54'), .02, M=put(cx, 0, cz) @ Matrix.Rotation(radians(a), 4, 'Y'))
        m.lathe([(.98, -3.0), (.98, -1.72), (.86, -1.56), (0, -1.56)], (0, 0, 0), rim, 20, M=T, smooth=False); emblem(m, (cx, 1.56, cz), .78, .10, metal('b03632'), metal('c4c8d0'))
    for i in range(20):      # plates on the wall, where no opening is near
        for j in range(8):
            x, z = -7 + i*1.85, -11 + j*2.0; c = [(a, b) for a in (x + .06, x + 1.79) for b in (z + .06, z + 1.94)]
            if all(math.dist(q, h) > 4.62 for q in c for h in HUBS) and all(not (x - .2 < h[0] < x + 2.05 and abs(z + 1 - h[1]) < 5.6) for h in HUBS): m.box((x + .06, .86, z + .06), (x + 1.79, .95, z + 1.94), panel, .03)
def blades(m):
    for i in range(6):
        T = Matrix.Rotation(radians(60*i + 10), 4, 'Y')
        def part(r0, r1, c):
            w, d = lambda r: .34 + (r - .95)*.135, lambda r: .30 + (r - .95)*.02; hull(m, [q for r in (r0, r1) for s in (-1, 1) for q in ((s*w(r), s*d(r) - .035, r), (s*w(r), s*d(r) + .035, r))], c, .02, M=T)
        part(.95, 3.5, metal('aab0ba')); part(3.48, 3.98, metal('e0a63c'))
def meter(m):
    """The wind meter: a grey box on a dark foot, a mast; its three blue cups are wind2_wheel."""
    m.box((.26, -.74, .25), (.74, -.26, .33), ink, .01); m.box((.28, -.72, .33), (.72, -.28, .74), metal('8d939d'), .03); m.box((.34, -.735, .44), (.66, -.71, .62), metal('dfe4e8'), .01); m.box((.47, -.742, .47), (.51, -.73, .58), metal('c8402e'), .003); m.cyl((.5, -.5, .72), (.5, -.5, 1.50), .045, metal('a9b0ba'), 8, .006); m.cyl((.5, -.5, 1.44), (.5, -.5, 1.54), .07, ink, 8, .01)
def cups(m):
    for i in range(3):
        T = Matrix.Rotation(radians(120*i + 90), 4, 'Z'); m.cyl((0, 0, 1.5), (.24, 0, 1.5), .018, metal('2a5c80'), 6, 0, M=T)
        K = T @ Matrix.Translation((.33, .06, 1.5)) @ Matrix.Rotation(radians(90), 4, 'X'); a = [(radians(q)) for q in (0, 30, 60, 90)]; m.lathe([(0, .0)] + [(.14*sin(q), .14*(1 - cos(q))) for q in a[1:]] + [(.14, .16), (.115, .16)] + [(.115*sin(q), .03 + .115*(1 - cos(q))) for q in a[::-1][1:-1]] + [(0, .03)], (0, 0, 0), metal('3a9ae0'), 10, M=K, smooth=False)
def crate(m):
    """A cargo crate of boards in a frame of stronger ones."""
    a, b = V((.12, -.73, .25)), V((.88, .51, 1.11)); W_, L_ = [wood('d49a62'), wood('c68a54'), wood('dca56c')], wood('a8683a'); t = .05; m.box(a + V((t, t, .02)), b - V((t, t, .03)), wood('5a3418'), 0)
    for i in range(6): y0 = a.y + .03 + i*(1.18/6); m.box((a.x + .03, y0 + .006, b.z - .06), (b.x - .03, y0 + 1.18/6 - .006, b.z - .018), W_[i % 3], .008)
    for s in (0, 1):
        for i in range(4):
            z = a.z + .03 + i*.2; x = a.x + .018 if s == 0 else b.x - .068; m.box((x, a.y + .03, z), (x + .05, b.y - .03, z + .188), W_[(i + s) % 3], .008, turn=False); y = a.y + .018 if s == 0 else b.y - .068; m.box((a.x + .03, y, z), (b.x - .03, y + .05, z + .188), W_[(i + s + 1) % 3], .008)
    for x in (a.x, b.x - .1):
        for y in (a.y, b.y - .1): m.box((x, y, a.z), (x + .1, y + .1, b.z), L_, .012, turn=True)
        for z in (a.z, b.z - .1): m.box((x, a.y + .1, z), (x + .1, b.y - .1, z + .1), L_, .012)
    for y in (a.y, b.y - .1):
        for z in (a.z, b.z - .1): m.box((a.x + .1, y, z), (b.x - .1, y + .1, z + .1), L_, .012)
def splinter(*B):
    """A piece of the burst crate: boards round its own middle. B: (half sizes, turns in degrees, colour)."""
    def f(m):
        for (x, y, z), (a, b, c), k in B: m.box((-x, -y, -z), (x, y, z), wood(k), .01, M=Matrix.Rotation(radians(c), 4, 'Z') @ Matrix.Rotation(radians(b), 4, 'Y') @ Matrix.Rotation(radians(a), 4, 'X'))
    return f
THINGS.update(wind0=fan_wall, wind0_blade=blades, wind2=meter, wind2_wheel=cups, wind4=crate, wind4_bit0=splinter(((.19, .18, .03), (8, 4, 0), 'd49a62'), ((.17, .035, .07), (0, 0, 88), 'a8683a')), wind4_bit1=splinter(((.05, .05, .26), (14, 10, 0), 'a8683a')), wind4_bit2=splinter(((.27, .025, .10), (0, 0, 4), 'dca56c')), wind4_bit3=splinter(((.20, .025, .10), (20, 40, 0), 'c68a54')), wind4_bit4=splinter(((.11, .025, .07), (15, 30, 10), 'd49a62')))
if __name__ == '__main__':
    from room_parts import make; make(THINGS)
