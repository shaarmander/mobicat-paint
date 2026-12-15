"""Only cohesion varies between these two wet strokes."""
from pathlib import Path
import os,sys
from .strokes import capture,score
if __name__=='__main__':
    for name,k in [('wet-new',.58),('unbound-new',0)]:
        capture(score('blue',True,tempo=20,cohesion=k),
                Path(sys.argv[1])/name,os.environ.get('MOBICAT_BACKEND','cpu'))
