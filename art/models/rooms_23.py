"""Theatre lobby."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rooms_34 import *
from rooms_1 import computer as center_pc

THINGS = shared(23, 79, 20)

KIOSK=bound(center_pc,(-.712,-.291,.031),(.712,.5,2.25))
THINGS.update(catalog(23,{0:KIOSK,86:vending}))
if __name__ == '__main__': make(THINGS)

