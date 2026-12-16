"""Report material movements. A returned volume can include paint lifted more than once."""
from pathlib import Path
import csv,json,sys
def measure(folder):
    base=Path(folder)
    with open(base/'balance.csv') as f:b=list(csv.DictReader(f))
    with open(base/'trace.csv') as f:t=list(csv.DictReader(f))
    with open(base/'marks.jsonl') as f:m=list(map(json.loads,f))
    assert len(m)==len(t)==len(b)
    def total(key,ids):return sum(float(b[i][key]) for i in ids)
    loaded=[i for i,d in enumerate(m) if d['load']>0]
    soft=[i for i,d in enumerate(m) if d['load']==0]
    def stats(ids):
        return dict(gestures=len(ids),fresh_ul=total('fresh_ul',ids),returned_ul=total('returned_ul',ids),
                    pickup_ul=total('pickup_ul',ids),visits_per_cell=sum(int(t[i]['native_contacts']) for i in ids)/6000**2)
    return dict(all=stats(range(len(m))),loaded=stats(loaded),unloaded=stats(soft))
if __name__=='__main__':
    for folder in sys.argv[1:] or ['.']:print(json.dumps(measure(folder),indent=2))
