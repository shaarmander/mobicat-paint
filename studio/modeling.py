"""Model form in a passage, then review selected edges on the live canvas."""
from itertools import groupby
import numpy as np
from .painting import at, width, color
from .routing import length
from .workflow import footprint

EDGES = ('hard', 'soft', 'lost', 'broken')
CONTROLS = ('action','brush','wipe','exchange','body','speed','supply_ul','wait_s')

def treatment(m, styles):
    if 'edge' in m:
        if m['edge'] not in EDGES:
            raise ValueError('edge must be hard, soft, lost or broken')
        return m['edge']
    if m.get('action') == 'accent' or m.get('close'):
        return 'hard'
    style = styles.get(m['part'])
    if style in EDGES:
        return style
    if m.get('action') == 'rake':
        return 'broken'
    if width(m) < 6:
        return 'hard'
    return 'lost' if style == 'atmosphere' else 'soft'

def charge(m, edge, ground):
    """Preserve explicit controls. Light shapes need enough body over dark paint."""
    if any(k in m for k in CONTROLS) or m['load'] == 0:
        return dict(m, action=m.get('action','manual'))
    if m['part'] == ground:
        return dict(m,action='stain',load=min(m['load'],14),exchange=0,wipe=1,brush='ground')
    if edge == 'hard':
        return dict(m,action='accent',brush='detail',exchange=.055,speed=97,body=.76,wipe=1)
    bright = color(m) @ [.25,.65,.1] > 151
    broken = edge == 'broken'
    # A two-color load puts the chosen half-tone on one shoulder of the brush.
    tone = m.get('halftone',m.get('other'))
    factor = .86 if bright else .73
    if edge == 'lost':
        factor *= .84
    return dict(m, other=tone, action='comb' if broken else 'turn', touchdown=not broken,
                brush='light' if bright else 'earth', speed=85 if width(m)<58 else 106,
                exchange=.88 if bright else 1.35, body=.44,
                load=round(m['load']*factor,3))

def crossing(m, side, t):
    """An oblique filbert crossing one shoulder, with a short tapered exit."""
    a,p,b = at(m,np.array([t-.07,t,t+.07]))
    direction = b[:2]-a[:2]
    size = np.linalg.norm(direction)
    if size < 1 or p[2] < 9:
        return
    along = direction / size
    normal = side * np.array([-along[1],along[0]])
    span = min(44, .76*p[2], .48*length(m))
    center = p[:2] + .34*p[2]*normal
    shape = [(-.37,-.64,.43),(-.18,-.30,.91),(.03,.02,1),(.21,.38,.63),(.28,.69,.16)]
    path = np.array([[*(center+span*(x*along+y*normal)),1.18*span*w] for x,y,w in shape])
    if np.any((path[:,:2]<2)|(path[:,:2]>998)):
        return
    return dict(part=m['part'],tool='filbert',brush='softener',origin=m['origin'],
                path=path.round(3).tolist(),paint=m['paint'],other=None,
                edge=m['edge'],action='lose' if m['edge']=='lost' else 'soften',
                load=0,pressure=.79,speed=72,wipe=1,exchange=1.28,body=.39,close=False)

def repeated_arc(m, history):
    """Look for successive scaled or rotated copies of one curved highlight."""
    if width(m)<10 or length(m)<36 or color(m).mean()<135:
        return False
    xy=at(m,np.linspace(0,1,11))[:,:2]
    z=xy[:,0]+1j*xy[:,1]
    chord=z[-1]-z[0]
    if abs(chord)<8:
        return False
    shape=(z-z[0])/chord
    if np.max(abs(shape.imag))<.23:
        return False
    matches=sum(np.max(abs(shape-s))<.09 for s in history[-14:])
    history.append(shape)
    return matches>=2


def model(rows, limit, styles, ground):
    """Review at passage boundaries. An overlapping crisp feature vetoes a sweep."""
    actions, options = [], []
    protect = np.zeros((128,128),bool)
    for part, group in groupby(enumerate(rows),key=lambda pair:pair[1]['part']):
        candidates = []
        curves = []
        for i,m in group:
            edge = treatment(m,styles)
            z = charge(dict(m,edge=edge,origin=i),edge,ground)
            if (edge in ('soft','lost') and z['action']=='turn'
                    and not any(k in m for k in CONTROLS) and repeated_arc(m,curves)):
                # Vary emphasis while retaining the authored path and pigment.
                z.update(load=round(z['load']*.71,3),exchange=1.4,repeat=True)
            actions.append(z)
            if z['load']<=0 or part==ground:
                continue
            if edge=='hard' or z['action']=='accent' or z.get('close'):
                protect |= footprint(z,128)
                continue
            if any(k in m for k in CONTROLS) or edge=='broken' or z['action']!='turn' or length(z)<28 or width(z)<12:
                continue
            # Pick spatially separate places on opposite sides of a longer stroke.
            lost = edge=='lost'
            segments = (.34,.68) if length(z)>max(105,width(z)*2.5) else (.49,)
            for j,t in enumerate(segments):
                q = crossing(z,(-1)**(i+j),t)
                if q:
                    priority = min(width(z),52)**.5 * (1.5 if lost else 1) / (1+.45*j)
                    candidates.append((priority,q))
        for priority,q in candidates:
            if np.any(footprint(q,128)&protect):
                continue
            options.append((priority,len(actions)-1,q))
            if q['action']=='lose':
                # A separate return pass revisits the boundary after the first
                # transfer. It must independently improve the painted surface.
                rev = [p[:] for p in reversed(q['path'])]
                for p,scale in zip(rev,(.4,.8,1,.6,.1)):
                    p[2]=round(scale*width(q),3)
                options.append((priority*.73,len(actions)-1,dict(q,path=rev,action='scrub')))
    spare = min(limit-len(actions),round(.39*len(actions)))
    add = {}
    # Diminishing priority within a passage stops a large, soft background
    # exhausting the budget before smaller facial planes are considered.
    ranks = {}
    ranked = []
    for priority,after,q in sorted(options,key=lambda item:-item[0]):
        n = ranks.get(after,0)
        ranked.append((priority/(1+.22*n),after,q))
        ranks[after] = n+1
    for _,after,q in sorted(ranked,key=lambda item:-item[0])[:spare]:
        add.setdefault(after,[]).append(q)
    return [item for i,m in enumerate(actions) for item in [m,*add.get(i,[])]]
