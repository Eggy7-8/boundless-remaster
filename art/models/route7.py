"""Route 7's small things out of its bundle (o9): signs and brown rocks; they are the ones Driftveil and Nimbasa have.   convert/blend.sh art/models/route7.py [names]"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from house_parts import main
import houses_8, houses_53
MAKERS = dict(o9_151=houses_8.MAKERS['o8_151'], o9_154=houses_8.MAKERS['o8_154'], o9_258=houses_53.MAKERS['o53_258'], o9_21=houses_53.MAKERS['o53_21'])
if __name__ == '__main__': main(MAKERS)
