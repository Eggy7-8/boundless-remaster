"""Things that stand on the land and are drawn as copies (land.put): lamps, benches, bins, machines, plants in pots.
Each stands on z = 0 round (0, 0). What has a side (the back of a bench, the arm of a lamp) has it to the north (+y), long things lie along x.
  convert/blend.sh art/models/props.py [names]"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from foliage import blade, finish, tuft
from trees_more import crown, put as leaves, hexes, OLIVE
ALL = {}
def prop(f): ALL[f.__name__] = f; return f
Z = V((0, 0, 1))
def post(m, h, c, light, r=.055, base=.24, n=12):
    """A lamp's cast foot, shaft and collar."""
    m.lathe([(base, 0), (base, .07), (base*.86, .11), (base*.80, .28), (base*.52, .40), (r*1.7, .52), (r*1.25, .58), (r*1.1, .62), (r, h*.55), (r*.86, h - .06), (r*1.5, h - .04), (r*1.5, h)], (0, 0, 0), c, n); m.lathe([(r*1.6, .60), (r*2, .63), (r*2, .67), (r*1.6, .70)], (0, 0, 0), light, n)
def lantern(m, x, y, z, s, c, glow='window__ffe2a0'):
    """Four-sided lantern: cup, warm glass, ribs, pointed roof."""
    m.lathe([(.05*s, 0), (.13*s, .05*s), (.15*s, .09*s)], (x, y, z), c, 8); m.lathe([(.13*s, .09*s), (.20*s, .42*s)], (x, y, z), glow, 4, start=45, smooth=False); m.lathe([(.27*s, .42*s), (.27*s, .46*s), (.12*s, .60*s), (.05*s, .64*s), (.035*s, .72*s), (0, .76*s)], (x, y, z), c, 4, start=45, smooth=False)
    for a in range(4): t = math.radians(45 + 90*a); d = V((math.cos(t), math.sin(t), 0)); o = V((x, y, z)); m.cyl(o + d*.135*s + Z*.08*s, o + d*.205*s + Z*.43*s, .016*s, c, 6, 0)
@prop
def hd_lamp(m):
    g, l = 'metal_painted__3f7a55', 'metal_painted__5f9a70'; post(m, 2.72, g, l); m.lathe([(.06, 2.72), (.10, 2.78), (.17, 2.86), (.19, 2.92), (.16, 2.95)], (0, 0, 0), g, 14); m.ball((0, 0, 3.17), .285, 'window__ffe6a8', n=3)
    m.lathe([(.20, 3.36), (.21, 3.40), (.16, 3.48), (.13, 3.52), (.13, 3.56), (.17, 3.58), (.12, 3.64), (.04, 3.68), (0, 3.71)], (0, 0, 0), g, 14)
    for a in range(4): t = a*math.pi/2 + .785; m.tube([V((math.cos(t)*r, math.sin(t)*r, z)) for r, z in ((.18, 2.92), (.275, 3.04), (.300, 3.17), (.275, 3.30), (.20, 3.38))], .012, l, 6)
@prop
def hd_lamp_fair(m):
    b, l = 'metal_painted__33456f', 'metal_painted__6070a8'
    m.box((-.27, -.27, 0), (.27, .27, .12), b, .02); m.box((-.23, -.23, .12), (.23, .23, 1.10), b, .03)
    for a in range(4): M = around(90*a); m.box((-.13, -.245, .30), (.13, -.22, .92), l, .01, M=M)
    m.lathe([(.32, 1.10), (.30, 1.20), (.13, 1.42), (.10, 1.5)], (0, 0, 0), l, 4, start=45, smooth=False); m.cyl((0, 0, 1.4), (0, 0, 3.45), .085, b, 12); m.box((-.16, -.16, 3.42), (.16, .16, 3.72), b, .03); m.box((-.12, -.17, 3.48), (.12, .17, 3.66), l, .01)
    m.cyl((-1.5, 0, 3.6), (1.5, 0, 3.6), .045, b, 10); [m.ball((s*1.5, 0, 3.6), .07, l, n=2) for s in (-1, 1)]; lantern(m, 0, 0, 3.74, 1.28, b)
@prop
def hd_lamp_quay(m):
    b, l = 'metal_painted__4a78a8', 'metal_painted__9ab8dc'; m.box((-.44, -.44, 0), (.44, .44, .08), b, .02); m.lathe([(.40, .08), (.26, .30), (.22, .36)], (0, 0, 0), l, 4, start=45, smooth=False); m.box((-.19, -.19, .3), (.19, .19, 1.45), b, .03)
    for a in range(4): m.box((-.09, -.21, .5), (.09, -.18, 1.3), l, .01, M=around(90*a))
    m.cyl((0, 0, 1.45), (0, 0, 2.7), .10, b, 12); m.ball((0, 0, 2.82), .17, l); m.cyl((-1.33, 0, 2.86), (1.33, 0, 2.86), .05, 'metal_painted__c0484c', 10); m.lathe([(.10, 2.95), (.14, 3.2), (.05, 3.35)], (0, 0, 0), b, 10)
    for s in (-1, 1): m.prism([(0, 3.18), (s*.30, 3.32), (s*.55, 3.62), (s*.20, 3.44), (0, 3.40)], -.05, .05, 'metal_painted__c0484c', .015)
    m.lathe([(.05, 3.3), (.16, 3.52), (.13, 4.1), (0, 4.6)], (0, 0, 0), 'window__b8d8f8', 4, start=45, smooth=False)
@prop
def hd_lamp_red(m):
    b, l = 'metal_painted__87384f', 'metal_painted__b0587a'; m.lathe([(.22, 0), (.22, .08), (.19, .12), (.19, .5), (.21, .54), (.21, .62), (.18, .66), (.18, 1.15), (.20, 1.2), (.10, 1.3), (.09, 1.4)], (0, 0, 0), b, 8, smooth=False); m.cyl((0, 0, 1.3), (0, 0, 3.5), .085, b, 10); m.lathe([(.14, 2.6), (.15, 2.7), (.15, 3.3), (.11, 3.4), (.15, 3.5), (.13, 3.66), (0, 3.73)], (0, 0, 0), l, 8, smooth=False)
    for s in (-1, 1): m.tube([V((0, 0, 2.05)), V((s*.35, 0, 2.12)), V((s*.6, 0, 2.3)), V((s*.6, 0, 2.5))], .045, b, 8); m.lathe([(.05, 2.48), (.2, 2.55), (.2, 2.62), (.13, 2.66)], (s*.6, 0, 0), b, 8, smooth=False); m.lathe([(.12, 2.66), (.17, 3.08)], (s*.6, 0, 0), 'window__fff0a0', 8, smooth=False); m.lathe([(.23, 3.08), (.24, 3.14), (.19, 3.30), (.08, 3.36), (0, 3.38)], (s*.6, 0, 0), l, 8, smooth=False)
@prop
def hd_lamp_globe(m):
    b = 'metal_painted__585f86'; post(m, 2.95, b, 'metal_painted__8088a8', .06, .25, 8); m.cyl((0, 0, 2.85), (0, 0, 3.1), .10, b, 10); m.cyl((0, 0, 2.95), (0, .22, 2.95), .05, b, 8); m.ball((0, .47, 2.9), .27, 'window__fff0c0', n=3)
@prop
def hd_lamp_road(m):
    b = 'metal_painted__b3c4cb'; m.lathe([(.15, 0), (.15, .06), (.09, .12), (.075, 1.2), (.06, 3.0)], (0, 0, 0), b, 12); m.tube([V((0, 0, 2.9)), V((0, .06, 3.15)), V((0, .3, 3.27)), V((0, .8, 3.3))], .05, b, 8); m.box((-.17, .7, 3.22), (.17, 1.4, 3.37), b, .05); m.box((-.12, .78, 3.195), (.12, 1.32, 3.23), 'window__fff6dc', .01)
@prop
def hd_lamp_city(m):
    b, l = 'metal_painted__24425a', 'metal_painted__3a6078'; m.box((-.36, -.36, 0), (.36, .36, .14), b, .03); m.lathe([(.36, .14), (.31, .2), (.27, 1.2), (.30, 1.25), (.26, 1.45), (.11, 1.6), (.09, 1.7)], (0, 0, 0), b, 4, start=45, smooth=False); m.lathe([(.13, 1.55), (.09, 3.6), (.07, 3.9)], (0, 0, 0), b, 10); [m.box((-.12, -.25, .4), (.12, -.2, 1.05), l, .01, M=around(90*a)) for a in range(4)]
    m.tube([V((0, 0, 3.6)), V((0, 1.2, 3.95)), V((0, 2.7, 4.2))], .05, b, 8); m.box((-.2, 2.5, 4.12), (.2, 3.4, 4.36), b, .06); m.box((-.14, 2.6, 4.09), (.14, 3.3, 4.14), 'window__fff6dc', .01)
def bench(m, L, wood, iron, deep=.62, seat=.42, high=.81, arms=False):
    """Slats on two cast sides; the back is to the north."""
    y0, y1 = -deep/2, deep/2
    for i in range(4): y = y0 + .04 + i*(deep - .16)/4; m.box((-L/2, y, seat - .045), (L/2, y + (deep - .16)/4 - .02, seat), wood, .012)
    for i in range(3): z = seat + .10 + i*(high - seat - .10)/3; k = .10*i/3; m.box((-L/2, y1 - .10 + k*.8, z), (L/2, y1 - .06 + k*.8, z + (high - seat - .10)/3 - .025), wood, .012)
    for x in (-L/2 + .10, L/2 - .10):
        m.prism([(y0, 0), (y0 + .08, 0), (y0 + .10, seat - .10), (y1 - .14, seat - .10), (y1 - .10, 0), (y1, 0), (y1 - .02, seat), (y1 + .03, high), (y1 - .03, high), (y1 - .09, seat - .045), (y0, seat - .045)], x - .035, x + .035, iron, .012, axis='x')
        if arms: m.box((x - .04, y0, seat + .22), (x + .04, y1, seat + .27), iron, .015); m.box((x - .035, y0, seat - .05), (x + .035, y0 + .06, seat + .24), iron, .012)
@prop
def hd_bench(m): bench(m, 1.5, 'planks__e0d0a8', 'metal_painted__4a98ac')
@prop
def hd_bench_wood(m): bench(m, 1.5, 'planks__d8c8a4', 'planks__7a6a54')
@prop
def hd_bench_city(m): bench(m, 2.5, 'planks__c88a3c', 'metal_painted__34343a', .84, .52, 1.2, True)
@prop
def hd_bench_blue(m): bench(m, 1.5, 'planks__2a6088', 'planks__d09038', arms=True)
@prop
def hd_post(m):
    r, d = 'metal_painted__c85c48', 'metal_painted__983c34'; m.box((-.09, -.09, 0), (.09, .09, .85), r, .02); m.box((-.14, -.14, 0), (.14, .14, .06), d, .015); n = 9; arch = [(-.26, .80), (.26, .80), (.26, 1.28)] + [(math.cos(t)*.26, 1.28 + math.sin(t)*.26) for t in (math.pi*i/n for i in range(1, n))] + [(-.26, 1.28)]
    m.prism(arch, -.32, .32, r, .025); m.prism([(x*.82, 1.17 + (z - 1.17)*.84) for x, z in arch], -.345, -.30, 'metal_painted__d87460', .012); m.box((-.15, -.36, 1.22), (.15, -.335, 1.28), 'flat__4a1c1c', .004); m.box((-.18, -.375, 1.29), (.18, -.33, 1.325), d, .008); m.box((-.29, -.35, .78), (.29, .35, .83), d, .015); m.box((-.06, -.36, .95), (.06, -.335, 1.01), 'metal_painted__e8c860', .006)
@prop
def hd_vending(m):
    b, d = 'metal_painted__8cc4e8', 'metal_painted__6098c0'; m.box((-.75, -.22, .06), (.75, .25, 2.31), b, .05); m.box((-.70, -.18, 0), (.70, .22, .08), 'metal_painted__4a5a68', .01); r = random.Random(4)
    for z0, z1 in ((1.58, 2.16), (.92, 1.42)):
        w = 1.02 if z0 > 1 else .90; m.box((-.66, -.255, z0 - .04), (-.66 + w + .08, -.20, z1 + .04), d, .015); m.box((-.62, -.262, z0), (-.62 + w, -.25, z1), 'window__e8f8ff', 0)
        for i in range(6): x = -.62 + w*(i + .5)/6; m.cyl((x, -.285, z0 + .03), (x, -.285, z0 + .32), .055, 'flat__' + ('4fb0c8', 'e8f0e8', '5cb87c', 'd88468', '4a80c8', 'f0d070')[(i + r.randrange(3)) % 6], 8, .01)
    m.box((-.62, -.265, .28), (.05, -.21, .56), 'flat__4a4a50', .012); m.box((-.58, -.285, .50), (.01, -.255, .56), d, .01); m.box((.30, -.262, .86), (.52, -.21, 1.10), 'flat__50555c', .01); m.box((.36, -.265, .42), (.52, -.21, .60), 'flat__50555c', .01); m.box((.56, -.262, 1.5), (.66, -.21, 1.62), 'window__a0f0c0', .008)
@prop
def hd_bin(m):
    g, l = 'metal_painted__4a4a50', 'metal_painted__8c8c94'; m.lathe([(.33, 0), (.36, .05), (.42, .80)], (0, 0, 0), g, 16); m.lathe([(.43, .78), (.46, .82), (.46, .94), (.41, 1.0), (.33, 1.0), (.33, .86), (0, .84)], (0, 0, 0), l, 16)
    for s in (-1, 1):
        for i in range(10): a = i*2*math.pi/10; m.tube([V((math.cos(a + s*t*.63)*(.355 + .065*t + .006), math.sin(a + s*t*.63)*(.355 + .065*t + .006), .06 + .72*t)) for t in (0, .25, .5, .75, 1)], .011, l, 5)
@prop
def hd_dustbin(m):
    g, d = 'metal_painted__14806a', 'metal_painted__0c5a4c'; m.prism([(-.46, .12), (.46, .12), (.55, 1.05), (-.55, 1.05)], -.52, .52, g, .03); m.box((-.60, -.60, 1.03), (.60, .60, 1.13), g, .035); m.box((-.46, -.46, 1.12), (.46, .46, 1.22), g, .05); m.box((-.30, -.30, 1.20), (.30, .30, 1.26), 'metal_painted__1f9a80', .03)
    for x in (-.25, 0, .25): m.box((x - .03, -.545, .2), (x + .03, -.50, .95), d, .012)
    for x in (-.45, .45): m.cyl((x - .06, .45, .13), (x + .06, .45, .13), .13, 'flat__2a2a30', 12)
@prop
def hd_skip(m):
    b, d = 'metal_painted__2484c0', 'metal_painted__17608c'; m.prism([(-.70, .18), (.62, .18), (.82, 1.10), (-.82, 1.10)], -1.5, 1.5, b, .03, axis='x', M=None); m.prism([(-.86, 1.08), (.86, 1.08), (.86, 1.20), (.30, 1.58), (-.86, 1.34)], -1.56, 1.56, b, .04, axis='x')
    for i in range(7): x = -1.32 + i*.44; m.box((x - .05, -.80, .28), (x + .05, -.70, 1.02), d, .015); m.prism([(-.80, 1.36), (.30, 1.59), (.30, 1.63), (-.80, 1.40)], x - .07, x + .07, 'metal_painted__3c9cd4', .012, axis='x')
    for x in (-1.2, 1.2):
        for y in (-.5, .45): m.cyl((x - .05, y, .10), (x + .05, y, .10), .10, 'flat__26262c', 10)
@prop
def hd_cart(m):
    w, d = 'planks__a88a50', 'planks__7a5c30'; m.box((-.75, -.55, .55), (.65, .55, .62), w, .012)
    for y in (-.55, .50):
        for z in (.64, .82, 1.00): m.box((-.8 - (z - .6)*.25, y, z), (.68 + (z - .6)*.2, y + .05, z + .16), w, .012)
        for x in (-.7, -.05, .6): m.box((x - .04, y - .03, .5), (x + .04, y + .08, 1.18), d, .012)
        m.cyl((.3, y + .025, .5), (1.4, y + .025, .62), .045, d, 8)
    for x in (-.80, .68):
        for z in (.64, .82, 1.00): m.box((x, -.52, z), (x + .05, .52, z + .16), w, .012)
    for y in (-.70, .70):
        ring = [V((-.35 + math.cos(t)*.40, y, .42 + math.sin(t)*.40)) for t in (2*math.pi*i/20 for i in range(21))]; m.tube(ring, .05, d, 6); m.cyl((-.35, y - .07, .42), (-.35, y + .07, .42), .09, d, 10)
        for i in range(6): t = i*math.pi/3; m.cyl((-.35, y, .42), (-.35 + math.cos(t)*.38, y, .42 + math.sin(t)*.38), .028, w, 6, 0)
    m.cyl((-.35, -.7, .42), (-.35, .7, .42), .04, d, 8)
@prop
def hd_hay(m):
    r = random.Random(3); m.lathe([(.80, -.04), (.78, .10), (.62, .42), (.42, .72), (.18, .90), (0, .94)], (0, 0, 0), 'flat__c89a48', 14, shade=.15); bm = bmesh.new(); uv = bm.loops.layers.uv.new('u'); bent = {}
    for i in range(240): t = (i + .5)/240; a = i*2.39996; R = .80*math.sqrt(t); z = .92*(1 - (R/.80)**1.7) + .04; out = V((math.cos(a), math.sin(a), 0)); blade(bm, uv, out*R*.9 + Z*z, a + r.uniform(-.5, .5), r.uniform(-.02, .10), .05, r.uniform(.18, .32), r.uniform(.1, .8), bent, 2)
    leaves(m, bm, bent, hexes('b08038', 'd0a450', 'ecc870'), 2, mat='flat__ffffff')
@prop
def hd_barrier(m):
    y, d = 'metal_painted__f0b020', 'metal_painted__7a5008'
    for i in range(6): m.box((-.69 + i*.23, -.05, .28), (-.46 + i*.23, .05, .50), 'flat__26262a' if i % 2 else y, .008)
    for x in (-.55, .55): [m.cyl((x, s*.29, 0), (x, s*.03, .36), .03, d, 8) for s in (-1, 1)]; m.box((x - .025, -.2, .10), (x + .025, .2, .14), d, .008)
@prop
def hd_quay_rail(m):
    m.box((-1.24, -.15, 0), (1.24, .15, .08), 'plaster__c8c8cc', .02); m.cyl((-1.05, 0, .46), (1.05, 0, .46), .13, 'metal_painted__b8c8dc', 14, .04)
    for x in (-1.0, -.35, .35, 1.0): m.box((x - .07, -.12, .06), (x + .07, .12, .36), 'metal_painted__90a4c0', .02)
    for s in (-1, 1): m.ball((s*1.05, 0, .46), .15, 'metal_painted__90a4c0', n=2)
@prop
def hd_pot(m):
    m.lathe([(.60, 0), (.64, .06), (.62, .12), (.78, .50), (.86, .56), (.90, .62), (.88, .70), (.78, .72), (.76, .62), (0, .60)], (0, 0, 0), 'plaster__c8bca4', 18); m.lathe([(.76, .61), (0, .64)], (0, 0, 0), 'flat__4a3420', 14); r = random.Random(2); bm = bmesh.new(); uv = bm.loops.layers.uv.new('u'); bent = {}
    for i in range(6): a = i*1.047; crown(bm, uv, bent, V((math.cos(a)*.42, math.sin(a)*.42, .80)), .30, r, .25, .4)
    crown(bm, uv, bent, V((0, 0, .92)), .36, r, .4, .6); leaves(m, bm, bent, OLIVE, 1.4, .6); m.ball((0, 0, .72), .45, 'flat__203a0c', scale=(1, 1, .5), n=2)
@prop
def hd_veg(m):
    """A young vegetable: broad light leaves in a cross, close to the earth."""
    r = random.Random(1); bm = bmesh.new(); uv = bm.loops.layers.uv.new('u'); bent = {}
    for i in range(9): a = i*2.4; blade(bm, uv, V((math.cos(a)*.03, math.sin(a)*.03, 0)), a, .24 if i > 4 else .17, .26, .34 if i < 5 else .15, .3 + .05*i, bent)
    leaves(m, bm, bent, hexes('74a828', 'a4d038', 'c8ec58', 'e0f880'), .4); m.ball((0, 0, -.05), .20, 'flat__8a6038', scale=(1.2, 1, .45), n=2)
@prop
def hd_cabbage(m):
    r = random.Random(1); bm = bmesh.new(); uv = bm.loops.layers.uv.new('u'); bent = {}
    for i in range(12): a = i*2.4; k = i/12; blade(bm, uv, V((math.cos(a)*.04, math.sin(a)*.04, 0)), a, .10 + .12*k, .17, .22*(1 - k*.75), .15 + .6*k, bent)
    leaves(m, bm, bent, hexes('3a7a1c', '74a83c', 'b8d898', 'e8f4d8'), .4); m.ball((0, 0, .09), .09, 'flat__dcecc4', n=2)
@prop
def hd_lavender(m):
    r = random.Random(5); bm = bmesh.new(); uv = bm.loops.layers.uv.new('u'); bent = {}
    for i in range(14): a = i*2.4; blade(bm, uv, V((math.cos(a)*.07, math.sin(a)*.07, 0)), a, r.uniform(.45, .7), .05, r.uniform(.1, .25), r.uniform(.2, .6), bent)
    leaves(m, bm, bent, hexes('3f7a4c', '6aa070', '9cc890'), 1)
    for i in range(6):
        a = i*2.4 + 1; d = V((math.cos(a), math.sin(a), 0))*r.uniform(.05, .17); h = r.uniform(.74, 1.02); m.tube([d*.4, d + Z*h], .009, 'flat__5f9a68', 4, sway=lambda p: p.z); n = 6
        for j in range(n): m.ball(d*(1 + .02*j) + Z*(h - .28 + .32*j/n), .052*(1 - .11*j), 'flat__' + ('9060d0', 'a878e0', 'c8a0f0')[j//2], scale=(1, 1, .8), n=1, sway=lambda p: p.z)
@prop
def hd_dish(m):      # a light sunk into the paving
    m.lathe([(.20, 0), (.20, .025), (.15, .03)], (0, 0, 0), 'plaster__a8a49c', 14); m.lathe([(.15, .028), (0, .034)], (0, 0, 0), 'window__fff0c0', 14)

# ---- machines on the roofs of the cities (land_build.py sets them)
@prop
def hd_roof_fan(m):
    g, d = 'metal_painted__b4bac2', 'metal_painted__7c8490'
    for x in (-.55, .45): m.box((x, -.5, 0), (x + .1, .5, .16), d, .015)
    m.box((-.7, -.55, .14), (.7, .55, .82), g, .04)
    for x in (-.35, .35):
        m.lathe([(.30, .80), (.30, .90), (.27, .92), (.25, .86)], (x, 0, 0), d, 18); m.lathe([(0, .85), (.25, .85)], (x, 0, 0), 'flat__3a4048', 18); m.lathe([(0, .93), (.07, .91), (.07, .86)], (x, 0, 0), g, 10)
        for a in range(4): m.box((.05, -.05, .87), (.24, .05, .89), g, .005, M=Matrix.Translation((x, 0, 0)) @ Matrix.Rotation(math.radians(20 + 90*a), 4, 'Z'))
    for i in range(5): m.box((-.6, -.57, .24 + i*.105), (.6, -.54, .30 + i*.105), d, .008)
@prop
def hd_roof_box(m):
    g, d = 'metal_painted__c6cacc', 'metal_painted__868c96'; m.box((-.75, -.5, .1), (.35, .5, 1.0), g, .05); m.box((-.8, -.55, 0), (.4, .55, .1), d, .02); m.box((.3, -.28, .3), (.85, .28, .75), g, .04); m.tube([V((.8, 0, .52)), V((.98, 0, .5)), V((1.05, 0, .36)), V((1.05, 0, 0))], .14, d, 12)
    for i in range(6): m.box((-.64, -.525, .24 + i*.11), (.22, -.49, .30 + i*.11), d, .008)
@prop
def hd_roof_pipe(m):
    g, d = 'metal_painted__aeb4ba', 'metal_painted__747c88'
    for x, y, h, r in ((-.35, .1, 1.0, .13), (.15, -.2, .7, .10), (.5, .25, 1.25, .11)): m.lathe([(r*2, 0), (r*2, .05), (r*1.1, .12), (r, .16), (r, h), (r*.9, h + .04)], (x, y, 0), g, 14); m.lathe([(r*1.2, h + .04), (r*1.9, h + .08), (r*1.8, h + .12), (.02, h + .26)], (x, y, 0), d, 14)
@prop
def hd_roof_tank(m):
    w, d = 'planks__a88560', 'metal_painted__545c6a'
    for x in (-.5, .5):
        for y in (-.5, .5): m.cyl((x, y, 0), (x*.9, y*.9, .8), .05, d, 8)
    for s in (-1, 1): m.cyl((-.5, s*.48, .15), (.48, s*.46, .7), .025, d, 6); m.cyl((s*.48, -.5, .15), (s*.46, .48, .7), .025, d, 6)
    m.box((-.62, -.62, .76), (.62, .62, .86), d, .02); m.lathe([(.66, .86), (.68, 1.0), (.68, 1.9), (.66, 2.0)], (0, 0, 0), w, 20); m.lathe([(.76, 1.98), (.74, 2.03), (.1, 2.42), (0, 2.45)], (0, 0, 0), d, 20)
    for z in (1.05, 1.42, 1.8): m.lathe([(.685, z), (.71, z + .01), (.71, z + .05), (.685, z + .06)], (0, 0, 0), d, 20)
@prop
def hd_roof_house(m):
    w, d = 'plaster__b8b8b8', 'metal_painted__5c6674'; m.box((-1.0, -.8, 0), (1.0, .8, 1.75), w, .04); m.box((-1.1, -.9, 1.75), (1.1, .9, 1.9), 'plaster__d0d0d0', .03); m.box((-.4, -.86, 0), (.4, -.78, 1.5), d, .02); m.box((-.32, -.88, .05), (.32, -.84, 1.42), 'metal_painted__7c8898', .015); m.ball((.24, -.9, .72), .035, 'metal_painted__d8d8d8', n=2); m.box((-.55, -1.05, 1.5), (.55, -.78, 1.57), d, .02)

@prop
def hd_tub(m):
    """A round wooden tub full of leaves and red and yellow flowers."""
    n = 14
    for i in range(n): m.box((-.095, -.47, 0), (.095, -.42, .46), 'planks__a88a5c' if i % 2 else 'planks__987a4e', .012, M=around(360*i/n))
    for z in (.08, .34): m.lathe([(.475, z), (.50, z + .01), (.50, z + .05), (.475, z + .06)], (0, 0, 0), 'metal_painted__54442c', 28)
    m.lathe([(.44, .02), (.44, .38), (0, .40)], (0, 0, 0), 'flat__4a3a2e', 18); r = random.Random(5)
    for i in range(26): a = i*2.4; q = .42*math.sqrt((i + .5)/26); m.ball((math.cos(a)*q, math.sin(a)*q, .50 + .16*(1 - q/.42)), r.uniform(.10, .14), 'leaf_flat__' + ('5a9a30', '6cae38', '86c048')[i % 3], scale=(1, 1, .75), n=1, rough=.25, seed=i, sway=lambda p: max(0, p.z - .4)*.4)
    for i in range(13):
        a = i*2.4 + .7; q = .38*math.sqrt((i + .5)/13); p = V((math.cos(a)*q, math.sin(a)*q, .66 + .12*(1 - q/.38))); c = ('f06050', 'f8d840')[i % 3 == 2]
        for k in range(5): t = k*1.2566; m.ball(p + V((math.cos(t)*.038, math.sin(t)*.038, 0)), .032, 'flat__' + c, scale=(1, 1, .5), n=1)
        m.ball(p + Z*.012, .022, 'flat__fce860', n=1)
@prop
def hd_bollard(m): m.lathe([(.27, 0), (.27, .05), (.19, .10), (.17, .40), (.20, .46), (.36, .52), (.40, .60), (.37, .69), (.22, .77), (0, .80)], (0, 0, 0), 'metal_painted__e86450', 18)
@prop
def hd_van(m):
    """A parked delivery van, 3.4 long, front to the south."""
    c, d, g = 'metal_painted__e0c088', 'metal_painted__a88c60', 'window__a8bce0'
    m.prism([(-1.7, .38), (1.68, .38), (1.7, .5), (1.7, 1.85), (1.62, 1.98), (-.75, 1.98), (-.95, 1.9), (-1.32, 1.18), (-1.66, 1.02), (-1.7, .9)], -.82, .82, c, .06, axis='x')
    m.box((-.84, -1.74, .34), (.84, 1.74, .52), d, .03); m.box((-.84, -1.80, .36), (.84, -1.70, .56), 'metal_painted__6c6458', .03); m.box((-.84, 1.70, .36), (.84, 1.80, .56), 'metal_painted__6c6458', .03)
    m.quad([(-.70, -1.345, 1.24), (.70, -1.345, 1.24), (.62, -1.03, 1.82), (-.62, -1.03, 1.82)], g)
    for x in (-1, 1):
        m.box((x*.83 - .01, -.98, 1.18), (x*.83 + .01, -.28, 1.72), g, .008); m.box((x*.83 - .01, -.18, .62), (x*.83 + .01, -.16, 1.8), d, .004); m.box((x*.83 - .01, .02, 1.22), (x*.83 + .01, 1.45, 1.70), 'metal_painted__ecd4a4', .008); m.box((x*.84 - .02, -.42, 1.02), (x*.84 + .02, -.24, 1.07), 'metal_painted__6c6458', .01)
        m.box((x*.92 - .06, -1.12, 1.16), (x*.92 + .06, -1.04, 1.36), 'metal_painted__6c6458', .02); m.box((x*.60 - .14, -1.725, .66), (x*.60 + .14, -1.66, .86), 'window__f4f8ff', .02); m.box((x*.72 - .06, 1.68, .70), (x*.72 + .06, 1.73, .96), 'metal_painted__c03a30', .01); m.box((x*.36 - .28, 1.68, 1.20), (x*.36 + .28, 1.715, 1.72), g, .01)
        for y in (-1.08, 1.08): m.cyl((x*.60, y, .33), (x*.86, y, .33), .33, 'flat__26282c', 20, .05); m.cyl((x*.84, y, .33), (x*.885, y, .33), .19, 'metal_painted__b8bcc0', 14, .02)
    m.box((-.30, -1.735, .64), (.30, -1.67, .86), 'metal_painted__54504c', .01); m.box((-.01, 1.69, .56), (.01, 1.715, 1.86), d, .003); m.box((-.2, 1.70, .60), (.2, 1.72, .70), 'metal_painted__f0f0e8', .005)
    for y in (-.4, .3, 1.0): m.box((-.66, y - .03, 1.97), (.66, y + .03, 2.03), d, .01)
@prop
def hd_crane_tracks(m):
    """A crane's undercarriage, 3.75 long (x)."""
    o, d, k = 'metal_painted__d07830', 'metal_painted__8c4c20', 'metal_painted__463828'; P = [(-1.62, .0), (1.62, .0), (1.80, .10), (1.875, .37), (1.80, .70), (1.62, .87), (-1.62, .87), (-1.80, .70), (-1.875, .37), (-1.80, .10)]
    m.box((-1.45, -.95, .18), (1.45, .95, .92), d, .06); m.lathe([(.95, .86), (.95, 1.0), (.88, 1.06)], (0, 0, 0), k, 28)
    for s in (-1, 1):
        a, b = sorted((s*.88, s*1.62)); m.prism(P, a, b, k, .04)
        for (x0, z0), (x1, z1) in zip(P, P[1:] + P[:1]):
            L = math.hypot(x1 - x0, z1 - z0); n = max(1, round(L/.2)); w = math.atan2(z1 - z0, x1 - x0)
            for i in range(n): f = (i + .5)/n; m.box((-.075, a - .02, -.05), (.075, b + .02, .02), 'metal_painted__5c4a34', 0, M=Matrix.Translation((x0 + (x1 - x0)*f, 0, z0 + (z1 - z0)*f)) @ Matrix.Rotation(-w, 4, 'Y'))
        for x in (-1.45, -.87, -.29, .29, .87, 1.45): r = .33 if abs(x) > 1.4 else .22; m.cyl((x, s*1.55, .42 if abs(x) > 1.4 else .26), (x, s*1.655, .42 if abs(x) > 1.4 else .26), r, o, 18, .03); m.cyl((x, s*1.64, .42 if abs(x) > 1.4 else .26), (x, s*1.69, .42 if abs(x) > 1.4 else .26), r*.4, d, 12, .01)
        m.box((-1.0, min(s*1.56, s*1.66), .55), (1.0, max(s*1.56, s*1.66), .72), o, .03)
@prop
def hd_crane(m):
    """The crane's turning part: cab, engine, frame and the long lattice arm to +x, tip at 8.7 / 6.2; stands on hd_crane_tracks."""
    o, l, d, k = 'metal_painted__cc742e', 'metal_painted__e49450', 'metal_painted__8c4c20', 'metal_painted__3c3830'; g = 'window__a8c4d0'
    m.box((-2.42, -.55, 1.0), (.82, 1.42, 1.20), d, .04); m.box((-2.42, -.52, 1.18), (-1.0, 1.40, 1.96), o, .10); m.box((-1.0, -.94, 1.18), (.80, -.20, 1.94), o, .08)
    for i in range(5): m.box((-.75 + i*.26, -.965, 1.38), (-.62 + i*.26, -.92, 1.76), d, .012)
    m.box((-2.62, -.40, 1.10), (-2.36, 1.28, 1.86), k, .08); m.cyl((-.3, -.55, 1.9), (-.3, -.55, 2.45), .07, k, 12, .02)
    m.prism([(-.90, 1.18), (.80, 1.18), (.82, 1.98), (.10, 2.78), (-.90, 2.78)], .98, 1.80, o, .06)
    for y in (.965, 1.815): m.prism([(-.62, 2.02), (.56, 2.02), (.02, 2.62), (-.62, 2.62)], y - .012, y + .012, g, .008)
    m.quad([(.845, 1.08, 2.0), (.845, 1.70, 2.0), (.165, 1.70, 2.76), (.165, 1.08, 2.76)], g); m.box((-.95, .94, 2.76), (.14, 1.84, 2.84), d, .03); m.box((.80, 1.08, 1.30), (.835, 1.70, 1.85), l, .02)
    for y in (-.12, 1.0):      # the frame that holds the stay
        m.tube([V((-2.1, y, 1.9)), V((-1.62, y, 3.2))], .075, d, 8); m.tube([V((-1.2, y, 1.9)), V((-1.62, y, 3.2))], .06, d, 8)
    m.tube([V((-1.62, -.2, 3.2)), V((-1.62, 1.08, 3.2))], .09, k, 10); m.cyl((-1.55, .1, 2.1), (-1.55, .78, 2.1), .26, k, 18, .03)
    S = [(-.80, .56, 1.30, 1.78), (4.0, .56, 2.92, 4.28), (8.70, .32, 6.02, 6.48)]; ax = .442; C = lambda i, y, t: V((S[i][0] + (.32 if i == 1 and t == 0 else -.38 if i == 1 else .1 if t == 0 and i == 2 else 0), ax + y*S[i][1], S[i][2 + t]))      # the arm's four long bars, thickest in the middle
    for y in (-1, 1):
        for t in (0, 1): m.tube([C(0, y, t), C(1, y, t), C(2, y, t)], .065, o, 8)
    for a, b, n in ((0, 1, 6), (1, 2, 6)):
        R = [[C(a, y, t).lerp(C(b, y, t), i/n) for y, t in ((-1, 0), (1, 0), (1, 1), (-1, 1))] for i in range(n + 1)]
        for i, q in enumerate(R):
            for j in range(4):
                if i or a == 0: m.tube([q[j], q[(j+1) % 4]], .04, d, 6)
                if i < n: m.tube([q[j], R[i+1][(j+1) % 4]] if i % 2 else [q[(j+1) % 4], R[i+1][j]], .032, l, 6)
    m.box((8.55, .10, 5.95), (8.92, .78, 6.55), d, .05); m.cyl((8.72, .06, 6.55), (8.72, .82, 6.55), .13, k, 16, .02)
    for y in (.30, .58): m.tube([V((-1.62, y, 3.24)), V((8.6, .442 + (y - .442)*.6, 6.56))], .025, 'flat__3a2c20', 6)
@prop
def hd_drum(m):
    m.lathe([(.27, 0), (.30, .02), (.30, .06), (.28, .08), (.28, .27), (.30, .29), (.30, .32), (.28, .34), (.28, .54), (.30, .56), (.30, .59), (.28, .61), (.28, .80), (.30, .82), (.30, .87), (.27, .87), (.26, .84), (0, .84)], (0, 0, 0), 'metal_painted__30588c', 24); m.lathe([(.26, .845), (0, .846)], (0, 0, 0), 'metal_painted__c87c34', 24); m.cyl((.14, 0, .84), (.14, 0, .875), .05, 'metal_painted__8c4c20', 12, .01)
@prop
def hd_toll_bar(m):
    """A toll's barrier: two blue cheeks and a striped arm to +y."""
    b, l, k = 'metal_painted__1c6494', 'metal_painted__2ca0dc', 'metal_painted__5c6470'
    for s in (-1, 1): m.prism([(s*.19, 0), (s*.50, 0), (s*.37, 1.42), (s*.19, 1.42)][::s], -.5, .5, b, .035); m.box((min(s*.18, s*.40), -.52, 1.40), (max(s*.18, s*.40), .52, 1.50), l, .03)
    m.box((-.5, -.54, 0), (.5, .54, .10), k, .03); m.box((-.2, -.5, .08), (.2, .5, .42), b, .02); m.cyl((-.24, 0, 1.08), (.24, 0, 1.08), .13, k, 16, .02); m.box((-.155, -.62, .95), (.155, .55, 1.25), k, .04)
    for i in range(6): m.box((-.13, .5 + i*.4, .97), (.13, .9 + i*.4, 1.23), 'metal_painted__f4f4f4' if i % 2 else l, .012)
    m.box((-.135, 2.9, .965), (.135, 2.96, 1.235), 'metal_painted__d83838', .015)
@prop
def hd_toll_post(m):
    """The toll's machine, face to the south."""
    b, l, k = 'metal_painted__1c6494', 'metal_painted__2ca0dc', 'metal_painted__243c50'
    m.box((-.28, -.28, 0), (.28, .28, .5), b, .03); m.prism([(-.28, .5), (.28, .5), (.14, .78), (-.14, .78)], -.2, .2, l, .02); m.box((-.13, -.13, .7), (.13, .13, 1.7), b, .02); m.prism([(-.26, 1.6), (.26, 1.6), (.26, 2.62), (-.13, 2.62)], -.38, .38, b, .04, axis='x')
    T = Matrix.Translation((0, -.195, 2.11)) @ Matrix.Rotation(math.radians(-7.3), 4, 'X'); f = lambda a, c, mat, h=.02: m.box((a[0], -h, a[1]), (c[0], .02, c[1]), mat, .008, M=T)
    f((-.30, -.08), (.30, .42), k); f((-.25, -.03), (.25, .37), 'window__9cb8b0', .028); f((-.16, .14), (-.02, .28), 'window__b8f0b8', .034)
    for x, c in ((-.22, 'a0b8a0'), (-.12, 'e8f0e8'), (-.02, '28b048'), (.12, 'd82c34')): f((x, -.34), (x + (.08 if c != 'd82c34' else .15), -.18), 'metal_painted__' + c, .035)
@prop
def hd_smoke(m):
    """Puffs for a chimney's mouth. They all lie round the origin, each a little larger (Unreal joins corners that lie in one place); the material (M_HD_Smoke) sends each on its way, its turn is in the alpha."""
    for i in range(18): m.ball((0, 0, 0), .5 + .02*i, 'smoke__c9ced8', n=2, sway=lambda q, a=(i + .5)/18: a)
    for p in ((-10, 1, 4), (1, -1, 0)): m.box(p, [c + .01 for c in p], 'smoke__c9ced8', 0, sway=lambda q: 0)      # as far as they go, so that the picture's edge does not cut them
if __name__ == '__main__':
    want = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    for n, f in ALL.items():
        if not want or n in want: clear(); m = Model(n); f(m); m.save(floor=0)
