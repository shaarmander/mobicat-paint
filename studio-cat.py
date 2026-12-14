"""Rehearse Drowsy with one rack of reusable brush sizes and a moving arm."""
from pathlib import Path
import runpy, io
from contextlib import redirect_stdout
from math import log

def main():
    out=io.StringIO()
    with redirect_stdout(out):
        runpy.run_path(str(Path(__file__).with_name('timed-cat.py')),run_name='__main__')
    print("motor normal")
    sizes=[1.6,2,2.5,3,4,5,6,8,10,12,15,18,22,27,33,40,50,62,76,94,115,142,175,214,266,330,410]
    last={}
    for row in out.getvalue().splitlines():
        if row.startswith('brush '):
            load=float(row.split()[1])
        if not row.startswith('gesture '):
            print(row)
            continue
        _,label,col,strength,w,duration=row.split()
        n=int(label.split('_')[1])
        dose=load
        d=2.5 if n>619 else min(sizes,key=lambda s:abs(log(s/float(w))))
        print('tool b'+str(d),d)
        rgb=bytes.fromhex(col)
        previous=last.get(d)
        if previous:
            old,idx=previous
            diff=max(abs(x-y) for x,y in zip(old,rgb))
            if n>620 and (n-620)%3:
                dose=0
            elif diff>65 or n-idx>18 or dose==0:
                print('rinse')
            else:
                print('wipe',.82 if diff>32 else .51)
        if dose>0:
            print('dip',col,round(dose*float(strength)*.01,4))
            last[d]=(rgb,n)
        print('gesture',label,'carry',strength,d, max(160,int(duration)+35))

if __name__=='__main__':
    main()
