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

def crag(m,c,r,h,mat,seed):
    """One closed, hewn stone that stands on the ground."""
    rng=random.Random(seed); turn=rng.uniform(0,6)
    hull(m,[(c[0]+r*w*cos(a)*rng.uniform(.9,1.06),c[1]+r*w*sin(a)*rng.uniform(.9,1.06),h*z*(rng.uniform(.9,1.06) if z else 1))
            for z,w in ((0,.95),(.45,1),(.80,.80),(1,.46)) for a in (turn+2*pi*(i+rng.uniform(-.16,.16))/6 for i in range(6))],mat,.045 if h>.6 else .025)
def heap_hewn(m,big):
    """Brown rock that is in the way: one big stone, smaller ones leaning on it."""
    k=1 if big else .5
    for c,r,h,t,n in (((-.04,.08),.84,1.5,'6e5444',3),((.60,-.34),.44,.86,'64493c',12),((-.56,-.56),.30,.46,'775c4b',8)):
        crag(m,(c[0]*k,c[1]*k),r*k,h*(k if big else .36),paint('cave_wall',t),n)
    w=1 if big else .5
    export(m,((-w,-w,.125),(w,.5,.125+(1.5 if big else .5))),reach=.32)
def paint(tex,colour):
    import terrain; from land_relief import tinted
    return tinted(tex,colour)

def boulder(m):
    """The boulder one pushes with Strength: one whole, heavy stone. No cracks, those would promise Rock Smash."""
    crag(m,(0,.34),1,1.28,paint('cave_wall','8a6a50'),38)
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
    base=paint('cave_wall','56625a')
    m.prism([(-1.84,0),(1.875,0),(1.875,2.90),(-1.84,.08)],-1.43,1.43,base,.045,axis='x')
    for i in range(12):
        y=-1.84+i*3.715/12
        z=(i+1)*.25
        x=rng.uniform(-.82,.82)
        for a,b in ((-1.405,x),(x,1.405)):
            m.box((a+.005,y,max(0,z-.54)),(b-.005,y+.322,z-.056),base,.022)
            m.box((a+.005,y-.018,z-.09),(b-.005,y+.315,z),paint('cave_floor',rng.choice(['968f7a','8f8974','9d9680'])),.03)
    for s in (-1,1):
        for i in range(6):
            y=-1.80+i*.61
            z=.5*i
            hull(m,[(s*x,y+t,z+h) for x in (1.32,1.5)
                    for t,h in [(0,0),(.61,0),(.61,.50),(.36,.54),(0,.26)]],paint('cave_wall','748272'),.04)
    export(m,((-1.50,-1.84,0),(1.50,1.875,3)))

cave=('99654d','7e5339','694832')
land=('ea9967','bb7853','9e6745')
river=('d9dac8','98958c','76747a')
def build(n):
    m=Model(n)
    if n=='boulder':boulder(m)
    elif n=='hero_ride':ride(m)
    elif n=='i50_84':stair(m)
    elif n in ('i50_39','i50_40'):heap_hewn(m,n=='i50_39')
    else:
        tag=n.split('_')[1]
        sea=tag in ('54','55')
        heap(m,tag in ('39','21','54'),river if sea else cave if n.startswith('i') else land,sea)
if __name__=='__main__':main(dict.fromkeys(('i50_39','i50_40','i50_84','boulder','hero_ride'),build))
