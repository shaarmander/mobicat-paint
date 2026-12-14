"""Critique and commit actual oil outcomes. There is no target raster."""
from dataclasses import dataclass
import math
import numpy as np
from .vision import describe, response, luma

@dataclass(frozen=True)
class Goal:
    task:str
    box:tuple
    amount:float
    ceiling_um:float
    note:str=''
    def __post_init__(self):
        if not 0<=self.amount<=1 or not 0<self.ceiling_um<math.inf:raise ValueError('Invalid goal')

    def cost(self,reading):
        excess=max(0,reading['raise_um']/self.ceiling_um-1)
        return abs(self.amount-reading['color_step'])+.15*excess

def verify(proposed,actual):
    for name in ('rgb','height','mobile','strokes','ms','packets','deposit','pickup'):
        if not np.array_equal(getattr(proposed,name),getattr(actual,name)):
            raise RuntimeError(f'Committed {name} diverged from preview')


class Artist:
    def __init__(self,easel,book,source):
        self.s=easel
        self.book=book
        self.source=source

    def choose(self,goal,ink,width,*points,brush='round',pressure=.64,
               flows=(100,24,10,5,2),learn=True,recall=True,**kwargs):
        """A nearest-context proposal comes first. Test additional doses only
        when requested. Passing flows=() permits a genuine one-shot transfer.
        """
        if not isinstance(ink,str) or len(ink)!=6 or len(bytes.fromhex(ink))!=3:
            raise ValueError('Supply a six-digit paint color')
        s=self.s
        start=s.look()
        local=describe(start,goal.box)
        ctx=dict(task=goal.task,brush=brush,width=float(np.mean(width)),contact=pressure,
                 value=local['value'],wet=local['mobile_um'],amount=goal.amount,
                 light=float(luma(np.array(list(bytes.fromhex(ink))))))
        hits=self.book.recall(ctx) if recall else []
        options=list(dict.fromkeys(([hits[0]['flow']] if hits else [])+list(flows)))
        if not options:options=[100]
        folder=s.folder/f'choice-{len(s.history):03}'
        folder.mkdir()
        start.image(goal.box).save(folder/'before.png')
        def attempt(flow):
            if flow==0:return '',start
            action=s.mark(ink,width,*points,tool=brush,pressure=pressure,flow=flow,**kwargs)
            return action,s.look(action)
        trials=[]
        error=math.inf
        for flow in options:
            action,proposed=attempt(flow)
            stats=response(start,proposed,goal.box,ink)
            cost=goal.cost(stats)
            if cost<error:
                error,chosen,cmd,proposal=cost,flow,action,proposed
            trials.append((cost,flow,stats))
            proposed.image(goal.box).save(folder/f'flow-{flow}.png')
        if cmd:s.apply(cmd)
        committed=s.look()
        verify(proposal,committed)
        result=dict(chosen=chosen,errors=[dict(flow=f,cost=e,**r) for e,f,r in trials])
        lesson=None
        if learn and chosen and error<.18:
            lesson=self.book.remember(self.source,ctx,result,goal.note,
                                      start.image(goal.box),committed.image(goal.box))
        record=dict(kind='choice',index=start.strokes,task=goal.task,box=goal.box,context=ctx,
                    requested=goal.amount,ceiling=goal.ceiling_um,folder=folder.name,
                    source=hits[0] if hits else None,lesson=lesson,**result,**committed.stats())
        s._record(record)
        return record

    def edit(self,title,measure,options,tolerance=0,box=None):
        """Compositional judgment supplied by the artist. Lower loss wins.
        Keeping the present painting wins ties and tiny changes.
        """
        s=self.s
        old=s.look()
        if not math.isfinite(tolerance) or tolerance<0 or 'keep' in options:
            raise ValueError('Use nonnegative tolerance and reserve keep')
        def evaluate(panel):
            cost=float(measure(panel))
            if not 0<=cost<math.inf:raise ValueError('Expected nonnegative finite loss')
            return cost
        first=evaluate(old)
        crops={}
        if box:
            folder=s.folder/f'edit-{len(s.history):03}'
            folder.mkdir()
            old.image(box).save(folder/'keep.png')
            crops['keep']=folder.name+'/keep.png'
        best,choice,actions,proposed=first,'keep','',old
        evidence={'keep':first}
        if first>tolerance:
            for name,cmd in options.items():
                view=s.look(cmd)
                cost=evaluate(view)
                if box:
                    path=folder/f'trial-{len(crops)}.png'
                    view.image(box).save(path)
                    crops[name]=str(path.relative_to(s.folder))
                evidence[name]=cost
                if cost<best and cost<first-tolerance:
                    best,choice,actions,proposed=cost,name,cmd,view
        if actions:s.apply(actions)
        panel=s.look()
        verify(proposed,panel)
        record=dict(kind='edit',title=title,choice=choice,loss=evidence,box=box,crops=crops,
                    index=old.strokes,**panel.stats())
        s._record(record)
        return record
