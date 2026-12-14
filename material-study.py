"""Capture the five surfaces and build a continuous tracking shot and CSV."""
import argparse
import csv
from pathlib import Path

import numpy as np
from canvas import ROOT, capture, frames, movie

NAMES = ['Bare linen', 'Primed linen', 'Wet oil', 'Impasto', 'Cured oil']


def ease(t):
    t = np.clip(t, 0, 1)
    return t*t*(3-2*t)


def measure(scene):
    rows = []
    for i, (pose, hair, z, mesh, values) in enumerate(frames(scene, telemetry=True)):
        fn, ft, x, slip, flow, drift, pickup, spent = values
        rows.append([i, pose[2], pose[3], pose[5], pose[13], fn, ft, ft/fn if fn else 0,
                     x, slip, -z.min(), flow, drift, pickup, spent])
    return np.asarray(rows)


def summarize(rows):
    means = []
    for label, center in zip(NAMES, range(400, 601, 50)):
        # Use the central 30 units of each swatch away from transitions.
        region = rows[(abs(rows[:, 8]-center) < 15) & (rows[:, 4] > .729)]
        means.append(float(region[:, 7].mean()))
        print(f'{label:15s} drag/load {means[-1]:.4f}    {len(region)} frames')
    return means


def track(rows):
    live = rows[rows[:, 2] > 0]
    # Hold the lifted brush while the camera descends to canvas level.
    for j in range(44):
        u = ease(j/44)
        yield int(live[0, 0]), 490-131*u, 500, 1+12*u, -7-22*u, 29+20*u, 326-229*u
    for j, r in enumerate(live):
        u = j/(len(live)-1)
        v, w = ease(j/63), ease((u-.84)/.16)
        x = r[3] - 7 - 14*v + 4*w
        pitch = 49+13*v-17*np.sin(np.pi*u)**4+5*np.exp(-((u-.72)/.09)**2)-11*w
        az = -29+51*ease(u)+7*np.sin(2*np.pi*u)
        span = 97-32*v-16*np.sin(np.pi*u)**2+24*w
        yield int(r[0]), x, 500, 13-7*v+6*w, az, pitch, span
    # Cut to the settled paint. Traverse the wet boundary, then pull back.
    for j in range(156):
        u = j/155
        v = ease((u-.32)/.49)
        yield int(rows[-1, 0]), 494+50*ease(u/.52)-44*v, 500, .4, -33+33*ease(u/.85), 61-44*v, 41+242*v


def write_files(scene, folder):
    rows = measure(scene)
    summarize(rows)
    with (folder/'forces.csv').open('w') as stream:
        out = csv.writer(stream)
        out.writerow('frame active fibers root_x push normal tangential drag_over_load contact_x '
                     'slip dip flux_volume transport_x pickup deposit'.split())
        out.writerows(rows)
    with (folder/'tracking.cam').open('w') as stream:
        for i, *key in track(rows):
            print(i, *key, file=stream)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('output', type=Path)
    cli.add_argument('--capture-only', action='store_true')
    cli.add_argument('--width', type=int, default=720)
    args = cli.parse_args()
    folder = args.output
    folder.mkdir(parents=True, exist_ok=True)
    scene = folder/'material.scene'
    capture((ROOT/'Materials.paint').read_text(), scene, 'tight', 8)
    write_files(scene, folder)
    if not args.capture_only:
        movie(scene, folder/'tracking.cam', folder/'materials.mp4', width=args.width)
