"""An aborted gesture must not modify the next stroke or any inventory."""
import tempfile,os,subprocess,json,sys,csv
from pathlib import Path
root=Path(__file__).resolve().parent
def run(insert):
    def line(y,origin,load):
        return dict(paint='2d4e9f',other='4fabc8',pressure=.88,load=load,origin=origin,
                    tool='filbert',brush='test',path=[[290,y,32],[445,y+10,32],[580,y,8]])
    moves=[line(400,0,48),line(401,1,0)]
    if insert:
        moves.insert(1,dict(line(650,0,0),action='feather',wipe=1))
    with tempfile.TemporaryDirectory() as folder:
        p=Path(folder)
        (p/'marks.jsonl').write_text(''.join(json.dumps(m)+'\n' for m in moves))
        env=dict(os.environ,OMP_NUM_THREADS='3',MOBICAT_MODE='clean',PYTHONPATH=str(root.parent))
        for cmd in [[sys.executable,root/'score.py'],[root/'surface'],[sys.executable,root/'resolve.py']]:
            subprocess.run(cmd,cwd=p,env=env,check=True)
        with open(p/'decisions.csv') as f:
            d=list(csv.DictReader(f))
            if insert:assert d[1]['index']=='-1' and d[1]['trials']=='3'
        import hashlib
        return [hashlib.sha256((p/x).read_bytes()).digest() for x in ['balance.csv','physics.csv','paint.bin','oil.bin','marks.jsonl']]
if __name__=='__main__':
    assert run(False)==run(True)
    print('Rollback, material inventory and committed replay passed')
