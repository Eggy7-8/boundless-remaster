"""Study and green cabinet."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rooms_0 import *

THINGS = shared(45, 8, 25, 20, 30, 33)
THINGS.update(homes(45,12))
if __name__ == '__main__': make(THINGS)

