"""Select fresh-paint shots by visible area and contrast on the solved canvas."""
import csv, json
import numpy as np
from pathlib import Path

def difference(i):
    def channels(s):
        mapped=np.memmap('patch'+str(i)+s,mode='r',dtype='u1',offset=16).reshape(-1,8)
        return mapped[::7,:3].astype('i2')
    delta=np.max(np.abs(channels('b')-channels('a')),axis=1)
    return float(np.maximum(0,delta-15).sum())

if json.load(open('macros.json')):
    moves=list(map(json.loads,open('marks.jsonl')))
    ledger=list(csv.DictReader(open('balance.csv')))
    best={}
    for i,m in enumerate(moves):
        if not m.get('close') or m['load']<=0 or float(ledger[i]['fresh_ul'])<=0:continue
        name=m['shot']
        val=difference(i)
        if val>0:best[name]=max(best.get(name,(0,-1)),(val,i))
    # The brow and cheek occupy the same editorial beat.
    if 'cheek' in best and 'brow' in best:
        del best[min(['cheek','brow'],key=best.get)]
    selected=sorted(i for _,i in best.values())
    if len(selected)!=8:raise ValueError('Expected eight distinct visible deposits')
    for i in selected:print(i,moves[i]['shot'],ledger[i]['fresh_ul'],'uL')
    Path('macros.json').write_text(json.dumps(selected))
