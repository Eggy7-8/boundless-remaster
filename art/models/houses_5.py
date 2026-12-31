"""Route 4, 5, 16 and Desert Resort. Also shared street and station fittings for Nimbasa."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from house_parts import *
from math import sin, cos, pi, tau, radians
import houses_52 as town
from houses_55 import vending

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
    m.lathe([(.79,.56),(.63,.74),(.48,1.28),(.38,1.63),(.25,1.8),(.12,1.85),(0,1.82)],(0,0,0),'water',24)
    for i in range(10):
        a=i*tau/10
        m.tube([((.09+.76*t)*cos(a),(.09+.76*t)*sin(a),1.82-1.23*t*t) for t in (0,.18,.36,.54,.72,.9,1)],.027,'glass__b2e5fa',5)
        m.ball((.87*cos(a),.87*sin(a),.625),.09,'glass__caebff',n=1)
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
    m=Model(n);rust=metal('80553d')
    for x,y,z,c in ((-.48,0,.01,iron),(.28,0,.01,iron),(.36,.03,.55,rust)):
        T=put(x,y,z,around(-2 if z>.1 else 0))
        for h in (.046,.49):panel(m,0,0,h,.59,4.8,.091,c,.018,T,2)
        panel(m,0,0,.27,.11,4.79,.4,c,.016,T)
        for y0 in (-1.68,1.68):
            for s in (-1,1):panel(m,s*.16,y0,.27,.24,.065,.37,c,M=T)
        for j in range(9):
            panel(m,.21*sin(j*3),j*.48-2,.536,.105+.03*(j%3),.16,.006,rust if c==iron else metal('614334'),.002,T)
    m.save()
def sea(n):
    m=Model(n);big=n.endswith('54');w,d,h,y=(1,.75,1.5,-.25) if big else (.5,.5,.5,0)
    for j,(a,b,r,t) in enumerate(((0,.09,.68,.63),(-.54,-.17,.4,.39),(.52,-.09,.42,.38),(.12,-.55,.4,.31),(-.33,.44,.34,.29))):
        m.ball((a*w,y+b*d,.16+h*t*.59),1,'rock_grey__'+('94a39f' if not j else '727c7e'),(r*w,r*d,h*t*.93),n=3 if not j else 2,rough=.16,seed=j)
    P=ellipse(0,y,.97*w,.95*d,32)
    m.tube([(x,q,.19+.015*sin(i*1.57)) for i,(x,q) in enumerate(P+P[:1])],.034 if big else .023,'glass__c6ecff',6)
    for v in m.bm.verts:v.co.z=max(.125,v.co.z)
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
                for k in range(2):panel(m,0,0,2.26+k*.43+r.uniform(-.08,.08),.83,.82,.48,r.choice(stone),.087,T,2)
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
            m.lathe([(.44,.08),(.44,.37),(.38,.44),(.3,.45),(.3,h)],(x,y,0),stone[0],8,.02)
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

def flats(n):
    m=Model(n);city=n.endswith('94');pool=n.endswith('322');route=n.endswith('321')
    a,b,u,v=((-2.55,-1.22,3.64,5.96) if pool else (-.45,-3.95,5.45,3.95) if route else (-3.02,-3.45,3.19,3.45))
    foot=.375 if pool or route else .19
    P=rect(a,b,u,v);band=2.94 if pool or route else 2.4;trim=pearl if pool else metal('174771') if route else iron
    for side,(M,l,r,y) in enumerate(faces(a,b,u,v)):
        front=city and side==0
        west=route and side==3
        door=1.5 if front else -.5
        width=1.14 if front else 1.54
        holes=[hole(door,0,width,2.02 if front else 2.63)] if front or west else []
        lights=[]
        if pool:
            split=l+(r-l)*.4
            lights=[(l+.67+i*.85,1.08,.42,1.48) for i in range(2)]+[(split+.48+i*.88,2.22,.42,.43) for i in range(3)]+[(split+1+i,1.02,.47,.83) for i in range(2)]
            holes=elevation(m,l,r,y,foot,band,concrete,lights,ink,M,glass=pane('879dc4'))
            boards(m,split,r-.04,.58,2.12,y,['planks__b79260','planks__cbab79'],holes,.31,.05,M)
        else:
            wall(m,l,r,foot,band,y,ink,holes,M)
            count=round((r-l)/.98);dx=(r-l)/count
            for j in range(count):
                x=l+(j+.5)*dx
                if holes and abs(x-door)<width/2+dx*.42:continue
                panel(m,x,y-.016,(foot+band)/2,dx-.11,.06,band-foot-.45,metal('35495f') if not route else metal('545965'),.02,M)
                panel(m,x-dx/2+.04,y-.05,(foot+band)/2,.08,.12,band-foot,iron,.014,M)
            if holes:
                portal(m,door,y,width,foot,2.02-foot if front else 2.63-foot,steel if front else pearl,iron,M,1.35)
                if west:panel(m,door,y-.29,2.72,2,.52,.23,pearl,.035,M)
                else:panel(m,door,y-.15,2.13,1.28,.42,.22,steel,.035,M)
        for l0,r0 in ([(l,door-width/2),(door+width/2,r)] if front or west else [(l,r)]):
            panel(m,(l0+r0)/2,y-.02,foot+.09,r0-l0,.14,.18,iron,.016,M)
    rim(m,P,band-.14,.2,trim,.08)
    tiers=[(a,band,3.49),(-1,3.49,5.04)] if not (route or pool) else [(a,band,5.36 if route else 5.5)]
    for x0,z,t in tiers:
        for side,(M,l,r,y) in enumerate(faces(x0,b,u,v)):
            count=round((r-l)/1.04);dx=(r-l)/count
            L=[]
            for j in range(count):
                x=l+dx*(j+.5)
                if route:
                    for k in range(2):L.append((x,z+.31+k*1.02,.47,.51))
                else:L.append((x,z+.29,.47,1.38 if pool and j>=count-2 else min(.66,t-z-.43)))
                panel(m,l+j*dx+.042,y-.018,(t+z)/2,.088,.084,t-z,steel,.014,M)
            elevation(m,l,r,y,z,t,stucco('777d86') if not pool else concrete,L,iron,M,glass=pane('a3b3d1'))
        rim(m,rect(x0,b,u,v),t-.135,.15,trim,.07)
    if pool:
        # The pool is sunk into the deck, with two opposed ladders.
        rim(m,P,5.48,.26,pearl)
        panel(m,.55,2.37,5.34,6.1,7.1,.27,concrete)
        for y in (-.29,5.04):
            panel(m,.55,y,5.5,5.74,1.24,.13,stucco('358059'))
            for j in range(19):
                for k in (-1,1):
                    m.ball((.55+(j-9)*.29,y+k*.25,5.57),.22,'flat__'+('42a85a' if (j+k)%3 else '62bd62'),(1,.98,.58),n=2,rough=.17,seed=j)
            panel(m,.55,y+(.5 if y<1 else -.5),5.63,2.9,.32,.08,'planks__cca370')
        Q=rect(a,.63,u,4.15);rim(m,Q,5.48,.48,pearl)
        rim(m,rect(-.97,1.25,2.07,3.54),5.47,.23,aqua,.04,.02)
        panel(m,.55,2.4,5.53,3.01,2.28,.08,'water')
        for x1,x2,y1,y2 in ((-2.36,-1,.84,3.95),(2.1,3.45,.84,3.95),(-1,2.1,.84,1.22),(-1,2.1,3.58,3.95)):
            boards(m,x1,x2,y1,y2,-5.66,['planks__bc976b'],high=.15,M=FLAT)
        for s in (-1,1):
            for j in (-1,1):
                x=.55+s*.88+j*.145
                m.tube([(x,2.4+s*d,z) for d,z in ((.95,5.55),(.95,5.91),(1,6),(1.23,6),(1.29,5.94),(1.29,5.65))],.035,steel)
    elif route:
        terrace(m,P,5.35,.14,blue)
        terrace(m,rect(a,-2,u,2),5.43,.49,trim)
        condenser(m,1.61,-.86,5.43,2.1)
    else:
        terrace(m,rect(a,b,-1.05,v),3.46,.27,steel)
        terrace(m,rect(-1.04,b-.1,u+.10,v+.1),5,.48,iron)
        condenser(m,1.59,-1.46,5.04)
    m.save()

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
    cream=stucco('cdc9ae');olive=metal('78785c');beam=metal('4e382f')
    P=rect(-1.97,-1.95 if open_ else -1.86,1.99,1.99 if open_ else 2.10)
    for i,(M,a,b,y) in enumerate(faces(*P[0],*P[2])):
        L=[(x,2.26 if open_ else 1.98,.53,1.11) for x in (-1.26,0,1.26)]
        if open_:L+=[(x,.48,.49,.98) for x in (-1.33,-.49,.35)]
        H=elevation(m,a,b,y,0,3.73 if open_ else 3.49,cream,L,olive,M,glass='glass__28323a',arched=not open_)
        blocks(m,a,b,.09,1.78,y,[stucco('b1a383'),stucco('b9af8c')],H,(.91,.38),.026,.045,.02,M=M)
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
            for dy in (-2.26,-2.53):panel(m,0,dy,z,5.68,.25,.102,olive,.015,M)
            for x in (-2.56,-.92,.92,2.56):
                panel(m,x,-2.45,z,.18,.82,.118,iron,.012,M)
                for s in (-1,1):panel(m,x+s*.15,-2.45,z+.05,.087,.76,.025,brass,.005,M)
            for x in (-1.72,0,1.72):bar(m,(x-.79,-2.62,z),(x+.79,-2.62,z+.53),.026,olive,M)
    T=put(1.33,-2.82,0,Matrix.Rotation(-.058,4,'X')) if open_ else put(-1.95,-2.63,.081,Matrix.Rotation(pi/2,4,'Y') @ Matrix.Rotation(pi/2,4,'Z'))
    length=4.11 if open_ else 2
    for s in (-1,1):panel(m,s*.32,0,length/2,.073,.087,length,ink,M=T)
    for i in range(round(length/.23)):bar(m,(-.32,0,.12+i*.23),(.32,0,.12+i*.23),.035,iron,T)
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
    m=Model(n);red=metal('ab3423');dark=metal('842824')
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
    m=Model(n)
    for s in (-1,1):
        x=1+s*2.52
        P=[(1+s*q,z) for q,z in ((1.55,.23),(3.47,.23),(3.47,2.2),(2.82,3.44),(1.55,3.44))]
        m.prism(P,-1.93,5.04,iron,.05)
        for y in (-1.94,.54,2.84,4.97):
            m.prism([(1+s*q,z) for q,z in ((1.56,.26),(3.50,.26),(3.50,2.19),(2.84,3.46),(1.56,3.46))],y-.057,y+.057,steel,.045)
        for y in (-.7,1.7,3.91):panel(m,1+s*3.48,y,1.41,.085,1.93,1.01,pane('6593a7'))
        panel(m,1+s*1.82,-2.76,1.48,.58,1.73,2.5,iron,.06,seg=2)
        panel(m,1+s*1.82,-3.62,1.33,.24,.056,1.78,blue)
        panel(m,1+s*1.82,-3.65,2.13,.25,.05,.21,lamp('93cbff'))
    portal(m,1,-3.39,3,.25,2.67,iron,steel,depth=2.3)
    panel(m,1,.72,3.28,5.61,8.67,.33,steel,.065,seg=2)
    panel(m,1,1.67,3.48,4.15,6.75,.11,ink)
    P=soft([(-1.51,3.56),(.75,4.49),(1.76,4.62),(5,4.62)],.54,5)
    m.prism(P+[(5,3.48),(-1.51,3.48)],-1,3,'glass__467db5',.032,axis='x')
    for x in (-1,0,1,2,3):m.tube([(x,y,z) for y,z in P],.055,blue)
    for y,z in P[::3]+[(2.76,4.62),(3.76,4.62),(4.76,4.62)]:bar(m,(-1,y,z),(3,y,z),.046,aqua)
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

MAKERS=dict(o5_1=town.gate,o5_102=bridge,o5_112=vehicles,o5_134=vehicles,o5_148=transit,
            o5_151=town.board_sign('green'),o5_153=town.stone_sign,o5_154=town.board_sign('wood'),
            o5_155=vending,o5_156=town.bin_,o5_24=fountain,o5_261=grey_door,o5_321=flats,o5_322=flats,
            o5_33=building_site,o5_34=building_site,o5_35=beams,o5_36=sandbag,o5_37=ruins,o5_38=ruins,
            o5_429=concourse,o5_54=sea,o5_55=sea,o5_56=cone,o5_67=cabin,o5_95=flats)
if __name__=='__main__': main(MAKERS)
