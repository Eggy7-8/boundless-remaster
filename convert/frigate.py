"""Team Plasma's frigate in the air, for the film over Opelucid (Castelia.cpp: FIce) -> extracted/meshes/frigate.glb. Run after aspertia.py (it empties materials.json).
python convert/frigate.py <rom>"""
import json
import aspertia as A

if __name__ == '__main__':
    A.save_model('frigate', A.rom.narc('a/1/5/8')[379], True, drop=('baku', 'jet_01', 'jet_02', 'hikari'))      # the film's blasts and jets, which lie about where its first picture has them: the game makes its own
    path = A.OUT/'materials.json'; path.write_text(json.dumps({**json.loads(path.read_text()), **A.materials}, indent=1)); print('frigate:', A.done['frigate'], len(A.materials), 'materials')
