"""Append-only artist decisions and read-only review of simulated easel studies."""
import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

from .physical import configure
from .routing import bounds, length, overlap


class Sketchbook:
    """Single-writer JSONL history. Edits refer to stable stroke IDs."""

    def __init__(self, path):
        self.path = Path(path)

    def _events(self):
        if not self.path.exists():
            return []
        return [json.loads(row) for row in self.path.read_text().splitlines()]

    @staticmethod
    def _apply(events):
        marks = {}
        options = {}
        for event in events:
            op = event['op']
            if op == 'start':
                options = event['options']
                continue
            if op == 'note':
                continue
            key = event['id']
            if op == 'remove':
                del marks[key]
                continue
            if op == 'add' and key not in marks:
                m = {}
            elif op == 'edit' and key in marks:
                m = marks[key].copy()
            else:
                raise ValueError(f'Invalid {op} for {key}')
            m.update(event['mark'])
            m.update(intent=event['why'], stroke_id=key)
            bounds(m)
            marks[key] = m
        source = dict(options, marks=list(marks.values()))
        configure(source)
        return source

    def _record(self, op, why, **data):
        if not isinstance(why, str) or not why.strip():
            raise ValueError('Give a reason for this decision')
        events = self._events()
        if (op == 'start') != (not events):
            raise ValueError('Start a fresh sketchbook exactly once')
        row = dict(op=op, why=why, **data)
        self._apply(events + [row])
        line = json.dumps(row, allow_nan=False, ensure_ascii=False)
        with self.path.open('a', encoding='utf-8') as f:
            f.write(line+'\n')
        return len(events)+1

    def start(self, why, **options):
        return self._record('start', why, options=options)

    def add(self, key, why, **mark):
        return self._record('add', why, id=key, mark=mark)

    def edit(self, key, why, **changes):
        return self._record('edit', why, id=key, mark=changes)

    def remove(self, key, why):
        return self._record('remove', why, id=key)

    def note(self, text):
        return self._record('note', text)

    def export(self, path, revision=None):
        events = self._events()
        if revision is not None:
            if not 1 <= revision <= len(events):
                raise ValueError('Unknown revision')
            events = events[:revision]
        source = self._apply(events)
        if not source['marks']:
            raise ValueError('No marks at this revision')
        if Path(path).resolve() == self.path.resolve():
            raise ValueError('Keep the journal separate from the drawing')
        Path(path).write_text(json.dumps(source, indent=2, allow_nan=False)+'\n')
        return source


def geometry(marks):
    """Group by passage so that deliberate contrasts between regions survive."""
    groups = defaultdict(list)
    for mark in marks:
        xy = np.asarray(mark['path'], dtype=float)
        delta = np.diff(xy[:,:2], axis=0)
        angles = np.arctan2(delta[:,1], delta[:,0])
        turn = float(np.abs(np.diff(np.unwrap(angles))).sum())
        size = float(xy[:,2].max())
        chord = xy[-1,:2]-xy[0,:2]
        direction = math.atan2(chord[1],chord[0]) % math.pi
        groups[mark.get('part','Body')].append((length(mark), size, direction, turn))
    report = {}
    for name, items in groups.items():
        travel, width, angle, turn = np.asarray(items).T
        signatures = Counter(zip(np.rint(np.log2(travel)*3), np.rint(np.log2(width)*3),
                                 np.rint(angle*12/np.pi)%12, np.rint(turn*4)))
        repeat = max(signatures.values())/len(items)
        report[name] = dict(count=len(items), median_length_mm=float(np.median(travel)/4),
                            median_width_mm=float(np.median(width)/4),
                            median_bend_deg=float(np.degrees(np.median(turn))),
                            alignment=float(abs(np.exp(2j*angle).mean())),
                            short_marks=int((travel<width).sum()), similar_fraction=repeat,
                            review_repetition=len(items)>=5 and repeat>=.6)
    return report


def appearance(image):
    """Image-space descriptors for visual review, never used by the planner."""
    a = np.asarray(image, float)
    gray = a @ [.2126, .7152, .0722]
    y, x = np.gradient(gray)
    return dict(mean_rgb=a.mean(axis=(0,1)).round(2).tolist(),
                luminance_percentiles=np.percentile(gray, [10,50,90]).round(2).tolist(),
                strong_edge_fraction=float((np.hypot(x,y)>12).mean()))


def region(image, box, size):
    x0,y0,x1,y1 = box
    if not 0<=x0<x1<=1000 or not 0<=y0<y1<=1000:
        raise ValueError('Region must fit the 1000-unit board')
    rect = (image.width*x0/1000,image.height*y0/1000,image.width*x1/1000,image.height*y1/1000)
    return image.resize(size, Image.Resampling.LANCZOS, box=rect).convert('RGB')


def review(folder, box=(0,0,1000,1000), reference=None, name='review'):
    folder = Path(folder)
    source = folder/'native.ppm'
    marks = [json.loads(row) for row in (folder/'marks.jsonl').read_text().splitlines()]
    with (folder/'balance.csv').open() as f:
        ledger = list(csv.DictReader(f))
    if len(ledger)!=len(marks):
        raise ValueError('Incomplete material ledger')
    ids = [i for i,m in enumerate(marks) if overlap(bounds(m),box)]
    size = np.array(box[2:])-box[:2]
    size = tuple(np.maximum(2,np.rint(size*min(6,1080/max(1,max(size)))).astype(int)))
    with Image.open(source) as image:
        panel = region(image, box, size)
    summary = dict(box=list(box), painting=appearance(panel),
                   passages=geometry([marks[i] for i in ids]),
                   intersecting=[dict(index=i, stroke_id=marks[i].get('stroke_id'),
                                      intent=marks[i].get('intent'), action=marks[i].get('action'),
                                      fresh_ul=float(ledger[i]['fresh_ul']),
                                      pickup_ul=float(ledger[i]['pickup_ul']),
                                      returned_ul=float(ledger[i]['returned_ul'])) for i in ids])
    if reference:
        with Image.open(reference) as im:
            other = region(ImageOps.exif_transpose(im).convert('RGB'),box,size)
        summary['reference'] = appearance(other)
        pair = Image.new('RGB', (2*size[0]+8,size[1]), '#282728')
        pair.paste(panel); pair.paste(other,(size[0]+8,0))
        panel = pair
    panel.save(folder/(name+'.png'))
    (folder/(name+'.json')).write_text(json.dumps(summary,indent=2)+'\n')
    return summary


def journal(folder):
    """Join accepted and declined proposals with the real material ledger."""
    folder = Path(folder)
    def rows(file):
        with (folder/file).open() as f:
            return list(csv.DictReader(f))
    choices = rows('decisions.csv')
    materials = rows('balance.csv')
    physics = rows('physics.csv')
    planned = (folder/'proposals.jsonl').read_text().splitlines()
    committed = (folder/'marks.jsonl').read_text().splitlines()
    if len(choices)!=len(planned) or len(committed)!=len(materials) or len(physics)!=len(committed):
        raise ValueError('Incomplete decision ledger')
    with (folder/'journal.jsonl').open('w') as out:
        for proposal,choice in zip(planned,choices):
            i = int(choice['index'])
            row = dict(proposal=json.loads(proposal),decision=choice)
            if i>=0:
                row.update(committed=json.loads(committed[i]),material=materials[i])
                row['physics']=physics[i]
            print(json.dumps(row, separators=(',',':')),file=out)
    if committed and all('swatch' in json.loads(m) for m in committed):
        trace = rows('trace.csv')
        result = []
        for i, line in enumerate(committed):
            m = json.loads(line)
            area = int(trace[i]['native_contacts']) / 24**2
            result.append(dict(tool=m['tool'], pressure=m['pressure'], contact_mm2=area,
                               mean_width_mm=area/(length(m)/4),
                               delivered_ul=float(materials[i]['fresh_ul'])))
        (folder/'calibration.json').write_text(json.dumps(result, indent=2)+'\n')
    (folder/'native.sha256').write_text(digest(folder/'native.ppm')+'  native.ppm\n')
    flags = {key:os.environ.get(key,'') for key in
             ('MOBICAT_MODE','MOBICAT_STYLE','MOBICAT_CROSSFLOW','MOBICAT_ATELIER')}
    (folder/'replay.json').write_text(json.dumps(flags,indent=2)+'\n')


def digest(path):
    with path.open('rb') as f:
        digest=hashlib.sha256()
        for block in iter(lambda:f.read(1024*1024),b''):
            digest.update(block)
    return digest.hexdigest()


def replay(folder):
    """Re-simulate the proposals in a clean directory. Never run scripts from the journal."""
    root = Path(__file__).resolve().parents[1]
    folder = Path(folder)
    flags = json.loads((folder/'replay.json').read_text())
    plan = json.loads((folder/'plan.json').read_text())
    expected = (folder/'native.sha256').read_text().split()[0]
    rows = [json.loads(line)['proposal'] for line in (folder/'journal.jsonl').read_text().splitlines()]
    env = dict(os.environ, PYTHONPATH=str(root), OPENBLAS_NUM_THREADS='1')
    for key in ('MOBICAT_MODE','MOBICAT_STYLE','MOBICAT_CROSSFLOW','MOBICAT_ATELIER'):
        env[key] = flags.get(key,'')
    subprocess.run(['make','studio14'], cwd=root, env=env, check=True)
    with tempfile.TemporaryDirectory(dir=root,prefix='work-replay-') as tmp:
        work = Path(tmp)
        for file in (root/'session').iterdir():
            if file.suffix in ('.inc','.py','.sh'):
                shutil.copyfile(file,work/file.name)
        (work/'plan.json').write_text(json.dumps(plan))
        (work/'marks.jsonl').write_text(''.join(json.dumps(m)+'\n' for m in rows))
        for command in (['bash','build.sh'],[sys.executable,'score.py'],['./surface']):
            subprocess.run(command,cwd=work,check=True,env=env)
        actual = digest(work/'native.ppm')
        if actual!=expected:
            raise ValueError(f'Replay mismatch. Expected {expected}, obtained {actual}')
        return actual


def calibration(path):
    """Isolated pressure sweeps for the same production renderer."""
    marks=[]
    for i, tool in enumerate(('liner','round','filbert','flat')):
        for j,pressure in enumerate((.45,.85,1.25)):
            x,y=65+j*300,140+i*225
            width=(5,18,32,52)[i]
            marks.append(dict(part=tool,tool=tool,swatch=True,brush=f'{tool}-{j}',paint='254972',
                              pressure=pressure,load=55,wipe=1,action='manual',
                              path=[[x,y,width],[x+230,y,width]],intent='Measure pressure response'))
    Path(path).write_text(json.dumps(dict(physics={},marks=marks),indent=2)+'\n')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='cmd',required=True)
    p=sub.add_parser('review')
    p.add_argument('folder')
    p.add_argument('--box',nargs=4,type=float,default=[0,0,1000,1000])
    p.add_argument('--reference')
    sub.add_parser('replay').add_argument('folder')
    p=sub.add_parser('export')
    p.add_argument('file')
    p.add_argument('output')
    p.add_argument('--revision',type=int)
    sub.add_parser('calibrate').add_argument('output')
    a=parser.parse_args()
    if a.cmd=='review':
        print(json.dumps(review(a.folder,a.box,a.reference),indent=2))
    elif a.cmd=='replay':
        print('Verified native SHA-256',replay(a.folder))
    elif a.cmd=='export':
        Sketchbook(a.file).export(a.output,a.revision)
    else:
        calibration(a.output)


if __name__=='__main__':
    main()
