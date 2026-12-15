"""End-to-end smoke test and timing for the same packed gesture on two backends."""
import argparse, json, math, time
from pathlib import Path
from .strokes import score,capture
from .audit import record

def bench(folder,name,device):
    results={}
    for backend in ['cpu',device]:
        if backend in results:continue
        path=folder/backend/(name+'-new')
        start=time.perf_counter()
        capture(score(name,tempo=2),path,backend)
        elapsed=time.perf_counter()-start
        r=record(path)
        if r['engine']!=backend or r['links']<=0 or r['root_overlaps'] or r['vertical_reversals']:
            raise RuntimeError('bad device, roots or shape')
        if not 0<r['deposited_uL'] or not r['relative_mass_error']<1.e-5:
            raise RuntimeError('oil accounting failed')
        r['wall_seconds_including_boot_and_io']=elapsed
        results[backend]=r
    a=results['cpu']
    b=results[device]
    if a['links']!=b['links'] or a['hairs']!=b['hairs']:
        raise RuntimeError('mismatched density or integration')
    (folder/'compare.json').write_text(json.dumps(results,indent=2)+'\n')
    print('Gross microliters deposited',a['deposited_uL'],b['deposited_uL'])
    if not math.isclose(a['deposited_uL'],b['deposited_uL'],rel_tol=.05):
        raise RuntimeError('End-to-end deposit differs by more than 5%. Inspect compare.json.')

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('folder',type=Path)
    cli.add_argument('--name',choices=['point','blue','flat','filbert'],default='blue')
    cli.add_argument('--device',choices=['cpu','cuda'],default='cuda')
    args=cli.parse_args()
    bench(args.folder,args.name,args.device)
