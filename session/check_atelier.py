"""Check the committed painting, including reservoir debits and finite pigment."""
from collections import defaultdict
import csv,json,math
from pathlib import Path

def inspect(folder):
    root=Path(folder)
    def rows(name):
        with open(root/(name+'.csv')) as f:return list(csv.DictReader(f))
    def lines(name):
        return [json.loads(line) for line in (root/(name+'.jsonl')).read_text().splitlines()]
    diary=rows('atelier')
    decisions=rows('decisions')
    balance=rows('balance')
    marks=lines('marks')
    proposals=lines('proposals')
    chosen=[r for r in decisions if int(r['index'])>=0]
    assert len(marks)==len(balance)==len(diary)==len(chosen)==len(rows('trace'))
    assert len(proposals)==len(decisions)
    remaining=defaultdict(float)
    dips=carry=soft=adjusted=steered=0
    wells=set()
    for i,(r,b,m,d) in enumerate(zip(diary,balance,marks,chosen)):
        assert int(r['index'])==int(d['index'])==int(b['index'])==i
        key=int(r['brush'])
        dip,discard,retained,fed=(float(r[k]) for k in ('dip_ul','discard_ul','remaining_ul','delivered_ul'))
        assert all(math.isfinite(x) and x>=0 for x in (dip,discard,retained,fed))
        assert abs(remaining[key]+dip-discard-fed-retained)<1e-6
        assert abs(fed-float(b['fresh_ul']))<1e-6 and dip==m['dip_ul']
        remaining[key]=retained
        if m['load']==0:
            assert not (fed or dip)
            soft+=1
        else:
            if dip:dips+=1;wells.add(int(r['well']))
            elif fed:carry+=1
            assert abs(float(r['offset']))<=.07
            adjusted+=float(r['gain'])<.98
            steered+=abs(float(r['offset']))>.01
    print(dict(accepted=len(marks),rejected=len(proposals)-len(marks),dips=dips,
               reused=carry,soft=soft,wells=len(wells),lighter=adjusted,steered=steered))
    return carry

if __name__=='__main__':inspect('.')
