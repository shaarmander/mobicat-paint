"""Exercises the persistent inventory, deterministic replay and joint controller."""
import csv
from math import dist
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory


def run(score, bad=False):
    with TemporaryDirectory() as temp:
        trace = Path(temp)/'arm.csv'
        pic = Path(temp)/'out.ppm'
        p = subprocess.run(['./mobicat-paint','256',pic,'still','oil',trace],
                           input=score.encode(),capture_output=True,timeout=45)
        if bad:
            assert p.returncode == 1, score
            return
        assert p.returncode == 0, p.stderr
        assert float(p.stderr.split()[-1]) < 1e-4
        return pic.read_bytes(), list(csv.DictReader(trace.read_text().splitlines()))


start = 'motor normal\nfibers 48\ntool test 80\n'
dab = '''gesture ribbon carry 100 80 360
at 0 235 480 0 0 20 0
at 40 418 495 .9 5 24 0
at 100 725 520 0 0 22 0
end
'''
red = 'dip ac3311 2\n'
blank,_ = run('')
assert run(start+red+'rinse\n'+dab)[0] == blank
assert run(start+red+'wipe 1\n'+dab)[0] == blank
assert run(start+red+'tool clean 80\n'+dab)[0] == blank
normal,trace = run(start+red+dab)
assert normal != blank
assert run(start+red+'tool other 80\ntool test 80\n'+dab)[0] == normal
assert run(start+red+'wipe .95\n'+dab)[1][0]['wet'] != trace[0]['wet']
assert run(start+red+'rest 5000\n'+dab)[0] != normal
assert run(start+red+'dip 155a88 .4\nstir 1\n'+dab)[0] != normal
assert run(start+red+dab) == (normal,trace)
assert run(start+red+dab+'tool off\n')[0] == normal
for bad in ['tool test 81','dip abcd 1','rinse 0','wipe -1','stir 1.1','motor rapid',
            'dip ffffff 4','tool off\nrinse',dab.replace('carry','000000')]:
    run(start+bad+'\n',True)
memory = Path('Memory.paint').read_text()
_,rows = run('motor normal\n'+memory)
starts = [float(r['wet']) for r in rows if r['air']=='0' and r['ms']=='0']
assert len(starts)==4 and all(a>b for a,b in zip(starts,starts[1:]))
assert all(r['active']=='0' for r in rows if r['air']=='1')
assert any(r['air']=='1' for r in rows)
print('Brush inventory, aging, cleaning, replay and lifted travel passed')
turn = Path('Turn.paint').read_text()
loose,rows = run('motor loose\n'+turn)
firm,other = run('motor firm\n'+turn)
assert loose != firm and loose != run(turn)[0]
assert max(float(r['lag']) for r in rows)>max(float(r['lag']) for r in other)
assert max(float(r['flex']) for r in rows)>0
for r in rows:
    previous=(870,1280)
    for name,d in zip(('elbow','wrist','pinch','grip'),(820,718,148,80)):
        here=float(r[name+'_x']),float(r[name+'_y'])
        assert abs(dist(here,previous)-d)<.005
        previous=here
print('Four rigid link lengths, tracking lag and contact deflection passed')
