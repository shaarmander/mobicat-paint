"""Play the original gesture study with an eight-tool rack and authored tool changes."""
import io
from contextlib import redirect_stdout
from pathlib import Path
import runpy

# A change of task usually prompts a tool change. Keep a brush for the group.
rack = dict(block='166 flat hog .09', model='69 filbert mixed .12',
            draw='24 round nylon', detail='10 round sable', line='3 rigger sable',
            soften='52 mop squirrel', texture='17 fan hog .6', lift='38 rag cotton')
passes = [(17,'detail'), (39,'block'), (43,'model'), (58,'block'), (63,'soften'),
          (80,'block'), (87,'model'), (92,'draw'), (98,'model'), (101,'block'),
          (103,'model'), (116,'draw'), (121,'model'), (128,'soften'), (150,'draw'),
          (165,'model'), (168,'draw'), (172,'model'), (190,'draw'), (202,'soften'),
          (208,'draw'), (217,'detail'), (220,'draw'), (230,'detail'), (250,'draw'),
          (268,'texture'), (275,'model'), (280,'block'), (292,'draw'), (300,'texture'),
          (308,'soften'), (318,'draw'), (323,'lift'), (326,'model'), (339,'draw'),
          (348,'detail'), (352,'draw'), (366,'model'), (368,'block'), (374,'model'),
          (385,'soften'), (397,'draw'), (407,'model'), (413,'draw'), (424,'detail'),
          (429,'draw'), (453,'detail'), (459,'draw'), (475,'detail'), (506,'texture'),
          (526,'detail'), (543,'detail'), (554,'draw'), (560,'texture'), (570,'draw'),
          (586,'texture'), (600,'detail'), (607,'draw'), (619,'detail'), (637,'line')]

def main():
    out = io.StringIO()
    with redirect_stdout(out):
        runpy.run_path(str(Path(__file__).with_name('timed-cat.py')),run_name='__main__')
    last,held={},None
    print('!0.049\nmotor normal')
    for row in out.getvalue().splitlines():
        if row.startswith(('!', '@')):continue
        parts=row.split()
        if row.startswith('brush '):
            load=float(parts[1])
        if row.startswith('gesture '):
            _,label,col,strength,w,duration=parts
            n=int(label.split('_')[1])
            tool=next(name for stop,name in passes if n<=stop)
            d=float(rack[tool].split()[0])
            if tool!=held:
                print('tool',tool,rack[tool])
                held=tool
            color=bytes.fromhex(col)
            if tool!='lift' and (tool!='line' or (n-620)%3==0):
                if tool in last:
                    old,idx=last[tool]
                    diff=max(abs(a-b) for a,b in zip(color,old))
                    if not load or diff>58 or n-idx>22:print('rinse')
                    else:print('wipe',.78 if diff>28 else .45)
                if load:
                    print('dip',col,round(min(3,load*int(strength)/95),4))
                last[tool]=color,n
            if n==620:print('!0.8')
            print('gesture',label,'carry',strength,d,max(160,int(duration)+35))
        elif row.startswith('at '):
            _,t,x,y,p,yaw,tilt,roll=parts
            ratio=min(1,float(w)/d)
            pressure=float(p)
            if tool in ('draw','detail','line','soften'):
                pressure=min(1,pressure*(.42+.91*ratio**1.4))
                tilt=float(tilt)*.57
            elif tool=='lift':
                pressure*=.59
            else:
                pressure*=.66+.34*ratio
                roll=float(roll)+max(0,1-ratio)*69
            print('at',t,x,y,round(pressure,5),yaw,round(float(tilt),3),round(float(roll),3))
        else:print(row)

if __name__=='__main__':main()
