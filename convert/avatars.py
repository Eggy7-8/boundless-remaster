"""Prepare local field avatar strips from the player's supplied games."""
from pathlib import Path
from PIL import Image
from nds import Rom
from nitro import Textures


def export(source):
    source = Path(source)
    out = Path(__file__).resolve().parents[1] / 'extracted' / 'avatars'
    out.mkdir(exist_ok=True)
    def emit(data, name, order=None):
        tex = Textures(data)
        keys = list(tex.tex)
        if order:
            keys.sort(key=lambda key: int(key.rsplit('.', 1)[1]))
            keys = [keys[i] for i in order]
        frames = [tex.image(k, next(iter(tex.pal))) for k in keys]
        w, h = frames[0].size
        strip = Image.new('RGBA', (w * len(frames), h))
        for i, frame in enumerate(frames):
            strip.paste(frame, (w*i, 0))
        strip.save(out / (name + '.png'))
    sprites = Rom(source).narc('a/0/4/8')
    for idx, name in [(209,'Nate'), (218,'Rosa'), (7,'Hilbert'), (10,'Hilda')]:
        emit(sprites[idx], name)
        for offset, suffix in [(1,'bike'),(2,'surf'),(8,'fish')]:
            if idx in (209,218) or offset < 3:
                emit(sprites[idx+offset], name+'.'+suffix)
    johto = next(source.parent.glob('*SoulSilver*.nds'), None)
    if johto:
        sprites = Rom(johto).narc('a/0/8/1')
        for idx, name in [(69,'Ethan'), (70,'Lyra'), (170,'Red'), (213,'Lucas'), (214,'Dawn'), (246,'Lucas Platinum'), (247,'Dawn Platinum')]:
            order = [start + face + step for start in (0, 0 if idx == 170 else 16)
                     for face in (0,4,8,12) for step in (0,1,3)]
            emit(sprites[idx], name, order)


if __name__ == '__main__':
    import sys
    export(sys.argv[1])
