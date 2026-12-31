"""Driftveil rooms including 90, 40, 26, 47 and 70. Run with optional iNN_ID names."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from drift_parts import *
import room_parts as home
from rooms_1 import computer
from props import hd_vending

def carton(m,w,d,h,taped):
    card=stone('dbbf75')
    m.box((-w,-d,0),(w,d,h-.032),card,.028)
    for s in (-1,1):
        m.box((s*.005,-d,h-.04),(s*w,d,h),stone('f4dc91'),.009)
        for x in (-w+.05,w-.05):
            m.box((x-.033,s*d,0),(x+.033,s*(d+.009),.067),stone('b39857'),.005)
        if taped:
            m.box((-.105,s*d,h-.22),(.105,s*(d+.014),h),stone('947541'),.006)
            for i in range(3):
                x=-.105+i*.07
                m.prism([(x,h-.21),(x+.035,h-.245),(x+.07,h-.21)],s*d,s*(d+.013),stone('947541'),.001)
    if taped:m.box((-.105,-d-.01,h-.007),(.105,d+.01,h+.012),stone('a48953'),.006)
    m.box((-w+.065,-d+.07,h-.002),(-w+.19,-d+.14,h+.007),stone('fff1bf'),.003)

def stack(m):
    carton(On(m,put(.06,0,.125)),.62,.73,.83,True)
    carton(On(m,place(.06,.04,.963,-17)),.45,.49,.70,True)

def kitchen(m):
    plan=[(-.75,.25),(.25,.25),(.25,-.5),(1,-.5),(1,1),(-.75,1)]
    m.prism(home.grow(plan,-.04),.125,.22,slate,.01,axis='z')
    m.prism(home.grow(plan,-.023),.20,.64,wood('864117'),.015,axis='z')
    for a,b in zip(plan[:3],plan[1:4]):
        T,L=edge_of(a,b)
        for i in range(2):
            x=(i+.5)*L/2
            w=L/4-.016
            m.box((x-w,-.01,.22),(x+w,.04,.63),wood('d66b17'),.012,M=T)
            m.box((x-w+.035,-.02,.265),(x+w-.035,.01,.59),wood('ec821d'),.01,M=T)
            u=x+(1-2*i)*(w-.046)
            m.box((u-.013,-.039,.42),(u+.013,-.012,.54),slate,.006,M=T)
    for a,b,c,d in ((-.75,.25,.25,.45),(-.75,.79,.25,1),(-.75,.44,-.56,.8),(.0,.44,.25,.8),(.25,-.5,1,1)):
        m.box((a,b,.63),(c,d,.735),metal('e2e3e6'),.012)
    path=soft(rect(-.58,.43,.02,.81),.055,3,True)
    sweep(m,path,[(.03,.73),(.03,.748),(-.02,.748),(-.04,.738),(-.06,.65)],silver)
    plate(m,path,.647,steel)
    m.cyl((-.28,.62,.645),(-.28,.62,.652),.035,ink,12,.003)
    m.tube([(-.28,.86,.73),(-.28,.86,.88),(-.28,.83,.92),(-.28,.69,.92),(-.28,.655,.88)],.019,silver)
    for x,c in ((-.38,'d95839'),(-.18,'4888be')):m.cyl((x,.86,.73),(x,.86,.78),.025,metal(c),10)
    m.box((.385,-.36,.73),(.865,.12,.76),slate,.015)
    m.lathe([(.14,0),(.14,.023),(.115,.023),(.115,.005),(.04,.005),(.04,.025),(0,.025)],(.625,-.12,.759),ink,16)
    for s in (-1,1):m.cyl((.49,-.12+s*.135,.795),(.76,-.12-s*.135,.795),.015,ink,6)

def register(m):
    cream,trim=metal('fff6da'),metal('ccbaaa')
    m.box((-.37,-.33,0),(.37,.32,.12),metal('436080'),.023)
    m.box((-.32,.29,.032),(.32,.332,.105),slate,.008)
    m.prism([(-.29,.10),(.27,.10),(.27,.19),(.06,.41),(-.29,.41)],-.32,.32,cream,.032,axis='x')
    m.box((-.32,-.31,.11),(.32,-.275,.235),trim,.01)
    m.box((-.29,-.30,.29),(-.035,-.28,.314),ink,.004)
    T=put(0,.07,.408,Matrix.Rotation(-.795,4,'X'))
    for i in range(4):
        for j in range(4):
            x=-.17+i*.112
            m.box((x-.034,.012+j*.065,0),(x+.034,.064+j*.065,.026),metal('459bc7') if i==3 else trim,.009,M=T,segments=1)
    m.cyl((.14,-.1,.4),(.14,-.1,.65),.056,trim)
    m.box((-.035,-.2,.615),(.32,-.028,.84),cream,.025)
    for y in (-.207,-.02):
        m.box((-.01,y-.01,.66),(.295,y+.01,.80),ink,.01)
        for x in (.10,.16,.22):m.box((x-.017,y-.013,.704),(x+.015,y+.013,.752),glass('9bdfc5'),.004)

def lift(m):
    teal,blue=metal('3c6068'),metal('80aec0')
    # Tiled cab and paired sliding glazed leaves
    for i in range(3):
        for j in range(3):
            m.box((-.24+i*.49,-.30+j*.49,-.06),(.24+i*.49,.18+j*.49,.005),stone(('bf9485','ba8679')[(i+j)%2]),.012)
    for x in (-.25,1.25):
        m.box((x-.03,-.33,0),(x+.03,1.17,2.27),metal('ae9480'))
        m.box((x-.047,-.33,.82),(x+.047,1.17,.89),brass,.013)
    m.box((-.27,1.11,0),(1.27,1.19,2.25),stone('b88470'))
    m.box((-.3,-.36,2.24),(1.3,1.19,2.31),teal)
    for a,b in ((-.63,-.26),(1.26,1.62)):
        m.box((a,-.47,0),(b,-.31,2.52),teal)
        for z,h,c in ((.16,.30,blue),(.5,1.06,ice),(1.6,.56,blue)):m.box((a,-.49,z),(b,-.43,z+h),c,.015)
    for a in (-.25,.5):
        m.box((a,-.43,.01),(a+.75,-.32,2.28),teal)
        for s in (-1,1):
            y=-.375+s*.062
            m.box((a+.065,y-.018,.24),(a+.685,y+.018,2.07),blue,.012)
            m.box((a+.10,y-.025,.28),(a+.65,y+.025,2.03),glass('adddea'),.012)
    m.box((-.64,-.52,2.25),(1.62,-.285,2.62),blue)
    m.box((-.64,-.54,2.36),(1.62,-.49,2.46),teal,.012)
    m.box((-.875,-.545,.62),(-.43,-.44,1.55),silver)
    disc(m,(-.65,-.54,1.1),.16,.026,brass)
    disc(m,(-.65,-.56,1.1),.117,.026,light('ffea88'))

def window_banks(m):
    # Tall side lights in map1012. Their cast sunlight comes from the renderer.
    for x,sign in ((-15.75,1),(-1.25,-1)):
        for i in range(4):
            y=3.125+i*1.90625
            t=place(x,y+.953,0,90*sign)
            m.box((-.95,-.032,-.375),(.95,.015,3.275),pane('78b5dc'),.02,M=t)
            for z,c in ((-.36,metal('f1c176')),(1.51,ivory),(3.17,steel)):
                m.box((-.95,-.077,z),(.95,.02,z+.095),c,.016,M=t)
            for u in (-.92,.92):m.box((u-.035,-.08,-.37),(u+.035,.03,3.26),silver,.012,M=t)

def monitor(m):
    casing=metal('434249')
    for low,high in [((.44,.425,.065),(.32,.30,.43)),((.32,.30,.43),(.46,.4,.68))]:
        hull(m,[(.03+s*w,.28+t*d,z) for s in (-1,1) for t in (-1,1)
                for w,d,z in (low,high)],casing,.028)
    m.box((-.46,-.165,.065),(.46,.72,.15),ink)
    m.box((-.39,-.11,.45),(.39,.67,.55),ink)
    m.prism([(-.18,.60),(.74,.60),(.72,1.51),(.58,1.845),(-.07,1.845),(-.18,1.55)],-.50,.56,casing,.042,axis='x')
    m.box((-.45,-.19,.71),(.50,-.14,1.52),ink)
    m.box((-.35,-.202,.82),(.41,-.17,1.41),glass('217748'))
    m.box((-.28,-.216,.88),(.34,-.19,1.35),glass('39ac54'))
    for i in range(6):
        x=-.31+i*.125
        m.box((x,-.15,1.56),(x+.065,.1,1.74),ink,.01)
        m.box((x,.71,.76),(x+.065,.75,1.21),ink,.01)
    m.box((-.33,.04,1.832),(.39,.48,1.855),slate,.012)

# The same furnishings and dimensions occur in multiple areas.
items={
 0:(computer,(-.71,-.29,.03),(.71,.5,2.25)),
 8:(lambda m:home.chair(m,'189fc9'),(-.375,-.41,.09),(.375,.28,.91)),
 16:(lambda m:home.bed(m,1.34,1.84,'966f55','624134','fff5db',.75,.49),(-.69,-1,0),(.69,.875,.75)),
 17:(kitchen,(-.75,-.5,.125),(1,1,.94)),
 18:(home.fridge,(-.44,0,.125),(.44,.5,1.875)),
 19:(lambda m:home.plant(m,stone('e0c692')),(-.50,-.48,0),(.50,.61,1.94)),
 20:(lambda m:home.bin_(m,'c7473b'),(-.36,-.36,.01),(.36,.36,.55)),
 35:(lambda m:home.bouquet(m,'f2eff0',('ffa45d','ffca57','f78d45','ffdf72')),(-.48,-.30,.14),(.44,.23,1.11)),
 38:(register,(-.37,-.34,0),(.37,.32,.84)),
 86:(hd_vending,(-.5,.125,.19),(.5,.5,2.25)),
 92:(lambda m:carton(m,.375,.34,.5,False),(-.375,-.19,.125),(.375,.50,.625)),
 93:(stack,(-.5625,-.75,.125),(.6875,.75,1.67)),
 126:(lambda m:home.lockers(m,1.72,.47,1.72,3,'c1bec2'),(-.875,0,.125),(.875,.5,1.875)),
 129:(lift,(-.875,-.56,-.0625),(1.625,1.19,2.625)),
 144:(monitor,(-.50,-.19,.06),(.56,.75,1.85)),
 166:(window_banks,(-15.75,3.125,-.375),(-1.25,10.75,3.28))}
groups={39:(8,16,17,18,20,35,92,93,126),40:(8,17,18,19,20,38),26:(19,),47:(19,129,166),70:(0,19,20,86,144)}
groups[90]=groups[39]

class Furniture(Model):
    def add(self,bm,mat,bevel=0,**kw):
        if self.name.split('_')[1] in ('0','17','93','129','166') and bevel<=.035:
            kw['segments']=1
        return super().add(bm,mat,bevel,**kw)

    def ball(self,at,r,mat,*args,**kw):
        if self.name.endswith('_35') and r<.04:
            return self.lathe([(r,0),(0,r)],at,mat,6,M=kw.get('M'))
        return super().ball(at,r,mat,*args,**kw)

    def tube(self,points,r,mat,n=8,**kw):
        if r==.008: # flower stems
            return super().tube([points[0],points[-1]],r,mat,4,**kw)
        return super().tube(points,r,mat,n,**kw)

def build(n):
    f,a,b=items[int(n.split('_')[1])]
    m=Furniture(n)
    f(m)
    export(m,(a,b),reach=.3)
if __name__=='__main__':main({f'i{g}_{i}':build for g,ids in groups.items() for i in ids})
