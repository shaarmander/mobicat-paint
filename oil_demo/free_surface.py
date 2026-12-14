"""Capture, measure and render a synchronized 3E and 3E.1 proof movie."""
import argparse
import csv
import os
from pathlib import Path
import runpy
import subprocess
import sys
from reproduce import demo,root,run,capture,frames,render

def audit(name):
    scene=Path(name+'.scene')
    runpy.run_path(str(root/'test-canvas.py'))['audit'](scene)
    with open(name+'-a.cam','w') as f:
        for i,(*_,p) in enumerate(frames(scene,True,True)):
            if len(p):print(i,500,500,1,0,60,10,file=f)
    with open(name+'.csv','w') as f:
        subprocess.run([root/'canvas-view',scene,name+'-a.cam','128','audit'],stdout=f,check=True)

def summarize():
    with open('Mobicat-3E1-Audit.csv','w',newline='') as f:
        writer=csv.writer(f)
        writer.writerow(['brush','frame','model','measurement','inventory_nL','geometry_nL',
                         'geometry_over_inventory','absolute_relative_error','particles','triangles','coarse_5um_nL'])
        for name,label in [('lift','nylon liner'),('pull','sable filbert')]:
            for old in (True,False):
                with open(('old' if old else '')+name+'.csv') as stream:
                    for r in csv.DictReader(stream):
                        t=r['inventory_nL']
                        v=r['union_2_5um_nL'] if old else r['surface_nL']
                        ratio=float(v)/float(t)
                        if not old and abs(ratio-1)>2e-5:raise ValueError(r)
                        writer.writerow([label,r['frame'],'3E' if old else '3E.1',
                                         'voxel union 2.5 um' if old else 'closed triangle mesh',
                                         t,v,f'{ratio:.12g}',f'{abs(ratio-1):.7g}',
                                         r.get('particles',''),r.get('triangles',''),r.get('union_5um_nL','')])

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('dest',type=Path)
    opts=parser.parse_args()
    opts.dest.mkdir(parents=True,exist_ok=False)
    os.chdir(opts.dest)
    os.environ.setdefault('OMP_NUM_THREADS','4')
    run('make','-C',root,'canvas')
    run(sys.executable,demo/'comparison.py')
    for name,base,score,keys,shots in [
            ('lift','Bridge','Lift-3E1',[208,213,217,222,230],['macro','separate']),
            ('pull','Impasto','Pull-3E1',[664,667,668,671],['sweep','detail'])]:
        original=(root/(base+'.paint')).read_text()
        upgraded=(root/(score+'.paint')).read_text()
        assert original==upgraded.replace('surface3d\n','')
        capture(original,'old'+name+'.scene','tight',8)
        capture(upgraded,name+'.scene','tight',8)
        audit(name)
        with open('old'+name+'.csv','w') as f:
            subprocess.run([sys.executable,root/'compare-oil.py','old'+name+'.scene',
                            *map(str,keys)],stdout=f,check=True)
        for shot in shots:
            render('old'+name,shot,864)
            render(name,shot,864)
    render('lift','fluid',864)
    summarize()
    run(sys.executable,demo/'proof.py')
    run('sh',demo/'proof-mobile.sh')
