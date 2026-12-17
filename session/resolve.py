"""Materialize the actual choices for the renderer, including physical controls."""
from pathlib import Path
import json,csv
def resolve():
    proposals=Path('marks.jsonl').read_text()
    moves=[json.loads(s) for s in proposals.splitlines()]
    with open('decisions.csv') as f: choices=list(csv.DictReader(f))
    if len(choices)!=len(moves):raise ValueError('Incomplete solver trace')
    live=bool(moves and "gesture" in moves[0])
    if live:
        with open('atelier.csv') as f: diary=list(csv.DictReader(f))
    accepted=[];heroes=[]
    for m,d in zip(moves,choices):
        if int(d['index'])<0:continue
        assert int(d['index'])==len(accepted)
        if m.get('close'):heroes.append(len(accepted))
        for k in ['pressure','speed','wipe','exchange','load']:m[k]=float(d[k])
        if live:
            r=diary[len(accepted)]
            assert int(r["index"])==len(accepted)
            m["gesture"]["offset"]=float(r["offset"])
            m["dip_ul"]=float(r["dip_ul"])
            if m["load"]>0:
                m["paint"],m["other"]=(format(int(r[x]),'06x') for x in ("left","right"))
        accepted.append(m)
    Path('proposals.jsonl').write_text(proposals)
    Path('marks.jsonl').write_text(''.join(json.dumps(m,separators=(',',':'))+'\n' for m in accepted))
    if json.loads(Path('macros.json').read_text()):Path('macros.json').write_text(json.dumps(heroes))
    print(len(accepted),'gestures from',len(moves),'proposals',heroes)
if __name__=='__main__':resolve()
