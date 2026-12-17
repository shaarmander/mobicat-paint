"""Build a feature edit in the work directory using committed brush contacts."""
import csv
import json
import math
from pathlib import Path
import numpy as np

import pose
from studio.easel.schedule import pack, closing_move
from studio.features import resolve


def write(name, value):
    Path(name).write_text(json.dumps(value, indent=2))


def main():
    data = pose.data
    groups = resolve(json.loads(Path('groups.json').read_text()))
    Path('settings.inc').write_text('')
    write('features.json', [])
    if not groups:
        return
    total = 1440 if len(groups) >= 5 else 990
    with open('trace.csv') as f:
        hairs = [int(row['hairs']) for row in csv.DictReader(f)]
    # Preview a detail from late in the painting. Skip its insert later.
    hook = max(groups, key=lambda g: g['ids'][0]/len(data) + .5*len(g['visible'])
               + .6*any(data[i].get('close') for i in g['ids']))
    sequence = [hook] + [g for g in groups if g is not hook]
    sounds, rows, settings, story = [], [], [], []
    time = 0
    for group in sequence:
        # Roughly half the original 58–70 frame close-up duration.
        group['frames'] = [round(21 + 7*min(1, sum(math.dist(a[:2],b[:2])
                           for a,b in zip(data[i]['path'],data[i]['path'][1:])) / 155))
                           for i in group['ids']]

    def hold(count, end, lens, source=-1):
        nonlocal time
        rows.append((lens, end, count, source))
        time += count

    def wide(start, stop, frames, lens):
        if start == stop:
            hold(frames, stop, lens)
            return
        weights = np.cumsum([1 + min(2,math.dist(m['path'][0][:2],m['path'][-1][:2])/140)
                             for m in data[start:stop]])
        count = min(len(weights), max(1,round(frames/2.6)))
        ids = np.unique(np.searchsorted(weights,np.linspace(0,weights[-1],count+1)[1:]))+start+1
        ticks = np.rint(np.linspace(0,frames,len(ids)+1)).astype(int)
        for k,t in zip(ids,np.diff(ticks)):
            hold(int(t),int(k),lens)

    def passage(group, opening=False):
        ids, lengths = group['ids'], group['frames']
        x,y,w = group['x'],group['y'],group['width']
        # Work from the trailing edge so the brush clears the deposited stroke.
        dx = sum(data[i]['path'][-1][0]-data[i]['path'][0][0] for i in ids)
        yaw = 3.30 if dx>0 else .16
        story.append(dict(group, frame=time, length=sum(lengths)))
        for q,(i,n) in enumerate(zip(ids,lengths)):
            d = data[i]
            start = len(pose.poses)
            before = q>0 and hairs[i-1]==hairs[i]
            after = q+1<len(ids) and hairs[i+1]==hairs[i]
            sounds.append([time+4,n-9,i])
            for j in range(n):
                u = np.clip((j-4)/(n-10),0,1)
                t = u*(.68+.32*u*(3-2*u))
                pose.put(6,pose.make(i,t,override=yaw+.032*math.sin(i*.94)))
            values = [start,start+n,x-500,500-y,2,w,68,i,int(d.get('other') or d['paint'],16),
                      0,hairs[i],int(before),int(after),time]
            settings.append('{'+','.join(map(str,values))+'}')
            hold(n,0 if opening else i,2,start)

    passage(hook,True)
    hold(7,0,0)
    # Allocate the remaining screen time across the intervening easel states.
    starts = [0]+[g['ids'][-1]+1 for g in sequence[1:]]
    ends = [g['ids'][0] for g in sequence[1:]]+[len(data)]
    free = total-315-7-sum(sum(g['frames']) for g in groups)
    weights = np.cumsum([max(1,b-a)**.7 for a,b in zip(starts,ends)])
    ticks = np.rint(np.r_[0,weights/weights[-1]]*(free-6*len(groups))).astype(int)
    for j,(a,b,dur) in enumerate(zip(starts,ends,np.diff(ticks)+6)):
        # The final painting must first be shown from the front.
        wide(a,b,int(dur),0 if j==len(groups)-1 else j%2)
        if j+1<len(groups):
            passage(sequence[j+1])
    hold(315,len(data),0)
    assert time==total and all(r[2]>0 for r in rows)
    assert all(a[1]<=b[1] for a,b in zip(rows,rows[1:]))
    np.asarray(pose.poses,dtype='f').tofile('poses.bin')
    np.asarray(pose.meta,dtype='i').tofile('meta.bin')
    Path('settings.inc').write_text(',\n'.join(settings))
    Path('exposures.txt').write_text(str(len(data))+'\n'+''.join(' '.join(map(str,r))+'\n' for r in rows))
    Path('duration.txt').write_text(str(total))
    write('features.json',story)
    write('inserts.json',sounds)
    if total==990:
        write('short-inserts.json',sounds)
    pack()
    closing_move()
    path = np.loadtxt('closing.txt')
    q = np.linspace(0,len(path)-1,290)
    np.savetxt('closing.txt',np.c_[np.arange(total-290,total),
        *[np.interp(q,np.arange(len(path)),v) for v in path.T[1:]]],fmt='%i %.8f %.8f %.8f')
    print(len(story),'passages,',len(settings),'brush strokes,',total,'frames')


if __name__ == '__main__':
    main()
