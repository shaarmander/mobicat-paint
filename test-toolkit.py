"""Regression checks for the tool builder, surface contacts and authored changes."""
import csv
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess as sp
import sys

def run(score,fail=False):
    with TemporaryDirectory() as tmp:
        pic=Path(tmp)/'paint.ppm'
        p=sp.run(['./mobicat-paint','256',pic,'meter'],input=score,text=True,
                 capture_output=True,timeout=25)
        if fail:
            assert p.returncode==1,score
            return
        assert p.returncode==0 and float(p.stderr.split()[-1])<1e-4,p.stderr
        return pic.read_bytes(),list(csv.DictReader(p.stdout.splitlines())),p.stderr

def script(*args):
    return sp.check_output([sys.executable,*args],text=True)

blank=run('')[0]
press=script('toolkit-study.py','press','round','nylon')
pictures=set()
for shape in 'round flat bright filbert fan rigger mop dagger deerfoot comb'.split():
    pic,rows,_=run(press.replace('round',shape))
    assert pic!=blank and pic not in pictures
    pictures.add(pic)
    if shape in ('round','flat','filbert'):
        assert int(rows[-1]['contact'])==0
        assert int(rows[85]['contact'])>144
        if shape=='round':assert 0<int(rows[30]['contact'])<90
        if shape=='flat':assert int(rows[30]['contact'])>130
assert len({run(press.replace('nylon',m))[0] for m in
            ['hog','sable','squirrel','nylon','goat','mixed','nylon .85']})==7
for bad in ['round wood','flat','mop goat 1.1','rag foam','knife hog','bad sable']:
    run('tool test 35 '+bad+'\n',True)
run('tool test 35 round hog\ntool test 35 round sable\n',True)
for pad in ('sponge foam','knife steel','rag cotton'):
    study=press.replace('round nylon',pad)
    assert run(study.replace('gesture press','rinse\ngesture press'))[0]==blank
    assert run(study)[0]!=blank
    air='\n'.join(' '.join(x.split()[:4]+['0']+x.split()[5:]) if x.startswith('at ') else x
                   for x in study.splitlines())
    assert run(air)[0]==blank
score=script('toolkit-study.py','surfaces')
before=run(score.split('tool cloth')[0])
after=run(score)
def field(result,key):return float(result[2].split(key+' ')[1].split()[0])
assert field(after,'Film')<field(before,'Film')
assert field(after,'stored')>field(before,'stored')
assert field(before,'displaced')>0
assert run(score)==after
cat=script('toolkit-cat.py')
tools=[r for r in cat.splitlines() if r.startswith('tool ')]
assert len(set(tools))==8 and len(tools)==59 and cat.count('gesture ')==637
print('Ten heads, six hair types, wear, pressure, blade, foam, cloth and rack passed')
