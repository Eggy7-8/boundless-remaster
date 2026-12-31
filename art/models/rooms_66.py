"""Things of the homes (i66_*, and i67_*'s twins of them): convert/blend.sh art/models/rooms_66.py [names]"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from room_parts import *

back = lambda D: place(0, D/2)      # the old cases stand with their front at y = 0
def console(m):
    """The game console on its stand, two controllers beside it."""
    c = F('e4e6ea'); g = F('a4a8b2'); m.box((-.42, -.28, .02), (-.08, .22, .07), g, .015); T = Matrix.Translation((-.25, -.02, .07)) @ Matrix.Rotation(math.radians(-14), 4, 'X'); m.box((-.085, -.20, 0), (.085, .20, .60), c, .02, M=T); m.box((-.05, -.206, .08), (-.02, -.19, .50), F('4cc4d8'), .004, M=T); m.box((.02, -.206, .30), (.05, -.19, .50), g, .004, M=T)
    for x, y, a in ((.10, -.02, 14), (.36, -.20, -12)):
        T = Matrix.Translation((x, y, .02)) @ Matrix.Rotation(math.radians(a), 4, 'Z'); m.box((-.065, -.20, 0), (.065, .20, .07), c, .025, M=T); m.box((-.035, .07, .06), (.035, .13, .08), g, .008, M=T)
        for k in range(3): m.ball((0, .0 - k*.06, .07), .017, F('8c90a0' if k else '4cc4d8'), n=2, M=T)
    m.tube([(.10, .18, .04), (.02, .36, .03), (-.18, .34, .03), (-.24, .20, .05)], .010, F('6a6e7c'), 6)
SAME = dict(tv=tv, chair=lambda m: chair(m, '2c8cc4'), shelf=lambda m: cupboard(On(m, back(.5)), 1.72, .5, 2.0, '8a6240'), books=lambda m: bookcase(On(m, back(.5)), .98, .5, 1.88, 'd08038'),
            sink=sink, fridge=fridge, plant=plant, bin=bin_, window=wall_window, down=stairs_down, picture=picture)
THINGS = dict(i66_2=SAME['tv'], i66_4=SAME['down'], i66_8=SAME['chair'], i66_10=lambda m: chair(m, 'b83a2c', .92), i66_11=SAME['shelf'], i66_15=SAME['books'], i66_16=lambda m: bed(On(m, place(0, -.06)), 1.36, 1.86, '7a5a48', '7c5c4c', 'f0e8d0', .75, .48), i66_17=SAME['sink'], i66_18=SAME['fridge'], i66_19=SAME['plant'], i66_20=SAME['bin'], i66_25=SAME['window'], i66_32=console, i66_77=SAME['picture'])
if __name__ == '__main__': make(THINGS)
