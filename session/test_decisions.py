"""Integration checks on the scored study and committed material transfers."""
import csv,json
from pathlib import Path
from collections import Counter
import numpy as np
def table(name):
    with open(name+'.csv') as f:return list(csv.DictReader(f))
def read(name):
    return list(map(json.loads,Path(name+'.jsonl').read_text().splitlines()))
wet=json.loads(Path('plan.json').read_text())['style']=='wet'
decisions=table('decisions')
accepted=[r for r in decisions if int(r['index'])>=0]
moves=read('marks')
balance=table('balance')
physics=table('physics')
assert len(physics)==len(moves)
assert all(int(r['index'])==i for i,r in enumerate(physics))
assert any(int(r['reservoirs'])>64 for r in physics)
assert any(int(r['parcels'])>0 for r in physics)
assert len(decisions)==len(read('proposals'))
assert len(moves)==len(accepted)==len(balance)==len(table('trace'))<=json.loads(Path('plan.json').read_text())['budget']
assert [m['origin'] for m in moves if m['load']>0]==[m['origin'] for m in read('proposals') if m['load']>0]
assert all(int(r['index'])==i for i,r in enumerate(accepted))
assert all(float(b['fresh_ul'])>0 for m,b in zip(moves,balance) if m['load'])
assert all(m['wipe']==1 for m in moves if m['action']=='accent')
assert np.all(np.diff([float(r['clock']) for r in accepted])>0)
trial=[r for r in decisions if int(r['trials'])>0]
soft=[int(r['index']) for r in trial if int(r['index'])>=0]
# A study can have no rejected trials. test_rollback.py forces a blank-area rejection.
assert all(int(r['selected'])==-2 for r in trial if int(r['index'])<0)
assert soft and len({accepted[i]['selected'] for i in soft})>1
for i in soft:
    b=balance[i];m=moves[i]
    assert m['load']==0 and float(b['fresh_ul'])==0
    assert float(b['pickup_ul'])>0 and float(b['returned_ul'])>0
    assert int(accepted[i]['trials'])==3 and float(accepted[i]['edge_ratio'])<(1. if not wet else .95 if m['action']=='blend' else .99)
assert any(moves[i]['close'] for i in soft)
print('Committed',len(moves),Counter(m['action'] for m in moves))
print('Proposals',len(trial),'committed',len(soft),'declined',len(trial)-len(soft))
print('Settings',Counter(accepted[i]['selected'] for i in soft))
print('Median local edge reduction (%)',100*(1-np.median([float(accepted[i]['edge_ratio']) for i in soft])))
print('Softening pickup and return (uL)',*[sum(float(balance[i][k]) for i in soft) for k in ['pickup_ul','returned_ul']])
print('Total fresh paint (uL)',sum(float(b['fresh_ul']) for b in balance))
from measure import measure
loaded=measure('.')['loaded']
if wet:
    assert loaded['gestures']<450 and loaded['fresh_ul']<4000
    assert loaded['returned_ul']>.05*loaded['fresh_ul']
    assert all(float(b['pickup_ul'])==0 for b,m in zip(balance,moves) if m['action']=='stain')
    assert any(float(b['returned_ul'])>0 for b,m in zip(balance,moves) if m['action']=='turn')
else:
    # Authored loads and proposed sweeps are fixed. Wet contacts determine
    # which of those sweeps the current solver can actually execute.
    assert loaded['gestures']==1130 and len(trial)==89
    assert len(moves)==1130+len(soft)
    assert all(int(r['trials'])==3 for r in trial)
print('Passed')
