"""Wastepaper basket."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rooms_7 import *

THINGS = shared(16, 20)

if __name__ == '__main__': make(THINGS)

