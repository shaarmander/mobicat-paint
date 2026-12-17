"""Seven tube paints, two-sided knife mixes and continuous brush gestures."""
from functools import lru_cache
from pathlib import Path
import numpy as np
from scipy.optimize import minimize
from studio.oil import spectrum

TUBES = ('ffffff','ffcb28','f1381c','80312a','2130bb','1eaf78','06060a')
PIGMENTS = np.array([spectrum(x) for x in TUBES])

@lru_cache(None)
def recipe(hex_color):
    # Constrain the fit to the convex hull of the actual tube spectra.
    # Relative errors matter most at low absorption (the light mixtures).
    k = spectrum(hex_color)
    A = (PIGMENTS-k) / (.075+k)
    Q = A @ A.T
    Q /= max(1., Q.max())
    result = minimize(lambda x: x @ Q @ x, np.eye(7)[0], jac=lambda x: 2*Q@x,
                      constraints=dict(type='eq',fun=lambda x:x.sum()-1,jac=lambda x:np.ones(7)),
                      bounds=[(0.,1.)]*7,method='SLSQP',tol=1e-14,options={'maxiter':160})
    if not result.success:
        raise ValueError((hex_color,result.message))
    a = np.maximum(0,result.x)
    return a / a.sum()

def gesture(m):
    # A signed roll, lean and pressure curve at landing, belly and release.
    seed = m.get('origin',0)
    sign = 1 if seed%2 else -1
    amp = dict(flat=28,filbert=33,round=17,liner=9).get(m['tool'],0)
    # Cover large uninterrupted ground planes with the face of the flat.
    if m['tool']=='flat' and max(q[2] for q in m['path'])>145: amp=4
    broken = m.get('edge')=='broken'
    if broken: amp*=1.35
    if m.get('action')=='accent':amp*=.7
    return dict(roll=[-sign*amp*.53, sign*amp*.22, sign*amp],
                lean=[28,39 if broken else 32,24],
                force=[.91,1.08,.61 if broken else .78])

def arrange(moves):
    """Set aside brushes by value. Anticipate the next compatible pulls."""
    queues={}
    for m in moves:
        m["gesture"]=gesture(m)
        if m["load"]<=0 or m["action"] not in ("comb","turn"):continue
        col=np.frombuffer(bytes.fromhex(m["paint"]),"u1").astype(float)
        band=int(col @ [.24,.68,.08]//52)
        if m.get("brush") in ("light","earth"):
            m["brush"]=f"value-{band}"
        points=np.array(m["path"])
        span=np.linalg.norm(np.diff(points[:,:2],axis=0),axis=1)
        dose=np.dot(span,(points[1:,2]+points[:-1,2])/2)*m["load"]
        queues.setdefault((m["tool"],m.get("brush",0)),[]).append((m,col,dose))
    for queue in queues.values():
        for i,(m,col,dose) in enumerate(queue):
            extra=0.
            for other,color,amount in queue[i+1:i+4]:
                if np.linalg.norm(col-color)>52:break
                extra+=amount/max(1.,dose)
            m["gesture"]["reserve"]=min(2.3,extra)

def write(moves):
    with open('recipes.txt','w') as out:
        for a in PIGMENTS: print(*a,file=out)
        for m in moves:
            a,b=recipe(m['paint']),recipe(m.get('other') or m['paint'])
            g=m['gesture']
            print(*a,*b,*g['roll'],*g['lean'],*g['force'],g.get('reserve',0),file=out)
