"""Recreate the 790-mark study and extract a physical pre-stroke patch."""
import json
import sys
from pathlib import Path

import numpy as np
from .salon import Board, Painter, PALETTES, rain, Easel


def baseline(dest, hybrid=False):
    dest.mkdir(parents=True,exist_ok=True)
    doc=json.loads(Path(__file__).with_name("score14.json").read_text())
    p=doc['plans'][0]
    pal=doc['palette']
    with Board(1800,solver='dense') as b:
        a=Painter(b,doc['experience_before'],PALETTES['After-Rain'].split(),None)
        plan0=a.supply.plan
        def plan(m,board):
            use,key,same=plan0(m,board)
            if board.number in (11,699):
                load=pal['peach' if board.number==11 else 'scarlet']
                assert use.tool==load['tool']
                use.paint=np.array(load['left']);use.other=np.array(load['right'])
                cost=board.mark(use,trial=True).ink
                while cost>load['mass']:
                    use.load*=.98*load['mass']/cost
                    cost=board.mark(use,trial=True).ink
                key=load['ink'];same=False
            return use,key,same
        a.supply.plan=plan
        previous=b.mark
        region=(144,378,216,162)
        def mark(m,trial=False):
            if hybrid and not trial and 531<=b.number<=535:
                from .adapt14 import refine
                print("Refining",b.number,flush=True)
                return refine(b,m)
            if not trial and b.number==531:
                d={k:v for k,v in vars(m).items() if k!='robot'}
                d['clock']=b.clock
                (dest/'gesture.json').write_text(json.dumps(d,default=lambda x:np.asarray(x).tolist()))
                np.save(dest/'before.npy',b.saved(region))
            v=previous(m,trial)
            if not trial and b.number==532:
                np.save(dest/'after.npy',b.saved(region))
            return v
        b.mark=mark
        choices=iter(doc['choices'])
        def choose(name,options,loss,window):
            choice=next(choices)
            assert name==choice['feature'] and window==choice['region']
            k=choice['selected']
            if k:a.apply(options[k-1])
            return k
        a.choose=choose
        rain(Easel(a,p['seed'],p['dx'],p['dy']))
        assert b.number==790
        np.save(dest/'final_region.npy',b.saved(region))
        b.image().save(dest/('hybrid.png' if hybrid else 'original.png'))
        np.savez(dest/'surface.npz',rgb=b.rgb,height=b.depth,ground=b.ground)
        (dest/'ledger.json').write_text(json.dumps(b.ledger(),indent=2))
        print(b.ledger(),flush=True)


if __name__=='__main__':
    baseline(Path(sys.argv[1]),'--hybrid' in sys.argv)
