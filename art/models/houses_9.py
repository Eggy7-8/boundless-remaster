"""Airfield, aircraft, greenhouse and timber cottage."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from drift_parts import *
import houses_52 as common
import bmesh

blue, navy, red = metal('277fa5'),metal('175676'),metal('bd1748')

def blue_door(n):
    m=Model(n)
    door_leaf(m,-1.06,.06,.375,2,metal('436f97'),metal('5798d8'),lemon,thick=.04,stile=.112)
    for t in (-1,1):
        for x in (-.72,-.50,-.28):
            m.box((x-.018,t*.024,.49),(x+.018,t*.047,1.88),metal('4276a8'),.008)
    m.save()

def air_door(m):
    for x in (-.75,0):
        door_leaf(m,x,x+.75,.25,2.75,slate,steel,silver,glass=(0,),thick=.034,knob_left=x==0,stile=.097,y=-1.115)
        m.box((x,-1.17,2.29),(x+.75,-1.07,2.75),slate,.023)

def cottage(m):
    beam,oak,wallc=wood('633f2b'),wood('8a5c40'),wood('b8895f')
    cladding=[wood('deb484'),wood('d4a277')]
    for T,L,y in ((None,1.77,-1.78),(N,1.77,-1.78),(E,1.77,-1.78),(W,1.77,-1.78)):
        wins=[(-.82,1.08,.74,.95)] if T is None else [(0,1.06,.96,1.0)]
        holes=[hole(*q) for q in wins]+([(-.07,.25,1.07,2.09)] if T is None else [])
        wall(m,-L,L,.25,2.68,y,wallc,holes,T)
        boards(m,-L,L,.46,2.67,y,cladding,holes,.24,.04,T)
        for x,z,w,h in wins:window(m,x,z,w,h,y,beam,beam,M=T,bars=(2,2),edge=.095,thin=.034,head=True)
        for a,b in ([(-L,-.07),(1.07,L)] if T is None else [(-L,L)]):
            m.box((a,y-.08,.25),(b,y+.04,.49),oak,.024,M=T)
        m.box((-L,y-.09,2.54),(L,y+.08,2.72),beam,.025,M=T)
    for T in (None,N):
        m.prism([(-1.96,2.64),(1.96,2.64),(0,4.1)],-1.77,-1.67,wallc,.02,M=T)
        boards(m,-1.88,1.88,2.7,4.05,-1.78,cladding,high=.205,M=T,shape=lambda z:(-(4.18-z)*1.4,(4.18-z)*1.4))
        m.window(0,2.86,.63,.65,-1.94,beam,'window',M=T,bars=(2,2),edge=.07)
        m.box((-.39,-1.89,2.78),(.39,-1.75,3.55),beam,.025,M=T)
    for s in (-1,1):
        for t in (-1,1):
            x,y=1.67*s,1.74*t
            m.box((x-.19,y-.24,.25),(x+.19,y+.24,2.77),beam,.04,turn=True)
            m.box((x-.215,y-.255,.25),(x+.215,y+.255,.44),oak,.028)
        slope(m,s,2.1*s,2.73,0,4.11,-2.065,2.055,[red,metal('ce2256')],beam,oak,(.36,.285),seed=s+6)
        gutter(m,(s*2.12,-2.09,2.72),(s*2.12,2.07,2.72),red)
        m.tube([(s*2.12,1.78,2.72),(s*2.12,1.78,2.58),(s*1.91,1.78,2.45),
                (s*1.91,1.78,.40),(s*1.99,1.78,.32)],.042,red)
        for z in (.61,1.7,2.35):m.box((s*1.8,1.717,z),(s*1.965,1.843,z+.05),brass,.01)
    cap(m,(0,-2.08,4.17),(0,2.08,4.17),metal('d33462'),.095)
    # West dormer and little tiled door hood.
    T=put(-1.98,.25,3.075,W)
    start=len(m.bm.verts)
    m.box((-.48,0,-.38),(.48,.72,.012),oak,.012)
    m.prism([(-.48,0),(.48,0),(0,.53)],0,.72,oak,.012)
    for s in (-1,1):
        slope(m,s,s*.57,0,0,.57,-.2,1.06,red,beam,oak,(.26,.2))
    m.bm.verts.ensure_lookup_table()
    for v in m.bm.verts[start:]:v.co=T @ v.co
    m.window(0,.065,.35,.24,-.045,beam,'window',M=T,bars=(2,1),edge=.04)
    portal(m,.50,-1.955,1.135,.25,2.075,beam,.73,.14)
    m.prism([(-2.20,2.12),(-2.2,2.2),(-1.75,2.44),(-1.75,2.12)],-.23,1.23,beam,.022,axis='x')
    tiles(m,(-.235,-2.2,2.21),(1.235,-2.2,2.21),(1.235,-1.75,2.45),(-.235,-1.75,2.45),red,(.32,.25),.035)

def tower(m):
    grey,trimc,dark=metal('a7a8ac'),metal('878a90'),metal('565a63')
    wall(m,-3.27,3.27,.25,2.79,-1.5,trimc,[(-1.05,.25,1.05,2.76)])
    m.box((-3.27,-1.37,.25),(3.27,2.14,2.76),grey,.06)
    for s,T in ((-1,W),(1,E)):
        x=s*2.27
        band(m,(x-.82,-1.64),(x+.82,-1.64),1.12,1.15,3,dark,'window',.083)
        for j in range(3):
            a=x-.8+j*.54
            m.box((a,-1.565,.41),(a+.51,-1.46,1.065),grey,.024)
        m.box((x-.88,-1.69,1.03),(x+.88,-1.48,1.13),silver,.022)
        band(m,(3.34*s,.29-s*1.42),(3.34*s,.29+s*1.42),1.08,1.2,4,dark,'window',.08)
        for t in (-1.46,2.07):
            m.box((s*3.13,t-.078,.25),(s*3.33,t+.08,2.75),trimc,.026)
        P=[(.75*s,-2.51),(1.25*s,-2),(1.25*s,-1.42),(.75*s,-1.3)]
        m.prism(P,.25,2.79,grey,.04,axis='z')
        for a in (.81,1.16):m.box((s*a,-3.27+a,.36),(s*(a+.065),-3.13+a,2.73),trimc,.015)
    portal(m,0,-2.48,1.50,.25,2.74,trimc,1.04,.116)
    m.prism([(-1.23,-2),(-.74,-3.46),(.74,-3.46),(1.23,-2)],.16,.252,steel,.016,axis='z')
    band(m,(2.83,2.205),(-2.83,2.205),1.02,1.12,8,dark,ice)
    P=[(-3.24,-1.92),(-1.85,-1.92),(-.94,-2.92),(.94,-2.92),(1.85,-1.92),(3.24,-1.92),(3.62,-1.54),(3.62,2.04),(3.24,2.42),(-3.24,2.42),(-3.62,2.04),(-3.62,-1.54)]
    m.prism(P,2.74,3.39,blue,.065,axis='z')
    trim(m,P,2.86,.09,navy)
    trim(m,P,3.34,.16,blue,.05,.32)
    plate(m,P,3.405,navy)
    for x in (-2.92,-2.19,0,2.19,2.92):
        y=-1.925 if x else -2.93
        disc(m,(x,y,3.13),.147,.052,navy)
        disc(m,(x,y-.04,3.13),.086,.05,light('ffde76'))
    base=octagon(0,-1.25,1.255,1.255,.38)
    m.prism(base,3.4,5.23,trimc,.045,axis='z')
    for i,(p,q) in enumerate(zip(base,base[1:]+base[:1])):
        T,L=edge_of(p,q)
        if i%2:band(m,p,q,3.67,1.38,2,trimc,silver)
        else:
            m.box((L/2-.27,-.07,3.46),(L/2+.27,.02,5.21),silver,.028,M=T)
            for j in range(3):
                z=3.58+.51*j
                m.box((L/2-.16,-.088,z),(L/2+.16,-.055,z+.35),dark,.016,M=T)
    P=octagon(0,-1.25,1.71,1.71,.49)
    m.prism(P,5.23,5.75,blue,.06,axis='z')
    trim(m,P,5.35,.075,navy)
    disc(m,(0,-2.965,5.52),.084,.065,light('ffe483'))
    # Canted glazing around the control room
    A=octagon(0,-1.25,1.22,1.22,.38)
    B=octagon(0,-1.25,1.51,1.51,.44)
    for i in range(8):
        j=(i+1)%8
        a,b,c,d=V((*A[i],5.79)),V((*A[j],5.79)),V((*B[j],7.24)),V((*B[i],7.24))
        m.quad([a,b,c,d],pane('d2e4f0'))
        ribs(m,a,d,dark,.071,.07)
        if not i%2:
            for f in (.33,.67):ribs(m,a.lerp(b,f),d.lerp(c,f),dark,.045,.055)
    trim(m,A,5.75,.16,dark,.055)
    trim(m,B,7.09,.18,dark,.055)
    m.prism(B,7.2,7.44,blue,.054,axis='z')
    trim(m,B,7.33,.115,navy,.09)
    hull(m,[(*p,z) for z,h in ((7.4,1.51),(7.75,1.08),(7.94,.64)) for p in octagon(0,-1.25,h,h,h*.28)],blue,.05)
    for x,y,z in ((-2.94,-1.32,3.41),(-1.17,-1.48,7.48)):
        m.lathe([(.21,0),(.21,.14),(.105,.23),(.05,.26),(.05,1.36)],(x,y,z),dark)
        for h in (.44,.74):m.cyl((x-.24,y,z+h),(x+.24,y,z+h),.042,silver,8)
        m.cyl((x,y,z+1.32),(x,y,z+1.51),.067,light('ffcf57'))

def greenhouse(m):
    # Six glazed bays on a kerb; every pane is blue with a pale band drawn over it, the ribs dark. Section follows the original bent ribs.
    path=[(-1.76,.21),(-1.76,1.11),(-1.76,1.96),(-1.53,2.58),(-.89,3.17),(0,3.39),(.89,3.17),(1.53,2.58),(1.76,1.96),(1.76,1.11),(1.76,.21)]
    frame,rib=metal('5b626c'),metal('737b86')
    m.box((-4.13,-1.81,.125),(4,1.81,.31),frame,.03)
    w=8.01/6
    for j in range(6):
        x=-4.07+j*w
        for i,((y,z),(v,h)) in enumerate(zip(path,path[1:])):
            T=put(x,y,z,Matrix.Rotation(atan2(h-z,v-y),4,'X'))
            L=hypot(v-y,h-z)
            def glazing():
                m.box((.03,.03,-.09),(w-.03,L-.03,.0),glass('4f8fc4' if i%2 else '5a9cd0'),0,M=T)
                a,b=(.52,.86) if i<5 else (.14,.48)
                m.quad([(.09,L*a,.004),(w-.09,L*a,.004),(w-.09,L*b,.004),(.09,L*b,.004)],glass('86bfe6'),M=T)
                m.quad([(.09,L*(.10 if i<5 else .84),.004),(w-.09,L*(.10 if i<5 else .84),.004),(w-.09,L*(.16 if i<5 else .90),.004),(.09,L*(.16 if i<5 else .90),.004)],glass('3f78ac'),M=T)
            plain(m,glazing)
    for i in range(7):m.tube([(-4.07+i*w,y,z) for y,z in path],.075,frame,6)
    for y,z in path:m.cyl((-4.07,y,z),(3.94,y,z),.055,rib if z>2 else frame,6)
    for x in (-4.07,3.94):
        m.prism(path,x-.02,x+.02,glass('6fb0de'),.01,axis='x')
        for y in (-.59,.59):m.cyl((x,y,.28),(x,y,3.23),.06,frame,6)
        for z,y in ((1.12,1.76),(1.96,1.76),(2.6,1.50)):m.cyl((x,-y,z),(x,y,z),.055,frame,6)

def plane(m,prop):
    accent=metal('da9d22') if prop else metal('256b97')
    body=metal('d0d2d4')
    tire=flat('30313b')
    # Stations from nose to tail: y, centre height, half width, half height.
    stations=([(-2.72,1.14,.18,.17),(-2.54,1.15,.35,.30),(-2.39,1.16,.39,.35),
               (-2.30,1.15,.43,.42),(-2.08,1.22,.55,.56),(-1.78,1.26,.63,.61),
               (-1.4,1.27,.675,.66),(.72,1.27,.68,.66),(1.12,1.34,.60,.595),
               (1.24,1.36,.57,.57),(1.34,1.38,.54,.55),(2.65,1.67,.24,.285),(3.33,1.78,.11,.14),(3.53,1.8,.04,.052)]
              if prop else [(-4,1.19,.175,.18),(-3.80,1.26,.52,.43),(-3.62,1.38,.725,.63),
                  (-3.46,1.53,.839,.82),(-3.25,1.73,.94,1.03),(-2.83,1.89,1.038,1.2),
                  (-2.23,1.93,1.095,1.255),(-1.63,1.93,1.12,1.27),(2.48,1.93,1.12,1.27),
                  (3.34,1.94,.84,.96),(4.52,2,.32,.46),(4.94,2.02,.14,.23)])
    def station(st,delta=0):
        y,z,r,h=st
        return [((r+delta)*cos(i*pi/16),y,z+(h+delta)*sin(i*pi/16)) for i in range(32)]
    rings=[station(s) for s in stations]
    for j,(a,b) in enumerate(zip(rings,rings[1:])):
        mat=accent if prop and j in (0,1,8,10) else body
        plain(m,lambda:skin(m,[b,a],mat,True))      # the rings of the seams would shade its few corners
    for i in (0,-1):
        p=rings[i]
        m.prism([(a,c) for a,b,c in p],p[0][1]-.01,p[0][1]+.01,steel,.004)
    for st in (stations[6],stations[7],stations[8]):
        y,z,r,h=st
        m.tube(station(st,.001)+[station(st,.001)[0]],.014,silver,6)
    # Flight deck glass follows the forward shell with individual mullions
    for j in range(4):
        a,b=stations[3],stations[4]
        def visor(u,t):
            y,z,r,h=[v+(w-v)*t for v,w in zip(a,b)]
            return (r*sin(u)*1.012,y-.012,z+h*cos(u)*1.012)
        u=-.954+j*.477
        path=[[visor(u+.44*i/4,t) for i in range(5)] for t in (.04,.54,1)]
        skin(m,path,glass('273749'))
        for row in (path[0],path[-1]):m.tube(row,.015,steel,6)
    for y,z in ((-1.51,1.94),(.37,1.94)) if prop else ((-1.1,3.20),(2,3.2)):
        m.lathe([(.07,-.025),(.07,.008),(.047,.048),(0,.053)],(0,y,z),light('dc4145'),10)
    def foil(s,root,tip,top):
        # Cambered section and contrasting outboard panel
        def section(t):
            x,y0,y1,z=[u+(v-u)*t for u,v in zip(root,tip)]
            return [(s*x,y0+(y1-y0)*f,z+h*(1-.55*t)) for f,h in
                    ((0,0),(.06,.082),(.32,.118),(.75,.073),(1,.018),(1,-.025),(.24,-.076),(.04,-.055))]
        for a,b,mat in ((0,.78,top),(.78,1,accent)):
            A,B=section(a),section(b)
            skin(m,[B,A] if s>0 else [A,B],mat,True)
            if b==1:m.prism([(y,z) for x,y,z in B],B[0][0],B[0][0]+s*.018,accent,.006,axis='x')
        m.cyl(section(.24)[3],section(.965)[3],.012,steel,6,0)
    for s in (-1,1):
        if prop:
            foil(s,(0,-.8,.67,1.939),(3.38,-.32,.71,1.955),body)
            foil(s,(.04,2.32,3.12,1.935),(1.74,2.57,3.17,1.952),accent)
        else:
            foil(s,(.80,-.47,1.37,1.48),(4.33,.68,1.56,1.91),body)
            foil(s,(.14,3.08,4.16,2.37),(1.91,3.5,4.54,2.51),body)
        # Nacelles and either propeller blades or a recessed fan
        for x in (1.39,2.34) if prop else (1.84,):
            z=1.49 if prop else 1.057
            T=put(s*x,-.65 if prop else -.036,z,OUT_S)
            a=On(m,T)
            r=.247 if prop else .465
            m.box((s*x-.083,-.12,z+.16),(s*x+.083,.40,1.93 if prop else 1.69),silver,.04)
            a.lathe([(r*.65,-1.16),(r,-.84),(r,-.11),(r*.98,0),(r*.88,.05),(r*.78,.04),(r*.78,-.13)],(0,0,0),body,24)
            a.lathe([(r*.48,-1.195),(r*.75,-1.15),(r*.75,-1.025)],(0,0,0),steel,20)
            a.lathe([(r*.80,-.14),(0,-.13)],(0,0,0),tire,20)
            if prop:
                a.lathe([(.19,-.05),(.16,.07),(.102,.19),(.025,.285),(0,.29)],(0,0,0),accent,16)
                for j in range(4):
                    B=T @ put(0,0,.17,around(45+j*90))
                    m.prism([(-.025,.08),(.026,.08),(.066,.31),(.036,.48),(-.042,.47),(-.06,.24)],-.024,.025,ivory,.012,axis='z',M=B)
                    m.box((-.043,.418,-.031),(.045,.455,.031),accent,.006,M=B,segments=1)
            else:
                a.lathe([(.108,-.14),(.075,-.04),(0,-.017)],(0,0,0),silver,16)
                for j in range(12):
                    m.prism([(.08,0),(.345,.008),(.32,.087),(.08,.04)],-.13,-.10,slate,.004,axis='z',M=T @ around(30*j))
        if not prop:
            for y in (-1.25,-.86,1.54,1.96):
                m.box((s*1.112,y-.069,1.82),(s*1.131,y+.069,1.946),ink,.014)
    # Fin, rudder, landing struts and hubcaps
    A=[(1.73,1.81),(2.65,2.66),(3.16,2.66),(3.43,1.79)] if prop else [(3.16,2.41),(3.79,3.46),(4.36,3.46),(4.44,2.24)]
    m.prism(A,-.085,.085,accent,.034,axis='x')
    m.prism([A[1],A[2],(2.98,3.15) if prop else (4.32,4.17),(2.79,3.15) if prop else (4.05,4.17)],-.078,.078,body,.023,axis='x')
    for x,y in ((0,-1.73),(-.48,.22),(.48,.22)) if prop else ((0,-2.67),(-.86,.68),(.86,.68)):
        r=.21 if prop else .29
        z=(.265 if prop else .30)+r
        m.cyl((x,y,z),(x,y+.08,z+.58),.066,steel)
        for s in (-1,1):
            m.cyl((x+s*.032,y,z),(x+s*.17,y,z),r,tire,18,.034)
            m.cyl((x+s*.16,y,z),(x+s*.184,y,z),r*.49,silver,14,.009)
            m.cyl((x+s*.174,y,z),(x+s*.196,y,z),r*.23,steel,10,.006)

def center(n):
    # Use the common Center down to the leaf position. The rear utility bay
    # reaches the north edge of the footprint in both of these areas.
    class LocalCenter(Model):
        def save(self,**kw):
            # The common vault skin faces inward when backface culling is on.
            roof=[f for f in self.bm.faces if self.mats[f.material_index]==common.RED
                  and min(v.co.z for v in f.verts)>4.39 and max(v.co.z for v in f.verts)>4.50]
            bmesh.ops.reverse_faces(self.bm,faces=roof)
            self.prism([(.94*cos(pi*i/20),4.39+.72*sin(pi*i/20)) for i in range(21)],1.91,1.99,common.RED,.012)
            self.box((-1.56,2.23,.20),(1.56,2.645,3.86),metal('304779'),.046)
            self.box((-1.64,2.21,3.80),(1.64,2.69,3.94),metal('ce3219'),.033)
            for x in (-1,0,1):
                self.box((x-.38,2.61,.70),(x+.38,2.66,1.58),ink,.025)
                for i in range(6):
                    z=.79+i*.13
                    self.box((x-.335,2.648,z),(x+.335,2.68,z+.062),steel,.011,segments=1)
            super().save(**kw)
    previous=common.Model
    try:
        common.Model=LocalCenter
        common.center(n)
    finally:
        common.Model=previous

MAKERS=dict(o9_0=center,o9_93=common.center_door,o9_152=common.board_sign('glass'),o9_153=common.stone_sign,o9_259=blue_door)
BUILD=dict(o9_57=tower,o9_58=cottage,o9_61=lambda m:plane(m,False),o9_331=lambda m:plane(m,True),o9_180=greenhouse,o9_287=air_door)
if __name__=='__main__':
    main(MAKERS)
    run(BUILD)
