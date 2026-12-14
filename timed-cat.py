"""Reinterpret the paths in Drowsy.paint as timed gestures. No image input."""
from math import atan2, degrees, dist, sqrt
from pathlib import Path
import re


def ks(s):
    r = (s+35)/290
    return (1-r)**2/(2*r)


def blend(a,b,f):
    def band(i):
        k = ks(a[i])*(1-f)+ks(b[i])*f
        return round(290/(1+k+sqrt(k*(k+2)))-35)
    a,b = bytes.fromhex(a),bytes.fromhex(b)
    return bytes(band(i) for i in range(3)).hex()


def plan(n,brush,stroke):
    load,_,_,roll,tilt,_,pressure = brush
    color,strength,*coords = stroke
    pts = list(zip(*[iter(map(float,coords))]*3))
    width = max(p[2] for p in pts)
    arc = [0]
    for a,b in zip(pts,pts[1:]):
        arc.append(arc[-1]+dist(a[:2],b[:2]))
    length = arc[-1]
    # Technique determines timing and rotation independently of the pigment.
    if n>619:
        name,speed,turn = 'whisker',950,6
    elif load==0:
        name,speed,turn = 'feather',480,26
    elif width>=65:
        name,speed,turn = 'block',650,12
    elif width<=8:
        name,speed,turn = 'liner',700,5
    elif load<.6:
        name,speed,turn = 'scumble',870,21
    else:
        name,speed,turn = 'pull',600,13
    ms = round(52+1000*length/speed)
    print('gesture',name+'_'+str(n),color,strength,width,ms)
    last=None
    for i,(x,y,w) in enumerate(pts):
        a,b=pts[max(0,i-1)],pts[min(i+1,len(pts)-1)]
        yaw=degrees(atan2(b[1]-a[1],b[0]-a[0]))
        if last is not None:
            yaw=last+(yaw-last+180)%360-180
        last=yaw
        t=arc[i]/length
        # More time at the root of a whisker. Lift through the fast end.
        phase=t**.76 if name=='whisker' else t+.32*t*(1-t)*(1-2*t)
        force=min(1,(.14+pressure*(.068+.932*(w/width)**2))/1.25)
        if name=='whisker' and i==0:
            force=.39
        if i==len(pts)-1:
            force=0
        angle=degrees(.30+.46*tilt)
        print('at',round(100*phase,4),x,y,round(force,4),round(yaw,2),
              round(angle+5*t,2),round(roll+(t-.5)*turn,2))
    print('end')


def main():
    n = 0
    for line in Path(__file__).with_name('Drowsy.paint').read_text().splitlines():
        row=line.split()
        if not row or line[0] in '!@':
            continue
        if row[0]=='brush':
            brush=list(map(float,row[1:]))
        if row[0]=='mix':
            row=[blend(row[1],row[2],float(row[3]))]+row[4:]
        if re.fullmatch('[0-9a-fA-F]{6}',row[0]):
            n+=1
            plan(n,brush,row)
        else:
            print(line)


if __name__=='__main__':
    main()
