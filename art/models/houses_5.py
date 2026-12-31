"""Route 4, 5, 16 and Desert Resort. Also shared street and station fittings for Nimbasa."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from house_parts import *
from math import sin, cos, pi, tau, radians
import houses_52 as town
from houses_55 import vending
from houses_53 import van
from drift_parts import fit
import rooms_50

def truck(n):
    m=Model(n)
    van(m,'metal_painted__ded5b2','metal_painted__f4ecc8','glass__6f88b4')
    fit(m,(-1.38,-1.43,.25),(1.38,1.50,2.25))
    m.save(floor=.25)

def metal(c): return 'metal_painted__' + c
def stucco(c): return 'plaster__' + c
def lamp(c): return 'lamp__' + c
def pane(c): return 'window__' + c
ink, iron, steel, pearl, brass, blue, aqua = map(metal, '242d40 445369 8c9dae e0e6ee d8ac4d 265588 679eaa'.split())
concrete = stucco('a5aaaf')
night = 'flat__151a2b'
def panel(m,x,y,z,w,d,h,c,b=.02,M=None,seg=1):
    m.box((x-w/2,y-d/2,z-h/2),(x+w/2,y+d/2,z+h/2),c,b,M=M,segments=seg)
def bar(m,a,b,r,c,M=None,n=8):
    m.cyl(a,b,r,c,n,0,M=M)
def ellipse(x,y,w,d,n=32,phase=0):
    return [(x+w*cos(phase+tau*i/n),y+d*sin(phase+tau*i/n)) for i in range(n)]
def rim(m,P,z,h,c,out=.04,inside=.12):
    sweep(m,P,soft([(-inside,0),(out,0),(out,h),(-inside,h),(-inside,0)],min(.03,h*.28),2),c,z=z)
def lid(m,P,z,h,c,b=.035):
    m.prism(P,z,z+h,c,b,axis='z')
def arch(x,z,r,h,n=24):
    return [(x+r*cos(pi*i/n),z+h*sin(pi*i/n)) for i in range(n+1)]
def vault(m,x,y0,y1,z,r,h,t,c,M=None):
    m.prism(arch(x,z,r,h)+arch(x,z,r-t,h-t)[::-1],y0,y1,c,min(t*.25,.035),M=M)
def steps(m,x,y,w,d,z,h,count,c,edge):
    for i in range(count):
        q=y+i*d/count; top=z+h*(i+1)/count
        m.box((x-w/2,q,z),(x+w/2,q+d/count+.012,top),c,.025)
        panel(m,x,q+.038,top-.02,w,.11,.046,edge,.012)
def portal(m,x,y,w,b,h,c,trim,M=None,depth=.85):
    dark_inside(m,x-w/2,x+w/2,b,b+h,y,y+depth,M=M)
    for s in (-1,1):
        panel(m,x+s*(w/2+.10),y+.035,b+h/2,.2,.36,h,c,.035,M,2)
        panel(m,x+s*(w/2+.027),y-.146,b+h/2,.052,.04,h,trim,.012,M)
    panel(m,x,y,b+h+.12,w+.46,.38,.25,c,.04,M,2)
    panel(m,x,y-.17,b+h+.08,w+.08,.08,.07,trim,.014,M)
    panel(m,x,y-.05,b-.028,w,.34,.06,iron,.014,M)
def doorway(m,x0,x1,z0,z1,y0,y1):
    """Cuts an opening through everything made so far (feet and shells that run across a door)."""
    bm=m.bm;lo,hi=(x0,y0,z0),(x1,y1,z1)
    for axis in range(3):
        for v in (lo[axis],hi[axis]):
            n=V((0,0,0));n[axis]=1
            F=[f for f in bm.faces if all(min(w.co[i] for w in f.verts)<hi[i]-1e-4 and max(w.co[i] for w in f.verts)>lo[i]+1e-4 for i in range(3))]
            if F:bmesh.ops.bisect_plane(bm,geom=F+list({e for f in F for e in f.edges})+list({w for f in F for w in f.verts}),plane_co=n*v,plane_no=n,dist=1e-5)
    F=[f for f in bm.faces if all(lo[i]-1e-4<f.calc_center_median()[i]<hi[i]+1e-4 for i in range(3))]
    bmesh.ops.delete(bm,geom=F,context='FACES')
def notice(m,x,y,z,c,scale=1):
    T=put(x,y,z)@Matrix.Scale(scale,4)
    for s in (-1,1): panel(m,s*.46,0,.49,.096,.15,.98,c,M=T)
    panel(m,0,0,.88,1.12,.14,.79,c,.035,T,2)
    panel(m,0,-.072,.88,.94,.035,.62,pearl,M=T)
    text_lines(m,-.40,.4,.64,1.12,-.094,blue,M=T)
def fountain(n):
    m=Model(n)
    P=soft(ellipse(0,0,1.47,1.47,6),.10,3,True)
    sweep(m,P,soft([(-.1,.19),(.03,.19),(.03,.28),(-.035,.33),(-.035,.72),(-.22,.72),(-.22,.36)],.022),stucco('94724e'))
    for i in range(6):
        a,b=ellipse(0,0,1.49,1.49,6)[i],ellipse(0,0,1.49,1.49,6)[(i+1)%6]
        T,L=edge_of(a,b)
        for j in range(3):
            u=L*j/3;v=u+L/3
            m.prism([(u+.01,0),(v-.01,0),(v-.17*(j==2)-.01,.28),(u+.17*(j==0)+.01,.28)],.69,.82,stucco('d7b581'),.02,axis='z',M=T,segments=1)
    plate(m,ellipse(0,0,1.29,1.29,6),.59,'water')
    m.lathe([(.36,.56),(.29,.81),(.15,1.31),(.07,1.75),(.15,1.79),(0,1.86)],(0,0,0),'glass__91d8fc',20)
    m.lathe([(.69,.6),(.45,.8),(.21,1.36),(.18,1.69),(.23,1.78),(.12,1.84),(0,1.82)],(0,0,0),'clear__abeaff',24,sway=lambda _: .59)
    for i in range(10):
        a=i*tau/10
        w=.80+.12*(i%2)
        m.tube([((.07+w*t)*cos(a),(.07+w*t)*sin(a),1.8+.26*t-1.47*t*t) for t in (0,.18,.36,.54,.72,.9,1)],.036,'glass__b2e5fa',6)
        m.ball((.17*cos(a),.17*sin(a),1.775),.079,'glass__eafaff',n=1)
        m.ball(((w+.07)*cos(a),(w+.07)*sin(a),.625),.11,'glass__caebff',(1,1,.63),n=1)
        for j in range(3):
            r=w+.07+.08*sin(i*1.8+j)
            m.ball((r*cos(a+j*.095),r*sin(a+j*.095),.66+.08*sin(i-j)**2),.037,'flat__e5fbff',n=1)
    m.save()

def grey_door(n):
    m=Model(n)
    door_leaf(m,-1.06,.06,.375,2,metal('928c8e'),metal('aaa4a4'),brass,((0,.48),(.48,1)),thick=.05,stile=.16)
    m.save(ao=.7)

def cone(n):
    m=Model(n);c=metal('eb5921')
    panel(m,0,0,.165,.81,.81,.08,c,.035,seg=2)
    m.lathe([(.33,.2),(.33,.23),(.30,.26)],(0,0,0),c,24)
    for a,b,t in ((.23,.56,c),(.56,.68,pearl),(.68,.82,c),(.82,.95,pearl),(.95,1.11,c)):
        m.lathe([(.032+.31*(1.11-z),z) for z in (a,b)],(0,0,0),t,24)
    m.lathe([(.034,1.11),(.024,1.125),(.013,1.125),(.013,1.098)],(0,0,0),c,16)
    m.save()

def sandbag(n):
    m=Model(n);c=stucco('b59a78')
    P=soft(rect(-.45,-.49,.45,.49),.14,4,True)
    def row(k,z):return [(x*k,y*k,z+.024*sin(8*x+2*y)*k) for x,y in P]
    skin(m,[row(k,z) for k,z in ((.72,.034),(.94,.076),(1,.149),(.94,.19),(.75,.27),(.42,.308),(0,.322))],c,True)
    m.tube(row(1,.149)+row(1,.149)[:1],.014,stucco('826652'),6)
    for x in (-.33,.33):
        m.tube([(x,y,z) for y,z in ((-.46,.16),(-.38,.25),(0,.285),(.38,.25),(.46,.16))],.019,stucco('997959'),6)
    m.save()
def beams(n):
    m=Model(n);rust=metal('5e4030');dull=metal('343a48')
    for x,y,z,c in ((-.48,0,.01,dull),(.28,0,.01,dull),(.36,.03,.55,rust)):
        T=put(x,y,z,around(-2 if z>.1 else 0))
        for h in (.046,.49):panel(m,0,0,h,.59,4.8,.091,c,.018,T,2)
        panel(m,0,0,.27,.11,4.79,.4,c,.016,T)
        for y0 in (-1.68,1.68):
            for s in (-1,1):panel(m,s*.16,y0,.27,.24,.065,.37,c,M=T)
        for j in range(9):
            panel(m,.21*sin(j*3),j*.48-2,.536,.105+.03*(j%3),.16,.006,rust if c==dull else metal('482e24'),.002,T)
    m.save()
def ruins(n):
    m=Model(n);pit=n.endswith('38');r=random.Random(54);stone=[stucco(c) for c in ('b59872','cfac81','d7b88e')]
    if pit:
        P=ellipse(0,0,3.03,3.14,6)
        skin(m,[[(x*k,y*k,z+r.uniform(-u,u)) for x,y in P] for k,z,u in ((1,1.565,0),(.91,2.20,.14),(.68,2.81,.25),(.43,2.6,.18),(.24,2.19,.04),(.12,1.95,.01))],'sand',True)
        lid(m,ellipse(0,0,.47,.47),1.83,.14,night)
        for a,b in zip(P,P[1:]+P[:1]):
            for j in range(3):
                v=V(a).lerp(V(b),(j+.5)/3)*.87
                if v.y<-.8 and abs(v.x)<1.45:continue
                T=put(*v,0,around(math.degrees(math.atan2(b[1]-a[1],b[0]-a[0]))+r.uniform(-8,8)))
                for k in range(2):
                    z=2.26+k*.43+r.uniform(-.09,.08)
                    # A split block with a broken high corner.
                    d=r.uniform(.04,.24)
                    m.prism([(-.41,-.37),(.41,-.37),(.41,.39-d),(.41-d,.39),(-.31,.39),(-.41,.25)],z-.23,z+.21,r.choice(stone),.055,axis='z',M=T)
                    if k:
                        m.prism([(-.35,-.31),(.14,-.31),(-.19,.19),(-.36,.14)],z+.18,z+.25,stone[2],.023,axis='z',M=T)
        for j in range(27):
            a=j*2.4
            radius=r.uniform(1.48,2.2)
            m.ball((radius*cos(a),radius*sin(a),2.72-.38*abs(radius-1.67)),r.uniform(.06,.16),r.choice(stone),(1,.78,.62),n=1,rough=.21)
    else:
        P=rect(-2.76,-2.74,2.59,2.74)
        skin(m,[[(x*k,y*k,z) for x,y in P] for k,z in ((1,.062),(.76,.33),(.55,.38),(.23,.29))],'sand',True)
        panel(m,0,0,.298,1.5,1.4,.06,night)
        for i in range(-3,4):
            for j in range(-3,4):
                if abs(i)<2 and abs(j)<2 or r.random()<.18:continue
                panel(m,i*.446,j*.44,.38,.435,.43,r.uniform(.14,.24),r.choice(stone),.036,around(r.uniform(-1,1)),2)
        for i in range(3):
            for s in (-1,1): panel(m,s*.87,-.37+i*.47,.714,.42,.46,.68,stone[1],.04,seg=2)
            panel(m,(i-1)*.71,.88,.715,.7,.42,.69,stone[2],.04,seg=2)
        for i in range(5):panel(m,0,-.44+i*.21,.34-i*.036,1.27,.22,.09,stone[0])
        for x,y,h in ((-2,-2,1.02),(2,2,1.27),(2,-2,.48),(-2,2,.62)):
            m.lathe([(.47,.09),(.47,.21),(.46,.24)],(x,y,0),stone[1],8,.014)
            m.lathe([(.44,.08),(.44,.37),(.38,.44),(.3,.45),(.3,h)],(x,y,0),stone[0],8,.02)
            for j in range(4):
                a=j*1.57+r.random()
                m.ball((x+.40*cos(a),y+.40*sin(a),.21),r.uniform(.08,.20),r.choice(stone),(1,.8,.53),n=1,rough=.18)
        for i in range(14):m.ball((r.uniform(-2.2,2.2),r.choice([-1,1])*r.uniform(1.3,2.1),.34),r.uniform(.08,.24),'sand',(1,.78,.37),n=2,rough=.2)
    m.save()


# Masonry and glazed bands. Distances on side elevations run north (east wall).
def faces(x0,y0,x1,y1):
    return [(None,x0,x1,y0),(E,y0,y1,-x1),(N,-x1,-x0,-y1),(W,-y1,-y0,x0)]
def elevation(m,a,b,y,z,t,col,lights,frame,M=None,doors=(),glass='window',arched=False):
    holes=[hole(*q) for q in lights]+list(doors)
    wall(m,a,b,z,t,y,col,holes,M)
    for x,h,w,d in lights:
        window(m,x,h,w,d,y,frame,frame,glass,M,(1,1),.055,.09,.035,True,arch=min(.35,w/2) if arched else 0,frame=.035)
    return holes
def condenser(m,x,y,z,w=1.6):
    panel(m,x,y,z+.24,w,1.05,.48,steel,.05,seg=2)
    for M in (None,FLAT):
        T=put(x,y,z+.24,M)
        d=.53 if M is None else .246
        panel(m,0,-d,0,w-.18,.03,.35,ink,M=T)
        for i in range(9):panel(m,(i-4)*(w-.22)/9,-d-.021,0,.048,.04,.33,pearl,.008,T)
    for s in (-1,1):panel(m,x+s*(w/2-.05),y,z+.22,.085,1.11,.55,pearl)
def terrace(m,P,z,h,c):
    lid(m,P,z-.15,.16,iron)
    a,b=P[0];u,v=P[2]
    blocks(m,a+.1,u-.1,b+.10,v-.1,-z-.012,[concrete,stucco('b6bbc2')],size=(.64,.65),depth=.02,gap=.015,M=FLAT,bond=0)
    rim(m,P,z,h,c,.02,.17)
    rim(m,P,z+h-.07,.08,c,.055,.21)

def strip(m, x0, x1, z0, z1, y, lights, M=None, frame=pearl, dark=metal('34373f')):
    """A dark band of windows in a pale frame that stands out of the wall. lights: (middle, width)."""
    m.box((x0, y - .02, z0), (x1, y + .02, z1), dark, .008, M=M)
    for a, b in (((x0, z0), (x1, z0 + .07)), ((x0, z1 - .07), (x1, z1)), ((x0, z0), (x0 + .07, z1)), ((x1 - .07, z0), (x1, z1))): m.box((a[0], y - .10, a[1]), (b[0], y + .02, b[1]), frame, .018, M=M)
    m.box((x0 - .03, y - .13, z0 - .05), (x1 + .03, y + .02, z0 + .02), frame, .016, M=M)
    for x, w in lights:
        m.box((x - w/2, y - .05, z0 + .11), (x + w/2, y, z1 - .11), steel, .014, M=M); m.box((x - w/2 + .04, y - .065, z0 + .15), (x + w/2 - .04, y, z1 - .15), pane('c4cdea'), .008, M=M)
def tower_block(n):      # grey, a wide blue rim round every roof, the way in on the west side
    m = Model(n); X0, X1, Y0, Y1 = -.38, 5.38, -3.88, 3.88; grey, lite, mid, soot = map(stucco, '787980 a6a7ad 5c5d66 3a3c45'.split()); blue1, blue2, navy_ = map(metal, '0a4c7c 1a78b8 06304e'.split())
    for M, a, b, f in faces(X0, Y0, X1, Y1):
        H = [(-1.27, 0, .27, 2.6)] if M is W else []
        wall(m, a, b, .19, 5.4, f, grey, H, M); k = round((b - a)/.96)
        for i in range(k + 1):
            x = a + (b - a)*i/k
            if H and -1.75 < x < .75: continue
            m.box((max(a - .06, x - .17), f - .09, .35), (min(b + .06, x + .17), f + .02, 2.72), mid if i % 2 else lite, .03, M=M)
        for u, v in gaps(a, b, H): m.box((u - .08, f - .13, .19), (v + .08, f + .02, .55), lite, .035, M=M)
        m.box((a - .12, f - .15, 2.70), (b + .12, f + .02, 2.92), blue1, .04, M=M); m.box((a - .09, f - .11, 2.90), (b + .09, f + .02, 3.0), navy_, .02, M=M)
        L = b - a; q = a + L*.60
        for z in (3.18, 4.22): strip(m, a + .22, q, z, z + .86, f, [(a + .22 + (q - a - .22)*(i + .5)/(4 if L > 7 else 3), .56) for i in range(4 if L > 7 else 3)], M, lite, soot)
        for i, (x, z) in enumerate(((.24, 4.42), (.62, 3.92), (.24, 3.34), (.62, 3.10 + .0))):
            x = q + (b - q)*x + .05; m.box((x - .23, f - .08, z - .02), (x + .23, f + .02, z + .44), lite, .03, M=M); m.box((x - .13, f - .095, z + .08), (x + .13, f + .02, z + .34), soot, .015, M=M); [m.box((x - .13, f - .105, z + .13 + j*.075), (x + .13, f, z + .155 + j*.075), mid, .005, M=M) for j in range(3)]
        m.box((a - .02, f - .06, 5.10), (b + .02, f + .02, 5.3), mid, .02, M=M)
    def lidded(R, z):
        plate(m, R, z - .12, soot); P = soft(R, .06, 2, True); sweep(m, P, soft([(-.02, z - .3), (.10, z - .26), (.10, z - .02), (.05, z + .02), (.10, z + .06), (.10, z + .16), (.0, z + .22), (-.22, z + .22), (-.30, z + .14), (-.30, z - .14)], .03, 2), blue1); sweep(m, P, soft([(.08, z + .055), (.13, z + .055), (.13, z + .15), (.08, z + .15)], .02, 1), blue2); sweep(m, P, [(.085, z - .2), (.115, z - .2), (.115, z - .1), (.085, z - .1)], navy_)
    for y0, y1 in ((Y0, -1.9), (1.9, Y1)):
        lidded(rect(X0, y0, X1, y1), 5.30); [m.box((X0 + .3, y0 + .34 + i*(y1 - y0 - .56)/5, 5.16), (X1 - .3, y0 + .34 + (i + .8)*(y1 - y0 - .56)/5, 5.22), stucco('5c5e66'), .02) for i in range(5)]
    for M, a, b, f in faces(X0, -1.96, X1, 1.96): m.box((a, f, 5.1), (b, f + .1, 5.7), mid, .02, M=M)
    lidded(rect(X0, -1.96, X1, 1.96), 5.72); blocks(m, X0 + .32, X1 - .32, -1.62, 1.62, -5.6, [stucco('54565e'), stucco('676972')], size=(.52, .52), depth=.025, M=FLAT, bond=0); condenser(m, 1.7, -.45, 5.62, 1.9)
    m.box((-.98, -.42, .19), (X0, -.27, 2.66), lite, .04); m.box((-.98, 1.27, .19), (X0, 1.42, 2.66), lite, .04); m.box((-1.02, -.5, 2.6), (X0, 1.5, 2.86), lite, .05); m.box((-1.05, -.32, 2.66), (-.9, 1.32, 2.78), blue1, .02); dark_inside(m, -1.27, .27, .3, 2.62, X0 - .5, X0 + .5, M=W)
    fit(m,(-1,-4,.38),(5.50,4,5.94))
    m.save(floor=.2)
def garden_block(n):      # white frames, dark window bands, a wooden bay, a pool between two gardens on the roof
    m = Model(n); X0, X1, Y0, Y1 = -2.48, 3.58, -1.16, 5.90; white, grey, mid, soot = map(stucco, 'e2e2e4 b9babf 8c8d95 3c3e46'.split()); wood_ = ['planks__bd945a', 'planks__a87c44']
    for M, a, b, f in faces(X0, Y0, X1, Y1):
        L = b - a; s = a + L*.40; wall(m, a, b, .19, 5.6, f, grey, M=M)
        m.box((a - .10, f - .12, .19), (b + .10, f + .02, .50), mid, .03, M=M)
        for z0, z1, o in ((2.92, 3.18, .11), (5.0, 5.55, .10)): m.box((a - .09, f - o, z0), (b + .09, f + .02, z1), white, .035, M=M)
        for x in (a + .02, b - .02, s): m.box((x - .13, f - .10, .4), (x + .13, f + .02, 5.3), white, .035, M=M)
        for i in range(2): x = a + .62 + i*(s - a - .95)*.75; strip(m, x - .23, x + .23, .72, 2.72, f, [(x, .24)], M, white, soot)
        k = 4 if L > 6.5 else 3; strip(m, s + .2, b - .22, 2.24, 2.86, f, [(s + .2 + (b - s - .42)*(i + .5)/k, .46) for i in range(k)], M, white, soot)
        strip(m, a + .25, s + .55, 3.42, 4.12, f, [(a + .25 + (s + .3 - a)*(i + .5)/3, .5) for i in range(3)], M, white, soot); m.box((a + .25, f - .07, 4.34), (s + .55, f + .02, 4.82), soot, .02, M=M); [m.box((a + .30, f - .09, 4.42 + j*.12), (s + .5, f, 4.47 + j*.12), mid, .008, M=M) for j in range(3)]
        for i in range(3 if L > 6.5 else 2): x = s + 1.05 + i*.92; strip(m, x - .25, x + .25, 3.42, 4.82, f, [(x, .28)], M, white, soot)
        m.box((s + .16, f - .20, .42), (b - .10, f + .02, 2.12), 'planks__8a6230', .03, M=M); H = [hole(s + (b - s)*q, .92, .50, .82) for q in (.40, .66)]; boards(m, s + .18, b - .12, .46, 2.08, f - .20, wood_, H, .23, .035, M); m.box((s + .10, f - .27, 2.06), (b - .04, f + .02, 2.20), 'planks__d2ac74', .03, M=M)
        for h in H: window(m, (h[0] + h[2])/2, h[1], .50, .82, f - .275, white, soot, pane('c4cdea'), M=M, bars=(1, 1), edge=.06, deep=.03, out=.03)
    plate(m, rect(X0, Y0, X1, Y1), 5.36, soot); ya, yb = .67, 4.10
    for R, z in ((rect(X0, Y0, X1, ya), 5.62), (rect(X0, yb, X1, Y1), 5.62), (rect(X0, ya, X1, yb), 5.88)): sweep(m, soft(R, .05, 2, True), soft([(-.02, 5.3), (.09, 5.34), (.09, z), (.03, z + .07), (-.18, z + .07), (-.22, z), (-.22, 5.3)], .03, 2), white)
    for a, b in ((Y0, ya), (yb, Y1)):
        c = (a + b)/2; m.quad([(X0 + .2, a + .2, 5.52), (X1 - .2, a + .2, 5.52), (X1 - .2, b - .2, 5.52), (X0 + .2, b - .2, 5.52)], 'flat__1f6a2c'); r = random.Random(3); S = []
        for i in range(20):
            for j in range(4):
                x, y = X0 + .35 + i*(X1 - X0 - .7)/19, a + .36 + j*(b - a - .72)/3
                if abs(x - .55) < 1.55 and abs(y - (c + .3*(1 if a < 0 else -1))) < .26: continue
                for g in range(2): w = r.uniform(0, 6.28); S.append(((x + r.uniform(-.05, .05), y + r.uniform(-.04, .04), 5.56 + r.uniform(0, .05)), (cos(w), sin(w), .5), r.uniform(.72, .97)))
        leaves(m, S, .27, .22, .4, high=5.9); y = c + .3*(1 if a < 0 else -1); m.box((-.9, y - .20, 5.58), (2.0, y + .20, 5.66), 'planks__d6ad7b', .025); [m.box((x - .07, y - .16, 5.46), (x + .07, y + .16, 5.6), 'planks__8a6230', .02) for x in (-.6, 1.7)]
    # the pool: a deck of boards, a pale edge, tiles under clear water
    m.box((X0 + .2, ya + .2, 5.3), (X1 - .2, yb - .2, 5.36), 'planks__8a6230', .01); Q = rect(-.75, 1.42, 1.9, 3.36); pool_ = (-.75, 1.42, 1.9, 3.36)
    for x0, x1, y0, y1 in ((X0 + .22, -.87, ya + .22, yb - .22), (2.02, X1 - .22, ya + .22, yb - .22), (-.87, 2.02, ya + .22, 1.30), (-.87, 2.02, 3.48, yb - .22)): boards(m, x0, x1, y0, y1, -5.60, ['planks__cfa06a', 'planks__bd8d58'], high=.15, out=.03, M=FLAT)
    sweep(m, soft(Q, .05, 2, True), soft([(.13, 5.55), (.13, 5.70), (.0, 5.70), (.0, 5.36)], .02, 1), metal('7fe0ee')); blocks(m, -.75, 1.9, 1.42, 3.36, -5.40, ['flat__2a7fb8', 'flat__3f9cd0', 'flat__57b2de'], size=(.33, .33), depth=.01, gap=.012, M=FLAT, bond=0, seed=4)
    m.quad([(*p, 5.62) for p in Q], 'clear__4ab4e8', sway=lambda v: .35)
    for x, y, s in ((-.45, 1.42, -1), (1.55, 3.36, 1)):
        for d in (-.16, .16): m.tube([(x + d, y - s*.16, 5.5), (x + d, y - s*.16, 5.98), (x + d, y - s*.06, 6.06), (x + d, y + s*.18, 6.06), (x + d, y + s*.26, 5.98), (x + d, y + s*.26, 5.6)], .032, pearl, 8)
    fit(m,(-2.60,-1.28,.38),(3.70,6.02,6.02))
    m.save(floor=.2)
def gaps(a, b, H): return [(a, H[0][0] - .16), (H[0][2] + .16, b)] if H else [(a, b)]
def office(n):
    m = Model(n); X0, X1, Y0, Y1 = -3.08, 3.25, -3.38, 3.5; grey, lite, darkg = map(stucco, '8f9094 bcbdc0 5c5e66'.split()); base, field, trim_, high = map(metal, '243442 34495a 3a5472 6d8db4'.split()); door = (.94, 0, 2.06, 2.0) if n.startswith('o6') else None
    for M, a, b, f, H in ((None, X0, X1, Y0, [door] if door else []), (E, Y0, Y1, -X1, []), (W, -Y1, -Y0, X0, []), (N, -X1, -X0, -Y1, [])):
        wall(m, a, b, .19, 2.5, f, base, H, M); k = round((b - a)/1.05)
        for i in range(k):
            u, v = a + (b - a)*i/k, a + (b - a)*(i + 1)/k
            if H and v > .84 and u < 2.16: u, v = (u, .80) if u < .8 else (2.20, v) if v > 2.6 else (0, 0)
            if v - u < .35: continue
            m.box((u + .10, f - .03, .62), (v - .10, f + .02, 1.92), field, .025, M=M); m.box((u + .20, f - .05, .74), (v - .20, f + .02, 1.80), pane('56748a') if M is None else trim_, .02, M=M); m.box((u - .05, f - .09, .5), (u + .05, f + .02, 2.05), base, .02, M=M)
        for g in gaps(a, b, H): m.box((g[0], f - .10, .19), (g[1], f + .02, .46), trim_, .03, M=M)
        m.box((a - .08, f - .12, 2.04), (b + .08, f + .02, 2.30), trim_, .035, M=M); m.box((a - .05, f - .07, 2.28), (b + .05, f + .02, 2.42), high, .02, M=M)
        # grey floors
        top = 3.75 if M is W else 5.0; cut = [] 
        lights = [(x, 2.68, .52, .50) for x in (-2.5, -1.5, -.42, .66, 1.72, 2.72)] + [(x, 4.02, .52, .50) for x in (-.42, .66, 1.72, 2.72)] if M is None else []
        O = [hole(*w) for w in lights]
        if M is None: wall(m, a, b, 2.4, 3.5, f, grey, O); wall(m, -1.0, b, 3.5, top, f, grey, O)
        elif M is N: wall(m, a, b, 2.4, 3.5, f, grey, M=M); wall(m, a, 1.0, 3.5, top, f, grey, M=M)
        else: wall(m, a, b, 2.4, top, f, grey, M=M)
        for w in lights: window(m, *w, f, lite, darkg, pane('d6def2'), bars=(1, 1), edge=.08, out=.05)
        for z in (3.36, 4.68):
            q = (-1.0, b) if M is None else (a, 1.0) if M is N else (a, b)
            if z > 4 and M is W: continue
            u, v = (a, b) if z < 4 else q; m.box((u - .04, f - .07, z), (v + .04, f + .02, z + .13), lite, .025, M=M)
        for z0, z1, rows in ((2.5, 3.3, (a, b)), (3.86, 4.62, (-1.0, b) if M is None else (a, 1.0) if M is N else (a, b))):
            if z0 > 3 and M is W: continue
            k = round((rows[1] - rows[0])/1.06)
            for i in range(k + 1):
                x = rows[0] + (rows[1] - rows[0])*i/k
                if any(abs(x - w[0]) < .4 and z0 < w[1] < z1 for w in lights): continue
                m.box((max(rows[0], x - .10), f - .055, z0), (min(rows[1], x + .10), f + .02, z1), lite, .025, M=M)
    m.box((-1.02, Y0, 3.2), (-.9, Y1, 5.0), grey, .02)
    for i in range(5): y = Y0 + .6 + i*1.4; m.box((-1.09, y - .1, 3.6), (-.95, y + .1, 4.66), lite, .025)
    # roofs: slabs with low parapets, the blue rim, the ventilator
    A = rect(X0, Y0, -.98, Y1); B = rect(-.98, Y0 + .02, X1, Y1); plate(m, A, 3.28, darkg); blocks(m, X0 + .22, -1.0, Y0 + .22, Y1 - .22, -3.285, [stucco('c2c3c6'), stucco('b6b7bc')], size=(.6, .6), depth=.025, M=FLAT, bond=0)
    sweep(m, [(-.98, Y1), (X0, Y1), (X0, Y0), (-.98, Y0)], soft([(-.24, 3.2), (-.24, 3.82), (.07, 3.82), (.07, 3.62), (0, 3.56)][::-1], .03, 2), lite, closed=False)
    plate(m, B, 4.78, darkg); blocks(m, -.62, 2.88, Y0 + .30, Y1 - .36, -4.785, [stucco('c2c3c6'), stucco('b6b7bc')], size=(.6, .6), depth=.025, M=FLAT, bond=0)
    sweep(m, soft(B, .06, 2, True), soft([(0, 4.84), (.12, 4.90), (.12, 5.14), (.08, 5.18), (.12, 5.22), (.12, 5.46), (.04, 5.54), (-.28, 5.54), (-.36, 5.46), (-.36, 4.7)], .03, 2), trim_); sweep(m, soft(B, .06, 2, True), soft([(.10, 5.24), (.15, 5.24), (.15, 5.44), (.10, 5.44)], .02, 1), high)
    m.box((.69, -2.3, 4.78), (2.5, -.69, 5.0), base, .04); hull(m, [(1.6 + s*w, -1.5 + t*d, z) for s in (-1, 1) for t in (-1, 1) for w, d, z in ((.86, .76, 4.98), (.62, .52, 5.30))], metal('8ab0b8'), .05); m.box((1.06, -1.80, 5.28), (2.14, -1.18, 5.33), base, .015)
    for i in range(6): x = 1.16 + i*.175; m.box((x, -1.74, 5.31), (x + .09, -1.24, 5.37), metal('a4c4ca'), .012)
    if not door:
        fit(m,(-3.08,-3.62,.19),(3.38,3.62,5.5))
        m.save(floor=.2)
        return
    dark_inside(m, .94, 2.06, .25, 2.0, Y0 + .02, -1.6)
    for x in (.86, 2.14): m.box((x - .085, Y0 - .12, .19), (x + .085, Y0 + .2, 2.04), lite, .025)
    m.box((.80, Y0 - .52, 2.0), (2.20, Y0 + .02, 2.12), darkg, .025); m.box((.76, Y0 - .56, 2.10), (2.24, Y0 + .02, 2.24), lite, .03); m.box((.9, Y0 - .30, .15), (2.1, Y0 + .1, .30), lite, .025)
    fit(m,(-3.08,-3.81,.19),(3.38,3.62,5.5))
    m.save(floor=.2)
def cabin(n):
    m=Model(n);green=metal('306761');light=stucco('c7dada')
    for i,(M,a,b,y) in enumerate(faces(-1.86,-1.86,1.86,1.86)):
        H=elevation(m,a,b,y,.375,2.93,light,[(-1,1.34,.8,.82)] if not i else [],ink,M,[hole(.5,0,1.14,2.25)] if not i else [])
        for x in (a,0,b) if i else (a,b):panel(m,x,y,1.64,.13,.15,2.54,green,.016,M)
        if i:
            for l,r in ((a,0),(0,b)):
                for z,t in ((.45,2.84),(2.84,.45)):bar(m,(l,y-.04,z),(r,y-.04,t),.045,aqua,M)
        panel(m,(a+b)/2,y,2.68,b-a,.13,.39,iron,.02,M)
    portal(m,.5,-1.87,1.14,.375,1.87,green,ink)
    panel(m,.5,-1.928,2.34,1.36,.39,.18,green,.035,seg=2)
    panel(m,-1,-1.82,1.75,.05,.12,.82,ink)
    panel(m,0,0,2.995,4,4,.21,green,.04,seg=2)
    for i in range(6):panel(m,(i-2.5)*.74,0,3.13,.115,4,.105,green,.023,seg=2)
    m.save()

def building_site(n):
    m=Model(n);open_=n.endswith('33')
    cream=stucco('a9a994' if open_ else 'c9c7b0');olive=metal('78785c');beam=metal('4e382f')
    P=rect(-1.97,-1.95 if open_ else -1.86,1.99,1.99 if open_ else 2.10)
    for i,(M,a,b,y) in enumerate(faces(*P[0],*P[2])):
        L=[(x,2.26 if open_ else 1.98,.53,1.11) for x in (-1.26,0,1.26)]
        if open_:L+=[(x,.48,.49,.98) for x in (-1.33,-.49,.35)]
        H=elevation(m,a,b,y,0,3.73 if open_ else 3.49,cream,L,olive,M,glass='glass__28323a',arched=not open_)
        blocks(m,a,b,.09,1.78,y,[stucco('8b8b7a'),stucco('979784')] if open_ else [stucco('b1a37c'),stucco('9a8c64')],H,(.91,.38),.026,.045,.02,M=M)
        if open_:panel(m,1.27,y-.02,.87,.75,.12,1.74,blue,.03,M)
    rim(m,P,1.68,.17,olive);rim(m,P,3.43,.1,olive)
    if open_:
        lid(m,P,3.61,.16,night);rim(m,P,3.69,.18,cream,.03,.26)
        for i in (-1,0,1):
            for j in (-1,0,1):
                if not i==j==0:panel(m,i*1.55,j*1.5,4.27,.23,.23,1.21,beam)
        rim(m,rect(-1.55,-1.5,1.55,1.5),4.21,.21,beam,.09)
    else:
        lid(m,P,3.42,.10,iron)
        skin(m,[[(x*k,y*k,z) for x,y in P] for k,z in ((1,3.48),(.97,3.59),(.74,3.84),(.65,3.88))],metal('427674'),True)
        lid(m,rect(-1.3,-1.25,1.3,1.37),3.83,.05,metal('659490'))
    for i,M in enumerate((None,E,N,W)):
        levels=[2,3.75] if open_ else [1.56,2.62]
        for j,x in enumerate((-2.56,-.92,.92,2.56)):
            y=-2.72 if not open_ else -2.62
            bar(m,(x,y,0),(x,y,levels[-1]+.78 if open_ else 3.75),.055,olive,M)
            m.cyl((x,y,0),(x,y,.33),.102,olive,8,M=M)
            for z in levels:m.cyl((x,y,z-.14),(x,y,z+.08),.081,iron,8,M=M)
        for k,z in enumerate(levels):
            if not open_ and i==k:continue
            for dy in (-2.26,-2.53):panel(m,0,dy,z,5.68,.25,.102,metal('5a5646'),.015,M)
            for x in (-2.56,-.92,.92,2.56):
                panel(m,x,-2.45,z,.18,.82,.118,iron,.012,M)
                for s in (-1,1):panel(m,x+s*.15,-2.45,z+.05,.087,.76,.025,metal('cbbf2c'),.005,M)
            for x in (-1.72,0,1.72):bar(m,(x-.79,-2.62,z),(x+.79,-2.62,z+.53),.026,olive,M)
    T=put(1.33,-2.82,0,Matrix.Rotation(-.058,4,'X')) if open_ else put(-1.95,-2.63,.081,Matrix.Rotation(pi/2,4,'Y') @ Matrix.Rotation(pi/2,4,'Z'))
    length=4.11 if open_ else 2
    for s in (-1,1):panel(m,s*.32,0,length/2,.073,.087,length,ink,M=T)
    for i in range(round(length/.23)):bar(m,(-.32,0,.12+i*.23),(.32,0,.12+i*.23),.035,iron,T)
    if open_: fit(m,(-2.88,-3,0),(2.75,2.75,4.88))
    else: fit(m,(-2.69,-2.88,0),(2.88,2.94,3.88))
    m.save()

def vehicles(n):
    m=Model(n);rv=n.endswith('112');paint=metal('ce6068' if rv else 'eedca6');highlight=metal('ffabb0' if rv else 'fff3ce')
    for x in ((-1.05,1.28) if rv else (-1.18,1.18)):
        for s in (-1,1):
            T=put(x,s*1.08,.59) if rv else put(s*1.15,x*.74,.59,E)
            m.lathe([(.30,-.16),(.36,-.1),(.36,.1),(.30,.16)],(0,0,0),ink,20,M=join(T,OUT_S))
            for f in (1,-1):
                disc(m,(0,-.15,.0),.222,.037,steel,16,join(T,N if f<0 else None))
    if rv:
        for x in (-.995,1.08):panel(m,x,0,.91,.8,2.42,.77,paint,.09,seg=2)
        panel(m,0,.72,.91,1.36,.94,.77,paint,.06,seg=2)
        P=soft([(-2.65,1.12),(1.91,1.12),(1.91,2.09),(1.6,2.51),(-.44,2.765),(-2.36,2.51),(-2.65,2.1)],.14,4,True)
        # Front and rear skins with a canopy crossing over the entrance.
        profile=[p for p in P if p[1]>1.15]
        sweep(m,profile,[(0,-1.24),(0,1.24),(-.09,1.24),(-.09,-1.24),(0,-1.24)],paint,closed=False,M=OUT_S)
        for x in (-1.64,1.24):panel(m,x,0,1.135,2.05 if x<0 else 1.34,2.48,.08,paint)
        for M in (None,N):
            front=M is None
            a,b=(-2.65,1.91) if front else (-1.91,2.65)
            L=[(-2,1.31,.63,.63),(1.36,1.31,.59,.63)] if front else [(-1.3,1.34,.76,.63),(.1,1.34,.75,.63),(1.73,1.34,.75,.63)]
            elevation(m,a,b,-1.22,1.13,2.1,paint,L,highlight,M,[hole(0,0,1.13,2.13)] if front else [],pane('b6c5e8'))
            m.prism([(a,2.1),(b,2.1),(b-.31,2.48),(-.44 if front else .44,2.74),(a+.31,2.48)],-1.23,-1.16,paint,.015,M=M)
            for l,r in ([(a,-.62),(.62,b)] if front else [(a,b)]):panel(m,(l+r)/2,-1.246,1.18,r-l,.085,.094,steel,M=M)
        for y in (-1.22,0,1.22):m.tube([(x,y,z) for x,z in profile],.047,highlight)
        for i in range(13):
            x=-1.68+.21*i
            for y in (-.59,.59):panel(m,x,y,2.788-abs(x+.44)*.126,.074,.85,.042,paint,.011)
        for x in (-2.05,1.36):panel(m,x,0,2.57,.37,.69,.078,steel,.03,put(x,0,2.57)@Matrix.Rotation(-.13 if x<0 else .13,4,'Y')@put(-x,0,-2.57))
        doorway(m,-.565,.565,.2,2.12,-2,.05)
        portal(m,0,-1.245,1.13,.32,1.8,steel,pearl,depth=1.28)
        panel(m,-.82,-1.25,1.64,.43,.08,.52,paint)
        for i in range(4):panel(m,-.82,-1.296,1.45+i*.11,.38,.06,.04,highlight)
        panel(m,-2.75,0,1.69,.24,1.72,.16,iron)
    else:
        P=soft(rect(-1.36,-1.42,1.36,1.48),.28,3,True)
        lid(m,P,.6,.66,paint,.075);rim(m,P,.47,.22,iron)
        panel(m,0,.85,1.238,2.31,1.09,.1,iron)
        for s in (-1,1):
            panel(m,1.25*s,.88,1.37,.14,1.06,.36,paint)
            panel(m,.85*s,-1.4,1.01,.44,.09,.24,lamp('deeeff'))
            panel(m,.85*s,-1.42,.72,.24,.08,.09,lamp('ff9127'))
        panel(m,0,-1.476,.59,.46,.05,.21,brass)
        panel(m,0,1.48,1.21,2.46,.106,.36,paint)
        for s in (-1,1):panel(m,s*1.03,1.54,.97,.23,.06,.23,lamp("e75536"))
        for j in range(7):panel(m,(j-3)*.27,.86,1.301,.21,1.1,.06,steel)
        A=rect(-1.19,-1.08,1.19,.24);B=rect(-.96,-.61,.96,.13)
        skin(m,[[(x,y,z) for x,y in P0] for z,P0 in ((1.21,A),(2.15,B))],'glass__526789',True)
        for p,q in zip(A,B):bar(m,(*p,1.22),(*q,2.17),.085,paint)
        lid(m,soft(rect(-1.04,-.7,1.04,.21),.12,2,True),2.12,.13,highlight)
        for j in range(4):panel(m,0,-1.411,.806+j*.096,.84,.054,.043,steel)
    m.save()

def bridge(n):
    m=Model(n);red=metal('b4240e');dark=metal('7c140a')
    panel(m,-1.51,.02,-.064,9,8.07,.34,iron)
    for i in range(33):panel(m,-5.87+i*.27,0,.119,.265,6.7,.044,stucco('c4b4a4'),.01)
    for s in (-1,1):
        y=s*4.53
        P=[(-6.03,2.12),(.98,.56),(2.91,.12),(2.91,-.12)]+[(2.91-8.94*i/16,-.12-3.34*(i/16)**3) for i in range(1,17)]
        m.prism(P,y-.49,y+.49,dark,.045)
        bar(m,(-6,y,2.91),(2.86,y,.96),.122,red)
        for i in range(25):
            x=-5.96+i*.365;z=2.1-(x+6)*.222
            panel(m,x,y,z+.43,.092,.75,.86,red)
        for z in (2.17,2.92):
            for j in (-.44,.44):bar(m,(-6,y+j,z),(2.9,y+j,z-1.96),.094,red)
        panel(m,-1.5,s*3.71,.157,9,.68,.15,steel)
        panel(m,2.25,s*2.92,.74,1.39,1.16,1.23,iron,.07,seg=2)
        truss(m,[(2.25,s*2.92,1.21),(2.25,s*2.92,5.3)],.86,red,(0,1,0),.79,.087)
        for z in (1.34,2.16,2.93,3.72,4.48,5.31):panel(m,2.25,s*2.92,z,1.06,1.05,.116,red)
    truss(m,[(2.25,-2.94,4.9),(2.25,2.94,4.9)],.82,red,bay=.74,r=.079)
    for y in (-2.61,0,2.61):
        m.lathe([(.33,5.26),(.33,5.48),(.25,5.55)],(2.25,y,0),iron,16)
        m.lathe([(.222,5.51),(.207,5.9),(.18,6.01),(.11,6.07),(0,6.08)],(2.25,y,0),lamp('ffad33'),16)
    panel(m,5.25,3.06,.17,3.5,2.37,.095,iron)
    blocks(m,3.65,6.91,2.02,4.06,-.213,[concrete],size=(.5,.5),M=FLAT)
    for y in (2,4.1):panel(m,5.25,y,.41,3.5,.27,.46,steel)
    panel(m,5,2,.81,.9,.33,.62,iron)
    panel(m,5,1.817,.85,.71,.045,.35,pane('3173aa'))
    for i,c in enumerate(('d84a34','72deac')):disc(m,(5.24,1.789,.92-i*.16),.055,.03,lamp(c))
    m.save(floor=-3.46)

def transit(n):
    m=Model(n);wallc,lite,deep=map(metal,'3c4f56 6f8a8c 27343c'.split());sky=['window__6cc0ec','window__3f93cc']
    for s in (-1,1):
        out=[(1.55,.23),(3.47,.23),(3.47,2.2),(2.82,3.44),(1.55,3.44)]
        m.prism([(1+s*q,z) for q,z in out],-1.93,5.04,wallc,.05)
        for y in (-1.94,-.72,.54,1.7,2.84,3.9,4.97):
            m.prism([(1+s*q,z) for q,z in ((1.56,.26),(3.52,.26),(3.52,2.21),(2.86,3.49),(1.56,3.49))],y-.075,y+.075,lite,.045)
        for y in (-1.33,-.09,1.12,2.27,3.37,4.43):
            m.box((1+s*3.44,y-.42,.6),(1+s*3.50,y+.42,1.02),deep,.02);m.box((1+s*3.44,y-.42,1.16),(1+s*3.51,y+.42,1.96),'window__6fa6b8',.025)
            m.prism([(1+s*q,z) for q,z in ((3.44,2.32),(3.50,2.30),(2.95,3.32),(2.89,3.30))],y-.40,y+.40,deep,.012)
        for z in (.3,2.12):m.box((1+s*3.40,-1.95,z),(1+s*3.56,5.02,z+.13),lite,.03)
        panel(m,1+s*1.82,-2.76,1.48,.58,1.73,2.5,wallc,.06,seg=2)
        for z in (.36,2.5):panel(m,1+s*1.82,-2.8,z,.68,1.8,.17,lite,.035)
        panel(m,1+s*1.82,-3.62,1.33,.24,.056,1.78,blue)
        for j in range(5):panel(m,1+s*1.82,-3.65,.62+j*.34,.25,.05,.24,lamp('93cbff' if j>2 else '4a9be0'))
    portal(m,1,-3.39,3,.25,2.67,wallc,lite,depth=2.3)
    # the lid that comes out over the way in, its corners cut
    P=[(-.9,-3.62),(2.9,-3.62),(3.82,-2.7),(3.82,5.05),(-1.82,5.05),(-1.82,-2.7)]
    lid(m,P,3.1,.34,wallc,.06);sweep(m,soft(P,.06,2,True),soft([(-.02,3.2),(.10,3.22),(.10,3.42),(.0,3.52),(-.34,3.52),(-.42,3.44)],.03,2),lite)
    lid(m,[(-.4,-3.1),(2.4,-3.1),(3.1,-2.4),(3.1,-1.6),(-1.1,-1.6),(-1.1,-2.4)],3.40,.10,deep,.03)
    for i in range(5):panel(m,1,-2.86+i*.28,3.53,2.7+min(i,2)*.4,.12,.05,lite,.012)
    # curved glass in strips between bars
    P=soft([(-1.51,3.50),(.75,4.49),(1.76,4.62),(5,4.62)],.54,5);Q=[P[0]]
    for a,b in zip(P,P[1:]):k=max(1,round(math.dist(a,b)/.42));Q+=[(a[0]+(b[0]-a[0])*i/k,a[1]+(b[1]-a[1])*i/k) for i in range(1,k+1)]
    m.prism(P+[(5,3.48),(-1.51,3.48)],-.97,2.97,metal('24506e'),.032,axis='x')
    for i,(a,b) in enumerate(zip(Q,Q[1:])):
        T=put(0,a[0],a[1],Matrix.Rotation(math.atan2(b[1]-a[1],b[0]-a[0]),4,'X'));L=math.dist(a,b)
        for x in (-1,0,1,2):m.box((x+.05,.025,-.02),(x+.95,L-.025,.035),sky[i%2],.012,M=T,segments=1)
    for x in (-1,3):m.tube([(x,y,z+.02) for y,z in P],.085,lite)
    for x in (0,1,2):m.tube([(x,y,z+.02) for y,z in P],.045,blue)
    m.save()

def concourse(n):
    m=Model(n);north=n.endswith('440');f=-2.4 if north else -4.9;back=f+7.23;first=-7.78 if north else -9
    q=-4.65 if north else -6.59
    P=[(-4.66,q),(4.66,q),(5.64,q+.66),(5.64,back),(-5.64,back),(-5.64,q+.66)]
    lid(m,P,.24,.66,metal('457c91'));rim(m,P,.74,.19,aqua)
    lid(m,[(x*.925,y+.27 if y<q+.7 else y) for x,y in P],.92,.031,iron,.01)
    steps(m,0,first,3.32,q-first+.05,.24,.71,5,blue,steel)
    for s in (-1,1):
        m.prism([(first,.24),(first,.39),(q,1.09),(q,.24)],1.48*s,1.78*s,aqua,.035,axis='x')
        x=s*4.33
        panel(m,x,(f+back)/2,2.2,.31,back-f,2.53,steel)
        for j in range(3):
            y=f+1.21+j*2.37
            panel(m,x+s*.16,y,2.19,.1,2.26,1.97,pane('bfd5df'))
            for h in (1.28,3.16):panel(m,x+s*.22,y,h,.12,2.35,.087,brass)
        for y in (f,back-.48):
            m.lathe([(.49,.94),(.49,1.38),(.39,1.53),(.36,3.42),(.45,3.54)],(x,y,0),aqua,12,.025)
    if not north:
        for i in range(6):
            for j in range(6):panel(m,(i-2.5)*1.128,f+.69+j*1.2,.962,1.124,1.194,.024,pearl if (i+j)%2 else iron,.006)
    vault(m,0,f,back,3.46,4.5,3.19,.17,'glass__bac6dc')
    # Separate arched panes with bronze glazing bars between the main frames.
    for j in range(3):
        a=f+(back-f-.095)*j/3+.115
        b=a+(back-f-.095)/3-.23
        for i in range(12):
            t,u=pi*(i+.025)/12,pi*(i+.975)/12
            arc=lambda v:(4.56*cos(v),3.46+3.25*sin(v))
            x,z=arc(t)
            X,Z=arc(u)
            m.quad([(x,a,z),(x,b,z),(X,b,Z),(X,a,Z)],pane('e3e9f3' if (i+j)%3 else 'bfd5e8'))
            bar(m,(x,a,z),(x,b,z),.035,brass,n=6)
    for j in range(4):
        y=f+(back-f-.095)*j/3;colour=aqua if j in (0,3) else brass
        vault(m,0,y-.10,y+.10,3.43,4.64,3.36,.29,colour)
        for s in (-1,1):panel(m,s*4.54,y,2.24,.19,.18,2.62,colour)
    for s in (-1,1):panel(m,s*.38,(f+back)/2,6.67,.11,back-f,.12,brass)
    panel(m,0,(f+back)/2,6.69,.68,back-f,.18,aqua)
    m.prism(arch(0,3.38,4.41,3.18),f-.14,f+.1,metal('386a84') if north else ink,.04)
    panel(m,0,f-.14,3.54,8.83,.16,.3,aqua)
    # Silver pointed arch and its pendant lights.
    for s in (-1,1):
        A=[(s*x,f-.69,z) for x,z in soft([(1.85,4.56 if north else 3.17),(1.66,4.61),(1.19,5.9),(.68,6.59),(0,6.89)],.32,4)]
        m.tube(A,.211,pearl,12)
        if north:continue
        x=s*1.84
        m.lathe([(.3,1),(.3,1.27),(.23,1.31),(.23,3.21),(.27,3.38)],(x,f-.67,0),steel,12)
        for j in range(4):m.cyl((x,f-.67,1.39+.44*j),(x,f-.67,1.68+.44*j),.253,lamp('ffbf48'),12)
        panel(m,s*3.09,f,2.17,1.92,.24,2.42,ink)
        for j in range(3):
            x=s*(2.53+j*.52)
            bar(m,(x,f-.25,1),(x,f-.25,3.44),.027,steel)
            for k in range(5):m.ball((x,f-.25,1.31+.41*k),.113,lamp('8ac6fa' if j==1 else '4778db'),(1,1,1.42),n=2)
    if not north:
        m.ball((0,f-.31,4.82),.79,pearl,(1,.23,.8))
        for s in (-1,1):
            disc(m,(s*.57,f-.45,4.82),.26,.084,blue)
            disc(m,(s*.57,f-.53,4.82),.136,.048,brass)
        panel(m,0,f-.47,4.99,.62,.08,.37,blue)
    m.save()

MAKERS=dict(o5_1=town.gate,o5_102=bridge,o5_112=vehicles,o5_134=truck,o5_148=transit,
            o5_151=town.board_sign('green'),o5_153=town.stone_sign,o5_154=town.board_sign('wood'),
            o5_155=vending,o5_156=town.bin_,o5_24=fountain,o5_261=grey_door,o5_321=tower_block,o5_322=garden_block,
            o5_33=building_site,o5_34=building_site,o5_35=beams,o5_36=sandbag,o5_37=ruins,o5_38=ruins,
            o5_429=concourse,o5_54=rooms_50.build,o5_55=rooms_50.build,o5_56=cone,o5_67=cabin,o5_95=office)
if __name__=='__main__': main(MAKERS)
