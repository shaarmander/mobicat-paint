"""Project the stage and create synchronized camera tracks for live capture."""
import json, math, sys
from pathlib import Path
import numpy as np
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from studio.easel.schedule import project

def ease(t):
    u=min(1,max(0,t))
    return u*u*(3-2*u)

def cameras(shots):
    total=sum(row[2] for row in shots)
    blank=sum(row[2] for row in shots if row[1]==0)
    if not (0<total<=2160 and blank>=2 and shots[-1][2]>1):
        raise ValueError('Expected studio exposures with blank opening and held finish, up to 90 s')
    finish=total-shots[-1][2]
    for f in range(total):
        push=ease(f/(blank-1))
        t=(f-finish)/(total-1-finish)
        detail=ease(t/.46)
        back=ease((t-.64)/.36)
        pan=ease((t-.18)/.61)
        z=.46+.324*push+.007*math.sin(f/127)+.69*detail-.52*back
        cx=711+4*math.sin(f/95)+detail*(-87+175*pan)-81*back
        cy=1154+3*math.sin(f/71)-216*detail+70*pan+14*back
        # A dolly affects a distant landscape less than the nearby easel.
        yield [z,cx,cy,1+.19*push+.14*detail-.11*back,(cx-711)*.19,(cy-1154)*.12]

def prepare(dest):
    cfg=json.loads((dest/'field.json').read_text())
    with Image.open(dest/'field.png') as image:
        if image.size!=(1422,2528):raise ValueError('Wrong stage size')
        (dest/'field.rgba').write_bytes(image.convert('RGBA').tobytes())
    np.savetxt(dest/'field.matrix',np.r_[project(cfg['face']),project(cfg['tray']),np.ravel(cfg['feet'])])
    lines=Path('exposures.txt').read_text().splitlines()
    shots=[list(map(int,row.split())) for row in lines[1:]]
    track=np.array(list(cameras(shots)))
    if len(track)!=int(Path('duration.txt').read_text()) or shots[-1][1]!=int(lines[0]):
        raise ValueError('Timeline mismatch')
    np.savetxt(dest/'camera.txt',track[:,:3])
    (dest/'camera.js').write_text('const track='+json.dumps(track[:,3:].round(5).tolist(),separators=(',',':'))+';\n')

if __name__=='__main__':prepare(Path(sys.argv[1]))
