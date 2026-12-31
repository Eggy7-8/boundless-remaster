"""Shared fittings for Driftveil and the airfield. Coordinates in metres, north is +y."""
from house_parts import *
from room_parts import On, place
from math import sin, cos, pi, sqrt, atan2, radians, hypot

def metal(c): return 'metal_painted__' + c
def stone(c): return 'plaster__' + c
def wood(c): return 'planks__' + c
def flat(c): return 'flat__' + c
def pane(c): return 'window__' + c
def glass(c): return 'glass__' + c
def light(c): return 'lamp__' + c

ivory, silver, steel, slate, ink = map(metal, ('eeeef2','b4bac2','808893','535865','303545'))
gold, brass, lemon = map(metal, ('e5b83c','aa7834','ffe68a'))
ice, jade = pane('b5def6'), pane('42bf9b')

def fit(m,lo,hi):
    """Remap outer extents, keeping the inner bays and door centres fixed."""
    for i,(a,b) in enumerate(zip(lo,hi)):
        vs=m.bm.verts
        left=min(v.co[i] for v in vs)
        right=max(v.co[i] for v in vs)
        margin=(right-left)*.32
        for v in vs:
            x=v.co[i]
            v.co[i]+=max(0,1-(x-left)/margin)*(a-left)+max(0,1-(right-x)/margin)*(b-right)

def export(m, target=None, **kw):
    """Fit accessories (handles, flower heads etc.) inside a surveyed envelope."""
    if target:
        for i,(a,b) in enumerate(zip(*target)):
            lo=min(v.co[i] for v in m.bm.verts)
            hi=max(v.co[i] for v in m.bm.verts)
            for v in m.bm.verts: v.co[i]=a+(v.co[i]-lo)*(b-a)/(hi-lo)
    m.save(**kw)

def trim(m,P,z,h,mat,out=.055,inside=.08):
    sweep(m,P,soft([(-inside,0),(out,0),(out,h),(-inside,h),(-inside,0)],min(.024,h*.25),2),mat,z=z)

def railings(m,p,q,z,h,mat,spacing=.48,r=.023):
    n=max(1,round(math.dist(p,q)/spacing))
    for i in range(n+1):
        a=V((*p,z)).lerp(V((*q,z)),i/n)
        m.cyl(a,a+V((0,0,h)),r,mat,8,0)
    for k in (.45,1): m.cyl((*p,z+h*k),(*q,z+h*k),r*1.2,mat,8,.006)

def ribs(m,p,q,mat,w=.05,d=.055):
    a,b=V(p),V(q)
    T=Matrix.Translation((a+b)/2) @ (b-a).to_track_quat('Z','Y').to_matrix().to_4x4()
    m.box((-w,-d,-(b-a).length/2),(w,d,(b-a).length/2),mat,min(w,d)*.35,M=T,segments=1)

def portal(m,x,y,w,z,h,mat,depth=.44,post=.11):
    """Deep enclosed recess with the threshold in front of a separate door leaf."""
    for t in (-1,1):
        a=x+t*w/2
        m.box((a,y-.045,z),(a+t*post,y+depth,h+.07),mat,.022)
        m.box((a,y-.07,z),(a+t*(post+.035),y+.12,z+.19),mat,.02)
    m.box((x-w/2-post,y-.05,h),(x+w/2+post,y+depth,h+.13),mat,.024)
    m.box((x-w/2,y-.08,z),(x+w/2,y+depth,z+.09),steel,.018)
    dark_inside(m,x-w/2,x+w/2,z+.085,h,y+.015,y+depth+.05)

def band(m,p,q,z,h,count,frame,fill,bar=.055,depth=.095):
    """A recessed glazing strip following any edge of a plan."""
    T,L=edge_of(p,q)
    m.box((0,.025,z),(L,.13,z+h),fill,.02,M=T)
    for j in range(count+1):
        a=bar/2+(L-bar)*j/count
        m.box((a-bar/2,-depth+.035,z),(a+bar/2,.065,z+h),frame,.013,M=T,segments=1)
    for b in (z,z+h-bar):m.box((0,-depth+.022,b),(L,.12,b+bar),frame,.012,M=T,segments=1)

def octagon(x,y,w,d,cut):
    return [(x-w+cut,y-d),(x+w-cut,y-d),(x+w,y-d+cut),(x+w,y+d-cut),
            (x+w-cut,y+d),(x-w+cut,y+d),(x-w,y+d-cut),(x-w,y-d+cut)]

def corners(m,P,z,h,frame,mat,step=.65):
    for p,q in zip(P,P[1:]+P[:1]):
        band(m,p,q,z,h,max(1,round(math.dist(p,q)/step)),frame,mat)

def run(builders):
    def make(n):
        m=Model(n)
        builders[n](m)
        export(m)
    main(dict.fromkeys(builders,make))
