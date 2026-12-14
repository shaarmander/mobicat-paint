"""Integration checks for fixed-step gestures and independent playback."""
from pathlib import Path
import subprocess
import tempfile
import csv

def run(score, mode='meter', fail=False):
    with tempfile.TemporaryDirectory() as tmp:
        out=Path(tmp)/'out.ppm'
        p=subprocess.run(['./mobicat-paint','256',str(out),mode],
                         input=score.encode(),capture_output=True,timeout=45)
        if fail:
            assert p.returncode==1,(score,p.stderr)
            return
        assert p.returncode==0,p.stderr
        stats=list(csv.DictReader(p.stdout.decode().splitlines())) if mode=='meter' else len(p.stdout)//(256**2*3)
        return out.read_bytes(),stats

sweep=Path('Sweep.paint').read_text()
slow,meters=run(sweep)
fast,short=run(sweep.replace('160 1200','160 300'))
assert [len(short),len(meters)]==[301,1201]
assert fast!=slow and float(meters[-1]['net_paint'])>float(short[-1]['net_paint'])>0
for a,b in zip(short,meters[::4]):
    for k in ('pressure','tilt','roll','yaw','x','y'):
        assert abs(float(a[k])-float(b[k]))<.001
print('Identical motion profile, different durations and deposited paint')
v1,n=run('!0.5\n'+sweep,'video')
v2,m=run('!2\n'+sweep,'video')
assert v1==v2==slow and m>n
hold='''gesture dwell 034368 100 84 300
at 0 500 500 0 0 22 0
at 25 500 500 .8 0 22 0
at 75 500 500 .8 0 22 0
at 100 500 500 0 0 22 0
end
'''
pic,contact=run(hold)
assert contact[-1]['contact']=='0' and int(contact[150]['contact'])>0
assert float(contact[200]['net_paint'])>float(contact[80]['net_paint'])
blank,_=run('')
assert pic!=blank and run(hold.replace('.8','0'))[0]==blank
assert run("!3.125\n"+hold.replace(" 300"," 1600")*2,"video")[1]==310
assert run('wait_ms 500\n'+hold,'video')[1]==run(hold,'video')[1]+12
assert run(hold)==(pic,contact)
for bad in [hold.replace('25 ','75 '),hold.replace('300','0'),hold.replace('100 500','90 500'),
            hold.replace('end',''),hold.replace(' .8 ',' 1.8 '),hold.replace('22 0','72 0'),
            hold.replace('end','end foo'),hold.replace('end','rest 10'),hold.replace('at 0','at 1'),
            hold.replace('25 ','0.01 '), 'wait_ms -1', 'wait_ms 5.5']:
    run(bad,fail=True)
print('Replay independence, stationary contact, lift, waits, determinism and input validation passed')
