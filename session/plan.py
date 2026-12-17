"""Prepare an easel study. New subjects use the same default as Amberlight."""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import numpy as np
from studio.oil import spline
from studio.painting import plan_oil
from studio.workflow import DEFAULT_STYLE, STYLES

def inside(d):
    p,_ = spline(d['path'])
    dx,dy = (p[:,:2]-p[:,:2].clip(0,1000)).T
    return np.any(np.hypot(dx,dy)<p[:,2]*.46)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--input',type=Path)
    parser.add_argument('--budget',type=int)
    parser.add_argument('--strict',action='store_true',help='Stop on a layering warning')
    parser.add_argument('--preserve-order',action='store_true',help=argparse.SUPPRESS)
    args = parser.parse_args()
    style = os.environ.get('MOBICAT_STYLE',DEFAULT_STYLE)
    if style not in STYLES:
        parser.error('Unknown style')
    config = {}
    if args.input:
        source = json.loads(args.input.read_text())
        from studio.physical import configure
        rows = configure(source)
        if os.getenv('MOBICAT_ATELIER')=='1' and any(m.get('pour_ul') for m in rows):
            parser.error('Use direct paint for pours. Atelier only meters brush loads.')
        for i,m in enumerate(rows):
            if not {'path','tool','paint','pressure','load'} <= m.keys():
                parser.error(f'Stroke {i} needs path, tool, paint, pressure and load')
            if m['tool'] not in ('flat','filbert','round','liner','fan','knife','cloth'):
                parser.error(f'Unknown tool at stroke {i}')
            if m.get('action') in ('blend','feather','lose','soften','scrub') and m['load']!=0:
                parser.error(f'Softening stroke {i} must have zero load')
            if not inside(m):
                parser.error(f'Stroke {i} misses the canvas')
        # Custom drawings start with the generic camera, never the cat's eye.
        Path('finish.json').write_text(json.dumps(source.get('finish', {})))
        config['technique'] = 'modeled' if os.getenv('MOBICAT_ATELIER')=='1' else source.get('technique','classic')
        config['styles'] = source.get('styles')
        config['ground'] = source.get('ground','Ground')
        config['preserve_order'] = True
    else:
        if style=='layered':
            from layered import groups
        else:
            from study import groups
        rows = [d for group in groups for d in group if inside(d)]
        styles = {s:'atmosphere' for s in ('Air','Lantern ear','Shade ear','Mask','Cheeks','Bib','Muzzle','Bridge')}
        styles.update({s:'hard' for s in ('Ground','Mass','Drawing','Eyes','Whiskers','Nose','Coat')})
        body = {'Air','Mass','Bib','Lantern ear','Shade ear','Mask','Cheeks','Bridge','Muzzle','Finishing','Nose'}
        config.update(styles=styles,body=body,preserve_order=True)
    # The bundled painting has a known edition for exact replay. All new
    # drawings derive their ceiling from the sketch unless the artist sets one.
    if not args.input and args.budget is None:
        args.budget = 525 if style == 'wet' else 1250
    report = {"physics": True, "solver": "per-hair-oil-v1"}
    try:
        marks = plan_oil(rows,args.budget,style=style,report=report,**config)
        if os.getenv("MOBICAT_ATELIER")=="1":
            if not args.input or style!="wet":
                parser.error("--atelier requires a custom wet painting")
            from atelier import arrange
            report["atelier"]=18
            arrange(marks)
        report['actions'] = Counter(m['action'] for m in marks)
        report['planned'] = len(marks)
        if config.get('technique')=='modeled' and style=='wet':
            report['technique']='modeled'
            report['edges']=Counter(m['edge'] for m in marks if m['load']>0)
            report['repeated_arcs']=[m['origin'] for m in marks if m.get('repeat')]
            report['crossflow']=os.environ.get('MOBICAT_CROSSFLOW')=='1'
        if not any(m['load']>0 and m.get('supply_ul')!=0 for m in marks):
            parser.error('Provide at least one loaded stroke')
    finally:
        Path('plan.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))
    if args.strict and report['warnings']:
        parser.error(' '.join(report['warnings']))
    with open('marks.jsonl','w') as out:
        for d in marks:
            print(json.dumps(d,separators=(',',':')),file=out)

if __name__=='__main__':
    main()
