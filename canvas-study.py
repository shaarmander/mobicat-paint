"""Render the three matched views with the same tracking path and clock."""
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse
import numpy as np
from canvas import capture, frames, movie, ROOT


def render(dest):
    dest.mkdir(parents=True,exist_ok=True)
    score=(ROOT/'Canvas.paint').read_text()
    with TemporaryDirectory(dir=dest) as tmp:
        base=Path(tmp)
        track=base/'section.txt'
        motion=None
        for kind in ('rigid','tight','loose'):
            scene=base/(kind+'.scene')
            capture(score,scene,kind)
            pose=[]
            data=[]
            for i,(h,b,z,_) in enumerate(frames(scene)):
                if h[1]==1:
                    pose.append(h[5:14])
                    data.append([i,h[2],max(0.,-z.min())])
            if motion is None:
                motion=np.array(pose)
                with track.open('w') as f:
                    for (i,_,_),p in zip(data,pose):
                        f.write(f'{i} {p[0]-34:.6f} 500 7 0 76 157\n')
            else:
                assert np.array_equal(pose,motion)
            with (dest/(kind+'.csv')).open('x') as f:
                np.savetxt(f,data,fmt='%i,%i,%.7f',
                           header='scene_frame,contacting_fibers,max_dip',comments='')
            movie(scene,track,dest/(kind+'.mp4'),cut=508)
            scene.unlink()


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('directory',type=Path)
    render(cli.parse_args().directory)
