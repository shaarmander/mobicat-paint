# Curved and folded tropical leaves grown from stems in the bar planters.
leaves=[material(c,.37,.01,.018) for c in ['133b22','2d652b','678637','275c36','17482a','538043','7d9b50']]
stem=material('6c9341',.58)
def plant(x,y,z,s,n=19):
    spin((x,y,z),(0,0,1),[(0,7*s),(2*s,8*s),(18*s,10.1*s),(20*s,10*s),(20*s,9*s),(18*s,9*s)],bronze)
    for h in [2,17.3,19.1]:ring((x,y,z+h*s),(7.8+h*.115)*s,.36*s,front)
    stems=[];veins=[]
    for i in range(n):
        a=i*2.39+u(-.4,.4);d=Vector((cos(a),sin(a),0));l=Vector((-sin(a),cos(a),0))
        f=i/n;start=Vector((x,y,z+16*s))+d*s*u(.3,4)
        end=start+d*u(6,14)*s*(1.3-f)+Vector((0,0,s*(6+13*f)))
        stems.append([(start,1),(end,.64)])
        length=u(20,35)*s;w=length*u(.12,.24)
        vz=u(.67,1.2);dx=u(.85,1.25)-.7*f;drop=u(.35,.93)*(1.17-f*.86)
        bend=u(-.19,.19)
        vs=[];fs=[];rib=[]
        for j in range(13):
            t=j/12
            mid=end+length*(d*dx*t+Vector((0,0,vz*t-drop*t*t))+l*bend*t*t)
            rib.append((mid,.7*(1-t)+.12))
            width=w*(.001+sin(pi*t**.77)**.86)*(1+.052*sin(24*t))
            for k in range(-2,3):
                b=k*.5
                pt=mid+l*b*width+Vector((0,0,width*(.22*abs(b)+.22*b*cos(5*t+a))))-d*width*(.27*abs(b)+.06*sin(t*29))
                h=len(vs);vs.append(pt)
                if k>-2 and j:fs.append((h-6,h-5,h,h-1))
        veins.append(rib)
        mesh('Tropical foliage',vs,fs,rnd.choice(leaves))
    thread(stems,stem,.32*s);thread(veins,stem,.09*s)
for x,z,h in [(-69,186,1.13),(37,186,.86),(-32,186,.6),(63,148,1.11),(-123,153,.69),(142,108,1.42),(-149,108,1.32)]:
    cube(x,211,z-1,26,29,2,brass,.4)
    plant(x,208,z,h,26)
for x in [-73,35]:
    area((x,164,239),(x,213,215),(21,19),16500,(.83,1,.61))
