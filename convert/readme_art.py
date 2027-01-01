"""Draws the front page's pictures (art/readme/) out of pictures of the game: only this project's own models, no one and nothing out of the ROM in them.

  python -X utf8 convert/readme_art.py      needs pictures/draft/readme/{d1..d4,l1..l4,...}.png, made by the play word Alone (see SHOTS)

Two looks: dark is Black 2's, light is White 2's; GitHub shows the one that fits the reader's own."""
import base64, io, re
from pathlib import Path
from PIL import Image

HERE = Path(__file__).parent.parent; SHOTS = HERE / 'pictures/draft/readme'; OUT = HERE / 'art/readme'; OUT.mkdir(parents=True, exist_ok=True)
LOOK = dict(dark=dict(ground='#0A0D10', sheet='#14181D', ink='#F4F8F8', soft='#9FB2B5', on='#5CCFC9', lit='#2A918F', deep='#1D6264', box='#1092E3'),
            light=dict(ground='#F7F4EE', sheet='#FFFFFF', ink='#23262B', soft='#6A6F76', on='#E0574A', lit='#E58A6B', deep='#F0C9B8', box='#1092E3'))
LOGO = re.findall(r'<path fill="(#[0-9A-F]+)" fill-rule="evenodd" d="([^"]+)"', (HERE / 'art/logo/banner.svg').read_text('utf8'))[:2]
LETTERS = dict(R='1111 1001 1111 1010 1001', E='1111 1000 1110 1000 1111', M='10001 11011 10101 10001 10001', A='0110 1001 1111 1001 1001', S='1111 1000 1111 0001 1111', T='11111 00100 00100 00100 00100')
FONT = "font-family=\"'Segoe UI',system-ui,-apple-system,Helvetica,Arial,sans-serif\""

def word(text, x, y, s, ink): # in the logo's lean, out of square pixels
    out = []
    for c in text:
        rows = LETTERS[c].split()
        for j, row in enumerate(rows):
            for m in re.finditer('1+', row): out.append(f'M{x + m.start()*s + (5-j)*s*.27:.1f} {y + j*s}h{len(m.group())*s}l{-s*.27:.1f} {s}h{-len(m.group())*s}Z')
        x += (len(rows[0]) + 1)*s
    return f'<path fill="{ink}" d="{"".join(out)}"/>'

def data(name, w, h, q=80):
    im = Image.open(SHOTS / f'{name}.png').convert('RGB'); k = max(w/im.width, h/im.height); im = im.resize((round(im.width*k), round(im.height*k)), Image.LANCZOS)
    x, y = (im.width - w)//2, (im.height - h)//2; b = io.BytesIO(); im.crop((x, y, x + w, y + h)).save(b, 'JPEG', quality=q, optimize=True, progressive=True); return 'data:image/jpeg;base64,' + base64.b64encode(b.getvalue()).decode()

def hero(look):
    c = LOOK[look]; w, h, each = 1280, 520, 5; names = ['d1', 'd2', 'd3', 'd4'] if look == 'dark' else ['l1', 'l2', 'l3', 'l4']; total = each*len(names)
    says = ['DAWN', 'DAY', 'DUSK', 'NIGHT'] if look == 'dark' else ['SPRING', 'SUMMER', 'AUTUMN', 'WINTER']
    css = f'@keyframes f{{0%{{opacity:0}}8%,25%{{opacity:1}}33%,100%{{opacity:0}}}}.f{{opacity:0;animation:f {total}s infinite}}' + ''.join(f'.f{i}{{animation-delay:{i*each - each*.33:.2f}s}}' for i in range(len(names)))
    css += '@keyframes in{from{opacity:0;transform:translateX(-46px)}to{opacity:1;transform:none}}.in{animation:in 1s cubic-bezier(.2,.8,.2,1) both}@keyframes up{0%{transform:translateY(0);opacity:0}15%{opacity:.9}100%{transform:translateY(-240px);opacity:0}}.up{animation:up linear infinite}@media (prefers-reduced-motion:reduce){.f,.in,.up{animation:none}.up{opacity:0}}'
    pics = f'<image href="{data(names[1], w, h)}" width="{w}" height="{h}"/>' + ''.join(f'<image class="f f{i}" href="{data(n, w, h)}" width="{w}" height="{h}"/>' for i, n in enumerate(names))
    motes = ''.join(f'<rect class="up" style="animation-duration:{5 + i*7 % 5}s;animation-delay:-{i*1.7 % 9:.1f}s" x="{60 + i*977 % 1160}" y="{300 + i*53 % 180}" width="{3 + i % 3}" height="{3 + i % 3}" fill="{c["on"]}"/>' for i in range(22))
    tags = ''.join(f'<text class="f f{i}" x="{w-44}" y="{h-34}" text-anchor="end" {FONT} font-size="17" font-weight="700" letter-spacing="5" fill="{c["ink"]}">{s}</text>' for i, s in enumerate(says))
    logo = '<g class="in" transform-origin="0 0"><g transform="translate(56 176) scale(.72)">' + ''.join(f'<path fill="{c["box"] if i == 0 else c["ink"]}" fill-rule="evenodd" d="{d}"/>' for i, (_, d) in enumerate(LOGO)) + '</g></g>'
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img"><title>Boundless Remaster</title><style>{css}</style>
<defs><linearGradient id="g"><stop offset="0" stop-color="{c['ground']}"/><stop offset=".34" stop-color="{c['ground']}" stop-opacity=".93"/><stop offset=".72" stop-color="{c['ground']}" stop-opacity="0"/></linearGradient><clipPath id="c"><path d="M22 0H{w}V{h-22}L{w-22} {h}H0V22Z"/></clipPath></defs>
<g clip-path="url(#c)"><rect width="{w}" height="{h}" fill="{c['ground']}"/>{pics}<rect width="{w}" height="{h}" fill="url(#g)"/>{motes}
{logo}{word('REMASTER', 62, 300, 11, c['on'])}
<text x="62" y="400" {FONT} font-size="23" fill="{c['ink']}">Every Pokémon region. One world. Rebuilt by hand in HD-2D.</text>
<text x="62" y="432" {FONT} font-size="17" fill="{c['soft']}">Starting with Unova, in Unreal Engine 5.9</text>
<path fill="{c['ground']}" opacity=".72" d="M{w-210} {h-62}H{w}V{h-20}H{w-222}Z"/><path fill="{c['on']}" d="M{w-222} {h-20}l12 -42h7l-12 42Z"/>{tags}
<path fill="{c['on']}" d="M62 138h44l-3 10h-44ZM112 138h14l-3 10h-14ZM132 138h6l-3 10h-6Z"/></g></svg>'''

def sheet(look, w, h, body, title): c = LOOK[look]; return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img"><title>{title}</title><path fill="{c["ground"]}" stroke="{c["deep"]}" stroke-width="2" d="M19 1H{w-1}V{h-19}L{w-19} {h-1}H1V19Z"/>{body}</svg>'

def journey(look): # what the whole game is going to be
    c = LOOK[look]; w, h = 1280, 330; out = []; say = lambda x, y, t, size, ink, more='': f'<text x="{x}" y="{y}" {FONT} font-size="{size}" fill="{ink}" {more}>{t}</text>'
    regions = ['Unova', 'Kanto', 'Johto', 'Hoenn', 'Sinnoh', 'Kalos', 'Alola', 'Galar', 'Paldea', 'Orre']
    steps = [('1', 'Choose a region', 'Start wherever you like'), ('2', 'Choose a version', 'Its story, its Pokémon, its colours'), ('3', 'Finish the first story', 'Then its sequel opens'), ('4', 'Become Champion', 'Travel to any other region')]
    for i, (n, a, b) in enumerate(steps):
        x = 34 + i*306; out.append(f'<path fill="{c["sheet"]}" stroke="{c["deep"]}" d="M{x+14} 34H{x+292}L{x+278} 134H{x}Z"/><path fill="{c["on"]}" d="M{x+14} 34h8l-14 100h-8Z"/>' + say(x+36, 78, a, 21, c['ink'], 'font-weight="700"') + say(x+33, 106, b, 15, c['soft']))
    for i, r in enumerate(regions):
        x = 34 + i*122; on = i == 0
        out.append(f'<path fill="{c["lit"] if on else c["sheet"]}" stroke="{c["on"] if on else c["deep"]}" d="M{x+10} 190H{x+114}L{x+104} 246H{x}Z"/>' + say(x+57, 224, r, 17, '#FFFFFF' if on else c['soft'], f'text-anchor="middle" font-weight="{700 if on else 500}"'))
    out.append(say(36, 176, 'THE REGIONS', 13, c['on'], 'font-weight="700" letter-spacing="3"') + f'<path d="M34 262H1248" stroke="{c["deep"]}"/>')
    out.append(say(36, 296, '<tspan font-weight="700" fill="' + c['on'] + '">In work: Unova.</tspan> Black 2 is playable to the fifth badge. You can swap it to White 2. Black and White come next, then the other regions.', 17, c['ink']))
    return sheet(look, w, h, ''.join(out), 'Choose a region, choose a version, finish its story, become Champion, travel on. Ten regions; Unova is in work.')

if __name__ == '__main__':
    for look in LOOK:
        (OUT / f'hero-{look}.svg').write_text(hero(look), 'utf8', newline='\n'); (OUT / f'journey-{look}.svg').write_text(journey(look), 'utf8', newline='\n')
    for f in sorted(SHOTS.glob('g_*.png')):
        im = Image.open(f).convert('RGB'); im.resize((900, round(900*im.height/im.width)), Image.LANCZOS).save(OUT / f'{f.stem[2:]}.jpg', quality=84, optimize=True, progressive=True)
    print({f.name: f.stat().st_size//1024 for f in OUT.iterdir()}, 'KB')
