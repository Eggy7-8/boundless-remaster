"""The moving parts of Clay's mine: conveyor belts and lifts (Source/Remaster/Driftveil.cpp puts and moves them; origin = middle of the belt or of the platform's top).  bash convert/blend.sh art/models/gym_driftveil.py [names]"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from house_parts import put, disc, main
DARK, STEEL = 'metal_painted__23262e', 'metal_painted__9aa2ae'

def belt(half, along, dip, paint, trim):
    """half: half its length; along: 'x' or 'y'; dip: it goes down two metres in the middle."""
    def make(n):
        m = Model(n); turn = Matrix.Rotation(math.pi/2, 4, 'Z') if along == 'y' else Matrix(); h = half
        way = [(-h, 0), (-h + 1, 0), (-h + 3, -2), (h - 3, -2), (h - 1, 0), (h, 0)] if dip else [(-h, 0), (h, 0)]; low = [(x + (.0 if abs(x) == h else 0), z - 1) for x, z in way]
        for s in (-1, 1):
            a, b = (.63, .98) if s > 0 else (-.98, -.63); m.prism(way + low[::-1], a, b, paint, .035, M=turn); out = s*.98
            for (x0, z0), (x1, z1) in zip(way, way[1:]):      # each stretch: a rim on top, plates with bolts outside
                L = math.hypot(x1 - x0, z1 - z0); M = turn @ Matrix.Translation((x0, 0, z0)) @ Matrix.Rotation(-math.atan2(z1 - z0, x1 - x0), 4, 'Y'); deep = -1*(x1 - x0)/L; k = max(1, round(L/1.25)); side = lambda y: sorted((out, out + s*y))
                y0, y1 = side(-.09); m.box((0, y0, -.02), (L, y1, .035), trim, .015, M=M); y0, y1 = sorted((s*.63, s*.70)); m.box((0, y0, -.05), (L, y1, .03), STEEL, .012, M=M)
                for i in range(k):
                    p, q = L*i/k + .06, L*(i + 1)/k - .06; y0, y1 = side(.02)
                    for z_, w_, c in ((-.10, deep + .10, trim), (-.15, deep + .15, paint)): e = .05*(c == paint); m.box((p + e, y0 + s*e*.3, w_), (q - e, y1 + s*e*.3, z_), c, .012, M=M, segments=1)
                    for x in (p + .10, q - .10):
                        for z in (-.20, deep + .20): m.cyl((x, out, z), (x, out + s*.05, z), .03, STEEL, 6, 0, M=M)
                    m.cyl(((p + q)/2, s*.80, .0), ((p + q)/2, s*.80, .03), .035, STEEL, 6, 0, M=M)
            for e in (-1, 1):      # the drum's bearing at both ends
                c = e*(h - .5); m.cyl((c, out, -.5), (c, out + s*.06, -.5), .36, trim, 24, .02, M=turn); m.cyl((c, out, -.5), (c, out + s*.075, -.5), .25, paint, 24, .015, M=turn); y0, y1 = side(.10); m.box((c - .10, y0, -.60), (c + .10, y1, -.40), DARK, .02, M=turn)
                for t in range(6): x, z = c + .305*math.cos(t*math.pi/3), -.5 + .305*math.sin(t*math.pi/3); m.cyl((x, out, z), (x, out + s*.075, z), .022, STEEL, 6, 0, M=turn)
        # the belt: over a drum at each end, rubber with a bar every hand's width
        arc = [(h - .5 + .47*math.sin(t), -.47 + .47*math.cos(t)) for t in (math.pi*i/14 for i in range(8))]; top = [p for p in way[1:-1]]; P = [(-x, z) for x, z in arc[::-1]] + top + arc; P = [(P[0][0], -1)] + P + [(P[-1][0], -1)]
        for (x0, z0), (x1, z1) in zip(P, P[1:]): m.quad([(x0, -.63, z0 - .02), (x1, -.63, z1 - .02), (x1, .63, z1 - .02), (x0, .63, z0 - .02)], DARK, M=turn)
        far = [0]
        for p, q in zip(P, P[1:]): far.append(far[-1] + math.hypot(q[0] - p[0], q[1] - p[1]))
        k = round(far[-1]/.25)
        for i in range(k):
            t = far[-1]*(i + .5)/k; j = max(j for j in range(len(P) - 1) if far[j] <= t); (x0, z0), (x1, z1) = P[j], P[j+1]; u = (t - far[j])/(far[j+1] - far[j]); M = turn @ Matrix.Translation((x0 + (x1 - x0)*u, 0, z0 + (z1 - z0)*u)) @ Matrix.Rotation(-math.atan2(z1 - z0, x1 - x0), 4, 'Y')
            m.box((-.105, -.61, -.03), (.105, .61, .004), 'metal_painted__6c6f78', .014, M=M, segments=1); m.box((-.03, -.50, 0), (.03, .50, .016), 'metal_painted__a39a80', 0, M=M, segments=1)
        m.box((-h + .1, -.6, -1), (h - .1, .6, -.95), DARK, 0, M=turn) if not dip else None; m.save(floor=-3 if dip else -1)
    return make

def lift(plate, dim, mark, pillar, low=False):
    """A platform with rails let into its edges, two lamps in front and the post it is steered with."""
    def make(n):
        m = Model(n); m.box((-2.5, -1.5, -.75), (2.5, 1.5, -.56), dim, .03); m.box((-2.44, -1.38, -.60), (2.44, 1.44, -.15), DARK, .02); m.box((-2.5, -1.5, -.19), (2.5, 1.5, -.02), dim, .035)
        cross = [(-2.46, -.5), (-.62, -.5), (-.62, -1.46), (.62, -1.46), (.62, -.5), (2.46, -.5), (2.46, .5), (.62, .5), (.62, 1.46), (-.62, 1.46), (-.62, .5), (-2.46, .5)]; m.prism(cross, -.06, .0, plate, .014, axis='z')
        for sx in (-1, 1):
            for sy in (-1, 1):
                x0, x1 = sorted((sx*.66, sx*2.46)); y0, y1 = sorted((sy*.54, sy*1.46)); m.box((x0, y0, -.06), (x1, y1, -.006), dim, .014)
                for x in (x0 + .12, x1 - .12):
                    for y in (y0 + .12, y1 - .12): m.cyl((x, y, -.02), (x, y, .008), .032, STEEL, 8, .008)
                x = sx*1.62; y0, y1 = sorted((sy*.98, sy*1.47)); m.box((x - .10, y0, -.05), (x + .10, y1, .008), mark, .01); m.box((x - .05, y0 + .05, -.04), (x + .05, y1 - .03, .013), DARK, .01)
        for x0, y0, x1, y1 in ((-2.0, -.12, -1.0, .12), (1.0, -.12, 2.0, .12), (-.12, -1.22, .12, -.72), (-.12, .72, .12, 1.22)): m.box((x0, y0, -.03), (x1, y1, .006), mark, .01); m.box((x0 + .05, y0 + .05, -.03), (x1 - .05, y1 - .05, .012), 'metal_painted__eceef2' if mark != 'metal_painted__ffb45c' else 'metal_painted__ffd9a4', .008)
        for x in (-1.62, 1.62):      # lamps in a housing under the front edge
            m.box((x - .52, -1.47, -.54), (x + .52, -1.36, -.21), STEEL, .03); m.box((x - .46, -1.485, -.49), (x + .46, -1.40, -.26), 'metal_painted__3a0c10', .02); m.box((x - .41, -1.498, -.455), (x + .41, -1.42, -.295), 'lamp__e0202a', .03)
        for i in range(9):
            for s in (-1, 1): x = s*2.47; y = -1.1 + i*.3; m.box((x - .03, y - .05, -.56), (x + .03, y + .05, -.19), 'metal_painted__3c414c', .012)
        for i in range(7): x = -.9 + i*.3; m.box((x - .05, -1.42, -.56), (x + .05, -1.36, -.19), 'metal_painted__3c414c', .012)
        top = .62 if low else 1.62; body, line, face = pillar; slant = .25*top/1.62; front = lambda z: 1.0 + slant*z/top
        side = lambda z0, z1, o: [(front(z0) - o, z0), (1.5 if not o else 1.5, z0), (1.5, z1), (front(z1) - o, z1)]
        m.prism(side(0, top, 0), .62, 1.38, body, .035, axis='x'); m.prism(side(.0, .06, .02), .60, 1.40, DARK, .012, axis='x'); a, b = (.10, .17) if low else (.22, .36); m.prism(side(a, b, .012), .608, 1.392, line, .008, axis='x')
        T = Matrix.Translation((1.0, front(top*.5), top*.5)) @ Matrix.Rotation(-math.atan2(slant, top), 4, 'X')
        if low: m.box((-.24, -.02, -.08), (.24, .05, .20), line, .015, M=T); [m.cyl((x, 0, .06), (x, -.045, .06), .045, c, 14, .012, M=T) for x, c in ((-.13, 'lamp__30c060'), (0, 'metal_painted__e8eaee'), (.13, 'lamp__e0303a'))]
        else:
            m.box((-.27, -.03, .16), (.27, .05, .70), face, .02, M=T); m.box((-.21, -.038, .22), (.21, .0, .64), 'glass__143c2a', .01, M=T)
            for i, w in enumerate((.30, .20, .26, .12)): m.box((-.16, -.043, .555 - i*.085), (-.16 + w, -.03, .575 - i*.085), 'lamp__2f9c62', 0, M=T)
            for x, c in ((-.15, 'lamp__30c060'), (0, 'metal_painted__e8eaee'), (.15, 'lamp__e0303a')): m.cyl((x, 0, .02), (x, -.04, .02), .045, c, 14, .012, M=T)
        m.save(floor=-.75)
    return make
SAGE, PINK = ('metal_painted__a4c0b0', 'metal_painted__6f9080'), ('metal_painted__d088b8', 'metal_painted__96527f'); GREY = 'metal_painted__9196a0', 'metal_painted__70757f', 'metal_painted__c2c6ce'
MAKERS = dict(mine0=belt(4, 'y', False, *SAGE), mine1=belt(2.5, 'x', False, *SAGE), mine2=belt(9.5, 'y', True, *PINK), mine3=belt(7.5, 'x', True, *PINK),
    mine5=lift(*GREY, ('metal_painted__3f5ee0', 'metal_painted__22359c', 'metal_painted__2a44b8')), mine9=lift(*GREY, ('metal_painted__f0c02c', 'metal_painted__b07c12', 'metal_painted__c89418')),
    mine11=lift('metal_painted__f08018', 'metal_painted__c4600e', 'metal_painted__ffb45c', ('metal_painted__f8a040', 'metal_painted__a85010', None), True))
if __name__ == '__main__': main(MAKERS)
