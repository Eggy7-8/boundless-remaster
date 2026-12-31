"""Reception and lounge."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rooms_7 import *

THINGS = shared(59, 95, 2, 19, 33, 35, 74, 77, 79, 129)

if __name__ == '__main__': make(THINGS)

