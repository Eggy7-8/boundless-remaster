"""Reads what the first wild battle needs out of the Boundless ROM into extracted/ (never into git). Run data.py first.

    python battle.py ROM

battle/battle.json: Pokemon, moves, the grass of Route 19, types, experience, and the game's own battle messages.
mons/*.png: front and back of the Pokemon that can be met there and of the three starters; the ball."""
import zlib, json, math, random, shutil, struct, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import driftveil
from nds import Rom, blz, lz, pages, text
import numpy as np
from animation import apart, render
from nitro import Textures, U16
import clearing, stages
from PIL import Image

OUT = Path(__file__).parent.parent / 'extracted'
GRASS = 437                     # Route 19, next to Aspertia, which has no tall grass of its own
STARTERS = [495, 498, 501]
DEMO = [506, 509]               # Bianca's lesson: whom they send out and whom they meet, as the game's code makes them (levels 5 and 2)
TEACHER = 1000                  # their back picture's place among the faces, where no trainer class is
BALL = 110                      # a ball lying on the ground, among the people's pictures
rom = Rom(sys.argv[1]); banks = rom.narc('a/0/0/2'); pictures = rom.narc('a/0/0/4')
load = lambda name: json.loads((OUT / 'data' / (name + '.json')).read_text('utf8'))
pokemon, moves, encounters, names = load('pokemon'), load('moves'), load('encounters'), load('names')

sys.path.insert(0, str(OUT.parent / 'notes' / 'gemini' / 'pictures')); import pictures as P; read = P.Pictures(sys.argv[1])     # Gemini found the tables of Boundless's own
def index(species, form): return pokemon[species]['first_form'] + form - 1 if form and pokemon[species]['first_form'] else species      # shortcut: Deerling looks as in spring all year, its other looks have no number of their own; when pictures are kept by form
forms = {index(s, f): first for s, f, first, *_ in struct.iter_unpack('<7H', read.code[P._seg_off(P.ADDR_FORM_TABLE):][:14*P.FORM_COUNT])}
for s, p in enumerate(pokemon):
    if p and p['first_form'] and p['sprite_offset']:
        for f in range(1, p['form_count']): forms.setdefault(index(s, f), (685 + p['sprite_offset'] + f - 1)*20)
def files(i):
    """Where a Pokemon's 20 picture files begin. Boundless's own come after some odd files; its other forms are in a table of its code."""
    if i < 650: return i*20
    if 710 <= i < 1222: return (i + 43)*20 + 5
    if i in forms: return forms[i]
    raise ValueError('no pictures of %d' % i)

PARTS = [(0, 0, 8, 8), (8, 0, 4, 8), (0, 8, 8, 4), (8, 8, 4, 4)]     # a still picture is kept as four pieces: tiles across, down, wide, high
def inks(p):
    at = p.find(b'TTLP') + 24; ink = [tuple(v*255//31 for v in (c & 31, c >> 5 & 31, c >> 10 & 31)) + (255,) for c in struct.unpack_from('<16H', p, at)]; ink[0] = (0, 0, 0, 0); return apart(ink)

def still(i, back):
    first = files(i); d = lz(pictures[first + 9*back]); ink = inks(pictures[first + 18])
    c = d.find(b'RAHC') + 8; assert struct.unpack_from('<HHI', d, c) == (12, 12, 3), i
    tiles = d[c + struct.unpack_from('<I', d, c + 20)[0]:]; im = Image.new('RGBA', (96, 96)); t = 0
    for x, y, w, h in PARTS:
        for n in range(w*h):
            for k in range(64): im.putpixel(((x + n % w)*8 + k % 8, (y + n//w)*8 + k//8), ink[tiles[t*32 + k//2] >> 4*(k & 1) & 15])
            t += 1
    return im

def moving(i, back):
    """[(picture, 60ths of a second)]: the game's own movement. Boundless's added Pokemon keep theirs in a block of its own, B2ST."""
    first = files(i); own = pictures[first + 9*back + 8]; at = own.find(b'B2ST')
    if at < 0:
        out = []; left = 0
        for im, t in render(pictures[first:first + 20], 'back' if back else 'front')[0]:        # a new picture at most every 4 ticks
            if out and left > 0: out[-1][1] += t; left -= t
            else: out.append([im, t]); left = 4 - t
        return out
    b = own[at:]; kind, count, size = struct.unpack_from('<HHI', b, 4); w, h = struct.unpack_from('<HH', own, 4); assert kind in (5, 6) and size == w*h//2, (i, kind, size, w, h)
    steps, table = struct.unpack_from('<I', b, 24)[0], struct.unpack_from('<I', b, 32)[0]; offs = struct.unpack_from('<%dI' % (count + 1), b, 36); ink = inks(pictures[first + 18]); ims = []
    for a, z in zip(offs, offs[1:]):
        d = lz(b[a:z]) if kind == 5 else zlib.decompressobj(-15, zdict=b[offs[0] - size:offs[0]]).decompress(b[a:z]);     # kind 6: against a first picture that lies before them
        assert len(d) == size, i
        im = Image.new('RGBA', (w, h)); im.putdata([ink[v] for c in d for v in (c & 15, c >> 4)]); ims.append(im)
    return [(ims[k], t) for k, t in struct.iter_unpack('<HH', b[table:table + steps*4])]

def patch():
    """The bare earth a Pokemon stands on, drawn here: earth, a dark rim, tufts of grass."""
    luck = random.Random(5); n = 96; im = Image.new('RGBA', (n, n)); lumps = [(luck.uniform(3, 17)//1, luck.uniform(0, 6.3), luck.uniform(.004, .02)) for _ in range(9)]
    for y in range(n):
        for x in range(n):
            u, v = (x + .5)/n*2 - 1, (y + .5)/n*2 - 1; a = math.atan2(v, u); r = math.hypot(u, v) + sum(h*math.sin(k*a + s) for k, s, h in lumps); tuft = .93 + .06*math.sin(a*41)*math.sin(a*17 + 1)
            if r < .55: c = (214, 180, 120)
            elif r < .78: c = (198, 160, 100)
            elif r < .85: c = (158, 118, 70)
            elif r < tuft: c = (74, 128, 50) if r < .9 else (98, 160, 62)
            else: continue
            if luck.random() < .07: c = tuple(k - 16 for k in c)
            im.putpixel((x, y), (*c, 255))
    return im

T = {b: [pages(v) for v in text(banks[b])] for b in (16, 18, 19)}
said = {k: T[19][i] for k, i in dict(appeared=1, go=11, back=26, hits=32, lost=57, grew=60, shake0=61, shake1=62, shake2=63, shake3=64, caught=65, dex=66,
    what=69, failed=71, away=72, stuck=73, exp=42, strong=78, weak=79, critical=81, empty=82,
    challenged=7, sent=14, next=20, defeated=44, lostto=46, out=54, panic=55, paid=56, won=58, picked_up=59, blocked=67, norun=76, noescape=74, selfhit=80, nothing=102, bell=111, water_sport=114, mud_sport=115).items()}
both = {k: T[18][i:i + 3] for k, i in dict(fainted=0, unaffected=210, avoided=213, poisoned=234, burned=255, burn=261, paralyzed=273, numb=276, frozen=288, ice=291, thawed=294,
    asleep=306, sleeping=309, woke=312, flinched=363, recoil=378, learned=688, drained=899, berry=908, restored=387, kept2=204, kept6=207,
    confused=345, confusion=348, snapped=351, already_confused=354, no_confusion=357, identified=369, bind_hurt=372, bind_free=375,
    seeded=607, seed_hurt=610, focus=616, spite=641, drowsy=667, cannot_switch=875, crash=902, snapped_berry=932, ooze=457, endured=514, hung_on=1007, blew_away=782,
    cured_numb=279, cured_burn=264, cured_poison=246).items()}     # the player's, the wild one's, a trainer's
# the PC's and Bianca's own words
box, ball = [pages(v) for v in text(banks[14])], [pages(v) for v in text(banks[23])]
said.update({k: box[i] for k, i in dict(release=2, released=3, byebye=4, full=5, last=6, goon=11, boxfull=12, deposit=38, withdraw=39, move=40).items()})
said.update({k: pages(text(banks[13])[i]) for k, i in dict(do_summary=74, do_release=77, do_withdraw=78, do_deposit=79, do_cancel=80, do_move=81).items()})
said.update({'box%d' % i: pages(text(banks[13])[6 + i]) for i in range(24)})
moved = [pages(v) for v in text(banks[441])]; said.update(to_someone=moved[177], to_amanita=moved[178], demo_tip=ball[0], demo_throw=ball[1])
assert said['box0'] == ['BOX 1'] and said['box23'] == ['BOX 24'] and said['demo_throw'] == ['Bianca used\na Pok\u00e9 Ball!'] and said['last'][0].startswith("That's your last") and said['do_deposit'] == ['DEPOSIT']
# the field, and what Abilities say. sky1 to 4: sun, rain, sand, hail, as Battle.h numbers them
said.update({k: T[19][i] for k, i in dict(sky1=84, sky2=85, sky3=86, sky4=87, clear1=89, clear2=90, clear3=91, clear4=92, no_sky=94, rages=95, crashes=96, one_hit=97, haze=101, ability=103, aroma=112, pain=113, **{'magnitude%d' % n: 100 + n for n in range(4, 11)}).items()})
both.update({k: [T[19][i], T[19][i + 1], T[19][i + 1]] for k, i in dict(reflect=124, no_reflect=126, light_screen=128, no_light_screen=130, safeguard=132, no_safeguard=134, mist=136, no_mist=138, tailwind=140, no_tailwind=142,
    lucky=144, no_lucky=146, spikes=148, no_spikes=150, poison_spikes=152, no_poison_spikes=154, rocks=156, no_rocks=158, nervous=176, aurora=256, no_aurora=258, web=260, no_web=262).items()})      # your team's, the other one's
both.update({k: T[18][i:i + 3] for k, i in dict(no_changes=195, kept=198, kept1=201, untouched=216, badly=237, melted=303, stays_awake=318, nightmare=321, nightmare_hurt=324, in_love=327, loves=333, love_stops=336, normal=342, tired=360, traced=381, sand_hurt=396, hail_hurt=399, hurts=402,
    acquired=405, popped=411, fire_up=427, was_hurt=430, alerted=433, shudders=436, frisked=439, breaks_mold=442, loafs=445, mummy=463, bounced=466, maxed=481, tormented=484, pressure=487, slow=496, fast=499, bursting=502, blazing=505, swapped=508,
    whirlwind=547, harsh_light=550, took_light=553, tucked=556, no_ability=565, ringed=601, ring=604, drum=613, slept=638, rises=658, falls=661, charging=664, swap_all=673, swap_attack=676, swap_defense=679, roots=736, root=739, recharges=848, spiked=851, stoned=854,
    freezing_light=863, freezing_air=866, no_escape=872, type=896, cannot_use=905, cursed=1064, curse=1071, same_type=1089, nimble=1102, power=1159, space=1171, electricity=1180, copied=1047, webbed=1195, trapped_self=1168).items()})
# shields, locks and what comes later
both.update({k: T[18][i:i + 3] for k, i in dict(guarded=517, guards=523, broke=520, feinted=526, braced=511, encored=559, encore_over=562, taunted=568, taunt_bars=571, taunt_over=574, torment=577, torment_bars=580, seals=586, seal_bars=589,
    disabled=592, disable_bars=595, disable_over=598, bond=626, bond_took=629, grudge=632, grudge_took=635, wished=700, embargo=727, embargo_over=730, snatches=751, coat=761, coat_back=764, doll=785, doll_hit=791, doll_gone=794,
    wide_saves=797, quick_saves=800, count=860, unhealed=881, heal_over=884, heal_bars=890, foresaw=1074, doom=1077, took_attack=1080, chop_bars=1162,
    lost_focus=366, rages=532, flew=529, dived=535, burrowed=538, vanished=541, sprang=544, anchors=454, root_holds=742, stores=745, unleashes=748, fled=767, went_back=770, dragged=845, charged=1022, wish_came=697, moonlight=694, sketched=691).items()})
# items, Berries, terrains and rooms, and what the last moves say
both.update({k: T[18][i:i + 3] for k, i in dict(weakened=219, new_look=222, not_stolen=493, exchanged=682, obtained=685, found=733, ate_its=776, flung=779, twisted=857, took=460, harvested=475, pumped=1001, hurries=1025, keen=1028, status_back=1010, burnt=1108, gravity_down=1083, gravity_bars=1086, electric_safe=1186, misty_safe=1189, psychic_safe=1192, belch_bars=1198,
    uproar=703, uproar_woke=706, uproar_keeps=709, uproar_awake=712, uproars=715, calmed=718, stocked=721, unstocked=724, turned_trick=773, power_split=1096, guard_split=1099, hurled=1140, unhurled=1143, straight_down=1128, sky_free=1125, flames=1105, stole_stages=1165, twice_bars=1174, all_out=1183, salted=1201, salt_hurt=1204, syrup=1207).items()})
both.update({'berry%d_%d' % (n, s): T[18][i + 3*s:i + 3*s + 3] for n, i in ((1, 935), (2, 956)) for s in range(1, 8)})
said.update({k: T[19][i] for k, i in dict(untwisted=116, gravity=117, no_gravity=118, turned_into=121, coins=122, wonder=178, no_wonder=179, magic=180, no_magic=181, land1=226, no_land1=227, land2=228, no_land2=229, land3=230, no_land3=231, land4=232, no_land4=233, ions=255).items()})
both.update({k: [T[19][i], T[19][i + 1], T[19][i + 1]] for k, i in dict(wide=160, quick=162).items()}, only=[T[19][100]]*3); said['perish'], said['waggles'] = T[19][119], T[19][120]
both.update({k: T[18][i:i + 3] for k, i in dict(avoids_ally=469, center=670, helps=1044, postponed=1131, kind_offer=1134, switched=1137, sea_hurt=1156).items()})      # two against two
both.update({k: [T[19][i], T[19][i + 1], T[19][i + 1]] for k, i in dict(rainbow=164, no_rainbow=166, fire_sea=168, no_fire_sea=170, swamp=172, no_swamp=174).items()})
said.update({k: T[19][i] for k, i in dict(appeared_two=2, challenged_two=9, go_two=12, sent_two=15, defeated_two=45, lostto_two=51, no_effect=68, joined=187).items()}); said['no_aim'] = pages(text(banks[1])[44]); said.update(what_will=T[19][69], in_battle=pages(text(banks[2])[86]), selected=pages(text(banks[2])[103]))
duos = {k: T[18][i:i + 7] for k, i in dict(waits=1146, aims=651, snatched=754, transforms=644, knocked=1050, stole=1057, received=1111, hurt_by=1031, sky_drop=1118).items()}      # of two that are out: the player's with the player's, a wild one, a trainer's; a wild one's; a trainer's
assert all('The wild' not in v[0][0] and 'the wild {w1}' in ' '.join(v[1][0].split()) and v[3][0].startswith('The wild') and v[5][0].startswith("The foe's") for v in duos.values()), duos
assert all(w in ' '.join(both[k][0][0].split()) for k, w in dict(guarded='protected itself', broke='broke through', feinted='feint', encored='received an encore', taunt_over='wore off', seals='sealed', disabled='was disabled', bond='trying to take its foe', bond_took='took its attacker down', grudge='bear a grudge', wished='wish came true',
    embargo="can't use items", snatches='waits', coat='Magic Coat', coat_back='back', doll='put in a substitute', doll_gone='faded', count='fell to {w1}', heal_bars='Heal Block', took_attack='took the {w1}', chop_bars='Throat Chop', lost_focus='lost its focus', rages='rage is building', flew='flew up', dived='underwater', burrowed='burrowed', vanished='vanished', sprang='sprang', fled='fled from battle', went_back='went back to {w1}', dragged='dragged out', charged='fully charged', only='only {w1}').items())
assert all(w in ' '.join(both[k][0][0].split()) for k, w in dict(badly='badly', in_love='in love', loves='in love', stoned='stones', webbed='sticky web', type='{w1} type', nervous='nervous', recharges='recharge', cursed='curse', space='space power', no_web='disappeared', same_type="match {w1}'s").items())
assert all(w in ' '.join(said[k][0].split()) for k, w in dict(sky1='sunlight', sky2='rain', sky3='sandstorm', sky4='hail', clear4='hail stopped', ability="{w0}'s {w1}").items())
# The binding message is chosen by move number. Messages with two battlers distinguish both sides.
bind = {20: [804, 806, 808], 35: [811, 813, 815], 128: [818, 820, 822], 250: [824, 825, 826],
        83: [827, 828, 829], 463: [830, 831, 832], 328: [833, 834, 835]}
for m, ids in bind.items(): both['bind%d' % m] = [T[18][i] for i in ids]
both['bind0'] = T[18][872:875]
for m, i in ((20, 805), (35, 812), (128, 819)):
    said['bind%d' % m] = T[18][i]
    assert "the foe's" in ' '.join(said['bind%d' % m]).lower()
assert all(w in ' '.join(both['bind%d' % m][0]) for m, w in
           ((20, 'squeezed'), (35, 'wrapped'), (128, 'clamped'), (250, 'vortex'), (83, 'fiery'), (463, 'magma'), (328, 'Sand Tomb'), (0, 'escape')))
assert all(w in ' '.join(both[k][0]) for k, w in dict(confused='became', confusion='confused!', snapped='snapped out', already_confused='already',
    no_confusion="doesn't", identified='was identified', bind_hurt='by {w1}', bind_free='was freed', seeded='was seeded', seed_hurt='sapped',
    focus='tightening', spite='by {w2}', drowsy='grew drowsy', cannot_switch="can't escape", crash='crashed', snapped_berry='snapped', ooze='liquid ooze', endured='endured', hung_on='hung on', blew_away='blew away',
    cured_numb='cured of', cured_burn='burn was healed', cured_poison='cured of').items())
assert said['selfhit'] == ['It hurt itself in its confusion!'] and said['nothing'] == ['But nothing happened!'] and said['noescape'] == ["Can't escape!"]
assert said['bell'] == ['A bell chimed!'] and said['water_sport'] == ["Fire's power was weakened!"] and said['mud_sport'] == ["Electricity's power was weakened!"]
both['hurt'] = next(T[18][i:i + 3] for i, m in enumerate(T[18]) if m and 'hurt' in m[0] and 'poison' in m[0])
stats = {k: [T[18][i + s*3:i + s*3 + 3] for s in range(7)] for k, i in dict(up1=27, up2=48, up3=69, down1=90, down2=111, down3=132, top=153, bottom=174).items()}
used = [T[16][m*3:m*3 + 3] for m in range(len(moves))]

zones = rom.narc('a/0/1/2')[0]; game = json.loads((OUT / 'game' / 'scenes.json').read_text('utf8')); mine = game['scenes']
wild, surf, fishing, dark, shaking, rippling = {}, {}, {}, {}, {}, {}      # by zone: [spring..winter] or [all_year]
for z in map(int, mine):
    number = struct.unpack_from('<H', zones, z*48 + 20)[0] & 0x1FFF; enc = number < len(encounters) and encounters[number]
    keys = ('spring', 'summer', 'autumn', 'winter') if enc and 'spring' in enc else ('all_year',)
    for dst, kind in ((wild, 'grass'), (surf, 'surf'), (fishing, 'fishing'), (dark, 'dark_grass'), (shaking, 'shaking_grass'), (rippling, 'rippling_surf')):
        blocks = [enc[k]['groups'][kind] for k in keys] if enc else []
        if blocks and any(s['species'] for b in blocks for s in b['slots']):
            dst[z] = [dict(rate=g['rate'], slots=[[index(s['species'], s['form']), s['min_level'], s['max_level']] for s in g['slots']]) for g in blocks]
grass = wild[GRASS][0]['slots']
KEEP = ('name', 'type', 'quality', 'category', 'power', 'accuracy', 'pp', 'priority', 'condition', 'chance', 'min_turns', 'max_turns', 'crit_stage', 'flinch', 'drain', 'heal', 'target', 'min_hits', 'max_hits', 'flags', 'effect')
ORDER = ('hp', 'attack', 'defense', 'special_attack', 'special_defense', 'speed')     # as the moves' stat numbers go
name = {i: p['name'] for i, p in enumerate(pokemon) if p}
for i, p in enumerate(pokemon):
    if p and p['name'] and p['first_form']: name.update({p['first_form'] + k: p['name'] for k in range(p['form_count'] - 1) if not name.get(p['first_form'] + k)})
own = {pokemon[s]['first_form'] + k: (s, k + 1) for s, p in enumerate(pokemon) if p and p['name'] and p['first_form'] for k in range(p['form_count'] - 1)}       # whose form a number past the last name is
def into(i, e): s, f = own.get(i, (i, 0)); f = f if e['form'] < 0 else e['form']; return index(e['species'], f if f < pokemon[e['species']]['form_count'] else 0)
data = dict(pokemon=[p and dict(name=name[i], friend=p['friendship'], form=p['first_form'], evolves=[[e['method'], e['param'], into(i, e)] for e in p['evolves']], stats=[p['stats'][k] for k in ORDER], evs=[p['ev_yields'][k] for k in ORDER], types=p['types'], catch=p['catch_rate'], exp=p['base_exp'], growth=p['growth'], weight=p['weight'],
                        gender=p['gender_ratio'], abilities=p['abilities'], held=p['held_items'], learns=[[l['move'], l['level']] for l in p['learns']]) for i, p in enumerate(pokemon)],
            moves=[dict({k: m[k] for k in KEEP}, stats=[[s['stat'], s['stages'], s['chance']] for s in m['stat_changes'] if s['stat']]) for m in moves],
            growth=[list(struct.unpack('<101I', f)) for f in rom.narc('a/0/1/7')], chart=names['chart'], types=names['types'], abilities=names['abilities'], items=names['items'],
            wild=wild, surf=surf, fishing=fishing, dark=dark, shaking=shaking, rippling=rippling, starters=STARTERS, said=said, both=both, stats=stats, used=used)
assert data['pokemon'][25]['weight'] == 60 and data['pokemon'][143]['weight'] == 4600 and all(m['effect'] == 196 for m in (data['moves'][67], data['moves'][447]))
# for the menus. An item: pocket (0 items, 1 medicine, 2 TMs, 3 berries, 4 key), price, HP (255 all, 254 half, 253 a quarter), PP (127 all), PP of every move, what it cures, wakes the fainted
goods = [[struct.unpack_from('<H', r, 8)[0] >> 7 & 15, struct.unpack_from('<H', r)[0]*10, r[29], r[30], r[21] >> 1 & 1, r[16], r[17] & 1, r[2], r[5], r[6], r[7], struct.unpack_from('<H', r, 8)[0] & 31] for r in rom.narc('a/0/2/4')]
lines = lambda bank: [' '.join(' '.join(pages(v)).split()) for v in text(banks[bank])]
places = lines(109)
both.update(duos); assert all(w in ' '.join(both[k][0][0].split()) for k, w in dict(weakened='weakened the damage', not_stolen='cannot be stolen', exchanged='switched items', found='found one', burnt='burnt up', gravity_bars='because of gravity', psychic_safe='Psychic Terrain', belch_bars='eaten a Berry', twice_bars='twice in a row', salt_hurt='Salt Cure', berry1_1="raised {w0}'s Attack", berry2_7='sharply raised', stole='stole', received='received', hurt_by='is hurt by').items()) and 'grass disappeared' in ' '.join(said['no_land2'][0].split())
data.update(goods=goods, itemsaid=lines(63), movesaid=lines(402), abilitysaid=lines(375), natures=names['natures'], places={z: places[zones[int(z)*48 + 26]] for z in mine},
            arenas=[struct.unpack_from('<H', zones, z*48 + 30)[0] & 0x3FF for z in range(len(zones) // 48)])
assert goods[17][:7] == [1, 300, 20, 0, 0, 0, 0] and goods[201][7:] == [36, 16, 10, 80, 11] and goods[18][5] == 2 and goods[28][2:7:4] == [254, 1] and goods[4][0] == 0 and goods[155][:3] == [3, 20, 10] and goods[450][0] == 4 and data['places']['427'] == 'Aspertia City'

# the trainers: class, name, what they are clever at, money, what they do when beaten (1 heal, 2 give a gift), and of each Pokemon: number, level, IV, gender (1, 2: given), ability (1 to 3: given), item, moves. speech: by trainer, what is said when (0 before, 1 beaten, 2 afterwards)
clean = lambda s: s.replace('\u2486\u2487', 'Pok\u00e9mon')
trainers = [t and dict(name='Hugh' if t['name'] == 'Rival' else t['name'], kind=clean(names['classes'][t['trainer_class']]), look=t['trainer_class'], ai=t['ai_flags'], money=t['money'], act=t['heals'] == 1 or (t['reward'] and 2), gift=t['reward'], two=t['style'] == 1,
    team=[[index(m['species'], m['form']), m['level'], m['difficulty']*31//255, m['gender'], m['ability'], m.get('item', 0), *(v for v in m.get('moves', []) if v)] for m in t['party']]) for t in load('trainers')]
speech = {}
for m, (who, when) in zip(text(banks[381]), struct.iter_unpack('<HH', rom.narc('a/0/8/9')[0])): speech.setdefault(who, {}).setdefault(when, pages(m))
# the World Tournament's: Hugh has Trainers of his own, Cheren and Colress come after the last; what each says there is speech 10 to 17. Their Pokemon get IVs of 12, as the tournament's table has it
cup = driftveil.cup(rom)
for i, who in enumerate(cup['foes']):
    mine_said = {1: who['said'][3], **{10 + k: v for k, v in who['said'].items()}}
    for t in range(driftveil.RIVAL, driftveil.RIVAL + 3) if i == 0 else [len(trainers)]: speech.setdefault(t, {}).update(mine_said)
    if i: trainers.append(dict(name=who['name'], kind=clean(names['classes'][who['look']]), look=who['look'], ai=7, money=0, act=0, gift=0, two=False, team=[[index(s, f), driftveil.CUP_LEVEL, 12, 0, 1, item, *m] for s, f, item, m in who['pool']]))
data.update(trainers=trainers, speech=speech, cup=cup['others'])
assert trainers[175]['two'] and not trainers[180]['two'] and all(w in ' '.join(said[k][0].split()) for k, w in dict(appeared_two='and {w1} appeared', go_two='{w0} and {w1}', sent_two='and', joined='joined').items()) and 'kind offer' in both['kind_offer'][0][0] and 'rainbow' in both['rainbow'][0][0]
assert speech[180][1][0].startswith('I guess it was I') and trainers[180]['kind'] == 'Youngster' and said['norun'][0].startswith('No!') and all(len(v) in (3, 7) and v[2] for v in both.values())
FOES = sorted({*range(driftveil.RIVAL, driftveil.RIVAL + 3), len(trainers) - 2, len(trainers) - 1} | {t for t in game['foes'] if t < len(trainers) and trainers[t] and trainers[t]['team']} | {p['script'] - 3000 for s in mine.values() for p in s['people'] if 3000 <= p['script'] < 5000})      # those of the story, and those who stand on the way

said.update({k: pages(text(banks[364])[i]) for k, i in dict(evolving=0, unevolved=1, evolved=2).items()})
assert said['evolving'] == ['What?\n{w0} is evolving!'] and said['unevolved'] == ['Huh? {w0}\nstopped evolving!'] and said['evolved'] == ['Congratulations! Your {w0}\nevolved into {w1}!']
assert data['pokemon'][1323]['evolves'] == [[4, 20, 1324]] and data['pokemon'][502]['evolves'][1] == [44, 108, 1377] and data['pokemon'][723]['evolves'] == [[32, 25, 724], [33, 25, 1416]]      # Galar's Zigzagoon stays Galar's; Samurott of Hisui; Lycanroc by day and at night

# what is well known must come out right
assert said['appeared'] == ['A wild {w0} appeared!'] and used[33] == [['{w0} used\nTackle!'], ['The wild {w0} used\nTackle!'], ["The foe's {w0} used\nTackle!"]] and stats['down1'][1][1] == ["The wild {w0}'s Defense\nfell!"]
assert 'Exp. Points' in said['exp'][0]
assert 'severely' in stats['down3'][0][0][0] and "won't" in stats['top'][6][0][0] and len(grass) == 12 and all(name[g[0]] and 0 < g[1] <= g[2] < 10 for g in grass)
assert len({g[100] for g in data['growth']}) >= 6 and data['growth'][0][100] == 1000000 and sum(p is not None for p in data['pokemon']) == 1546

assert not [i for i, p in enumerate(data['pokemon']) if p for e in p['evolves'] if p['growth'] != data['pokemon'][e[2]]['growth']]      # so their Exp. Points stay as they are
def grown(some):
    """These Pokemon, and all they can evolve into."""
    new = some
    while new: new = {e[2] for i in new for e in data['pokemon'][i]['evolves']} - some; some = some | new
    return some
def young(some):
    """And all that can hatch from their Eggs."""
    new = some
    while new: new = {i for i, p in enumerate(data['pokemon']) if p and any(e[2] in new for e in p['evolves'])} - some; some = some | new
    return some
shutil.rmtree(OUT / 'mons', ignore_errors=True); (OUT / 'mons').mkdir(); (OUT / 'battle').mkdir(exist_ok=True); data['pictures'] = {}; shutil.rmtree(OUT / 'shiny', ignore_errors=True); (OUT / 'shiny').mkdir()      # shiny: read by the game as they are, without an import
def dyed(sheet, i):
    """The same picture in its shiny colours."""
    to = np.zeros(1 << 24, np.uint32); n = lambda c: c[0] | c[1] << 8 | c[2] << 16
    for a, b in zip(inks(pictures[files(i) + 18])[1:], inks(pictures[files(i) + 19])[1:]): to[n(a)] = n(b) | 1 << 24
    p = np.array(sheet).astype(np.uint32); solid = p[..., 3] > 0; q = to[p[..., 0] | p[..., 1] << 8 | p[..., 2] << 16]; assert (q[solid] >> 24).all(), i
    return Image.fromarray(np.dstack([q & 255, q >> 8 & 255, q >> 16 & 255, p[..., 3]]).astype(np.uint8), 'RGBA')
for i in sorted(grown(young({g[0] for tbl in (wild, surf, fishing, dark, shaking, rippling) for w in tbl.values() for b in w for g in b['slots']} | set(STARTERS) | {1, 383, 570, 1015, 1065, 1391})) | set(DEMO) | {m[0] for t in FOES for m in trainers[t]['team']} | {225}):      # 225: Delibird, for the shop; 570, 1391: N's Zorua and the one from Hisui; 1: Route 5's grotto; 383, 1015, 1065: Groudon, Ting-Lu and Hoopa stand in the zones
    sides = []
    for back in (0, 1):
        try: shown = moving(i, back)
        except ValueError as wrong: print('  %s %d stands still from the %s: %s' % (name[i], i, ('front', 'back')[back], wrong)); shown = [[still(i, back), 60]]
        strip = []; steps = []
        for im, t in shown:
            if im not in strip: strip.append(im)
            steps += [strip.index(im), t]
        w, h = strip[0].size; assert w*len(strip) <= 16384 and all(im.size == (w, h) for im in strip), i
        sheet = Image.new('RGBA', (w*len(strip), h))
        for k, im in enumerate(strip): sheet.paste(im, (k*w, 0))
        sheet.save(OUT / 'mons' / ('%d%s.png' % (i, 'fb'[back]))); dyed(sheet, i).save(OUT / 'shiny' / ('%d%s.png' % (i, 'fb'[back]))); box = strip[0].getbbox(); kept = still(i, back).getbbox()
        low = max(im.getbbox()[3] for im in strip if im.getbbox())
        sizes = [(b[2] - b[0], b[3] - b[1]) for b in (im.getbbox() for im in strip) if b]; assert kept[2] - kept[0] == 96 or all(min(s[k] for s in sizes) - 18 < kept[2 + k] - kept[k] < max(s[k] for s in sizes) + 18 for k in (0, 1)), (i, box, kept)      # as big as its still picture; Koffing's gas comes and goes
        sides.append(dict(size=[w, h], box=[*box[:3], low], frames=len(strip), steps=steps))
    data['pictures'][i] = sides      # box: left, top, right, bottom of what is drawn at first: its feet stand on the ground
actors = rom.narc('a/0/4/7')[0]; at = next(p for p in range(4, len(actors), 28) if U16(actors, p) == BALL); t = Textures(rom.narc('a/0/4/8')[U16(actors, at + 16)])
im = t.image(next(iter(t.tex)), next(iter(t.pal))); im = im.crop(im.getbbox()); im.save(OUT / 'mons' / 'ball.png'); im.save(OUT / 'ui' / 'ball.png'); shutil.copy(OUT.parent / 'notes' / 'chatgpt' / 'icons.png', OUT / 'ui' / 'icons.png'); [shutil.copy(OUT.parent / 'notes' / 'gemini' / f, OUT / 'ui') for f in ('effects/effects.png', 'menus/status.png', 'menus/pockets.png')]; patch().save(OUT / 'mons' / 'stand.png'); clearing.make(OUT); stages.make(OUT, rom)
def seasons_ui():
    """The four short season splash titles from a/1/5/0 (RLCN, RGCN, RCSN triplets)."""
    try: arc = rom.narc('a/1/5/0')
    except Exception: return False
    if len(arc) < 12: return False
    for s in range(4):
        pal_d, chr_d, scr_d = arc[s*3], arc[s*3 + 1], arc[s*3 + 2]
        if b'TTLP' not in pal_d or b'RAHC' not in chr_d or b'NRCS' not in scr_d: return False
        tp = pal_d.find(b'TTLP') + 24
        cols = [(0, 0, 0, 0) if i < 2 else tuple((v >> sh & 31)*255//31 for sh in (0, 5, 10)) + (255,) for i, v in enumerate(struct.unpack_from('<16H', pal_d, tp))]
        tc = chr_d.find(b'RAHC'); nc = struct.unpack_from('<I', chr_d, tc + 24)[0]; tiles = chr_d[tc + 32:tc + 32 + nc]
        ts = scr_d.find(b'NRCS'); sw, sh = struct.unpack_from('<HH', scr_d, ts + 8); entries = struct.unpack_from('<%dH' % (struct.unpack_from('<I', scr_d, ts + 16)[0] // 2), scr_d, ts + 20)
        im = Image.new('RGBA', (sw, sh))
        for k, e in enumerate(entries):
            tx, ty = (k % (sw // 8)) * 8, (k // (sw // 8)) * 8; tid = e & 0x3FF; hf = (e >> 10) & 1; vf = (e >> 11) & 1
            for p in range(64):
                px = 7 - p % 8 if hf else p % 8; py = 7 - p // 8 if vf else p // 8
                im.putpixel((tx + px, ty + py), cols[tiles[tid*32 + p//2] >> (4*(p & 1)) & 15])
        im = im.crop((0, 0, 256, 192)); box = im.getbbox()
        if box: im.crop((max(0, box[0] - 2), max(0, box[1] - 2), min(256, box[2] + 2), min(192, box[3] + 2))).save(OUT / 'ui' / ('season%d.png' % s))
    return True
assert seasons_ui(), 'could not read ROM season splash banners (a/1/5/0)'
def small(g, palette, w, h):
    g = lz(g); p = g.find(b'RAHC') + 8; tiles = g[p + struct.unpack_from('<I', g, p + 20)[0]:]; im = Image.new('RGBA', (w, h))
    for k in range(w*h): im.putpixel((k//64 % (w//8)*8 + k % 8, k//(w*8)*8 + k % 64//8), palette[tiles[k//2] >> 4*(k & 1) & 15])
    return im
art = rom.narc('a/0/2/5')
sheet = Image.new('RGBA', (1024, len(goods)//32*32 + 32))
for i in range(len(goods)): g, c = read.item(i); sheet.paste(small(art[g], inks(lz(art[c])), 32, 32), (i % 32*32, i//32*32))
sheet.save(OUT / 'ui' / 'items.png')
minis = rom.narc('a/0/0/7'); c = lz(minis[0]); at = c.find(b'TTLP') + 24; colours = []
for n in range(3): colours.append([(0, 0, 0, 0)] + [tuple((v >> s & 31)*255//31 for s in (0, 5, 10)) + (255,) for v in struct.unpack_from('<15H', c, at + n*32 + 2)])
for i in data['pictures']:
    k, p = read.icon(i); small(minis[k], colours[p], 32, 64).save(OUT / 'ui' / ('mini%d.png' % i))
data['faces'] = {}       # the trainers', by their class
for look in sorted({trainers[t]['look'] for t in FOES}):
    shown = read.trainer(look); strip = []; steps = []
    for im, t in shown:
        if im not in strip: strip.append(im)
        steps += [strip.index(im), t]
    w, h = strip[0].size; sheet = Image.new('RGBA', (w*len(strip), h)); boxes = [im.getbbox() for im in strip]; assert any(boxes) and w*len(strip) <= 16384, look; boxes[0] = boxes[0] or next(b for b in boxes if b)      # the Shadow Triad comes out of nothing
    for k, im in enumerate(strip): sheet.paste(im, (k*w, 0))
    sheet.save(OUT / 'mons' / ('t%d.png' % look)); data['faces'][look] = dict(size=[w, h], box=[*boxes[0][:3], boxes[steps[-2]][3]], frames=len(strip), steps=steps)
PARTNERS = {145: 5, 38: 6, 197: 16, 10: 2, 12: 4, 11: 3, 0: 0, 1: 1, 238: 33, 4: 34}       # who fights beside the player, by class: Hugh, Bianca, Cheren, Chili, Cress, Cilan, Nate, Rosa, Lyra, Silver; their backs
for key, group in ((0, 0), (TEACHER, 6), *((2000 + look, g) for look, g in PARTNERS.items())):      # the throws seen from behind: the player's, Bianca's for the lesson, and the partners'
    f = rom.narc('a/0/7/2')[group*8:group*8 + 8]; strip = []; steps = []
    for im, t in render([b'', b'', f[1], b'', *f[2:6], f[6], *[b'']*9, f[7], b''], 'front', act=1)[0]: strip.append(im); steps += [len(strip) - 1, t]
    w, h = strip[0].size; sheet = Image.new('RGBA', (w*len(strip), h)); [sheet.paste(im, (k*w, 0)) for k, im in enumerate(strip)]; sheet.save(OUT / 'mons' / ('t%d.png' % key)); data['faces'][key] = dict(size=[w, h], box=strip[0].getbbox(), frames=len(strip), steps=steps)
data['seasons'] = {**clearing.season_materials(OUT), **{k: v for k, v in game.get('seasons', {}).items() if '_yama' in k or '_hana01' in k}}
# Boundless's own: how many levels its difficulties add in each zone, Mints, Egg moves, and what its items say (Own.cpp)
T = [pages(m) for m in text(banks[178])]; mints = dict(zip(range(749, 770), (T[192 + i][0].split()[-1].strip('!.') for i in range(21)))); assert set(mints.values()) <= set(names['natures']) and mints[750] == 'Adamant' and T[222][0].startswith('There are no moves')
said.update({'mint%d' % (749 + i): T[192 + i] for i in range(21)}, base_rose=T[56], bases_reset=T[213], ability_now=T[214], max_which=T[216], maxed_stat=T[218], already_max=T[219], all_maxed=T[220], none_forgotten=T[222])
eggs = [list(struct.unpack_from('<%dH' % struct.unpack_from('<H', d)[0], d, 2)) if d else [] for d in rom.narc('a/1/2/4')]; assert 276 in eggs[498]
data['own'] = dict(shift={z: struct.unpack_from('<H', zones, int(z)*48 + 34)[0] >> 13 for z in mine}, mints=mints, eggs=eggs, stats=['HP', 'Attack', 'Defense', 'Sp. Atk', 'Sp. Def', 'Speed']); assert data['own']['shift']['427'] == 1
(OUT / 'battle' / 'battle.json').write_text(json.dumps(data, ensure_ascii=False), 'utf8')
import effects_art
effects_art.generate(rom)
print(len(data['pictures']), 'Pokemon with pictures;', ', '.join('%s %d-%d' % (name[a], b, c) for a, b, c in grass), '; ball', im.size)
