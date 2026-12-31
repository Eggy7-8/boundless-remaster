"""Mine stair, cave and river rocks, moving boulder and surf silhouette."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from drift_parts import *

def pebble(m,at,rad,col,seed,detail=2):
    bm=bmesh.new()
    bmesh.ops.create_icosphere(bm,subdivisions=detail,radius=1)
    rng=random.Random(seed)
    planes=[(V((rng.uniform(-1,1),rng.uniform(-1,1),rng.uniform(-1,1))).normalized(),rng.uniform(.74,.87)) for i in range(12)]
    for v in bm.verts:
        p=v.co.copy()
        for u,h in planes:p-=u*max(0,p.dot(u)-h)
        v.co=V(at)+V((p.x*rad[0],p.y*rad[1],max(-.49,p.z)*rad[2]))
    m.add(bm,'rock_grey__'+col)

def heap(m,big,palette,sea=False):
    rng=random.Random(35 if big else 7)
    height=1.50 if big else .50
    pebble(m,(.04,.05,.42),(.68,.66,.69),palette[0],32,3)
    for j in range(7):
        t=2*pi*(j+.33)/7
        r=rng.uniform(.30,.44)
        pebble(m,(.59*cos(t),.59*sin(t),.19),(r,r*.96,rng.uniform(.30,.59)),palette[1+j%2],j*14)
    for j in (1,3,6):
        t=j*2*pi/7
        pebble(m,(.78*cos(t),.78*sin(t),.10),(.2,.23,.20),palette[2],j*7)
    if sea:
        for j in range(12):
            ringpoints=[]
            for i in range(7):
                a=(j+i/6)*pi/6
                r=.96+.045*sin(a*9)
                ringpoints.append((r*cos(a),r*sin(a),.04+.012*sin(a*12)))
            m.tube(ringpoints,[.018,.043,.047,.04,.04,.033,.015],flat(('c1ecfc','84cfe7')[j%2]),6)
    w=1 if big else .5
    export(m,((-w,-w,.125),(w,.5,.125+height)),reach=.32)

def boulder(m):
    pebble(m,(0,.34,.5),(1.12,1.06,.98),'ffe099',38,4)
    export(m,((-.98,-.61,.06),(.98,1.29,1.31)))

def ride(m):
    # Rider rests at the origin. Body is submerged with only the dorsal ridge and flippers above.
    m.lathe([(0,-.38),(.28,-.35),(.48,-.27),(.55,-.16),(.53,-.092),(.44,-.03),(.26,.007),(0,.03)],
            (0,0,0),flat('4e365e'),28,M=place(0,.105,0,0,(1,1.05,1)))
    for s in (-1,1):
        hull(m,[(s*x,y,z) for x,y,h in ((.39,-.13,.05),(.41,.26,.045),(.74,.21,.02),(.69,.10,.03))
                for z in (-.065-h,-.065+h)],flat('674577'),.018)
    m.tube([(0,.44,-.17),(0,.64,-.14),(0,.75,-.07),(0,.84,.08),(0,.96,.33)],
           [.125,.091,.066,.04,.012],flat('634477'),12)
    export(m,((-.75,-.47,-.38),(.75,.97,.33)),floor=-.45)

def stair(m):
    rng=random.Random(83)
    base='rock_grey__706841'
    m.prism([(-1.84,0),(1.875,0),(1.875,2.90),(-1.84,.08)],-1.43,1.43,base,.045,axis='x')
    for i in range(12):
        y=-1.84+i*3.715/12
        z=(i+1)*.25
        x=rng.uniform(-.82,.82)
        for a,b in ((-1.405,x),(x,1.405)):
            m.box((a+.005,y,max(0,z-.54)),(b-.005,y+.322,z-.056),base,.022)
            m.box((a+.005,y-.018,z-.09),(b-.005,y+.315,z),'rock_grey__'+rng.choice(['9d925c','978953','a49b64']),.03)
    for s in (-1,1):
        for i in range(6):
            y=-1.80+i*.61
            z=.5*i
            hull(m,[(s*x,y+t,z+h) for x in (1.32,1.5)
                    for t,h in [(0,0),(.61,0),(.61,.50),(.36,.54),(0,.26)]],'rock_grey__7c784f',.04)
    export(m,((-1.50,-1.84,0),(1.50,1.875,3)))

cave=('99654d','7e5339','694832')
land=('ea9967','bb7853','9e6745')
river=('d9dac8','98958c','76747a')
def build(n):
    m=Model(n)
    if n=='boulder':boulder(m)
    elif n=='hero_ride':ride(m)
    elif n=='i50_84':stair(m)
    else:
        tag=n.split('_')[1]
        sea=tag in ('54','55')
        heap(m,tag in ('39','21','54'),river if sea else cave if n.startswith('i') else land,sea)
if __name__=='__main__':main(dict.fromkeys(('i50_39','i50_40','i50_84','boulder','hero_ride'),build))
