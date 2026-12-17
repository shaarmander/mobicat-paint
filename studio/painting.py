"""Plan oil gestures from ordered brush intentions. Coordinates are quarter millimeters."""
from collections import Counter
import math
import numpy as np
from .routing import length
from .workflow import DEFAULT_STYLE, prepare

def color(m):
    return np.mean([list(bytes.fromhex(x)) for x in (m['paint'],m.get('other') or m['paint'])],axis=0)

def width(m):
    return max(p[2] for p in m['path'])

def at(m,t):
    p=np.array(m['path'],float)
    arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p[:,:2],axis=0),axis=1))]
    return np.array([np.interp(t*arc[-1],arc,c) for c in p.T]).T

def bridge(m,prior,style):
    """Rank pairs of nearby wet ribbons and cross only the shared edge.
    In the direction of the stroke, drift from its interior toward the older
    color and lift there. Do not join isolated shapes across gaps.
    """
    if width(m)<18 or length(m)<42 or m.get('close'):return None
    broad=style=='atmosphere'
    if not broad and width(m)<25:return None
    a=at(m,np.linspace(.11,.89,21))
    tang=np.gradient(a[:,:2],axis=0)
    tang/=np.maximum(.001,np.linalg.norm(tang,axis=1)[:,None])
    best=None
    for age,other in enumerate(reversed(prior[-9:])):
        if width(other)<.46*width(m) or width(other)<15:continue
        contrast=np.linalg.norm(color(m)-color(other))
        if not 12<contrast<(235 if broad else 166):continue
        b=at(other,np.linspace(.01,.99,45))
        delta=b[None,:,:2]-a[:,None,:2]
        near=np.argmin((delta**2).sum(axis=2),axis=1)
        offset=delta[np.arange(len(a)),near]
        gap=np.linalg.norm(offset,axis=1)
        side=offset[:,1]*tang[:,0]-offset[:,0]*tang[:,1]
        ratio=gap/(.5*(a[:,2]+b[near,2]))
        ok=(ratio>.31)&(ratio<.98)&(abs(side)>.76*gap)&(a[:,2]>13)
        for sign in (-1,1):
            good=np.where(ok&(side*sign>0))[0]
            for ids in np.split(good,np.where(np.diff(good)>1)[0]+1):
                if len(ids)<5:continue
                span=length(m)*.78*(len(ids)-1)/20
                if span<max(24,.57*width(m)):continue
                # A raking, tapered arc. The brush crosses the exposed boundary
                # obliquely near its middle, never spanning the full seam.
                k=np.rint(np.linspace(ids[0],ids[-1],5)).astype(int)
                w=a[k,2]
                f=np.array([.18,.34,.50,.63,.71])
                normal=np.c_[-tang[k,1],tang[k,0]]*sign
                p=a[k,:2]+normal*np.minimum(f*w,abs(side[k])*.98)[:,None]
                if np.any((p<4)|(p>996)):continue
                size=min((.56 if broad else .40)*np.median(w),47,.5*span)
                if size<7:continue
                path=np.c_[p,np.array([.63,1,.89,.60,.12])*size].round(2).tolist()
                score=min(span,220)*min(contrast,100)**.5/(1+.22*age)
                if best is None or score>best[0]:best=(score,path,other)
    return best

def _passages(marks,budget,styles=None):
    """Keep composition order and explicit controls. Spend spare gestures only
    on shared edges. Priority is per-pair independent of the stroke number."""
    if len(marks)>budget:raise ValueError('Gesture budget exceeded')
    styles=styles or {}
    proposals=[];history=[];last=None;actions=[]
    for i,m in enumerate(marks):
        part=m.get('part','')
        if last!=part:history=[];last=part
        style=styles.get(part,'model')
        w=width(m);v=color(m);light=np.dot(v,[.25,.65,.10])
        fixed=any(k in m for k in ('action','wipe','supply_ul','brush','exchange','wait_s','speed','body')) or m['load']==0
        if fixed:
            actions.append(dict(m,action=m.get('action','manual'),origin=i))
        else:
            # Select the edge treatment before introducing an extra pass.
            accent=w<=8 or (light>158 and w<23) or (light>198 and w<36)
            key='accent' if accent else 'block' if w>=48 else 'model'
            if not accent and not m.get('close') and style!='hard' and 11<w<38:
                # A broken, lightly charged stroke can turn a plane of a similar
                # hue. Reserve full loads for boundaries and hard silhouettes.
                mid=at(m,.5)
                for under in history[-4:][::-1]:
                    points=at(under,np.linspace(0,1,20))
                    inside=(np.linalg.norm(points[:,:2]-mid[:2],axis=1)<points[:,2]*.39)
                    if inside.any() and 10<np.linalg.norm(color(under)-v)<56:
                        key='scumble';break
            z=dict(m,action=key,origin=i,brush='detail' if accent else 'body')
            if key=='accent':z.update(wipe=1.,exchange=.055,speed=97,body=.76)
            elif key=='scumble':z.update(load=round(m['load']*.43,2),pressure=.74,speed=104,body=.71,exchange=1.12)
            else:z.update(speed=112 if key=='model' else 142,exchange=.80 if key=='model' else .56)
            actions.append(z)
            if style!='hard' and not accent and key!='scumble':
                proposal=bridge(m,history,style)
                if proposal:
                    priority,path,pair=proposal
                    name='blend' if style=='atmosphere' else 'feather'
                    proposals.append((priority*(1.6 if name=='blend' else 1),i,
                        dict(part=part,origin=i,action=name,path=path,tool='filbert',
                             brush='softener',paint=m['paint'],other=None,load=0,
                             pressure=.82 if name=='blend' else .64,speed=64 if name=='blend' else 90,
                             body=.49,exchange=1.2,wipe=1.,close=False)))
        history.append(m)
    spare=min(budget-len(marks),max(1,round(len(marks)*.08)))
    picks={};counts=Counter()
    for _,i,passage in sorted(proposals,reverse=True):
        if len(picks)>=spare:break
        part=passage['part']
        if counts[part]>=(12 if passage['action']=='blend' else 6):continue
        picks[i]=passage;counts[part]+=1
    result=[]
    for i,z in enumerate(actions):
        result.append(z)
        if i in picks:result.append(picks[i])
    return result

def direct_oil(marks, budget, styles, ground, body):
    """Charge, pull and mix in one gesture. Grouped rakes are thinned by
    the drawing before planning. Preserve traditional fine dry accents."""
    plan=_passages(marks,budget,styles)
    out=[]
    for m in plan:
        role=m['part']
        if m['load']<=0 or m['action'] in ('manual','pour'):
            out.append(m)
            continue
        if role==ground:
            m=dict(m,action='stain',load=14,exchange=0,wipe=1,brush='ground')
        elif role in body and m['action'] in ('block','model','scumble','rake'):
            rake=m['action']=='rake'
            bright=np.dot(color(m),[.25,.65,.1])>137
            if role=='Air':
                factor=.38
            elif role=='Mass':
                factor=.46
            elif rake:
                factor=.72
            else:
                factor=.68 if not bright else .82
            if m.get('shot'):factor=.94
            exchange=.66 if bright or m.get('shot') else 1.46
            m=dict(m, action='comb' if rake else 'turn',
                   load=round(m['load']*factor,2),body=.47,exchange=exchange,
                   speed=88 if rake else 101,brush='warm' if bright else 'earth')
        out.append(m)
    return out

def plan_oil(marks, budget=None, styles=None, *, style=DEFAULT_STYLE, ground='Ground',
             body=None, preserve_order=False, report=None, technique='classic'):
    """Default planner for new paintings. Use layered for the original build-up."""
    rows,limit=prepare(list(marks),style,budget,report,preserve_order)
    if technique not in ('classic','modeled'):
        raise ValueError('Unknown painting technique')
    if technique=='modeled' and style=='wet':
        from .modeling import model
        return model(rows,limit,styles or {},ground)
    if style=='layered':
        return _passages(rows,limit,styles)
    if body is None:
        body={m['part'] for m in rows}
    return direct_oil(rows,limit,styles or {},ground,body)
