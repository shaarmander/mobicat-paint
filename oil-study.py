"""Reproduce one 4x3 oil convergence matrix without writing 12 full scenes."""
import subprocess
import argparse
import itertools
import csv
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np

root = Path(__file__).resolve().parent
metrics = ['deposited_uL','pickup_uL','normal_mNs','drag_mNs']

def run(pair):
    density, hz = pair
    score = (root/'Oil-Test.paint').read_text().replace('oil_solver 2000',f'oil_solver {hz}')
    cmd = [root/'canvas-paint','1000','/dev/null','meter','oil']
    result = subprocess.run(cmd, input=f'support tight {density}\n'+score,
                            capture_output=True, text=True,check=True)
    row = dict((k,float(v)) for k,v in re.findall(r'(\w+)=([-+0-9.eE]+)', result.stderr))
    row['balance'] = float(result.stderr.strip().split()[-1])
    print(density,hz,*(round(row[k],7) for k in metrics), flush=True)
    return row

def matrix(path,jobs):
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        rows = list(pool.map(run,itertools.product([4,8,16,32],[1000,2000,4000])))
    with open(path,'w') as dest:
        out = csv.DictWriter(dest,list(rows[0]))
        out.writeheader()
        out.writerows(rows)
    a = np.array([[r[k] for k in metrics] for r in rows]).reshape(4,3,len(metrics))
    for name, comparison in [('space',a[-2,-1]),('time',a[-1,-2])]:
        print(name,abs(comparison/a[-1,-1]-1)*100)
        assert np.all(abs(comparison/a[-1,-1]-1)<.02), f"{name} convergence failed"
    assert max(r["balance"] for r in rows)<1e-5
    return a

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('csv')
    cli.add_argument('--jobs',type=int,default=2)
    args=cli.parse_args()
    matrix(args.csv,args.jobs)
