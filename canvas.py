"""Capture a 3B oil study, read its frames or render a camera path."""
import argparse
import os
from pathlib import Path
import struct
import subprocess
import numpy as np

ROOT = Path(__file__).resolve().parent


def capture(score, dest, support='tight', density=16):
    if support not in ('rigid','tight','loose') or density not in (4,8,16,32):
        raise ValueError('Unknown support or pigment density')
    if any(line.split()[:1] == ['support'] for line in score.splitlines()):
        raise ValueError('Specify the support when capturing')
    count = sum(line.split()[:1] == ['gesture'] for line in score.splitlines())
    if not count:
        raise ValueError('Expected one or more timed gestures')
    with open(dest, 'xb') as f:
        try:
            f.write(struct.pack('<4sII', b'MPC4', 1000, count))
            f.flush()
            subprocess.run([ROOT/'canvas-paint','1000',os.devnull,'spatial','oil'],
                           input=(f'support {support} {density}\n'+score).encode(),
                           stdout=f,check=True)
        except BaseException:
            Path(dest).unlink(missing_ok=True)
            raise


def from_project(project, dest, support='tight', density=16):
    from artist import compile_actions
    if project.medium != 'oil':
        raise ValueError('3B takes oil projects')
    lines, _, _ = compile_actions(project.actions,{},None)
    capture('\n'.join([f'motor {project.grip}',*lines]),dest,support,density)


def frames(path, telemetry=False):
    """Pose, 25 positions per strand plus tip data, z mesh, contact mesh (4× for MPC4).

    Relief is updated in place. Copy it before advancing if retaining frames.
    """
    with open(path,'rb') as f:
        magic,n,count=struct.unpack('<4sII',f.read(12))
        if magic not in (b'MPC3',b'MPC4') or n!=1000 or count<1:
            raise ValueError('Expected a 3B scene')
        modern=magic==b"MPC4"
        if modern:n*=4
        relief=np.zeros((n,n),np.float32)
        while head:=f.read(60):
            h=np.frombuffer(head,'<f4')
            hair=np.frombuffer(f.read(int(h[3])*324),'<f4').reshape(-1,81)
            z=np.frombuffer(f.read(40804),'<f4').reshape(101,101)
            stats=None
            if modern:
                stats=np.frombuffer(f.read(32),'<f4')
                f.seek(4000,1)
            d,pages=struct.unpack('<ii',f.read(8))
            f.seek(pages*(5124 if modern else 4100),1)
            x,y,w,b=struct.unpack('<4i',f.read(16))
            if modern and w*b:
                relief[y:y+b,x:x+w]=np.frombuffer(f.read(w*b*4),'<f4').reshape(b,w)
            elif w*b:
                patch=np.frombuffer(f.read(w*b*8),'<f4').reshape(b,w,2)
                relief[y:y+b,x:x+w]=patch[:,:,1]
            yield (h,hair,z,relief,stats) if telemetry else (h,hair,z,relief)


def movie(scene,track,dest,width=720,cut=None):
    args=[ROOT/'canvas-view',scene,track,str(width)]
    if cut is not None:
        args.append(str(cut))
    with subprocess.Popen(args,stdout=subprocess.PIPE) as proc:
        try:
            subprocess.run(['ffmpeg','-n','-v','error','-f','rawvideo','-s',f'{width}x{width}',
                            '-r','24','-pix_fmt','rgb24','-i','-','-c:v','libx264','-pix_fmt',
                            'yuv420p','-crf','17','-movflags','+faststart',dest],
                           stdin=proc.stdout, check=True)
        finally:
            proc.stdout.close()
        if proc.wait():
            raise RuntimeError('Rendering failed')


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('source',type=Path)
    cli.add_argument('output',type=Path)
    cli.add_argument('--support',default='tight',choices=['rigid','tight','loose'])
    cli.add_argument('--density',type=int,default=16,choices=[4,8,16,32])
    cli.add_argument('--track',type=Path,help='Render a scene instead of capturing one')
    cli.add_argument('--cut',type=float,help='Cutaway Y for a front-facing camera')
    opts=cli.parse_args()
    if opts.track:
        movie(opts.source,opts.track,opts.output,cut=opts.cut)
    elif opts.source.suffix=='.json':
        from artist import Project
        from_project(Project.model_validate_json(opts.source.read_bytes()),opts.output,
                     opts.support,opts.density)
    else:
        capture(opts.source.read_text(),opts.output,opts.support,opts.density)
