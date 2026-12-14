"""A small, inspectable inverse model. Select a physical gesture from swatches."""
from dataclasses import dataclass, asdict
import json
from pathlib import Path
import numpy as np
from .brushes import RACK, GROUNDS, Move, fingerprint, score
from .measure import STATIONS, line

# Average three transverse sections around each width request.
def profile(samples):
    return np.array([np.mean(samples[i-1:i+2]) for i in (2,8,14)])

@dataclass(frozen=True)
class Intent:
    widths: tuple[float,float,float]     # visible mm near 20%, 50%, 80%
    ground: str = 'dry'
    fill: float = .99                   # fraction of envelope occupied
    brush: str | None = None            # pin a tool when the artist insists
    split: bool = False
    edge: str | None = None             # prefer smoother left or right bank

    def __post_init__(self):
        if len(self.widths)!=3 or not all(0<w<=25 for w in self.widths):
            raise ValueError('Three positive widths in mm required')
        if self.ground not in GROUNDS or not 0<=self.fill<=1:
            raise ValueError('Unknown ground or invalid fill')
        if self.brush and self.brush not in RACK:raise ValueError('Unknown brush')
        if self.edge not in (None,'left','right'):raise ValueError('Unknown edge')

@dataclass
class Plan:
    move: Move
    path: list
    source: int | None
    predicted: list
    warnings: list
    intent: Intent

    def actions(self,ink,other=None,tempo=1,service=True):
        if bool(other)!=self.intent.split:raise ValueError('Split load requires two colors')
        return self.move.gesture(self.path,ink,other,tempo=tempo,service=service)

    def paint(self,ink,other=None,tempo=1):
        return score(self.intent.ground,self.actions(ink,other,tempo))

def uncalibrated(intent,path):
    """A control that already knows basic pressure shaping and nominal sizes."""
    a,b,c=intent.widths
    name=intent.brush or min(RACK,key=lambda x:abs(.25*RACK[x][0]-max(a,b,c)))
    mode='leaf' if b>1.15*max(a,c) else 'point' if c<.7*a else 'even'
    return Plan(Move(name,profile=mode),path,None,[],[],intent)

def translate(path,offsets):
    # Offset the hand opposite the measured lateral drift. Retain the artist's
    # knots, including straight paths that only have two points.
    p=np.asarray(path,float)
    s=np.r_[0,np.linalg.norm(np.diff(p,axis=0),axis=1).cumsum()]
    if s[-1]<1 or np.any(np.diff(s)<=0):raise ValueError('Degenerate path')
    u=np.unique(np.r_[0,.2,.5,.8,1,s/s[-1]])
    pos=line(p,u)
    v=np.gradient(pos,u,axis=0)
    perp=np.column_stack((-v[:,1],v[:,0]))/np.maximum(1.e-6,np.linalg.norm(v,axis=1)[:,None])
    return (pos-4*perp*np.interp(u,[.2,.5,.8],offsets)[:,None]).tolist()

def edge_cost(o,side):
    if not side:return 0
    bank=np.array(o['centers'])+(.5 if side=='right' else -.5)*np.array(o['widths'])
    return float(np.median(abs(np.diff(bank,2))))

class PracticeBook:
    def __init__(self,path):
        data=json.loads(Path(path).read_text())
        if data['version']!=1 or data['profile']!=fingerprint():
            raise ValueError('Recalibrate for this engine revision')
        self.rows=data['swatches']
        self.short=data.get('short',[])

    def endpoints(self,m,path,length):
        # Invert the measured motion of each end. One predictor-corrector
        # step accounts for the resulting change to stroke duration.
        trials=[r for r in self.short if r['move']['brush']==m.brush
                and r['move']['profile']==m.profile]
        if not trials:return path
        p=min(trials,key=lambda r:abs(r['move']['pressure']-m.pressure))['move']['pressure']
        trials=sorted([r for r in trials if r['move']['pressure']==p],key=lambda r:r['length'])
        def drift(d):
            return np.array([np.interp(d,[r['length'] for r in trials],[r[k] for r in trials])
                             for k in ('start','end')])
        a,b=drift(length)
        a,b=drift(length+a-b)
        pts=np.array(path)
        s=np.r_[0,np.linalg.norm(np.diff(pts,axis=0),axis=1).cumsum()]
        axis=(pts[-1]-pts[0])/max(1.e-6,np.linalg.norm(pts[-1]-pts[0]))
        shift=np.clip(a+(b-a)*s/s[-1],-.48*length,.48*length)
        return (pts-shift[:,None]*axis).tolist()

    def plan(self,intent,path):
        goal=np.asarray(intent.widths)
        candidates=[]
        for row in self.rows:
            m=Move(**row['move'])
            if row['ground']!=intent.ground or row['kind']!=('split' if intent.split else 'single'):continue
            if intent.brush and m.brush!=intent.brush:continue
            o=row['observations'][0]
            if o['clipped'] or not o['contacts']:continue
            pred=profile(o['widths'])
            err=np.sqrt(np.mean(((pred-goal)/(.35+goal))**2))
            loss=err+.70*abs(o['fill']-intent.fill)+.26*(1-o['continuity'])
            loss+=.35*edge_cost(o,intent.edge)/(.35+goal.mean())
            candidates.append((loss,row,m,pred,err))
        if not candidates:raise ValueError('No measured gesture for that combination')
        _,row,m,pred,error=min(candidates,key=lambda item:item[0])
        o=row['observations'][0]
        offsets=np.clip(profile(o['centers']),-.35*goal,.35*goal)
        length=np.linalg.norm(np.diff(path,axis=0),axis=1).sum()*.25
        cautions=[]
        if error>.22:cautions.append('Weak width match')
        if not 8<=length<=16:cautions.append('Length outside practice range')
        if np.max(np.abs(np.diff(np.unwrap(np.arctan2(*np.diff(path,axis=0).T[::-1])))),initial=0)>.45:
            cautions.append('Tight turn outside practice range')
        hand=translate(path,offsets)
        if length<=6.5 and intent.ground=='dry':
            hand=self.endpoints(m,hand,length*4)
        return Plan(m,hand,row['id'],pred.tolist(),cautions,intent)

def main():
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path,help='New .paint file')
    parser.add_argument('--book',type=Path,default=Path(__file__).with_name('learned.json'))
    parser.add_argument('--widths',type=float,nargs=3,required=True,metavar=('EARLY','MIDDLE','LATE'))
    parser.add_argument('--path',type=json.loads,default=[[476,500],[524,500]],help='Board XY pairs as JSON')
    parser.add_argument('--ground',choices=GROUNDS,default='dry')
    parser.add_argument('--ink',default='a03e18')
    parser.add_argument('--second',help='Load a second color on the other side of the tuft')
    parser.add_argument('--brush',choices=RACK)
    parser.add_argument('--fill',type=float,default=.99)
    parser.add_argument('--smooth',choices=['left','right'])
    a=parser.parse_args()
    intent=Intent(tuple(a.widths),a.ground,a.fill,a.brush,bool(a.second),a.smooth)
    plan=PracticeBook(a.book).plan(intent,a.path)
    cmd=plan.paint(a.ink,a.second,tempo=16)
    with a.output.open('x') as out:out.write(cmd)
    print(json.dumps(asdict(plan),indent=2))

if __name__=='__main__':
    main()
