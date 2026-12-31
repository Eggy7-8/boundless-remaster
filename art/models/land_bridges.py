"""Rules for bridges: the red Skyarrow Bridge (h02_*), the motorway (hway*), Driftveil's drawbridge (out9_hashi*, out9_ana)."""
from terrain import *
from land_relief import *
STEEL = 'metal_painted__ffffff'
RULES = [
    (r'h02_hasi2|h02_hasi4|h02_mizo', lambda l, s, F: l.faces(F, painted(s), True) if painted(s) else relief(l, s, F, depth=.03, merge=7)), (r'h02_hasi[56]|out9_hashi2|c13_crane2', reliefs(mat=STEEL, depth=.05, solid=.10, merge=11)), (r'h02_\w+|out9_(hashi\d|ana|cp1)|out56_gate\d+|c13_crane\d', reliefs(mat=STEEL, depth=.07, solid=0, merge=11)), (r'hway\d+', reliefs(mat='plaster__ffffff', depth=.08, merge=7)), (r'hashi02a|out09_hasi', lambda l, s, F: l.faces(F, painted(s), True) if painted(s) else relief(l, s, F, depth=.02, merge=7))]
