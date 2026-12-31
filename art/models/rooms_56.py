"""Research office."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rooms_7 import *

THINGS = shared(56, 92, 30, 94, 8, 19, 20)

if __name__ == '__main__': make(THINGS)

