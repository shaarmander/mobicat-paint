"""Low-level motions. A path is an artist-authored polyline in board units."""
from dataclasses import dataclass
from pathlib import Path
import hashlib
import re
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
ENGINE = ROOT / 'practice-paint'
# Exact rack from Night Watch. Width, head, material, representative hairs, wear.
RACK = {
    'sky': (63.6, 'flat', 'nylon', 83, 0),
    'belly': (41.7, 'filbert', 'mixed', 52, 0),
    'haze': (35.7, 'mop', 'goat', 46, 0),
    'soft': (27., 'filbert', 'sable', 39, 0),
    'edge': (15.6, 'filbert', 'nylon', 25, 0),
    'fan': (10.8, 'fan', 'hog', 16, .4),
    'round': (10.2, 'round', 'nylon', 18, 0),
    'tip': (4.2, 'round', 'sable', 10, 0),
    'pen': (1.5, 'rigger', 'sable', 5, 0),
}
PREFIX = 'support tight 4\noil_solver 1000\nprime 0 1000 .91\n'
GROUNDS = {
    'dry': '',
    'wet': 'coat 452 452 548 548 163c54 .54 .75 0 .04',
    'ridges': 'coat 452 452 548 548 163c54 1.68 .78 1 .67',
}
SETUP = 'surface3d\nrecipe .53 .58 1\nlift_mm .88\nmotor firm\n'
INK = {'dry':'16466c','wet':'ffe39a','ridges':'ffe39a'}

def fingerprint():
    h=hashlib.sha256()
    for p in sorted([*ROOT.glob('*.h'),ROOT/'mobicat-paint.cpp',
                     ROOT/'practice/portrait.patch',ROOT/'practice/station.h',
                     Path(__file__),ROOT/'practice/measure.py']):
        h.update(p.read_bytes())
    return h.hexdigest()

@dataclass(frozen=True)
class Move:
    brush: str
    pressure: float = .73
    tilt: float = 18
    roll: float = 0
    turn: float = 0
    speed: float = 70  # mm/s through the intended mark
    dose: float = 1.7
    profile: str = 'even'

    def gesture(self,path,ink,other=None, *, service=True, tempo=1):
        if not all(re.fullmatch('[a-fA-F0-9]{6}',c) for c in [ink]+([other] if other else [])):
            raise ValueError('Use six hexadecimal digits per pigment')
        d,head,hair,n,wear=RACK[self.brush]
        pts=np.asarray(path,float)
        if pts.ndim!=2 or pts.shape[1]!=2 or not np.isfinite(pts).all() or len(pts)<2:
            raise ValueError('Supply a path with two or more XY points')
        arc=np.r_[0,np.linalg.norm(np.diff(pts,axis=0),axis=1).cumsum()]
        if np.min(np.diff(arc))<1e-4:
            raise ValueError('Consecutive points must differ')
        ms=max(65,round(250*arc[-1]/self.speed))
        if ms>30000:raise ValueError('Divide long gestures')
        # Time keys for pressure and roll can move independently of XY.
        s=np.array([0,.08,.20,.42,.59,.73,.84,.92,1])
        curve={'even':[.65,.95,1,1,1,1,1,.85,0],
               'point':[.76,1,1,.84,.57,.38,.25,.14,0],
               'leaf':[.13,.31,.68,1,.97,.68,.37,.18,0],
               'chisel':[.92,1,1,1,1,1,.95,.94,0]}[self.profile]
        t=np.unique(np.rint(ms*np.r_[s,arc/arc[-1]]).astype(int))/ms
        xy=np.array([np.interp(t,arc/arc[-1],a) for a in pts.T]).T
        tangent=np.gradient(xy,t,axis=0)
        yaw=np.degrees(np.unwrap(np.arctan2(tangent[:,1],tangent[:,0])))
        pressure=self.pressure*np.interp(t,s,curve)
        roll=self.roll+self.turn*(t*t*(3-2*t))
        out=[f'fibers {n}',f'tool {self.brush} {d} {head} {hair} {wear}']
        if service:
            out.extend(['rinse',f'side_dip {other} 0 {ink} {self.dose}' if other
                        else f'dip {ink} {self.dose}'])
        out.extend([f'!{tempo}', 'brush 1 .24 .86 0 0 .13 1',
                    f'gesture {self.profile} carry 100 {d} {ms}'])
        for f,(x,y),p,a,r in zip(t,xy,pressure,yaw,roll):
            out.append(f'at {100*f:.7f} {x:.5f} {y:.5f} {p:.5f} {a:.4f} {self.tilt} {r:.3f}')
        return '\n'.join([*out,'end',''])

def score(ground,actions,study=False):
    return ('' if study else PREFIX)+SETUP+GROUNDS[ground]+'\n'+actions
