"""Time steady-state studio marks and compare wet fields against CPU."""
import json
import os
import sys
import time
from unittest.mock import patch

import numpy as np

from .oil import Board,Mark


def run(backend):
    with patch.dict(os.environ,MOBICAT_BACKEND=backend),Board(320,solver='studio') as b:
        strokes=[
            Mark([(8,16,9),(24,16,9)],'db5118','round',load=108,pressure=1.25),
            Mark([(16,6,9),(16,26,10)],'f8c955','round',load=54,pickup=.85),
            Mark([(25,18,9),(7,18,9)],'ffffff','knife',load=0,pickup=.8)]
        b.mark(strokes[0],trial=True)
        t=time.monotonic()
        traces=[b.mark(m) for m in strokes]
        elapsed=time.monotonic()-t
        field=b.saved((0,0,b.side,b.side))
        result=dict(wall_s=elapsed,steps=sum(v.steps for v in traces),**b.ledger())
        if not np.isfinite(field).all() or abs(result['balance_ul'])>2.e-4:
            raise RuntimeError(f'{backend} failed field or volume check')
        return result,field[:,:,0:30:10].copy(),b.rgb


def main():
    cpu,a,x=run('cpu')
    print(json.dumps(dict(cpu=cpu)),flush=True)
    if '--cpu' in sys.argv:return
    gpu,b,y=run('cuda')
    diff=a.astype(float)-b
    rel=np.linalg.norm(diff)/max(np.linalg.norm(a),1.e-10)
    rgb=float(np.mean(abs(x.astype(float)-y)))
    print(json.dumps(dict(cuda=gpu,speedup=cpu['wall_s']/gpu['wall_s'],
                          layer_relative_l2=float(rel),rgb_mae_8bit=rgb)),flush=True)
    if rel>.02 or rgb>1 or cpu['steps']!=gpu['steps']:
        raise RuntimeError('Check solver divergence before using this device')


if __name__=='__main__':main()
