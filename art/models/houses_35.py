"""Nimbasa amusement park: the wheel, gates, flower bowl, inflatables and halls."""
import os,sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from houses_5 import *

violet, midnight, cyan, pink, gold = map(metal,'5c239a 222652 167caf b12465 e7ad22'.split())
ice=lamp('5be6ff')
def star(m,x,y,z,r,c,points=5,M=None):
    P=[(x+a*sin(i*pi/points),z+a*cos(i*pi/points)) for i in range(2*points) for a in (r*(.49 if i%2 else 1),)]
    m.prism(P,y-.075,y+.075,c,min(.025,r*.08),M=M,segments=1)

def gate(n):
    m=Model(n);c=-.49
    for s in (-1,1):
        x=c+s*3.01
        m.lathe([(.66,.19),(.66,.30),(.61,.36),(.61,1.18),(.60,1.22),(.48,1.46),(.41,1.53),(.41,3.67),(.48,3.79),(.48,4.02)],(x,0,0),midnight,8,.025)
        for z,r in ((.35,.624),(1.29,.593),(1.5,.5),(3.72,.49),(3.94,.53)):
            m.cyl((x,0,z),(x,0,z+.085),r,metal('4c5598'),8)
        for j in range(8):
            a=tau*j/8
            bar(m,(x+.40*cos(a),.40*sin(a),1.55),(x+.40*cos(a),.40*sin(a),3.68),.045,blue)
    for y in (-.18,.18):
        m.tube([(x,y,z) for x,z in arch(c,3.91,3.02,2.79)],.102,midnight)
        m.tube([(x,y,z) for x,z in arch(c,3.91,3.02,2.49)],.079,blue)
    for j in range(13):
        a=pi*j/12
        bar(m,(c+3.02*cos(a),-.21,3.91+2.64*sin(a)),(c+3.02*cos(a),.21,3.91+2.64*sin(a)),.075,iron)
    for j in range(5):
        a=(j+1)*pi/6
        T=put(c+3.02*cos(a)+.20*cos(a),0,3.91+2.63*sin(a)+.20*sin(a),Matrix.Rotation(a-pi/2,4,'Y'))
        color=['2084ff','ff9624','35db66','ff9624','2084ff'][j]
        m.lathe([(.01,-.83),(.65,.15),(.66,.23)],(0,0,0),midnight,5,start=90,M=T)
        for r,z,mat in ((.66,.21,blue),(.53,.25,lamp(color)),(.31,.285,midnight),(.17,.31,lamp(color))):
            m.lathe([(r,z),(r,z+.04)],(0,0,0),mat,5,start=90,M=T)
        for s in (-1,1):disc(m,(0,-.29*s,-.01),.147,.049,lamp(color),10,join(T,N if s>0 else None))
    m.save()

def wheel(n):
    m=Model(n);z=8.87;red=metal('e24f24');pale=metal('b8c6d1');teal=metal('18617d')
    # Split boarding station: keep the lower cabins clear of the deck.
    for s in (-1,1):
        a,b=(-3.34,-.61) if s<0 else (.86,3.11)
        panel(m,0,(a+b)/2,1.31,4.91,b-a,2.12,ink,.052,seg=2)
        panel(m,0,(a+b)/2,2.14,4.99,b-a+.06,.49,teal,.05,seg=2)
        blocks(m,-2.44,2.44,a,b,-2.373,[iron,ink],size=(.53,.52),M=FLAT,bond=0)
        for j in (-1,1):
            panel(m,j*2.46,(a+b)/2,1.1,.066,b-a-.26,1.45,brass)
            for h in range(4):panel(m,j*2.49,(a+b)/2,.53+h*.36,.042,b-a-.32,.083,gold)
            panel(m,j*1.42,s*2.83-.17,2.42,.57,.57,.16,pearl)
            A=(j*1.42,s*2.83-.17,2.49);B=(0,s*.81+.125,z)
            m.cyl(A,B,.132,iron,10,r2=.091)
            bar(m,(A[0],A[1]-.098,A[2]),(0,B[1]-.082,z),.032,pale)
        bar(m,(-1.42,s*2.83-.17,2.48),(1.42,s*2.83-.17,2.48),.073,iron)
        for j in (-1,1):
            panel(m,j*1.42,-3.345 if s<0 else 3.11,1.09,1.36,.08,1.38,brass)
            for h in range(4):panel(m,j*1.42,-3.387 if s<0 else 3.16,.53+h*.36,1.3,.062,.095,gold)
    portal(m,0,-3.39,1.1,.27,1.49,iron,steel)
    bar(m,(0,-1.32,z),(0,1.32,z),.42,iron,n=20)
    for s in (-1,1):
        T=put(0,.125,z,N if s>0 else None)
        for r,d,c in ((1.44,.94,steel),(1.27,1.03,pearl),(1.11,1.11,iron),(.81,1.23,pale),(.57,1.33,steel)):
            disc(m,(0,-d,0),r,.125,c,32,T)
        emblem(m,(0,-1.46,0),.48,.113,pearl,teal,T)
    # 16 stations, offset by 7.5 degrees as on the map.
    point=lambda a,r,y:(r*cos(a),y,z+r*sin(a))
    for y in (-.37,.62):
        for r in (6.69,7.01):
            m.tube([point(radians(7.5)+tau*i/64,r,y) for i in range(65)],.063,pale,6)
    for i in range(16):
        a=radians(7.5)+i*pi/8
        for y in (-.37,.62):
            for sign in (-1,1):bar(m,point(a,1,y),point(a+sign*pi/16,6.7,y),.034,steel,n=5)
            for j in range(4):bar(m,point(a+j*pi/32,6.69 if j%2 else 7,y),point(a+(j+1)*pi/32,7 if j%2 else 6.69,y),.028,pale,n=5)
        bar(m,point(a,7,-.49),point(a,7,.74),.091,iron)
        x,_,h=point(a,7,.125)
        disc(m,(x,-.48,h),.14,.054,lamp('ffe595'),10)
        # Glazed wrap-around cabin with an enamel lower shell and cap.
        T=put(x,.125,h)
        for P,c in (([(.41,-1.36),(.56,-1.28),(.68,-.88),(.68,-.78)],red),([(.65,-.8),(.64,-.69),(.49,-.31)],'glass__6b91ab'),([(.57,-.35),(.55,-.28),(.33,-.19)],pearl)):
            m.lathe(P,(0,0,0),c,10,M=T@Matrix.Diagonal((1,.54,1,1)))
        for j in (-1,1):
            for k in (-1,1):
                bar(m,(j*.49,k*.23,-.8),(j*.35,k*.18,-.3),.032,pearl,T,5)
        bar(m,(0,0,-.26),(0,0,0),.085,ink,T)
        panel(m,0,-.345,-.78,1.04,.053,.078,pearl,.014,T)
    m.save(floor=.25)

def planter(n):
    m=Model(n)
    P=soft(ellipse(0,0,2.28,2.28,8,pi/8),.105,2,True)
    sweep(m,P,soft([(-.2,.13),(-.02,.13),(-.02,.31),(-.085,.36),(-.085,.77),(-.02,.81),(-.02,.94),(-.26,.94),(-.26,.72)],.032),blue)
    rim(m,P,.87,.13,metal('507bae'),.008,.23)
    lid(m,ellipse(0,0,2.07,2.07,8,pi/8),.68,.15,stucco('584637'))
    m.lathe([(1.6,.8),(1.5,1.0),(.9,1.3),(0,1.42)],(0,0,0),'flat__0d4440',16)
    S=[]
    for k,(q,h,t) in enumerate(((1.62,.93,.18),(1.42,1.07,.32),(1.18,1.2,.46),(.9,1.32,.6),(.6,1.41,.72),(.28,1.47,.84))):
        L=round(tau*q/.24)
        for j in range(L):
            a=tau*(j+k*.4)/L;S.append(((q*cos(a),q*sin(a),h),(cos(a),sin(a),.25),t))
    leaves(m,S,.36,.32,.5,high=1.7)
    for j in range(17):
        a=tau*j/8;r=1.38 if j<8 else .73 if j<16 else 0
        x,y=r*cos(a),r*sin(a)+.14;z=2.015-.24*r
        bar(m,(x,y,1.14),(x,y,z),.032,metal('22754a'),n=5)
        for k in range(5):
            b=tau*k/5+a
            m.ball((x+.146*cos(b),y+.146*sin(b),z+.048*sin(b)),.138,pearl if j<8 else metal('fe9b92' if j%2 else 'ffe596'),(1,1,.62),n=1)
        m.ball((x,y-.04,z+.076),.089,gold,n=2)
    m.save()


def mascots(n):
    m=Model(n);lemon=metal('ffeb44');blush=metal('f2606a');face=metal('f4ca7a');coral=metal('f68973')
    # Stitched, weighted bases on the park inflatables.
    def base(x,y,w,d,h,c):
        T=put(x,y,.24)@Matrix.Diagonal((w,d,h,1))
        m.lathe([(.86,0),(.95,.046),(1,.27),(.97,.47),(.86,.65),(.64,.84),(.41,.99),(0,1)],(0,0,0),c,40,M=T)
        for i in range(10):
            a=tau*i/10
            m.tube([(r*sin(a),r*cos(a),z) for r,z in ((.86,0),(.95,.046),(1,.27),(.97,.47),(.86,.65),(.64,.84))],.008,c,5,M=T)
    if n.endswith('149'):
        for x,y,k in ((.375,0,1),(-3.05,-.67,.51)):
            base(x,y,2.58*k if k==1 else .96,2.62*k if k==1 else .95,2.54*k,lemon)
            T=put(x,y,.24)@Matrix.Scale(k,4)
            m.lathe([(1.1,1.96),(1.65,2.14),(1.91,2.49),(2.01,3.02),(1.87,3.61),(1.59,4.04),(1.07,4.34),(.55,4.43),(0,4.46)],(0,0,0),lemon,36,M=T)
            for s in (-1,1):
                for a,b,r,q,c in ((1.18,1.79,.54,.36,lemon),(1.79,2.45,.36,.032,ink)):
                    if k!=1:a,b=(1.09,1.95) if c==lemon else (1.95,2.6)
                    def ear(u):return (s*u*(1 if k==1 or s>0 else 1.84),-.12,3.74+(u-1.17)*(1.525 if k==1 else .80))
                    m.cyl(ear(a),ear(b),r,c,20,.02,r2=q,M=T)
                m.ball((s*.8,-1.735,3.51),.24,ink,(1,.62,1.13),M=T)
                m.ball((s*.79,-1.87,3.58),.083,pearl,n=2,M=T)
                m.ball((s*1.32,-1.48,2.89),.312,blush,(1,.46,1),M=T@around(38*s,1.32*s,-1.48))
            m.ball((0,-2,3.29),.084,ink,(1.25,.63,.77),M=T)
            m.tube([(u,-2.014+.18*u*u,2.91+(.21-abs(u))*(.47 if k==1 else -.47)) for u in (-.38,-.22,0,.22,.38)],.035,metal('955835'),M=T)
    else:
        x=-1;y=-1.13
        base(x,y,2.48,2.64,2.57,coral)
        m.ball((x,y,3.64),1,face,(1.73,1.92,1.36),n=4)
        # Scalloped crown, lobes and curled tips.
        skin(m,[[(x+w*sin(a),y-d*cos(a),z-(.25*(i%2) if not k else 0)) for i in range(40) for a in (tau*i/40,)] for k,(w,d,z) in enumerate(((1.73,1.94,3.96),(1.71,1.86,4.19),(1.46,1.57,4.72),(.9,.98,5.08),(.36,.37,5.18),(0,0,5.2)))],coral,True)
        for s in (-1,1):
            P=[(x+s*u,-1.54,z) for u,z in soft([(1.15,4.37),(1.82,4.91),(2.23,4.84),(2.59,4.22),(2.76,4.19)],.34,4)]
            m.tube(P,[.39-.32*(i/(len(P)-1))**3 for i in range(len(P))],coral,16)
            m.tube([(u,v,z-.26) for u,v,z in P],.111,face)
            m.tube([(x+s*u,-1.69,z) for u,z in soft([(1.47,4.23),(1.94,3),(2.45,2.78),(2.66,3.12),(2.4,3.46),(2.12,3.29),(2.3,3.09)],.31,5)],.145,face,10)
            m.ball((x+s*.77,-2.854,4),.24,ink,(.88,.65,1.34))
            m.ball((x+s*.77,-3,4.13),.075,pearl,n=2)
        m.tube([(x+u,-3.055+.17*u*u,3.56+.47*abs(u)) for u in (-.37,-.18,0,.18,.37)],.033,metal('98523a'))
    m.save()

def hall(n):
    m=Model(n);old=n.endswith('425');c=-1.5
    if old:
        A=[(-2.78,-3.1),(1.36,-3.1),(3.7,-1.68),(3.7,2.31),(1.44,3.58),(-1.48,3.58),(-3.68,2.18),(-3.68,-1.86)]
        for j,(a,b) in enumerate(zip(A,A[1:]+A[:1])):
            T,L=edge_of(a,b)
            start=1.98 if j==0 else 0
            panel(m,(L+start)/2,0,1.76,L-start,.19,3.01,midnight,M=T)
            for z,col in ((.68,ice),(2.4,lamp('ff55b4'))):
                panel(m,(L+start)/2,-.115,z,L-start,.09,.152,col,M=T)
            panel(m,L,-.06,1.78,.32,.28,2.96,cyan,.042,T,2)
            for z in (.5,2.91):panel(m,L,-.06,z,.43,.36,.46,blue,M=T)
        for z,h,w,d,col in ((.26,.41,4.15,3.76,violet),(2.91,.49,4,4.87,midnight),(3.39,.46,4,4.87,violet),(3.82,.18,3.92,4.79,cyan)):
            P=soft(ellipse(0,.55,w/.924,d/.924,8,pi/8),.122,2,True)
            if z<1:
                sweep(m,[(1.63,-3.35)]+P[21:]+P[:18]+[(-2.77,-3.35)],[(0,.26),(0,.66),(-.33,.66),(-.33,.26)],violet,closed=False)
            else:
                lid(m,P,z,h,col);rim(m,P,z+.03,.063,lamp('9737ff') if z<3.8 else ice)
        P=ellipse(0,.55,4.04,4.92,8,pi/8)
        for (r,z),(q,t),col in zip([(1,3.97),(.96,4.16),(.89,4.32),(.77,4.84),(.62,5.16)],[(.96,4.16),(.89,4.32),(.77,4.84),(.62,5.16),(.51,5.25)],[ice,lamp('ffe349'),midnight,violet,lamp('a657ff')]):
            skin(m,[[(x*k,.55+(y-.55)*k,h) for x,y in P] for k,h in ((r,z),(q,t))],col,True)
        lid(m,ellipse(0,.55,2.08,2.53,8,pi/8),5.08,.16,midnight)
        doorway(m,c-.77,c+.77,.25,2.035,-4,-1.7)
        portal(m,c,-3.49,1.54,.275,1.76,blue,cyan,depth=1.83)
        for s in (-1,1):panel(m,c+s*1.09,-3.17,1.39,.34,.72,2.26,midnight)
        panel(m,c,-3.31,2.41,2.49,.59,.25,blue)
        notice(m,-3.52,-3.39,.25,pink,.94)
    else:
        # Faceted brass marquee, scalloped awning and five light wells.
        P=soft([(-3.85,-2.36),(-.55,-2.36),(-.33,-3.5),(3.05,-3.5),(3.91,-2.56),(3.91,4.46),(-3.85,4.46)],.12,3,True)
        wall(m,-3.85,-.51,.25,3.31,-2.41,iron,[hole(c,0,1.54,2.16)])
        for a,b in (((3.89,-2.55),(3.89,4.46)),((3.89,4.46),(-3.86,4.46)),((-3.86,4.46),(-3.86,-2.39))):
            T,L=edge_of(a,b)
            panel(m,L/2,0,1.77,L,.15,3.03,concrete,M=T)
            for j in range(5):
                panel(m,(j+.5)*L/5,-.093,1.77,L/5-.1,.065,2.71,pearl,M=T)
                for z in (.84,2.1):panel(m,(j+.5)*L/5,-.14,z,L/5-.16,.06,.09,steel,M=T)
        for a,b in (((-.54,-2.39),(-.32,-3.51)),((-.32,-3.51),(3.04,-3.51)),((3.04,-3.51),(3.91,-2.55))):
            T,L=edge_of(a,b);count=round(L/.65)
            panel(m,L/2,0,1.78,L,.18,3.05,ink,M=T)
            for j in range(count):
                x=(j+.5)*L/count
                panel(m,x,-.14,1.47,.2,.21,2.24,gold,M=T)
                panel(m,x,-.255,1.47,.073,.06,1.91,lamp('ffdf6f'),M=T)
            for z in (.42,2.61):panel(m,L/2,-.13,z,L+.08,.34,.19,iron,M=T)
        lid(m,P,3.16,.22,iron)
        m.prism(arch(0,3.34,4.14,1.15),-2.97,4.66,gold,.045)
        for j in range(6):
            y=-2.94+1.26*j
            for k in range(9):
                def pos(u):
                    x=(u-4.5)*.91
                    return x,3.37+1.15*math.sqrt(max(0,1-(x/4.14)**2))
                a,z=pos(k+.04);b,t=pos(k+.96)
                T=put((a+b)/2,y+.61,(z+t)/2,Matrix.Rotation(-math.atan2(t-z,b-a),4,'Y'))
                panel(m,0,0,0,math.hypot(b-a,t-z),1.21,.087,brass,.024,T)
                panel(m,0,0,.054,.69,1.02,.076,gold,.026,T)
        for i in range(5):
            x=i-1.95
            disc(m,(x,-2.975,3.69),.317,.088,iron,12)
            disc(m,(x,-3.06,3.69),.231,.039,lamp('ffa8eb'),12)
        portal(m,c,-2.52,1.56,.37,1.8,iron,gold,depth=1.33)
        panel(m,c,-2.94,2.53,2.52,1.23,.29,ink,.055,seg=2)
        panel(m,c,-3.53,2.56,2.61,.09,.14,gold)
        panel(m,c,-3.1,.325,1.5,1.67,.154,metal('b63433'))
        for s in (-1,1):panel(m,c+s*.68,-3.1,.403,.068,1.67,.022,brass)
        notice(m,-3.44,-3.44,.25,iron,.68)
        star(m,-1.82,-3.46,3.93,1.23,ink)
        emblem(m,(-2.12,-3.57,4.12),.48,.11,lamp('ffd4ff'),pink)
        # The billboard repeats the hall motif with heart lights along both edges.
        T=put(-7.08,-2.84,0,around(-12))
        for x in (-1.44,1.44):panel(m,x,0,1.28,.48,.31,2.05,iron,M=T)
        panel(m,0,0,3.13,5.62,.32,4.07,ink,.063,T,2)
        panel(m,0,-.17,3.16,5.22,.11,3.41,lamp('df7fd6'),.024,T)
        emblem(m,(-.51,-.23,3.14),1.12,.11,metal('bd56c0'),metal('dc74db'),T)
        star(m,.81,-.34,3.53,1.1,metal('b644a5'),M=T)
        for s in (-1,1):
            for j in range(5):
                z=1.85+j*.65
                m.prism([(s*2.31+x,z+h) for x,h in ((0,-.17),(.17,.06),(.11,.16),(0,.08),(-.11,.16),(-.17,.06))],-.31,-.21,lamp('ffe3fa'),.018,M=T)
            for i in range(4):panel(m,s*(.36+i*.63),-.18,5,.27,.064,.084,lamp('ffe3fa'),M=T)
    m.save()

MAKERS=dict(o35_129=wheel,o35_130=hall,o35_131=planter,o35_147=gate,o35_149=mascots,
            o35_155=vending,o35_156=town.bin_,o35_24=fountain,o35_425=hall,o35_438=mascots)
if __name__=='__main__':main(MAKERS)
