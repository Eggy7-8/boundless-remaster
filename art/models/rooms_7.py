"""Offices. Shared furniture also used in homes, galleries and laboratories."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from room_parts import *

ink, steel, pearl, ice = map(F, ('303447','8892a1','dce1e6','9ce8ef'))
def trim(m, a, b, color, bevel=.008, **kw):
    m.box(a, b, color, bevel, segments=1, **kw)

def at(m, x=0, y=0, z=0, turn=0, size=(1,1,1)):
    return On(m, place(x,y,z,turn,size))

def bound(fn, low, high):
    """Calibrate the whole assembly to measured extents, preserving the scene pivot."""
    def draw(m):
        fn(m)
        for i, (a,b) in enumerate(zip(low,high)):
            if a is None: continue
            l,h = [f(v.co[i] for v in m.bm.verts) for f in (min,max)]
            for v in m.bm.verts: v.co[i] = a + (v.co[i]-l)*(b-a)/(h-l)
    return draw

def hoop(m, section, center, color, n=32, M=None):
    """Revolve a closed cross section without filling the opening."""
    bm=bmesh.new()
    P=section[:-1] if section[0]==section[-1] else section
    if area(P)<0: P=P[::-1]
    rings=[]
    for r,z in P:
        rings.append([bm.verts.new((center[0]+r*math.cos(i*math.tau/n),
                                    center[1]+r*math.sin(i*math.tau/n),center[2]+z)) for i in range(n)])
    for i,B in enumerate(rings):
        A=rings[i-1]
        for j in range(n): bm.faces.new((A[j-1],A[j],B[j],B[j-1]))
    m.add(bm,color,M=M)

def finish(key,draw):
    """Tint wood, cloth and glass, keeping paper, hardware and paint distinct."""
    def build(m):
        draw(m)
        for i,name in enumerate(m.mats):
            base,_,c=name.partition('__')
            if base!='flat': continue
            if key in (0,2,6,23,30,31,38,81,82,86,144) and c in (
                '19aaaa','129fa4','3f9fc8','62b8d8','3587ef','63c6fa','35bada','6dd865',
                '2c6f86','6cc4d8','4c9fb4','ffe39a','87e0cf','9ce8ef','b4ebfb'):
                m.mats[i]='lamp__'+c
            if key in (94,95): m.mats[i]='carpet__'+c
            if key in (3,4,5,11,14,15,25,30,33,74,77) and int(c[:2],16)>int(c[4:],16)+36:
                m.mats[i]='wood__'+c
            if key in (79,80) and c in ('687c89','8397a2','566a77','768998','95a7b1'):
                m.mats[i]='marble__'+c
    return build

def catalog(group, items):
    return {'i%d_%d'%(group,k):finish(k,v) for k,v in items.items()}

def shell(m, blue=False):
    c = '1c88bc' if blue else '35a27c'
    for s in (-1,1):
        for d in (-1,1):
            foot=(s*.265,d*.24-.14,.06)
            m.cyl(foot,(s*.15,d*.12-.14,.405),.034,steel,10,.008,r2=.041)
            m.cyl((foot[0],foot[1],.032),(*foot[:2],.086),.044,ink,10,.009)
    m.box((-.22,-.32,.345),(.22,.075,.403),steel,.025)
    w=.374 if blue else .295
    cushion(m,(-w,-.405,.375),(w,.12,.507),F(c),.065)
    cushion(m,(-w*.85,-.35,.47),(w*.85,.06,.535),F(tone(c,1.14)),.036)
    T=place(0,.06,.43) @ Matrix.Rotation(-.235,4,'X')
    z=.48 if blue else .505
    P=rounded(rect(-w,0,w,z),[.07,.07,.08,.08] if blue else [.09,.09,.19,.19],5)
    m.prism(P,-.045,.066,F(c),.033,M=T)
    m.prism(grow(P,-.057),-.069,-.028,F(tone(c,1.13)),.018,M=T)
    trim(m,(-.115,.064,z-.135),(.115,.074,z-.094),F(tone(c,.83)),M=T)

def pouffe(m, c):
    # The original floor decal suggests a piped seat with a central tuft.
    for w,z,r,mat in ((.433,.0,.057,tone(c,.72)),(.464,.039,.091,c),(.468,.072,.088,tone(c,1.22)),(.46,.082,.138,c)):
        slab(m,rounded(rect(-w,-w,w,w),.16,6),z,r,F(mat),min(.033,(r-z)*.43))
    m.lathe([(.082,0),(.076,.012),(.054,.015),(.026,.006),(0,.005)],(0,0,.137),F(tone(c,.83)),20)

def palm(m):
    m.lathe([(.21,0),(.24,.025),(.313,.36),(.35,.37),(.35,.45),(.325,.47),(.286,.47),(.28,.415),(0,.415)],(0,-.08,0),F('dfc380'),12)
    m.lathe([(.278,0),(.28,.021),(.16,.05),(0,.054)],(0,-.08,.414),F('5f402e'),14)
    m.tube([(0,-.08,.43),(-.03,-.07,.83),(.04,0,1.33),(0,.02,1.56)],[.104,.071,.063,.047],F('795435'),9)
    for j,(n,l,h,z,c) in enumerate(((8,.51,.86,1.28,'226c48'),(8,.48,1.13,1.42,'388c42'),(7,.414,1.49,1.53,'55a43e'),(5,.28,1.86,1.57,'81be52'))):
        for i in range(n):
            a=6.283*i/n+j*1.24
            leaf(m,(.022,.01,z),(l*math.cos(a),.05+l*math.sin(a),h+.075*math.cos(3*a)),.125 if j<3 else .103,F(c),.52,.32)

def oak_table(m):
    for s in (-1,1):
        for t in (-1,1):
            x,y=s*.279,t*1.22
            m.box((x-.067,y-.067,.03),(x+.067,y+.067,.594),F('b87b40'),.02)
            trim(m,(x-.07,y-.07,.03),(x+.07,y+.07,.108),F('76513a'))
        m.box((s*.29-.035,-1.29,.406),(s*.29+.035,1.29,.59),F('c7894b'),.015)
    m.box((-.375,-1.375,.524),(.375,1.375,.666),F('dc9c54'),.034)
    for s in (-1,1):
        for i in range(4):
            x=-.32+i*.16
            trim(m,(x+.002,s*.033,.65),(x+.158,s*1.318,.685),F(('e6a662','e09e5c')[i%2]))
    trim(m,(-.334,-.03,.65),(.334,.03,.689),F('f2b86c'))

def square_table(m):
    for s in (-1,1):
        for t in (-1,1):
            x,y=s*.368,t*.368
            m.box((x-.061,y-.061,.041),(x+.061,y+.061,.595),F('9496a1'),.018)
            m.box((x-.069,y-.069,.03),(x+.069,y+.069,.12),pearl,.016)
    m.box((-.42,-.42,.462),(.42,.42,.60),steel,.025)
    m.box((-.461,-.461,.577),(.461,.461,.73),F('d4a468'),.033)
    slab(m,rounded(rect(-.407,-.407,.407,.407),.04),.712,.75,F('b08a54'),.01)

def files(m,x,y,z,n,blue):
    # Separate cloth spines, labels and page blocks.
    for i in range(n):
        u=x+.096*i
        h=(.425,.475,.463,.455,.49)[i%5]
        c=F('2687ba' if i>=n-blue else 'c94a35')
        trim(m,(u,y,z),(u+.09,y+.283,z+h),c,.01)
        trim(m,(u+.013,y+.026,z+h-.013),(u+.077,y+.274,z+h+.004),F('eee4cf'),.004)
        trim(m,(u+.012,y-.007,z+h*.61),(u+.078,y+.018,z+h*.84),pearl,.004)

def workstation(m, oak=False):
    # The user sits east of the desk. Files are at opposite ends in the two offices.
    a=at(m,0,0,.036,90)
    body,top,case=('b37d45','edbf7e','d2d4d6') if oak else ('989fac','d3d6ef','378fbc')
    desk(a,2.73,.737,.65,top,body,pull='586073')
    for s in (-1,1):
        x=s*.84
        a.box((x-.126,-.316,.018),(x+.126,.336,.583),F(body),.016)
        trim(a,(x-.105,-.33,.082),(x+.105,-.313,.53),F(tone(body,1.16)))
    a.box((-1.375,-.375,.546),(1.375,.375,.655),F(top),.023)
    files(a,-.90 if oak else .45,.032,.656,5,3 if oak else 2)
    a.box((-.305,-.29,.648),(.305,.268,.731),F(tone(case,.76)),.021)
    computer(at(a,0,-.057,.727,0,(1.08,1,1.14)),'129fa4',case)
    x=.81 if oak else -.86
    t=at(a,x,-.045,.656,8)
    trim(t,(-.218,-.202,0),(.218,.202,.036),F('47718f'))
    trim(t,(-.185,-.182,.032),(.185,.182,.049),F('f2eedf'))
    t.cyl((.095,-.135,.061),(.13,.123,.061),.011,F('d69041'),7,0)

def reception(m):
    for s in (-1,1):
        x=s*.78
        m.box((x-.35,-.305,.034),(x+.35,.43,.473),F('454652'),.026)
        trim(m,(x-.28,-.324,.112),(x+.28,-.295,.414),F('585865'))
        knob(m,x,-.324,.329)
    m.box((-1.25,-.375,.432),(1.25,.5,.614),F('d7dbdf'),.036)
    m.box((-1.19,-.314,.60),(1.19,.445,.632),pearl,.016)
    trim(m,(-1.00,-.277,.624),(.97,.386,.648),F('646775'))
    computer(at(m,0,-.09,.648,0,(1.1,1,.91)),'19aaaa','accbdc')
    for i in range(2):
        q=at(m,.684+.09*i,0,.65+i*.048,11-23*i)
        trim(q,(-.19,-.27,0),(.19,.27,.05),F('883942') if not i else pearl)
        if i:
            for j in range(5):trim(q,(-.135,.157-j*.062,.049),(.112,.18-j*.062,.056),steel,.002)

def parcel(m):
    m.box((-.366,-.175,.037),(.366,.49,.586),F('d7bc75'),.018)
    for s in (-1,1):
        m.box((.003*s,-.18,.57),(.375*s,.50,.617),F('f1d783'),.009)
        trim(m,(-.059,.153+s*.333-.009,.38),(.059,.153+s*.333+.009,.62),F('b99455'))
    trim(m,(-.061,-.185,.605),(.061,.494,.627),F('c9a85e'))
    trim(m,(-.307,-.19,.285),(-.118,-.163,.454),F('f3e6bb'))
    for i in range(2): trim(m,(-.274,-.195,.372-i*.043),(-.15,-.18,.39-i*.043),F('a68a5b'),.003)

def rack_unit(m, white):
    c='dddddf' if white else '343541'
    m.box((-.35,-.37,.04),(.35,.36,.2),ink,.021)
    m.box((-.375,-.357,.15),(.375,.375,1.91),F(c),.036)
    m.box((-.374,-.397,1.812),(.374,.367,1.937),F(tone(c,1.12)),.024)
    for s in (-1,1):
        m.box((s*.282-.05,-.476,.221),(s*.282+.05,-.308,1.803),F(tone(c,.84)),.018)
        for z in (.47,1.48):
            trim(m,(s*.357,-.241,z),(s*.384,.241,z+.066),F(tone(c,.74)))
    m.box((-.244,-.435,.225),(.244,-.34,1.806),F('232738'),.016)
    for i in range(7):
        z=.326+i*.201
        trim(m,(-.216,-.46,z),(.216,-.42,z+.166),F('474c58'))
        trim(m,(-.191,-.475,z+.057),(.047,-.45,z+.105),ink)
        for j in range(2):
            trim(m,(.086+j*.061,-.48,z+.06),(.118+j*.061,-.455,z+.10),F('ffe39a' if (i+j)%3 else '87e0cf'))
    trim(m,(-.238,-.497,.227),(-.216,-.455,1.797),steel)


def exhibit(m, butterfly=False):
    # A chamfered stone plinth and a freestanding cast-metal sculpture.
    for w,h,z0,z1,c in ((.445,.375,.03,.26,'687c89'),(.40,.335,.24,.344,'8397a2'),(.327,.267,.328,.73,'566a77'),(.445,.375,.698,.867,'768998'),(.404,.336,.846,.912,'95a7b1')):
        slab(m,rounded(rect(-w,.06-h,w,.06+h),.123,2),z0,z1,F(c),.027)
    m.box((-.211,-.231,.417),(.211,-.194,.647),steel,.017)
    m.box((-.176,-.242,.44),(.176,-.214,.624),pearl,.01)
    for i in range(2): trim(m,(-.128,-.246,.542-.061*i),(.129-i*.056,-.234,.565-.061*i),steel,.003)
    if butterfly:
        c=F('516d83')
        m.lathe([(.225,.899),(.234,.952),(.163,1.02),(.045,1.147)],(0,.07,0),c,20)
        m.ball((0,.085,1.39),.102,F('7491aa'),(.84,.96,3.4))
        for s in (-1,1):
            for j,p in enumerate(([ (.02,1.38),(.112,1.708),(.52,1.84),(.55,1.557),(.367,1.395),(.135,1.32)],[(.025,1.33),(.38,1.378),(.414,1.178),(.215,1.075),(.075,1.161)])):
                P=rounded(p if area(p)>0 else p[::-1],.064,2)
                T=place(0,.063,turn=s*32,size=(s,1,1))
                m.prism(P,-.056,.064,c,.021,M=T)
                m.prism(grow(P,-.056),-.077,-.037,F('99b4cb'),.012,M=T)
            m.ball((.327,-.076,1.575),.062,c,(1,.36,1),n=2,M=T)
            m.tube([(.094,-.081,1.39),(.255,-.081,1.54),(.314,-.081,1.574)],.014,c,6,M=T)
            m.tube([(0,.074,1.62),(.087*s,.04,1.74),(.135*s,.046,1.793)],.014,c)
    else:
        c=F('797d80')
        m.ball((0,.147,1.258),.304,c,(1,1.14,1))
        for s in (-1,1):
            m.ball((s*.294,.20,1.22),.21,c,(.91,1.3,1.14),n=2)
            m.ball((s*.187,-.057,1.083),.113,F('a7aaa1'),(.99,1,1.53),n=2)
            m.ball((s*.188,-.138,.977),.119,pearl,(1,1.08,.62),n=2)
        head=at(m,0,.038,1.49)
        head.ball((0,0,0),.301,F('a7aaa1'),(1.03,1.025,.91))
        for s in (-1,1):
            head.cyl((s*.195,.034,.115),(s*.271,.125,.317),.117,c,9,.012,r2=.032)
            head.ball((s*.136,-.235,.037),.069,ink,(.77,.65,1.23),n=2)
            head.ball((s*.14,-.273,.055),.026,pearl,n=2)
            head.cyl((s*.061,-.272,.075),(s*.198,-.178,.145),.039,c,8,.008)
        head.ball((0,-.233,-.092),.154,F('c4c4b2'),(1.18,.81,.69),n=2)
        head.ball((0,-.338,-.052),.058,ink,(1.23,.62,.72),n=2)

def elevator(m):
    # The car is offset half a tile. Keep the two sliding leaves inside the jambs.
    storm,cyan=F('3c5e69'),F('87b9cc')
    m.box((-.25,-.32,-.062),(1.25,1.185,.03),F('976d58'),.012)
    m.box((-.25,1.114,0),(1.25,1.188,2.25),F('805f57'),.012)
    for s in (-1,1):
        x=.5+s*.738
        m.box((x-.03,-.31,0),(x+.03,1.185,2.25),F('aa8172'),.012)
        x=.5+s*.935
        m.box((x-.19,-.50,.0),(x+.19,-.31,2.32),storm,.02)
        m.box((x-.148,-.53,.162),(x+.148,-.45,2.152),cyan,.023)
        trim(m,(x-.157,-.54,1.68),(x+.157,-.48,1.84),storm)
        x=.5+s*.373
        m.box((x-.372,-.389,-.02),(x+.372,-.325,2.252),storm,.012)
        m.box((x-.312,-.415,.189),(x+.312,-.373,2.127),F('6398ae'),.017)
        panes(m,(x-.316,-.456),(x+.316,-.456),.31,2.02,1,cyan,fw=.052,deep=.03)
        trim(m,(x-.354,-.436,.069),(x+.354,-.37,.146),steel)
    m.box((-.625,-.562,2.236),(1.625,-.311,2.625),cyan,.035)
    m.box((-.617,-.583,2.278),(1.617,-.529,2.423),storm,.02)
    for s in (-1,1):
        m.prism([(.50+s*.037,2.31),(.50+s*.166,2.31),(.50+s*.10,2.394)],-.595,-.57,ice,.005)
    m.box((-.875,-.55,.50),(-.382,-.32,1.50),steel,.031)
    m.box((-.829,-.562,.549),(-.431,-.48,1.45),F('adb7c1'),.016)
    for r,y,c in ((.143,-.581,storm),(.102,-.604,F('f8d873'))):
        m.cyl((-.63,-.55,1.034),(-.63,y,1.034),r,c,20,.008)

BLUE = bound(lambda m:shell(m,True),(-.375,-.406,.022),(.375,.281,.906))
MINT = bound(shell,(-.296,-.416,.034),(.296,.238,.94))
PALM = bound(palm,(-.5,-.481,-.004),(.5,.605,1.935))
TV = bound(tv,(-1.25,-.125,0),(1.25,.625,1.5))
BIN = bound(bin_,(-.363,-.363,0),(.363,.363,.553))
WINDOW = bound(wall_window,(-.875,-.15,.812),(.875,0,2.125))
FLOWERS = bound(bouquet,(-.481,-.296,.064),(.438,.231,1.108))
ART = bound(picture,(-.5,-.125,.188),(.5,0,1))
BEAST = bound(exhibit,(-.562,-.312,.031),(.562,.539,1.821))
BUTTERFLY = bound(lambda m:exhibit(m,True),(-.562,-.312,.031),(.562,.539,1.821))
COMMON = {2:TV,6:reception,8:BLUE,9:MINT,19:PALM,20:BIN,25:WINDOW,30:lambda m:workstation(m,True),31:workstation,
          33:oak_table,35:FLOWERS,74:square_table,77:ART,79:BEAST,80:BUTTERFLY,
          81:lambda m:rack_unit(m,False),82:lambda m:rack_unit(m,True),92:parcel,
          94:lambda m:pouffe(m,'efab4d'),95:lambda m:pouffe(m,'25b2c8'),
          126:lambda m:lockers(at(m,0,.25,.032),1.71,.5,1.823,3,'b9bbc1'),129:elevator}

def shared(group, *keys):
    return catalog(group,{k:COMMON[k] for k in keys})

THINGS=shared(7,9,95,19,31,126,74,129,20,82,6,77,81,2,94,92,33,35,79)
if __name__=='__main__': make(THINGS)

