"""Castelia's Gym: the silk cocoons one walks through."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rooms_7 import *

EGG = [(.25, 1.20), (.60, 1.38), (1.12, 1.50), (1.70, 1.49), (2.20, 1.43), (2.82, 1.22), (3.32, .90), (3.64, .47), (3.75, .02)]
def radius(z, P=EGG):
    for (a, r), (b, s) in zip(P, P[1:]):
        if z <= b: t = max(0, (z - a)/(b - a)); return r + (s - r)*t
    return P[-1][1]
SILK = ['plaster__e6ebf6', 'plaster__d3dbee', 'plaster__f0f3fa']
def cocoon(cy, side):
    """side: where the second way out is (degrees, 0 = east), or None."""
    def draw(m):
        c = V((.5, cy, 0)); ways = [-90] + ([side] if side is not None else []); N, K = 72, 36; Z = [.25 + 3.5*math.sin(math.pi/2*j/K) for j in range(K + 1)]
        def local(p, way): t = math.radians(way); d = p - c; return d.x*math.cos(t) + d.y*math.sin(t), -d.x*math.sin(t) + d.y*math.cos(t), p.z      # outwards, along, up
        def inside(p):
            for w in ways:
                o, a, z = local(p, w)
                if o > .2 and (math.hypot(a/.67, max(0,z-1.25)/.88) < 1): return True
        bm = bmesh.new(); R = []
        for z in Z: r = max(.015, radius(z)); R.append([bm.verts.new((c.x + math.cos(t)*r*(1 + .012*math.sin(t*7 + z*3)), c.y + math.sin(t)*r*(1 + .012*math.sin(t*5 - z*4)), z)) for t in (2*math.pi*i/N for i in range(N))])
        for P, Q in zip(R, R[1:]):
            for i in range(N):
                q = [P[i], P[(i+1) % N], Q[(i+1) % N], Q[i]]
                if not inside(sum((v.co for v in q), V())/4): bm.faces.new(q)
        m.add(bm, SILK[1])
        for w in ways:      # the mouth: a thick lip of silk, a dark hollow behind
            T = Matrix.Translation(c) @ Matrix.Rotation(math.radians(w + 90), 4, 'Z'); arch = lambda s: [(-.62*s, .25), (-.62*s, .75), *[(-.62*s*math.cos(a), 1.25 + .80*s*math.sin(a)) for a in [math.pi*i/14 for i in range(15)]], (.62*s, .75), (.62*s, .25)]
            # Follow the shell curvature so the lip conceals every cut edge.
            def rim(scale,offset):
                return [(x, -math.sqrt(max(.1, radius(z)**2-x*x))-offset, z) for x,z in arch(scale)]
            sections = [[(x,-.38,z) for x,z in arch(.87)]]
            sections += [rim(f,d) for f,d in ((.87,-.22),(.88,.035),(.94,.075),(1.15,.068),(1.29,.044),(1.42,-.06))]
            bm=bmesh.new()
            L=[[bm.verts.new(p) for p in ring] for ring in sections]
            for A, B in zip(L, L[1:]):
                for i in range(len(A) - 1): bm.faces.new((A[i], B[i], B[i+1], A[i+1]))
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.normal_update()
            if sum(f.normal.y for f in bm.faces) > 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
            m.add(bm, SILK[2], M=T); m.quad([(x, -.42, z) for x, z in arch(.95)[::-1]], F('3a4052'), M=T); m.quad([(-.6, -1.34, .275), (.6, -1.34, .275), (.6, -.4, .275), (-.6, -.4, .275)], F('8a92a8'), M=T)
            for k in range(3):
                m.tube(rim(.96+.106*k,.079-.007*k),.018,SILK[k],6,M=T)
        r = random.Random(20 + len(ways) + int(cy*2))      # strands wound round it
        def strand(z0, tilt, phase, w, mat, out=.02):
            pts = []
            for i in range(49):
                t = 2*math.pi*i/48; z = min(3.70, max(.3, z0 + tilt*math.sin(t + phase))); q = radius(z) + out; pts.append(V((c.x + math.cos(t)*q, c.y + math.sin(t)*q, z)))
            run = []
            for p in pts + [None]:
                if p is None or any((lambda o, a, z: o > .2 and abs(a) < .80 and z < 2.15)(*local(p, w)) for w in ways):
                    if len(run) > 3: m.tube(run, [.006] + [w_ for w_ in [w]*(len(run) - 2)] + [.006], mat, 5)
                    run = []
                else: run.append(p)
        for i in range(22): strand(.5 + 3.0*i/21 + r.uniform(-.1, .1), r.uniform(.05, .75), r.uniform(0, 6.28), r.uniform(.014, .028), r.choice(SILK))
        # the second, looser skin over the back: broad bands that stand off
        for j in range(9):
            a0 = 8 + j*18.5; P = [(.25, 1.30), (1.18, 1.66), (2.2, 1.60), (2.95, 1.35), (3.6, .85), (3.95, .10)]; bm = bmesh.new(); rows = []
            for i in range(17):
                z = .25 + 3.65*math.sin(math.pi/2*i/16); q = radius(z, P); a = math.radians(a0 + 5*math.sin(z*1.7 + j)); h = math.radians(7.2 + 1.3*math.sin(z*2.3 + j*2)); rows.append([(c.x + math.cos(a + k*h)*(q + (.035 if k == 0 else 0)), c.y + math.sin(a + k*h)*(q + (.035 if k == 0 else 0)), z) for k in (-1, 0, 1)])
            for s in (1, -1):
                bm = bmesh.new(); W = [[bm.verts.new((V(p) - c)*(1 if s > 0 else .985) + c) for p in q] for q in rows]
                for A, B in zip(W, W[1:]):
                    for k in range(2): f = (A[k], A[k+1], B[k+1], B[k]); bm.faces.new(f if s > 0 else f[::-1])
                m.add(bm, SILK[j % 3])
    depth=cy-1.358
    height=4.0 if side==-26 else (3.9 if side else 3.925)
    return bound(draw,(-1.17,depth,.25),(2.145,cy+1.618,height))
THINGS = catalog(20, {146: cocoon(0, -26), 147: cocoon(0, None), 148: cocoon(.5, 206)})
if __name__ == '__main__': make(THINGS)
