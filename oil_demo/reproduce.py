"""Regenerate all shots and compile the two proof movies in a new folder."""
from pathlib import Path
import argparse
import sys
import os
import subprocess
import runpy
import numpy as np

demo=Path(__file__).resolve().parent
root=demo.parent
sys.path.insert(0,str(root))
from canvas import capture, frames


def run(*args):
    subprocess.run(args,check=True)


def scan(name,path):
    data=[]
    for i,(pose,b,z,g,stats,threads) in enumerate(frames(path,True,True)):
        if not len(b):continue
        tip=b[:,72:75].mean(axis=0)
        length=0 if not len(threads) else np.max(np.linalg.norm(threads[:,:3]-threads[:,3:6],axis=1))
        data.append([i,pose[2],*tip,*pose[5:8],len(threads)/8,length,*stats])
    np.savetxt(name+'.data',data)


def render(name,lens,width):
    dest=f'{name}-{lens}.mp4'
    with subprocess.Popen([root/'canvas-view',name+'.scene',lens+'.cam',str(width)],stdout=subprocess.PIPE) as p:
        try:
            subprocess.run(['ffmpeg','-nostdin','-v','error','-n','-f','rawvideo','-video_size',f'{width}x{width}',
                            '-pix_fmt','rgb24','-r','24','-i','-','-c:v','libx264','-pix_fmt','yuv420p',
                            '-threads','2','-preset','veryfast','-crf','13',dest],stdin=p.stdout,check=True)
        finally:
            p.stdout.close()
        if p.wait():raise RuntimeError(name)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('dest',type=Path)
    args=parser.parse_args()
    args.dest.mkdir(exist_ok=False,parents=True)
    os.chdir(args.dest)
    os.environ.setdefault('OMP_NUM_THREADS','4')
    run('make','-C',root,'test-oil','PROBE='+str(Path.cwd()/'state.csv'))
    run(sys.executable,root/'oil-study.py','convergence.csv')
    audit=runpy.run_path(str(root/'test-canvas.py'))['audit']
    cases={f'c{d}':('Oil-Test',d,None) for d in (4,8,16,32)}
    cases.update(bare=('Flex',8,'0'),low=('Flex',8,'.015'),oil=('Flex',8,'1.5'),
                 pull=('Impasto',8,None),bridge=('Bridge',8,None))
    for name,(score,d,load) in cases.items():
        text=(root/(score+'.paint')).read_text()
        if load is not None:text=text.replace('dip d55524 1.5','dip d55524 '+load)
        path=Path(name+'.scene')
        capture(text,path,'tight',d)
        scan(name,path)
        audit(path)
    run(sys.executable,demo/'camera.py')
    for d in (4,8,16,32):render(f'c{d}','grid',432)
    for name in ('bare','low','oil'):render(name,'mixed',768)
    for name,lens in [('oil','focus'),('pull','lifting'),('bridge','orbit'),('bridge','rise')]:
        render(name,lens,864)
    run(sys.executable,demo/'compose.py')
    run('sh',demo/'mobile.sh')
