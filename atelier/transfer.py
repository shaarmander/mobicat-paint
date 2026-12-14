"""Measure a previously learned flow across six more wet passages.

Freeze the notebook. Both proposals see the same starting material for each
pair. Record their errors even if keeping the learned setting would be worse.
"""
from pathlib import Path
import argparse
import json
import statistics
from .easel import Easel
from .director import Artist,Goal
from .experience import Notebook

def evaluate(root):
    book=Notebook(root/'memory.db')
    out=root/'transfer'
    cases=[('124064','fff5cb',.58,0),('1b5963','ffdb86',.72,2),
           ('395490','ffe3be',.76,-1),('52486a','ffe9d8',.56,1),
           ('356476','ffbb80',.80,-2),('104b5f','fff3d1',.65,0)]
    rows=[]
    with Easel(out,156,'142f49') as s:
        a=Artist(s,book,'Transfer checks')
        for i,(blue,cream,weight,angle) in enumerate(cases):
            y=18+i*24
            s.apply(s.mark(blue,18,19,y,66,y+angle,95,y,136,y-1,
                        tool='soft',pressure=weight,speed=126))
            goal=Goal('reflected light',(59,y-2.5,89,y+2.5),.32,11)
            result=a.choose(goal,cream,4,50,y-angle,75,y,100,y+angle,
                            flows=(100,),learn=False)
            known=result['source']
            def error(flow):
                r=next(e for e in result['errors'] if e['flow']==flow)
                return abs(r['color_step']-goal.amount)
            rows.append(dict(ground=blue,paint=cream,from_lesson=known['id'] if known else None,
                            learned_error=error(known['flow']) if known else None,
                            default_error=error(100),chosen=result['chosen']))
        s.checkpoint('Six wet passages')
    tests=[r for r in rows if r['from_lesson']]
    summary=dict(total=len(cases),matches=len(tests),
                 wins=sum(r['learned_error']<r['default_error'] for r in tests),
                 means={k:statistics.mean(r[k] for r in tests) if tests else None
                        for k in ('default_error','learned_error')})
    print(summary)
    (out/'report.json').write_text(json.dumps(dict(pairs=rows,summary=summary),indent=2))


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('directory',type=Path)
    evaluate(cli.parse_args().directory)
