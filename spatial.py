"""Replay a portable action history into a 3D scene stream."""
from artist import ENGINE, Tool, Stroke, Pause, Project, compile_actions
from pathlib import Path
import subprocess, tempfile, os, struct
import numpy as np

def capture(project, target, speed=4, rates=None, still=os.devnull):
    rates=rates or {}
    script=[f'motor {project.grip}']
    count=0
    held=None
    rack={}
    for a in project.actions:
        if isinstance(a,Pause):
            script.append(f'rest {float(np.float32(a.ms)*np.float32(.001))}')
            continue
        if isinstance(a,Stroke):
            count+=1
            rate=rates.get(count,min(speed,1.5) if a.ms<180 else speed)
            if not .05<=rate<=24:raise ValueError('Use 0.05 to 24 times speed')
            script.append(f'!{1/rate}')
        lines,held=compile_actions([a],rack,held)
        script.extend(lines)
        if held and held.head in ('sponge','rag','knife'):
            raise ValueError('The spatial camera currently takes fiber brushes only.')
    if not count:raise ValueError('Empty painting')
    with open(target,'xb') as out:
        out.write(struct.pack('=4sII',b'MPC1',project.size,count))
        out.flush()
        subprocess.run([ENGINE,str(project.size),still,'spatial',project.medium],
                       input=('\n'.join(script)+'\n').encode(),stdout=out,check=True)

def poses(path):
    """Read frame metadata without loading the whole scene."""
    with open(path,'rb') as fp:
        magic,size,count=struct.unpack('=4sII',fp.read(12))
        if magic!=b'MPC1':raise ValueError('Invalid spatial capture')
        while buf:=fp.read(60):
            h=np.frombuffer(buf,np.float32)
            xyz=np.frombuffer(fp.read(int(h[3])*124),np.float32).reshape(-1,31)
            tip=xyz[:,24:27].mean(0)*1000/size if len(xyz) else [500,500,0]
            l,t,w,b=struct.unpack('=4i',fp.read(16))
            fp.seek(w*b*5,1)
            yield [*h[:4],h[4]*1000/size,*tip]

def lens_keys(data, closeups=()):
    """Return [frame, target XYZ, azimuth, inclination from vertical, field width].
    Each optional close-up is (first stroke, last stroke, field width, azimuth, inclination).
    """
    def ease(t):
        t=np.clip(t,0,1)
        return t*t*(3-2*t)
    keys=[]
    finish=np.where(data[:,1]!=0)[0][-1]+1
    for i,row in enumerate(data):
        t=i/finish
        end=ease((i-finish+46)/93)
        az=(-21*np.cos(3.7*np.pi*t)+2)*(1-end)
        pitch=(37+8*np.cos(3*np.pi*t+.45))*(1-end)+7*end
        a,b=np.deg2rad([az,pitch])
        x,y=500+np.sin(a)*55,500+np.cos(a)*(56-48*end)
        # Frame all four corners including the near edge in perspective.
        span=0
        for dx in (-x,1000-x):
            for dy in (-y,1000-y):
                v=dx*np.sin(a)+dy*np.cos(a)
                extent=max(abs(dx*np.cos(a)-dy*np.sin(a)),abs(v*np.cos(b)))
                span=max(span,2.12*extent+v*np.sin(b)/1.65)
        keys.append([i,x,y,0,az,pitch,span])
    keys=np.array(keys)
    def smooth(v,r):
        kernel=np.hanning(2*r+1)
        return np.convolve(np.pad(v,r,mode='edge'),kernel/kernel.sum(),mode='valid')
    keys[:,6]=smooth(keys[:,6],23)+6
    for first,last,span,az,pitch in closeups:
        ids=np.flatnonzero((data[:,0]>=first)&(data[:,0]<=last)&(data[:,1]==1))
        if not len(ids):continue
        a,b=ids[0],ids[-1]
        tx,ty=[smooth(data[a:b+1,j],5) for j in (5,6)]
        for i in range(a,b+1):
            t=(i-a)/max(b-a,1)
            keys[i,1:]=[tx[i-a],ty[i-a],span*.102,az+16*(t-.5),pitch+4*np.cos(t*np.pi),span*(1-.066*np.sin(t*np.pi))]
    return keys

def export(project,path,speed=4,width=1080,rates=None,closeups=()):
    """Make a self-contained HTML replay or a square H.264 orbit film."""
    target=Path(path)
    if target.exists():raise FileExistsError(target)
    if target.suffix not in ('.html','.mp4'):raise ValueError('Choose .html or .mp4')
    if not 128<=width<=2048 or width%2:raise ValueError('Use an even width from 128 to 2048.')
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        scene=Path(tmp)/'painting.scene'
        result=Path(tmp)/target.name
        capture(project,scene,speed,rates)
        if target.suffix=='.html':
            from viewer import build
            build(scene,result)
        else:
            data=np.array(list(poses(scene)))
            track=Path(tmp)/'lens.txt'
            np.savetxt(track,lens_keys(data,closeups),fmt='%d %.4f %.4f %.4f %.4f %.4f %.4f')
            res=width*4//3
            with subprocess.Popen([ENGINE.with_name('view3d'),scene,track,str(res)],
                 stdout=subprocess.PIPE,env={'OMP_NUM_THREADS':'5',**os.environ}) as renderer:
                try:
                    subprocess.run(['ffmpeg','-nostdin','-v','error','-f','rawvideo','-pix_fmt','rgb24',
                        '-s',f'{res}x{res}','-r','24','-i','-','-vf',
                        f'scale={width}:{width}:flags=lanczos:out_color_matrix=bt709,format=yuv420p',
                        '-c:v','libx264','-preset','veryfast','-crf','16','-colorspace','bt709',
                        '-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',result],
                        stdin=renderer.stdout,check=True)
                finally:renderer.stdout.close()
                if renderer.wait():raise RuntimeError('3D renderer failed')
        os.link(result,target)
    return target

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('checkpoint',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('--speed',type=float,default=4)
    parser.add_argument('--width',type=int,default=1080)
    args=parser.parse_args()
    export(Project.model_validate_json(args.checkpoint.read_bytes()),args.output,args.speed,args.width)
