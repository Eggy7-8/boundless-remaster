"""Original grids. Run with Python 3 + Pillow in the output directory.
CONFIRMED by the supplied brief: 16 px cells, eight columns, 8x preview.
All other numbers and colors are design choices, not ROM constants.
Zero-based index, row major. Battle Bag and Bag are separate icons.
"""
import json
from pathlib import Path
from PIL import Image, ImageColor

TYPES = "Normal Fighting Flying Poison Ground Rock Bug Ghost Steel Fire Water Grass Electric Psychic Ice Dragon Dark Fairy".split()
COLORS = "929299 c34442 768fde a14cb3 bf873e a18c56 8fa52a 72548d 748ea3 eb582c 3489d7 44a960 d59b0a e64d87 43aec0 6456cc 51495e df70ac".split()
TILE = """
....++++++++....
..++++++++++++..
.++==========++.
.+============+.
+==============+
+==============+
+==============+
+==============+
+==============+
+==============+
+==============+
+==============+
.#============#.
.##==========##.
..############..
....########....
"""
# Slash separates rows. Dots leave the background unchanged.
ART = """
Normal ...XXXX.../.XXXXXXXX./.XX....XX./XX......XX/XX..XX..XX/XX..XX..XX/XX......XX/.XX....XX./.XXXXXXXX./...XXXX...
Fighting ...XX...../.XXXXX.XX./.XX.XX.XX.X/.XX.XX.XX.X/..........X/XXXXXXX.XXX/XX...XXXXXX/XXX.XXXXXX./.XXXXXXXX../..XXXXXX...
Flying ........XXX/.....XXXXX./...XXXXXX../..XXXX...../.XXXXXXX.../XXXXXX...../XXX..XXX.../XXXXXX...../XXXX......./XX.........
Poison ...XXXXX.../.XXXXXXXXX./XXXXXXXXXXX/XX..XXX..XX/XX..XXX..XX/XXXXXXXXXXX/.XXXX.XXXX./...XXXXX.../...X.X.X...
Ground .....XX...../....XXXX..../...XX.XXX.../..XX...XXX../.XX..X..XXX./XX..XXX..XXX/............/XXXXXXXXXXXX
Rock ....XXXX..../...XX..XX.../..XX....XX../.XX......XX./XX.XXXXXX.XX/XX.X....X.XX/.XX.X..X.XX./..XXXXXXXX..
Bug .XX....XX./..XXXXXX../.XXXXXXXX./...XXXX.../XXXX..XXXX/XXXX..XXXX/XXXX..XXXX/.XXX..XXX./..XX..XX..
Ghost ...XXXX.../.XXXXXXXX./.XXXXXXXX./XX..XX..XX/XX..XX..XX/XXXXXXXXXX/XXXXXXXXXX/XXX.XX.XXX/XX..XX..XX/X...X....X
Steel ...XXXXX.../..XXXXXXX../.XXX...XXX./XXX.....XXX/XXX..X..XXX/XXX.....XXX/.XXX...XXX./..XXXXXXX../...XXXXX...
Fire .....X..../....XX..../...XXXX.../...XXXX.X./.X.XXXXXX./XXXXXXXXXX/XXXXX.XXXX/XXXX..XXXX/.XX....XX./..XX..XX..
Water ....XX..../....XX..../...XXXX.../..XXXXXX../.XXXXXXXX./XXXXXXXXXX/XX.XXXXXXX/XX..XXXXXX/.XX..XXXX./..XXXXXX..
Grass .......XXX/....XXXXXX/..XXXXXX.X/.XXXXXX.XX/.XXXXX.XXX/XXXXX.XXXX/XXXX.XXXX./XXX.XXXX../.X.XXX..../XX........
Electric .....XXXX/....XXXX./...XXXX../..XXXX.../.XXXXXXXX/XXXXXXXX./....XXX../...XXX.../..XXX..../..XX...../.X.......
Psychic ...XXXXX.../.XXXXXXXXX./XXX.....XXX/XX..XXX..XX/XX.XX.XX.XX/XX.XX...XXX/XX..XXXXXX./.XX......../..XXXXXX...
Ice .X...X...X./.XX.XXX.XX./..XX.X.XX../...XXXXX.../.X..XXX..X./XXXXXXXXXXX/.X..XXX..X./...XXXXX.../..XX.X.XX../.XX.XXX.XX./.X...X...X.
Dragon ..X.....X.../..XX...XX.../...XXXXXXX../..XXX..XXXX./.XXXXXX..XXX/XXXXX..XXXXX/..XXX......./.XXXX...XXX./.XXXXXXXXX../XX.XXXXX....
Dark ....XXX.../..XXX...../.XXX....../XXX......./XXX.....X./XXX....XXX/.XXX....X./.XXXX...../..XXXXXX../....XXXXX.
Fairy ....X....X/....X...XX/...XXX..../..XXXXX.../XXXXXXXXX./..XXXXX.../...XXX..../....X..X../.X..X.XXX./XXX....X..
Physical ...X....X..../...XX..XX...X/X..XXXXXX..XX/XXXXXXXXXXXX./.XXXXXXXXXX../..XXXXXXXXXXX/XXXXXXXXXXX../..XXXXXXXXXX./.XXXXXX.XXXX./.XXX.XX...XX./.X...X.....X.
Special ....XXXXX..../..XX.....XX../.X..XXXXX..X./X..X.....X..X/X.X..XXX..X.X/X.X.XXXXX.X.X/X.X..XXX..X.X/X..X.....X..X/.X..XXXXX..X./..XX.....XX../....XXXXX....
Status .XXX....XXX./X...X..X...X/.XXX....XXX./............/....XXXX..../...X....X.../....XXXX..../............/.XXX....XXX./X...X..X...X/.XXX....XXX.
Fight X..X......X..X/XX.XX....XX.XX/XXX.XX..XX.XXX/.XXX.XXXX.XXX./..XXX.XX.XXX../...XXX..XXX.../....XXXXXX..../.....XXXX...../....XXXXXX..../...XXX..XXX.../..XXX....XXX../..XX......XX..
Battle_Bag ....XXXX..../...XX..XX.../..XXXXXXXX../.XXXXXXXXXX./XXXXXXXXXXXX/XXXX....XXXX/XX........XX/XX.XXXXXX.XX/XX.XXXXXX.XX/XX........XX/.XXXXXXXXXX.
Ball ....XXXX..../..XXXXXXXX../.XXXXXXXXXX./XXXXX..XXXXX/XXXX....XXXX/.....XX...../.....XX...../XXXX....XXXX/XXXXX..XXXXX/.XXXXXXXXXX./..XXXXXXXX../....XXXX....
Run .........XXX./.........XXX./..........X../....XXXXX..../...XX.XXXX.../..XX.XXX.XXXX/.....XXX...../....XXXXX..../XX.XXX..XX.../.XXXX....XX../..........XX./..........XX.
Pokédex XXXXXXXXXXX/XX.......XX/XX..XXX..XX/XX..XXX..XX/XX.......XX/XXXXXXXXXXX/.........../XXXXXXXXXXX/XX.XX....XX/XXXXXXX..XX/XX.XX....XX/XXXXXXXXXXX
Party .....XXX...../....XXXXX..../....XXXXX..../.....XXX...../............./.XXX.....XXX./XXXXX...XXXXX/XXXXX...XXXXX/.XXX.....XXX.
Bag ....XXXXX..../...XX...XX.../..XXXXXXXXX../.XX.......XX./.XXXXXXXXXXX./XX.........XX/XX.XXXXXXX.XX/XX.X.....X.XX/XX.X.....X.XX/XX.XXXXXXX.XX/.XXXXXXXXXXX.
Trainer_Card XXXXXXXXXXXXXX/X............X/X..XXX..XXXX.X/X..XXX.......X/X.......XXXX.X/X.XXXXX......X/X.XXXXX.XXXX.X/X............X/XXXXXXXXXXXXXX
Save XXXXXXXXXXX./XX......XXXX/XX....X.XXXX/XX....X.XXXX/XXXXXXXXXXXX/XX........XX/XX.XXXXXX.XX/XX........XX/XX.XXXXXX.XX/XX........XX/XXXXXXXXXXXX
Options .....XXX...../.XX..XXX..XX./.XXXXXXXXXXX./..XXXXXXXXX../..XXX...XXX../XXXX.....XXXX/XXXX.....XXXX/XXXX.....XXXX/..XXX...XXX../..XXXXXXXXX../.XXXXXXXXXXX./.XX..XXX..XX./.....XXX.....
Map ...XX......XX/.XX..XX..XX.X/X...X..XX...X/X...X...X...X/X...X...X...X/X...X...X...X/X...X...X...X/X...X...X...X/X.XX.XX.X..XX/XX.....XXX...
Exit XXXXXXX....../XX.........../XX......X..../XX......XX.../XX..XXXXXXX../XX..XXXXXXXX./XX..XXXXXXX../XX......XX.../XX......X..../XX.........../XXXXXXX......
Male ......XXXXXX/.......XXXXX/........XXXX/..XXXXX.XX.X/.XX...XXX..X/XX.....XX.../XX.....XX.../XX.....XX.../.XX...XX..../..XXXXX.....
Female ..XXXXX../.XX...XX./XX.....XX/XX.....XX/.XX...XX./..XXXXX../...XXX.../...XXX.../.XXXXXXX./...XXX.../...XXX...
Cursor XX....../XXX...../XXXXX.../XXXXXX../XXXXXXXX/XXXXXX../XXXXX.../XXX...../XX......
"""

def build():
    out = Image.new("RGBA", (128, 80))
    index = {}
    for i, line in enumerate(ART.strip().splitlines()):
        name, rows = line.split()
        name = name.replace("_", " ")
        assert name not in index
        index[name] = i
        tile = Image.new("RGBA", (16, 16))
        ink = "#fffdf1"
        if i < len(TYPES):
            assert TYPES[i] == name
            rgb = ImageColor.getrgb("#"+COLORS[i])
            palette = {"=":rgb, "+":tuple(v+(255-v)//4 for v in rgb),
                       "#":tuple(v*3//4 for v in rgb)}
            for y,row in enumerate(TILE.strip().splitlines()):
                for x,key in enumerate(row):
                    if key != ".":
                        tile.putpixel((x,y),palette[key])
        elif i in (18,19,20,33,34,35):
            ink = {18:"#ff7557",19:"#67bdff",20:"#c498ff",
                   33:"#63bbff",34:"#ff82ad",35:"#ffdb67"}[i]
        grid = rows.split("/")
        w = max(map(len,grid))
        assert max(w,len(grid)) <= 16
        for y,row in enumerate(grid):
            for x,key in enumerate(row):
                if key == "X":
                    tile.putpixel((x+(16-w)//2,y+(16-len(grid))//2),ImageColor.getrgb(ink))
        out.paste(tile,(i%8*16,i//8*16))
    out.save("icons.png")
    out.resize((1024,640),Image.Resampling.NEAREST).save("icons_x8.png")
    path = Path("icons.json")
    path.write_text(json.dumps(index,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    loaded = json.loads(path.read_text(encoding="utf8"))
    assert sorted(loaded.values()) == list(range(36))
    assert list(loaded)[:18] == TYPES
    with Image.open("icons.png") as im:
        assert im.mode == "RGBA" and im.size == (128,80)
        for n in loaded.values():
            x,y = n%8*16,n//8*16
            assert im.crop((x,y,x+16,y+16)).getbbox()


if __name__ == "__main__":
    build()
