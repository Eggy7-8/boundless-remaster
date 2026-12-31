"""The two placeable objects on Driftveil Drawbridge. The bridge itself is terrain."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from house_parts import main
from houses_52 import center, center_door

MAKERS = dict(o7_0=center, o7_93=center_door)
if __name__ == '__main__': main(MAKERS)
