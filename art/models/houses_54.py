"""Virbank City and the refinery. Run through convert/blend.sh, optionally with object names."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from house_parts import *
import houses_52 as town
from houses_53 import blue_door
from houses_55 import ferry

def paint(c): return 'metal_painted__' + c
def render(c): return 'plaster__' + c
iron, steel, zinc, ivory, coal, gold = map(paint, ('47525e','7e8995','b9bfc5','ece6d8','252e3c','e3a63f'))
slate = render('777777')
light = 'lamp__ffea9c'

def rib(m,a,b,w,c,M=None):
    a,b=V(a),V(b)
    m.box((-w/2,-w/2,0),(w/2,w/2,(b-a).length),c,w*.18,segments=1,
          M=join(M,Matrix.Translation(a),(b-a).to_track_quat('Z','Y').to_matrix().to_4x4()))

def freight(n):
    m=Model(n)
    body,edge,deep=map(paint,('46a86c','2f8450','225f42') if n.endswith('41') else ('b4654a','96492f','6e3626'))
    m.box((-.673,-1.661,.23),(.673,1.661,1.956),deep,.045)
    for M in (E,W):
        for i in range(12):
            x=(i-5.5)*.27
            m.prism([(x-.124,-.67),(x-.071,-.738),(x+.071,-.738),(x+.124,-.67)],.28,1.93,body,.018,axis='z',M=M,segments=1)
        for h in (.19,1.88): m.box((-1.74,-.75,h),(1.74,-.64,h+.12),edge,.018,M=M)
    for i in range(14):
        y=(i-6.5)*.227
        m.prism([(y-.104,1.94),(y-.078,1.99),(y+.078,1.99),(y+.104,1.94)],-.65,.65,body,.014,axis='x',segments=1)
    for M in (None,N):
        for z in (.19,1.88): m.box((-.72,-1.74,z),(.72,-1.60,z+.12),edge,.018,M=M)
        for s in (-1,1):
            m.box((s*.62,-1.748,.2),(s*.746,-1.61,1.99),edge,.02,M=M)
            m.box((s*.015,-1.693,.31),(s*.617,-1.64,1.88),body,.018,M=M)
            for x in (.18,.48):
                m.cyl((s*x,-1.714,.302),(s*x,-1.714,1.89),.024,edge,8,.004,M=M)
                for h in (.48,1.66): m.box((s*x-.042,-1.75,h),(s*x+.042,-1.68,h+.064),deep,.009,M=M,segments=1)
            for h in (.51,1.05,1.6): m.box((s*.51,-1.757,h),(s*.676,-1.719,h+.08),edge,.01,segments=1,M=M)
            m.box((s*.04,-1.765,.94),(s*.22,-1.725,.99),zinc,.009,M=M)
    m.save()

def workboat(n):
    m=Model(n)
    green=paint('308559')
    H=[(-1.36,-2.37),(-.56,-3.47),(.68,-3.47),(1.36,-2.37),(1.36,3.47),(-1.36,3.47)]
    P=soft(H,.17,3,True)
    sweep(m,P,soft([(-.26,.19),(-.08,.48),(0,.76),(-.01,.81),(-.18,.81),(-.18,.31)],.03),zinc)
    sweep(m,P,[(-.04,.46),(.012,.51),(.016,.57),(-.012,.59)],steel)
    plate(m,P,.31,green)
    for i in range(11):
        x=(i-5)*.209
        m.box((x-.101,-2.33,.3),(x+.101,3.32,.33),green,.01,shade=.04*(i%3),segments=1)
    for x in (-.53,.53):
        m.box((x-.34,-.72,.32),(x+.34,-.28,.6),iron,.03)
        for j in range(5): m.box((x-.315+.13*j,-.73,.59),(x-.2+.13*j,-.27,.66),'planks__887044',.015)
    m.box((-1,0,.31),(1,1.75,1.13),steel,.05)
    m.box((-1.03,-.035,.99),(1.03,1.78,1.14),zinc,.04)
    m.box((-1,.9,1.12),(1,1.74,1.88),zinc,.04)
    for M,y in ((None,.895),(N,-1.747)):
        for x in (-.47,.47): window(m,x,1.28,.7,.43,y,zinc,iron,'glass__45515b',M,bars=(1,1),edge=.05,deep=-.022,out=.087)
    for y,z in ((.46,1.15),(1.31,1.895)):
        for j in range(7):
            x=(j-3)*.255
            m.box((x-.077,y-.16,z-.025),(x+.077,y+.16,z+.017),steel,.012)
    for a,b in zip(H[:3],H[1:4]): m.rail((*a,.81),(*b,.81),.33,steel,gap=.47,posts=.75)
    for s in (-1,1):
        for y,d in ((-2.37,(s*.51,0)),(3.37,(0,.52))):
            x=s*1.18
            m.lathe([(.16,0),(.16,.07),(.09,.1),(.09,.31),(.14,.32),(.14,.4)],(x,y,.78),iron,12,.01)
            m.tube([(x,y,1.04),(x+d[0]*.5,y+d[1]*.5,.99),(x+d[0],y+d[1],.35)],.051,gold)
            for j in range(4):
                t=j*.12
                m.cyl((x+d[0]*(.5+t),y+d[1]*(.5+t),.99-1.28*t),(x+d[0]*(.56+t),y+d[1]*(.56+t),.91-1.28*t),.058,iron,8,0)
    m.save(floor=.19)

def portico(m,x,y,z,h,w,frame,depth=.75):
    a,b=x-w/2,x+w/2
    for u,s in ((a,-1),(b,1)):
        m.box((u,y-.065,z),(u+s*.14,y+.26,h),frame,.023)
        m.box((u,y-.09,z),(u+s*.16,y+.24,z+.24),iron,.018)
    m.box((a-.14,y-.069,h),(b+.14,y+.27,h+.13),frame,.024)
    m.box((a,y-.13,z),(b,y+.28,z+.057),iron,.014)
    dark_inside(m,a,b,z+.055,h,y+.24,y+depth)

def gable(m,x,w,y0,y1,eave,high,wallmat,roof,trim,tile=(.37,.32),tiled=True):
    m.prism([(x-w+.06,eave-.12),(x+w-.06,eave-.12),(x,high-.045)],y0+.12,y1-.11,wallmat,.022)
    for s in (-1,1):
        xe=x+s*w
        if tiled:
            slope(m,s,xe,eave,x,high,y0,y1,roof,trim,trim,tile=tile,verge=False,high=.13)
        else:
            m.prism([(xe,eave),(x,high),(x,high-.16),(xe,eave-.16)],y0,y1,roof,.025)
            for yy in (y0+.035,y1-.035):
                rib(m,(xe,yy,eave-.04),(x,yy,high-.04),.132,trim)
            for j in range(1,8):
                yy=y0+(y1-y0)*j/8
                rib(m,(xe,yy,eave+.009),(x,yy,high+.009),.046,trim)
        gutter(m,(xe,y0,eave-.065),(xe,y1,eave-.065),trim,.045)
    if tiled: cap(m,(x,y0,high+.04),(x,y1,high+.04),trim,.063,.42)
    else: m.cyl((x,y0,high),(x,y1,high),.07,trim,10)

def barrel(m,x,w,y0,y1,eave,high,wallmat,roof,trim,tiled=False):
    P=[(math.sin(a)*w/math.sin(1.18),eave+(high-eave)*(math.cos(a)-math.cos(1.18))/(1-math.cos(1.18))) for a in [1.18*(i/3-1) for i in range(7)]]
    m.prism([(x+u*.96,z-.10) for u,z in P],y0+.12,y1-.11,wallmat,.02)
    m.prism([(x+u,z) for u,z in P]+[(x+u*.95,z-.15) for u,z in P[::-1]],y0,y1,roof,.03)
    for (u,z),(v,t) in zip(P,P[1:]):
        for y in (y0+.03,y1-.03): rib(m,(x+u,y,z-.03),(x+v,y,t-.03),.15,trim)
        for j in range(1,6):
            y=y0+(y1-y0)*j/6
            rib(m,(x+u,y,z+.01),(x+v,y,t+.01),.05,trim)
    for u,z in P[1:-1]: m.cyl((x+u,y0,z),(x+u,y1,z),.035,trim,8)
    m.box((x-.13,y0-.02,high-.03),(x+.13,y1+.02,high+.07),paint('3f74dc'),.03)
    for s in (-1,1): gutter(m,(x+s*w,y0,eave-.065),(x+s*w,y1,eave-.065),trim,.045)

def masonry(m,a,b,y0,y1,z,front,stone,case,base,opening=(),side_count=3,rows=(.79,2.19)):
    for M,l,r,y,count in ((None,a,b,y0,0),(E,y0,y1,-b,side_count),(W,-y1,-y0,a,side_count),(N,-b,-a,-y1,2)):
        panes=[(l+(i+.5)*(r-l)/count,h,.53,.82) for i in range(count) for h in rows] if M else front
        holes=[hole(*p) for p in panes]+([] if M else list(opening))
        wall(m,l,r,.25,z,y,base,holes,M)
        blocks(m,l+.16,r-.16,.52,z-.12,y,stone,holes,(.55,.26),.031,.011,.009,M=M,under=.063)
        for x,h,w,d in panes:
            window(m,x,h,w,d,y,case,iron,'window__cccde3',M,bars=(1,1),edge=.073,head=h<2,out=.068)
        for u,v in ([(l,r)] if M or not opening else [(l,opening[0][0]),(opening[0][2],r)]):
            m.box((u-.042,y-.092,.25),(v+.042,y+.04,.53),base,.025,M=M)
        m.box((l-.05,y-.073,z-.15),(r+.05,y+.03,z+.01),base,.023,M=M)
    for x,s in ((a,1),(b,-1)):
        for y,t in ((y0,1),(y1,-1)): quoins(m,x,y,.51,z-.14,[case,stone[0]],s,t,.28,.34,.18,.067)

def terraces(n):
    m=Model(n)
    stone=[render('b4a99d'),render('bfb5a8')]
    trim=render('857d78')
    roof=render('593c68')
    front=[(x,h,.34,.59) for x in (-1.04,-.08,1.08,2.04) for h in (.83,2.33) if h>2 or x<0]
    masonry(m,-1.58,2.58,-1.375,3.49,3.47,front,stone,trim,render('787572'),[(.93,.25,2.07,2.1)],3,(.73,2.2))
    portico(m,1.5,-1.375,.25,2.09,1.14,trim,.94)
    m.prism([(-1.38,2.26),(-1.83,2.07),(-1.83,1.955),(-1.38,2.13)],.79,2.21,roof,.018,axis='x')
    for x in (-.625,1.625):
        gable(m,x,1.125,-1.61,3.59,3.53,4.78,stone[0],roof,paint('473553'))
        for M,y,u in ((None,-1.50,x),(N,-3.49,-x)):
            window(m,u,3.63,.47,.29,y,trim,iron,'window',M,bars=(2,1),deep=-.02,out=.09,edge=.058)
    for x in (-1.25,2.25):
        for y in (-.25,2.25): chimney(m,x,y,3.93,5.25,.47,[render('a7a2a1')],trim,back=slate)
    m.save()

def works(n):
    m=Model(n)
    blue=n.endswith('314')
    face,back,roof,capmat,door=map(paint,('97a4a9','788588','2858b9','183b82','a0a7b1') if blue else ('998d98','736b75','484465','353249','ae6552'))
    y=-1.49
    for M,a,b,f in ((None,-1.62,2.62,y),(W,-3.51,1.49,-1.62),(E,y,3.51,-2.62),(N,-2.62,1.62,-3.51)):
        holes=[] if M else [(-.75,.25,1.75,2.52)]
        wall(m,a,b,.25,3.3,f,face,holes,M)
        blocks(m,a+.15,b-.15,.49,3.18,f,[face,back],holes,(.56,.27),.026,.01,.012,M=M,skip=.61)
        for l,r in ([(a,b)] if M else [(a,-.75),(1.75,b)]):
            m.box((l-.095,f-.118,.25),(r+.095,f+.06,.51),capmat if blue else back,.022,M=M)
            if blue: m.box((l,f-.06,.79),(r,f,.99),paint('9772b5'),.015,M=M)
        m.box((a,f-.067,3.08),(b,f+.02,3.27),back,.02,M=M)
        if M:
            for x in ((a+b)/2-1.16,(a+b)/2+1.16):
                window(m,x,1.8,1.12,.66,f-.043,back,iron,'glass__74818b',M,bars=(3,1),deep=-.017,out=.07)
    for x in (-1.62,2.62):
        for f in (y,3.51):
            m.box((x-.096,f-.096,.25),(x+.096,f+.096,3.28),back,.021)
            for i in range(9):
                h=.51+i*.295
                m.box((x-.11,f-.111,h),(x+.11,f+.111,h+.265),zinc if not blue else face,.016,segments=1)
    (barrel if blue else gable)(m,.5,2.20,-1.61,3.60,3.35,4.55,face,roof,capmat,tiled=False)
    m.box((-.78,-1.465,.25),(1.78,-1.35,2.56),iron,.025)
    for x in (-.786,1.786): m.box((x-.07,-1.602,.25),(x+.07,-1.39,2.61),back,.017)
    m.box((-.88,-1.6,2.5),(1.88,-1.39,2.69),zinc,.02)
    if blue:
        for i in range(12):
            z=.28+.184*i
            m.box((-.725,-1.512,z),(1.725,-1.45,z+.18),door,.015)
        m.box((.09,-1.55,.27),(.91,-1.50,2.5),roof,.015)
        m.box((.205,-1.57,.85),(.795,-1.54,1.58),capmat,.01)
        for i in range(6): m.box((.24,-1.611,.93+i*.1),(.76,-1.57,.98+i*.1),iron,.01)
        for x in (-1.093,2.093): disc(m,(x,y-.03,2.63),.145,.099,iron)
        for x in (-1.093,2.093): disc(m,(x,y-.119,2.63),.098,.067,light)
        m.box((.35,-1.645,3.4),(.65,-1.46,4.42),capmat,.025)
        m.box((-.02,-1.68,3.37),(1.02,-1.59,3.69),gold,.027)
        text_lines(m,.03,.97,3.43,3.63,-1.68,light,((0,.31,.39,.62,.68,.98),))
        for f in (-.38,2.37):
            for s in (-1,1): rib(m,(.5,f,4.63),(.5+s*.42,f,4.60),.147,steel)
    else:
        for x in (-.105,1.105):
            m.box((x-.595,-1.53,.26),(x+.595,-1.46,2.49),paint('854d44'),.02)
            for j in range(6):
                u=x-.576+j*.193
                m.box((u,-1.559,.29),(u+.185,-1.523,2.45),door,.014,turn=True)
            for z in (.49,1.41,2.28): m.box((x-.59,-1.585,z),(x+.59,-1.54,z+.09),paint('905445'),.014)
        for f in (-.125,2.125): chimney(m,.5,f,4.32,5.125,.48,['brick__a66b56'],iron,back=slate)
        for x in (.39,.61):
            m.tube([(x,-1.57,1.1),(x,-1.65,1.16),(x,-1.65,1.49),(x,-1.57,1.55)],.028,steel)
        for x,z in ((-1.15,1.41),(.81,1.53),(1.08,.86)):
            m.box((x-.132,-1.604,z),(x+.145,-1.552,z+.32),zinc,.008)
            text_lines(m,x-.1,x+.12,z+.06,z+.26,-1.604,iron)
        for i in range(5): m.box((.16+i*.15,-1.542,3.54),(.24+i*.15,-1.476,3.77),iron,.012)
    m.save()


MAKERS=dict(o54_0=town.center,o54_1=town.gate,o54_41=freight,o54_42=freight,o54_50=workboat,
    o54_69=town.hedge,o54_93=town.center_door,o54_152=town.board_sign('glass'),o54_153=town.stone_sign,
    o54_156=town.bin_,o54_259=blue_door,o54_260=town.leaf_door,o54_313=terraces,o54_314=works,
    o54_315=works,o54_318=ferry)



def life_ring(m,x,y,z,r):
    ring(m,(x,y,z),r*.6,r,.09,paint('f58e29'))
    for a in range(0,360,90): ring(m,(x,y-.014,z),r*.58,r*1.02,.09,ivory,5,start=a+26,turn_by=34)

def harbour(n):
    m=Model(n)
    cream=render('c5bfb6')
    frame=render('9a968f')
    roof=paint('363942')
    masonry(m,-1.65,2.65,-.626,3.49,3.46,[(x,z,.48,.68) for x in (-.97,.02,1.04,2.02) for z in (.82,2.25) if x<.5 or z>2],
            [render('999184'),render('a29b91')],cream,slate,opening=[(.92,.25,2.08,2.16)],side_count=4,rows=(.8,2.23))
    gable(m,.5,2.34,-.78,3.6,3.59,4.394,frame,roof,coal)
    for x in (.71,2.29):
        m.box((x-.21,-1.546,.25),(x+.21,-.6,2.15),frame,.024)
        blocks(m,x-.21,x+.21,.25,2.12,-1.55,[cream,frame],size=(.31,.17),under=0)
    portico(m,1.5,-1.55,.25,2.09,1.132,cream,1.36)
    m.box((.922,-1.82,.24),(2.08,-1.45,.301),paint('2751a6'),.012)
    gable(m,1.5,1.102,-1.807,-.63,2.27,2.895,cream,roof,coal)
    life_ring(m,2.27,-1.615,1.45,.265)
    m.box((-1.48,-1.54,.25),(.45,-.61,.59),'planks__865732',.026)
    for i in range(7):
        x=-1.46+i*.27
        m.box((x,-1.56,.58),(x+.26,-.62,.645),'planks__9c6c45',.014)
    # Anchor on a timber cradle and matching cast badge in the gable.
    for T,c in ((put(-.53,-1.224,.67,Matrix.Rotation(-.38,4,'Y')),coal),
                (put(.5,-.764,3.59,Matrix.Scale(.286,4)),steel)):
        m.cyl((0,0,.06),(0,0,1.26),.055,c,10,M=T)
        m.cyl((-.4,0,1),( .4,0,1),.049,c,10,M=T)
        ring(m,(0,.05,1.35),.09,.147,.102,c,20,T)
        m.tube([(i*.08,0,.07+i*i*.009) for i in range(-8,9)],.062,c,8,M=T)
        for s in (-1,1):
            m.prism([(s*.437,.64),(s*.68,.84),(s*.742,.55)],-.064,.064,c,.018,M=T)
    for x in (-1.18,-.5): life_ring(m,x,-1.754,.596,.307)
    m.save()

def badge(m,x,y,z,r,ink,fill):
    T=put(x,y,z,Matrix.Scale(r,4))
    disc(m,(-.18,0,.18),.65,.088,ink,32,T)
    ring(m,(-.18,-.08,.18),.245,.48,.05,fill,18,T,12,156)
    disc(m,(-.18,-.085,.18),.145,.072,fill,18,T)
    m.prism([(-.82,.09),(-.38,-.34),(-.05,-.4),(.21,-.96),(.97,.76),(.07,.06),(-.14,-.095),(-.39,.09)],-.19,-.099,fill,.026,M=T)

def basement(n):
    m=Model(n)
    sand=render('c4a886')
    plum=paint('6a398d')
    neon='lamp__dc48f2'
    for x in (-.445,1.445):
        m.box((x-.31,-.49,.25),(x+.31,1.49,2.54),sand,.035)
        blocks(m,x-.305,x+.305,.27,2.5,-.491,[render('cdb392'),render('b99c82')],size=(.36,.19),skip=.42)
        for i in range(3):
            u=x+(.055 if i%2 else -.057)
            m.box((u-.144,-.55,1.34+i*.21),(u+.152,-.53,1.675+i*.21),ivory,.008)
            text_lines(m,u-.105,u+.105,1.405+i*.21,1.59+i*.21,-.552,frame_ink)
        lantern(m,x,-.535,1.135,iron,s=.86)
    m.box((-.735,-.245,2.48),(1.735,1.49,3.04),sand,.02)
    gable(m,.5,1.206,-.235,1.49,3.04,3.875,sand,coal,iron,tiled=False)
    P=[(-.75,2.5),(1.75,2.5),(1.75,3.75),(1.09,4),(-.09,4),(-.75,3.75)]
    m.prism(P,-.53,-.217,sand,.036)
    for a,b in zip(P[2:5],P[3:]): rib(m,(a[0],-.541,a[1]-.07),(b[0],-.541,b[1]-.07),.11,render('977854'))
    for s in (-1,1):
        for z in (2.85,3.16):
            m.box((.5+s*.28,-.592,z-.062),(.5+s*1.33,-.51,z+.062),plum,.021)
            m.cyl((.5+s*.27,-.62,z),(.5+s*1.34,-.62,z),.033,neon,8)
    badge(m,.5,-.622,3.203,.74,coal,neon)
    m.box((-.126,-.75,.252),(1.126,-.49,.309),plum,.012)
    dark_inside(m,-.14,1.14,.26,2.508,-.49,1.4)
    for i in range(6): m.box((-.13,-.49+i*.197,.25),(1.13,-.301+i*.197,.29+i*.017),coal,.012)
    m.box((-.14,1.356,.25),(1.14,1.396,2.51),'flat__141620',.01)
    m.box((-.746,1.38,.25),(1.746,1.49,2.58),sand,.023)
    m.save()
frame_ink=render('aba395')

def nursery(n):
    m=Model(n)
    cream=render('ede8cf')
    teal=paint('397549')
    blue=render('414baa')
    trim=paint('2e3787')
    wood='planks__8d6944'
    for M,a,b,y,panes in ((None,-3.84,1.84,-1.749,[-2.86,.86]),(E,-1.75,2.34,-1.84,[-.94,.29,1.52]),
                         (W,-2.34,1.75,-3.84,[-1.52,-.29,.94]),(N,-1.84,3.84,-2.34,[-.78,1.02,2.8])):
        w=1.50 if not M else .924
        holes=[hole(x,.602,w,1.197) for x in panes]+([] if M else [(-1.66,.25,-.34,2.21)])
        wall(m,a,b,.25,2.18,y,cream,holes,M)
        boards(m,a,b,.31,2.18,y,[cream,'planks__e8dfca'],holes,.203,.031,M)
        for x in panes: window(m,x,.602,w,1.197,y,teal,teal,'window__d5d9ec',M,bars=(2,1),edge=.09)
        for u,v in ([(a,b)] if M else [(a,-1.66),(-.34,b)]):
            m.box((u,y-.055,.25),(v,y+.045,.427),wood,.016,M=M)
    for x in (-3.82,1.82):
        for y in (-1.72,2.32): m.box((x-.075,y-.085,.25),(x+.075,y+.085,2.202),wood,.018)
    m.prism([(-3.88,2.14),(1.88,2.14),(-.12,3.79),(-1.88,3.79)],-1.75,2.373,cream,.019)
    for s in (-1,1):
        slope(m,s,-1+s*2.96,2.192,-1+s*.87,3.82,-1.872,2.49,blue,trim,trim,(.335,.29),verge=blue,high=.19)
        gutter(m,(-1+s*2.96,-1.887,2.12),(-1+s*2.96,2.48,2.12),trim,.052,pipe=1.67)
        cap(m,(-1+s*.87,-1.87,3.846),(-1+s*.87,2.46,3.846),blue,.075)
    m.box((-1.9,-1.881,3.704),(-.1,2.5,3.873),trim,.03)
    for j in range(7): m.box((-1.81,-1.842+j*.614,3.867),(-.19,-1.24+j*.614,3.92),blue,.018)
    for i in range(7):
        w=2.67-.258*i
        m.box((-1-w,-1.794,2.25+i*.201),(-1+w,-1.737,2.44+i*.201),cream,.013,segments=1)
    portico(m,-1,-1.978,.256,2.136,1.25,wood,1.36)
    gable(m,-1,.945,-2.357,-1.745,2.189,2.826,cream,blue,trim,(.25,.24))
    m.box((-1.377,-2.377,2.682),(-.623,-1.73,3.159),cream,.033)
    m.box((-1.483,-2.431,3.114),(-.517,-1.76,3.218),blue,.022)
    for x in (-1.761,-.239):
        m.box((x-.096,-2.026,.26),(x+.096,-1.717,.81),trim,.022)
        corbel(m,x,-1.924,2.162,.16,.317,.298,wood)
    # Yard wall with raised leaves in its panels.
    for a,b in (((-4.96,2.53),(-4.96,-2.338)),((-4.96,-2.338),(-3.59,-2.338)),((1.72,-2.338),(5.34,-2.338)),((5.34,-2.338),(5.34,2.53))):
        T,L=edge_of(a,b)
        m.box((0,-.117,.25),(L,.117,.912),slate,.026,M=T)
        m.box((-.12,-.134,.896),(L+.12,.134,.975),zinc,.022,M=T)
        count=round(L/.78)
        for j in range(count):
            x=L*(j+.5)/count
            m.box((j*L/count+.026,-.13,.31),((j+1)*L/count-.026,.128,.87),render('bab7ae'),.018,M=T,segments=1)
            m.prism([(x,.355),(x+.14,.559),(x+.11,.682),(x,.806),(x-.134,.613),(x-.097,.465)],.12,.151,teal if j%2 else gold,.015,M=T)
    for x in (-3.595,1.72):
        m.box((x-.213,-2.565,.25),(x+.213,-2.096,1.138),wood,.034)
        hull(m,[(x+s*.237,-2.33+t*.237,1.1) for s in (-1,1) for t in (-1,1)]+[(x,-2.33,1.503)],gold)
    m.box((3.49,1.861,.25),(4.93,2.527,.37),slate,.02)
    m.box((3.52,2.337,.32),(4.9,2.51,.882),steel,.033)
    for x in (3.893,4.526):
        sweep(m,soft(rect(x-.29,1.92,x+.29,2.337),.08,3,True),[(0,.35),(0,.461),(-.05,.47),(-.066,.368)],zinc)
        m.cyl((x,2.126,.369),(x,2.126,.381),.057,iron)
    m.tube([(4.21,2.386,.76),(4.21,2.386,.964),(4.21,2.31,1),(4.21,2.055,1),(4.21,2.012,.897)],.031,zinc)
    m.lathe([(.168,.13),(.222,.195),(.237,.531),(.218,.56),(.195,.54),(.178,.225)],(2.819,2.43,0),gold,18)
    m.tube([(2.68,2.41,.24),(2.52,2.39,.324),(2.337,2.339,.542)],[.083,.065,.041],gold)
    m.tube([(3.01,2.423,.234),(3.219,2.421,.22),(3.277,2.421,.448),(3.22,2.423,.534),(3.04,2.422,.491)],.027,gold)
    m.tube([(2.82,2.246,.48),(2.82,2.27,.628),(2.82,2.68,.628),(2.82,2.754,.48)],.031,teal)
    m.save()


def polygon(r,n=8,angle=math.pi/8):
    return [(r*math.cos(angle+i*2*math.pi/n),r*math.sin(angle+i*2*math.pi/n)) for i in range(n)]

def reservoir(n):
    m=Model(n)
    green=paint('62cc9a')
    deep=paint('3f9a74')
    rim=paint('54b48a')
    m.lathe([(2.02*math.cos(a),2.724+1.81*math.sin(a)) for a in [math.pi*(i/24-.5) for i in range(25)]],(0,0,0),green,36)
    for z in (1.734,2.66,3.44,4.04):
        m.lathe([(2.02*math.sqrt(1-((z+t-2.724)/1.81)**2)+d,z+t) for t,d in ((-.027,0),(-.02,.017),(.017,.017),(.03,0))],(0,0,0),rim,36)
    m.lathe([(.72,4.376),(.72,4.485),(.59,4.54),(.59,4.818),(.631,4.825),(.632,4.875),(.55,4.875),(.53,4.734),(0,4.734)],(0,0,0),deep,24,.012)
    for i in range(16): m.box((-.024,-.609,4.552),(.024,-.563,4.811),green,.009,M=around(i*22.5),segments=1)
    for i in (-1,0,1): m.box((-.39,-.026+i*.17,4.727),(.39,.026+i*.17,4.77),iron,.012)
    arc=[V((0,2.05*math.sin(a),2.724+1.84*math.cos(a))) for a in [.36+i*.17 for i in range(10)]]
    for x in (-.2,.2): m.tube([p+V((x,0,.05)) for p in arc],.045,deep,8)
    for p in arc[1:]: m.cyl(p+V((-.2,0,.05)),p+V((.2,0,.05)),.026,rim,6,0)
    m.tube([(.62,.3,4.45),(.62,.9,4.36),*[p+V((.62,.04,-.06)) for p in arc[3:]]],.10,deep,10)
    P=polygon(2.63)
    sweep(m,P,soft([(-.57,1.84),(-.04,1.84),(0,1.89),(0,2.36),(-.56,2.36),(-.57,1.84)],.04,1),deep)
    sweep(m,P,[(0,1.932),(.032,1.974),(.032,2.238),(0,2.262)],rim)
    for i,(x,y) in enumerate(P):
        M=around(i*45+135)
        m.box((x-.149,y-.149,.25),(x+.149,y+.149,2.402),deep,.023)
        for z in (.25,.52,1.79,2.29): m.box((x-.166,y-.166,z),(x+.166,y+.166,z+.085),rim,.015,segments=1)
        if i%2:
            for s in (-1,1): rib(m,(-s*.856,-2.395,.474),(s*.856,-2.395,1.887),.079,deep,M)
        else:
            m.box((-.322,-2.39,2.354),(.322,-2.072,2.429),iron,.014,M=M)
            m.box((-.219,-2.346,2.419),(.219,-2.101,2.478),'lamp__bbffbe',.018,M=M)
        for x0 in (-.698,0,.698): m.cyl((x0,-2.424,2.079),(x0,-2.48,2.079),.039,green,8,0,M=M)
    m.save()

def column(n):
    m=Model(n)
    pearl=paint('c8bfb7')
    x=-.248
    m.lathe([(.838,.27),(.876,.42),(.876,6.443),(.841,6.566),(.66,6.656),(.617,6.78),(.53,6.859)],(x,0,0),pearl,28,.015)
    m.lathe([(.86,.27),(.86,.98)],(x,0,0),iron,16)
    for i in range(12):
        T=put(x,0,0,around(i*30))
        for s in (-1,1): rib(m,(s*.218,-.858,.31),(-s*.218,-.858,.952),.054,steel,T)
    m.tube([(1.012,0,.264),(1.012,0,6.541),(.965,0,6.811),(.76,0,6.996),(.52,0,7.027),(x,0,7.027),(x,0,6.714)],.219,paint('a69588'),16)
    for j,z in enumerate((.915,2.642,4.465,6.374)):
        m.lathe([(.868,z-.07),(.951,z-.04),(.96,z+.067),(.953,z+.106),(.87,z+.149)],(x,0,0),steel if j else paint('b6ab51'),24,.014)
        m.lathe([(.232,z-.13),(.232,z+.177)],(1.012,0,0),steel,16,.013)
        if j:
            for f in (-1,1):
                m.box((-.27,f*.836,z-.06),(1.16,f*.269,z+.051),steel,.012,segments=1)
                truss(m,[(-.248,f*.94,z),(.585,f*.783,z),(1.16,f*.335,z)],.118,zinc,bay=.32,r=.02)
            disc(m,(x,-.879,z-.798),.149,.059,steel)
            disc(m,(x,-.93,z-.798),.103,.042,'lamp__ddfff7')
    for y in (-.3,.3):
        m.lathe([(.08,0),(.08,.045),(.054,.074),(.047,.14)],(.39,y,6.463),iron,10)
        m.ball((.39,y,6.627),.057,'lamp__ff6043',n=2)
    for y in (-.186,.186): m.cyl((-1.169,y,.43),(-1.169,y,6.704),.024,iron)
    for j in range(20): m.cyl((-1.169,-.19,.512+j*.314),(-1.169,.19,.512+j*.314),.02,zinc,6,0)
    m.save()

def stacks(n):
    m=Model(n)
    red=paint('d6532e')
    m.box((-2.74,-2.75,.25),(2.74,2.75,1),iron,.045)
    for M in (None,E,W,N):
        for i in range(7):
            x=(i-3)*.769
            m.box((x-.364,-2.763,.336),(x+.364,-2.741,.898),steel,.01,M=M,segments=1)
        m.box((-2.74,-2.775,.891),(2.74,-2.66,1.015),zinc,.012,M=M)
    m.box((-2.482,.739,.99),(.478,2.5,2.721),steel,.034)
    m.box((-2.53,.706,2.653),(.524,2.541,2.768),zinc,.024)
    for i in range(6): m.box((-2.29,.893+i*.255,2.755),(.18,1.06+i*.255,2.794),iron,.014,segments=1)
    m.tube([(-1.236,.816,1.751),(-1.236,.172,1.751),(-1.036,.096,1.751),(-.15,.096,1.751),(0,-.083,1.751),(0,-4,1.751)],.204,steel,12)
    for y in (-.4,-2.33,-3.9): m.cyl((0,y-.061,1.75),(0,y+.061,1.75),.237,zinc,12)
    for i,(x,y,h) in enumerate(((-1.25,-1.25,6.92),(1.25,-1.25,6.92),(1.186,1.125,7.919))):
        if i<2:
            m.box((x-1,y-1,1),(x+1,y+1,1.246),red,.027)
            for j in range(4):
                z=1.242+j*1.052
                a=.91-j*.117
                b=a-.117
                tint=red if j%2==0 else ivory
                for k in range(4):
                    T=put(x,y,0,around(k*90))
                    rib(m,(-a,-a,z),(-b,-b,z+1.08),.117,tint,T)
                    rib(m,(-a-.05,-a,z+.05),(a+.05,-a,z+.05),.125,tint,T)
                    for s in (-1,1): rib(m,(-s*a,-a,z+.104),(s*b,-b,z+1.064),.076,tint,T)
            m.box((x-.536,y-.536,5.413),(x+.536,y+.536,5.516),zinc,.021)
        else:
            m.tube([(x,1.12,1.25),(x,2.138,1.25),(-.49,2.138,1.25)],.146,red,10)
        m.lathe([(.342,1),(.342,1.36),(.294,1.462),(.294,h-.107),(.347,h-.073),(.347,h),(.248,h),(.236,h-.224),(0,h-.224)],(x,y,0),zinc,18,.012)
        for z in ([2.6,4.35,h-1.058] if i==2 else [h-.511]):
            m.lathe([(.303,z),(.303,z+.912 if i==2 else z+.36)],(x,y,0),red,18)
        m.lathe([(.312,h-.169),(.36,h-.126),(.36,h),(.262,h)],(x,y,0),red,18)
        m.cyl((x,y,h-.162),(x,y,h-.16),.246,coal,16,0)
        # Thin curved trails keep the original long, windblown silhouette.
        dx,dy=((-10.12,4.71),(-7.36,2.51),(-12.44,5.004))[i]
        r=random.Random(i)
        for k in range(26):
            t=k/25
            f=math.sin(math.pi*min(1,t*.93+.07))**.7
            y_=.35*math.sin(t*7+i)*t
            m.ball((x+dx*t+r.uniform(-.1,.1),y+dy*t+y_,h+.01+.079*math.sin(3*t)),.17+.36*f*(.8+.4*r.random()),'clear__dfe4e8',(1.35,.85,.165),n=2,sway=lambda p:.36)
    m.save()

def shed(n):
    m=Model(n)
    shell=render('d3e2e2')
    teal=paint('365b60')
    for M,a,b,f in ((None,-1.89,1.89,-1.49),(N,-1.89,1.89,-1.868),(E,-1.49,1.868,-1.89),(W,-1.868,1.49,-1.89)):
        holes=[hole(x,1.341,.812,.818) for x in (-1,1)] if M is None or M==N else []
        wall(m,a,b,.38,2.817,f,shell,holes,M)
        for z,h,c in ((.376,.19,teal),(2.27,.5,steel),(2.737,.092,teal)):
            m.box((a-.044,f-.07,z),(b+.044,f+.03,z+h),c,.022,M=M)
        if holes:
            for x in (-1,1): window(m,x,1.341,.812,.818,f,teal,iron,'window__d2d6ee',M,bars=(2,1),edge=.055)
        else:
            for x in (a,(a+b)/2):
                for s in (0,1): rib(m,(x,-1.944,.52+s*2.25),(x+(b-a)/2,-1.944,2.77-s*2.25),.081,teal,M)
    for x in (-1.89,1.89):
        for y in (-1.49,1.868): m.box((x-.083,y-.083,.375),(x+.083,y+.083,2.813),teal,.019)
    m.box((-1.995,-1.625,2.785),(1.995,1.999,3.067),paint('284448'),.03)
    for j in range(6):
        x=j*.65-1.625
        m.box((x-.305,-1.61,3.035),(x+.305,1.979,3.131),teal,.026)
        m.box((x-.031,-1.614,3.101),(x+.031,1.98,3.182),paint('234349'),.019)
    m.save()

def outfalls(n):
    m=Model(n)
    r=random.Random(12)
    for x,y,w,d in ((-12,3.5,.97,4),(-10,3.5,.97,4),(-8.5,.5,1,3),(-7,3.5,.96,4),
                   (-4.75,4.5,1.72,7),(-2.5,4.5,.98,3),(1.5,4.5,1,3),(3.75,4.5,1.72,7),(6,3.5,.99,4),(9,3.5,.99,4)):
        for q,c,z in ((1,'7cc4d0',-.532),(.74,'a4dcde',-.520),(.46,'d0f2ea',-.508)):
            n_=26
            pts=[]
            for i in range(n_):
                g=2*math.pi*i/n_
                pts.append((x+w*q*math.sin(g)*(.82-.30*math.cos(g))*(1+.07*math.sin(5*g+x)),y-d*(.42*q-.42*q*math.cos(g))-.02))
            plate(m,pts,z,'flat__'+c)
        for j in range(2):
            t=j*.3
            path=[(x+w*math.sin(g)*(.94+.3*t),y-d*(.64+.435*t+.22*math.cos(g)),-.500) for g in [i*.18-1.08 for i in range(13)]]
            m.tube(path,[.006+.03*math.sin(k*math.pi/12) for k in range(13)],'flat__c4ece6',5)
        for j in range(9):
            m.ball((x+w*r.uniform(-.63,.63),y-d*r.uniform(.03,.51),-.492),r.uniform(.048,.132),'flat__d3f3eb',scale=(.79,1.22,.34),n=1)
    m.save(ao=.25,floor=-.71)

MAKERS.update(o54_316=harbour,o54_317=basement,o54_397=reservoir,o54_398=column,
              o54_399=stacks,o54_402=shed,o54_403=outfalls,o54_426=nursery)
# The Center's service bay and the breadth of the ferry wake differ here.
# Bind a local Model subclass to these two generators without changing shared modules.
def local_variant(maker,finish):
    from types import FunctionType
    class Local(Model):
        def save(self,**kw):
            finish(self)
            return super().save(**kw)
    return FunctionType(maker.__code__,dict(maker.__globals__,Model=Local),maker.__name__)

def service_bay(m):
    m.box((-1.96,2.18,.25),(1.96,2.54,3.91),town.NAVY,.083)
    for z in (.55,2.85):
        for x in (-1.34,0,1.34):
            window(m,x,z,1.127,1.04,-2.55,town.NAVY,town.WHITE,town.PANE,N,bars=(2,1),deep=-.026,out=.085,sill=False)
    for z,c in ((1.82,town.WHITE),(2.07,town.RED),(3.94,town.RED)):
        m.box((-2,2.206,z),(2,2.669,z+(.41 if z==2.07 else .104)),c,.041)

def wash(m):
    for v in m.bm.verts:
        p=v.co
        if abs(p.z+.93)<.002:
            p.x*=1.163
            p.y*=1.089 if p.y<0 else 1.045
        elif p.z<-.93: p.z=-.933

harbour_ferry=local_variant(ferry,wash)
MAKERS.update(o54_0=local_variant(town.center,service_bay),o54_318=harbour_ferry)
if __name__=='__main__': main(MAKERS)
