"""Rules for the Gear Station (gs_*), the tournament hall (in79*), the stadium's halls (out50_*) and Join Avenue (ja_*).
Their panels, tiles and frames are plates by the measure of the old pictures (land_relief's `anything`); made by hand are the crowd, the stairs, the lamps, plants and water."""
from land_caves import *

def people(way, hat=None):
    """The crowd's little pictures become little people: round head, hair, shirt, legs, in the picture's own colours. way: 1 seen from the front, -1 from behind, 0 from the side."""
    def rule(land, slot, F):
        a = pixels(slot)[::-1]; H, W = a.shape[:2]; N = 1 if hat else 4; m = land.m; r = land.r
        def tone_(i, j, y0, y1, x0=.36, x1=.64):
            c = a[int((j + y0)*H/N):max(int((j + y1)*H/N), int((j + y0)*H/N) + 1), int((i + x0)*W/N):int((i + x1)*W/N)].reshape(-1, 4); c = c[c[:, 3] > 110][:, :3]; c = c[c.sum(1) > 120] if (c.sum(1) > 120).any() else c; return '%02x%02x%02x' % tuple(int(v) for v in np.median(c, 0)) if len(c) else '6a6a72'
        seen = {}
        for f in F:
            u = [q[0]*N for q in f.uv]; v = [q[1]*N for q in f.uv]
            for i in range(math.floor(min(u) + .3), math.ceil(max(u) - .3)):
                for j in range(math.floor(min(v) + .3), math.ceil(max(v) - .3)):
                    foot, top = f.at((i + .5)/N, j/N), f.at((i + .5)/N, (j + 1)/N); s = (f.at((i + 1)/N, j/N) - f.at(i/N, j/N)).length*.94
                    if s < .3: continue
                    n = f.n; n = V((n.x, n.y, 0)).normalized(); turn = math.degrees(math.atan2(n.y, n.x)) + 90 + (0 if way > 0 else 180 if way < 0 else -90) + r.uniform(-12, 12); k = (i % N, N - 1 - j % N)
                    if k not in seen: seen[k] = (tone_(*k, .12, .25), tone_(*k, .60, .72), tone_(*k, .80, .90))
                    hair, shirt, legs = ('flat__' + c for c in seen[k]); skin = 'flat__e2b48e'; o = rp.On(m, Matrix.Translation((foot.x, foot.y, foot.z)) @ Matrix.Rotation(math.radians(turn), 4, 'Z') @ Matrix.Scale(s*r.uniform(.94, 1.04), 4))
                    for q in (-1, 1): o.cyl((q*.07, 0, .02), (q*.07, 0, .26), .055, legs, 6, 0); o.cyl((q*.16, 0, .46), (q*.21, -.05, .27), .04, shirt, 6, 0)
                    o.lathe([(.13, .22), (.145, .34), (.10, .49), (0, .50)], (0, 0, 0), shirt, 8); o.ball((0, -.01, .62), .165, skin, (1, .95, .92), n=2, rough=0); o.ball((0, .035, .665), .18, hair, (1.02, .95, .92), n=2, rough=.10, seed=k[0]*4 + k[1])
                    if hat: o.lathe([(.20, .70), (.215, .74), (.20, .83), (0, .85)], (0, 0, 0), 'flat__' + hat, 14); o.box((-.12, -.27, .715), (.12, -.14, .735), 'flat__24262c', .008)
    return rule
def arena(rule=anything):
    """What lay in the dark behind the stands stays dark."""
    def r(land, slot, F):
        full = max(max(c[:3]) for f in F for c in f.c) or 1; night = [f for f in F if sum(max(c[:3]) for c in f.c)/len(f.c) < .30*full]
        if night: land.faces(night, 'flat__1c1f26')
        rest = [f for f in F if f not in night]
        if rest: rule(land, slot, rest)
    return r
def lamp(c): return lambda land, slot, F: land.faces(F, 'lamp__' + c)
def leaves(land, slot, F):
    """Beds of the arcade: low round bushes with flowers where the picture stood."""
    for g, lo, hi in groups(F, .1):
        w, d = hi.x - lo.x, hi.y - lo.y; r = land.r; n = min(60, max(2, round(max(w, .5)*max(d, .5)*2.4))); h = min(.75, max(.3, hi.z - lo.z))
        for i in range(n):
            x, y = r.uniform(lo.x + .1, hi.x - .1) if w > .3 else (lo.x + hi.x)/2, r.uniform(lo.y + .1, hi.y - .1) if d > .3 else (lo.y + hi.y)/2; q = r.uniform(.2, .32); land.m.ball((x, y, lo.z + h*r.uniform(.35, .7)), q, 'flat__' + r.choice(('4f8a48', '5f9c50', '457a42', '78a858')), (1, 1, .85), n=2, rough=.3, seed=i)
            if i % 3 == 0: land.m.ball((x, y - .1, lo.z + h*.7 + q*.6), .06, 'flat__c8503c', (1, 1, .7), n=1, rough=0)

RULES = [
    (r'in79_fan1', people(1)), (r'in79_fan2', people(-1)), (r'in79_fan3', people(0)), (r'in79pol', people(0, '3a3e48')), (r'in79light0[23]', drop), (r'in79light01', anything), (r'in79tv_anim[12]', drop),
    (r'in79yuka0[12]|in79kabe01|in79saku01|in79tou01|in79ring0[12]|in79tv01|in79ami01|in79_e', arena()), (r'in79kaidan01', arena()),
    (r'gs_slope_b', steps('metal_painted__c87820', 'metal_painted__e0a040')), (r'gs_colum_a|gs_colum_d', lambda l, s, F: relief(l, s, F, depth=.05)), (r'gs_\w+|bs_slope_b', anything),
    (r'out50_line0[12]', drop), (r'out50_step01', steps('metal_painted', 'metal_painted__c4c8c8')), (r'out50_yuka07', lambda l, s, F: relief(l, s, F, depth=.014, merge=9, calm=.3, thick=.03)), (r'out50_seat02', solid('metal_painted__7c8488', 0)), (r'out50_siba01', lambda l, s, F: relief(l, s, F, depth=.01, merge=7, calm=.5, thick=.02)), (r'step', steps('metal_painted')), (r'out50_\w+', anything),
    (r'ja_plant1', leaves), (r'ja_water1|ja_foun1', water_('water')), (r'ja_foun2', drop), (r'ja_\w+', anything)]
