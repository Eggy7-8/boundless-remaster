"""Wood-framed twin windows."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rooms_7 import *

THINGS = shared(68, 25)

if __name__ == '__main__': make(THINGS)

