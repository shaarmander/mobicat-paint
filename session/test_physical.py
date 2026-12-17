"""Use the compiled physical easel. No display or reference image required."""
import csv
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def simulate(solver, threads, study):
    from studio.physical import configure
    marks = configure(study)
    for y, direction, eta, threshold, tension in [
        (100, 90, 4, 0, 0), (200, -90, 4, 0, 0), (300, 90, 40, 0, 0),
        (650, 90, 4, 250, 0), (800, 90, 4, 0, .003)
    ]:
        marks.append(dict(marks[0], path=[[470,y,16],[530,y,16]],
                          tilt_deg=90, downhill_deg=direction, flow_s=.24,
                          viscosity_pa_s=eta, yield_pa=threshold,
                          surface_tension_n_m=tension, pour_ul=12))
    env = dict(os.environ, MOBICAT_MODE='clean', OMP_NUM_THREADS=str(threads),
               OPENBLAS_NUM_THREADS='1', PYTHONPATH=str(ROOT))
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        (folder/'marks.jsonl').write_text(''.join(json.dumps(m)+'\n' for m in marks))
        subprocess.run([sys.executable, ROOT/'session/score.py'], cwd=folder, env=env, check=True)
        run = subprocess.run([solver], cwd=folder, env=env, check=True, text=True, capture_output=True)
        print(run.stderr)
        def table(file):
            with (folder/file).open() as f:
                return [{k:float(v) for k,v in r.items()} for r in csv.DictReader(f)]
        p = table('physics.csv')
        b = table('balance.csv')
        assert len(b) == len(p) == len(marks)
        assert abs(b[0]['fresh_ul'] - marks[0]['pour_ul']) < .0001
        assert p[0]['reservoirs'] == 0
        assert p[1]['reservoirs'] > 64 and p[1]['loaded_hairs'] > 64
        assert p[1]['parcels'] > 0 and p[1]['bricks'] > 0
        assert p[1]['to_film_ul'] > 0 and p[1]['to_brush_ul'] > 0
        assert b[2]['fresh_ul'] == 0 and b[2]['returned_ul'] > 0
        down, up, thick, stopped, curved = [r['moment_y_ul_mm'] for r in p[-5:]]
        print('Downhill moments in uL mm', down, up, thick, stopped, curved)
        assert up < 0 < thick < down and abs(down+up)<.001 and stopped==0
        assert curved != down
        assert float(re.search(r' peak (\S+)', run.stderr)[1]) < 2500
        assert abs(float(re.search(r'volume_error_ul (\S+)',run.stderr)[1])) < 1e-4
        from studio.sketchbook import digest
        return [digest(folder/f) for f in ('balance.csv','physics.csv','native.ppm')]


if __name__ == '__main__':
    exe = Path(sys.argv[1]).resolve()
    study = json.loads((ROOT/'examples/current.json').read_text())
    assert simulate(exe, 1, study) == simulate(exe, 5, study)
    print('Physical study passed. Paint, material and transport agree across threads.')
