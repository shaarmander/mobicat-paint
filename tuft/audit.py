"""Create a machine-readable audit from native logs, recorded sections and oil tiles."""
from pathlib import Path
import json,re,sys,os
import numpy as np
from .metrics import cross
from .camera import section,overlaps,shots
from .strokes import score,capture

def record(path):
    log=path.with_suffix('.log').read_text()
    groups=log.splitlines()
    packs=[dict((k,float(v)) for k,v in re.findall(r'(\w+)=([\d.e+\-]+)',line))
           for line in groups if line.startswith('PACK ')]
    fields={k:float(v) for k,v in re.findall(r'\b(\w+)=([\d.e+\-]+)\b', '\n'.join(x for x in groups if not x.startswith('PACK ')))}
    fields['relative_mass_error']=float(log.split('relative mass error ')[-1])
    fields['brushes']=packs
    fields['engine']='cuda' if 'backend=cuda' in log else 'cpu'
    fields['vertical_reversals']=0
    for p,h in shots(path.with_suffix('.scene')):
        if p[1]!=1:continue
        delta=np.diff(h[:,:75].reshape(-1,25,3),axis=1)
        lens=np.linalg.norm(delta,axis=-1)
        if not np.isfinite(lens).all() or lens.min()<=0:raise ValueError('Invalid rod')
        fields['vertical_reversals']+=int(np.sum(delta[:,:,2]>.999*lens))
    if path.name!='Poppies':
        roots=section(path.with_suffix('.scene'))
        fields.update(hairs=len(roots),root_overlaps=overlaps(roots),
                      diameter_um_mean=float(2000*roots[:,2].mean()),
                      diameter_um_sd=float(2000*roots[:,2].std()))
    if path.name.startswith('flat'):fields['transverse']=cross(path)
    return fields

def sweep(folder):
    backend=os.environ.get('MOBICAT_BACKEND','cpu')
    for name,p in [('light',.45),('firm',.85)]:
        capture(score('flat',pressure=p,tempo=1),folder/('flat-'+name+'-new'),backend)
    text=score('flat',tempo=1).replace('60 250','60 1000')
    for x,X in zip(['490','492.4','507.6','510'],['460','469.6','530.4','540']):
        text=text.replace(' '+x+' 500',' '+X+' 500')
    capture(text,folder/'flat-long-new',backend)

def report(folder):
    data={p.stem:record(p) for p in sorted(folder.glob('*.log'))}
    return dict(reference='https://doi.org/10.1038/s41467-023-36859-5',figure='3b,c',
                reference_Rz_um=59,reference_sd_um=6,
                note='Comparative check only. Simulated wet oil on primed weave. Published oil paint on paper.',
                transverse_units='width in mm above 5 um, mean and relief in um, cover as a fraction. Relief is the average range over five 2 mm windows and nine transverse profiles.',
                counters='links counts updates, pairs and clumps count pair events over all ticks, exchanged_uL is cumulative internal throughput, max_overlap_um measures worst dynamic pair overlap before correction.',
                tests=data)
if __name__=='__main__':
    folder=Path(sys.argv[1])
    if '--sweep' in sys.argv:sweep(folder)
    (folder/'audit.json').write_text(json.dumps(report(folder),indent=2)+'\n')
