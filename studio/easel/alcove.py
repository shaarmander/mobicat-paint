# Joinery. The counter, back bar, sign and lights occupy the same room.
bottle_mats=[material(c,.17,.245) for c in ('46200e','46290e','8d430c','102c24','123c34','262426','1f4040','754523','321925','203d26')]
labels=[material(c,.52) for c in ('ded1b3','d6a35b','181921','872e22','cfbd94','734b27')]
ox=grain('180e0c','53261c',2,.43)
ebony=grain('160f0e','51231b',0,.67)
bronze=material('885024',.37,.73)
verdigris=material('0c2825',.52,.05,.054)
ivory=material('e6d7ae',.36,.04)
def backarch(x,y,z,r,bottom,thick,mat):
    path=[(x-r,y,bottom)]+[(x-r*cos(i*pi/96),y,z+r*sin(i*pi/96)) for i in range(97)]+[(x+r,y,bottom)]
    thread([[(v,1) for v in path]],mat,thick)
def bottle(x,y,z,h,w):
    shade=rnd.choice(bottle_mats); label=rnd.choice(labels)
    k=h*u(.49,.73)
    a=spin((x,y,z),(0,0,1),[(.02,w*.82),(.6,w),(k-1,w),(k,w*.93),(k+1.4,w*.64),(k+2.6,1.24),(h-2,1.17),(h,1.39)],shade,steps=24)
    a.name="Back bar • bottle"
    spin((x,y,z),(0,0,1),[(2.5,w+.02),(k*u(.65,.91),w+.02)],label,steps=24,caps=False)
    spin((x,y,z),(0,0,1),[(h-3,1.28),(h-1,1.53),(h,1.5)],rnd.choice([brass,wine,black,bronze]),steps=16)
    spin((x,y,z),(0,0,1),[(h*.18,w+.04),(h*.197,w+.04)],brass,steps=20,caps=False)
    spin((x,y,z),(0,0,1),[(h*.28,w+.05),(h*.34,w+.05)],shade,steps=20,caps=False)
# Central bay, full-height stone and two glass cabinets.
def stone(light,dark,scale):
    m=material(light,.235,.06,.005);N=m.node_tree.nodes;L=m.node_tree.links
    uv=N.new('ShaderNodeTexCoord');v=N.new('ShaderNodeVectorMath');v.operation='MULTIPLY'
    v.inputs[1].default_value=(.43*scale,.53*scale,.77*scale)
    L.new(uv.outputs['Object'],v.inputs[0])
    n=N.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=.062;n.inputs['Distortion'].default_value=.54
    n.inputs['Detail'].default_value=6;n.inputs['Roughness'].default_value=.56
    L.new(v.outputs[0],n.inputs[0])
    ramp=N.new('ShaderNodeValToRGB')
    R=ramp.color_ramp.elements
    R[0].position=.27;R[0].color=color(light)
    R[1].position=.74;R[1].color=color(light)
    for k,f in [(.43,.1),(.498,.22),(.504,.93),(.511,.34),(.541,.08),(.61,.28),(.65,.04)]:
        e=R.new(k);e.color=tuple(a+(b-a)*f for a,b in zip(color(light),color(dark)))
    L.new(n.outputs['Fac'],ramp.inputs[0]);L.new(ramp.outputs[0],N.get('Principled BSDF').inputs['Base Color'])
    return m
marble=stone('f2eadb','584242',.62)
jade=stone('143e37','769483',.35)
mirror=material('8b7770',.25,.86)
front=material('e7cb92',.24,.77)
basecoat=material('191b1b',.25,.47)
topaz=glow('ffcf83',1.9)
# Full-width marble counter and very narrow reed moulding on a dark green face.
cube(0,155,103.7,524,94,7.6,marble,.81)
cube(0,109,99.7,522,2.5,1.15,front,.19)
cube(0,121,52,518,8,91,verdigris)
for x in range(-257,258,3):
    cube(x,116.6,53,2.71,2.1,87,spruce,.87)
for x in range(-250,256,51):cube(x,115.4,53,.44,.58,87,gilt,.15)
cube(0,115.7,10,515,2.1,9,bronze,.4)
for x in [-195,-60,75,201]:
    area((x,112,98),(x,116,63),(116,4),17500,(1,.54,.22))
rod((-246,93,17),(246,93,17),1.87,brass)
for x in range(-235,241,50):rod((x,93,17),(x,118,17),1.91,brass)
group('02 Counter')
# A curved upholstered back on four tapered legs with metal ferrules.
fabric=material('145046',.66,.02,.11)
seam=material('509180',.63)
for x,tilt in [(-169,-.08),(-81,.21),(69,-.12),(158,.17)]:
    y=64
    def local(a,b,z):return (x+a*cos(tilt)-b*sin(tilt),y+b*cos(tilt)+a*sin(tilt),z)
    for side in (-1,1):
        for k in (-1,1):
            bot=Vector(local(side*17.1,k*17.1,0));v=Vector(local(side*12.8,k*12.8,68))-bot
            spin(bot,v,[(0,.94),(1,1.04),(60,1.68),(68,2.42)],ebony,steps=24)
            spin(bot,v,[(.2,1.1),(14,1.31)],brass,steps=24)
        rod(local(-15,15*side,23),local(15,15*side,23),1.03,brass)
        rod(local(15*side,-15,23),local(15*side,15,23),.88,brass)
    spin((x,y,66),(0,0,1),[(0,19),(1,21),(4,22),(6,21)],ebony)
    ring((x,y,69),21.73,.62,front)
    spin((x,y,70),(0,0,1),[(0,20),(1,21.8),(5.5,22.3),(8,21.5),(9.4,20.1),(10.4,16),(10.6,.05)],fabric)
    ring((x,y,77.65),21.75,.27,seam)
    for a in [-.96,.96]:
        rod(local(19*sin(a),-19*cos(a),67),local(22*sin(a),-22*cos(a),94),1.37,brass)
    def curve(t,r,z):return local(r*sin(t),-r*cos(t),z-4.3*t*t)
    vs=[];fs=[]
    prof=[(19,91),(18.2,93),(18.5,105),(19.5,106.6),(22,107.5),(24,106.5),(24.6,104.5),(24.6,92),(23,90),(20.5,90),(19,91)]
    for j in range(55):
        a=(j/54-.5)*2.65
        for k,(r,z) in enumerate(prof):
            i=len(vs);vs.append(curve(a,r,z))
            if j*k:fs.append((i-12,i-11,i,i-1))
    fs += [tuple(range(10)),tuple(range(len(vs)-11,len(vs)-1))]
    mesh('Curved velvet bolster',vs,fs,fabric)
    for r,z,m in [(24.55,104.3,seam),(23.45,90.3,brass)]:
        thread([[(curve((i/54-.5)*2.65,r,z),1) for i in range(55)]],m,.31)
group('03 Stools')
# A recessed bay. The neon is supported by clips on the marble rather than a badge.
cx,cy,cz=-17.4,214,268
radius=34.5
cube(cx,231,207,137,10,217,jade,.41)
for side in [-1,1]:
    a=cx+side*65
    for dx,w,m in [(0,4,brass),(3,.8,front),(-5,.53,bronze),(-8,.46,gilt)]:
        cube(a+side*dx,224,209,w,3,209,m,.17)
    # Rounded cabinet opening, champagne mirror backing and thin brass mullions
    x=cx+side*112
    cube(x,237,196,83,4,192,mirror,.8)
    for dx in [-42,42]:
        cube(x+dx,216,206,3.2,41,214,bronze,.61)
        cube(x+dx,194.8,206,1.9,2.7,214,front,.49)
    backarch(x,193,245,40,108,1.21,front)
    backarch(x,195,245,37,108,.55,brass)
    for j,z in enumerate([113,153,193,233,288]):
        cube(x,216,z-1.15,82,39,2.15,brass,.28)
        cube(x,196,z,82,1,.71,front,.22)
        cube(x,220,z-2.2,79,17,.56,topaz,.22)
        area((x,213,z-3.3),(x,223,z-27),(70,10),21000,(1,.68,.31))
        if j==4:continue
        for k in range(8):
            if (k+j)%9==3:continue
            a=x+(k-3.5)*9.37+u(-.45,.45)
            bottle(a,u(208,218),z,u(20,31),u(3.2,4.55))
        for d in [-39,39]:rod((x+d,198,z),(x+d,198,z+6),.42,brass)
        rod((x-39,198,z+6),(x+39,198,z+6),.55,brass)
    cube(cx+side*193,231,211,74,12,216,jade)
    for dx in range(-33,34,3):cube(cx+side*193+dx,224,210,1.6,2.61,215,bronze,.55)
for j in range(3):
    z=302+j*4
    cube(0,205,z,520,33+j*6,4,brass if j==0 else pole,.57)
# Fine gold inlay in the stone surrounds the tubes.
for r,m,w in [(43,gilt,.32),(45,bronze,.48)]:
    ring((cx,225,cz),r,w,m,(0,-1,0))
for j in range(-14,15):
    a=j*pi/31
    r=min(87,55/max(.01,abs(sin(a))))
    if r<=45:continue
    rod((cx+45*sin(a),225,cz-45*cos(a)),(cx+r*sin(a),225,cz-r*cos(a)),.124,brass,8)
group('04 Back bar and stone')
for i in range(8):
    a=tau*i/8
    rod((cx+33.1*cos(a),cy+.25,cz+33.1*sin(a)),(cx+33.1*cos(a),226,cz+33.1*sin(a)),.44,steel,12)
    area((cx+29*cos(a),cy+1,cz+29*sin(a)),(cx+31*cos(a),225,cz+31*sin(a)),(17,13),1750,(1,.009,.19))
rose=glow('ff1478',8)
lines=json.loads((root/'tubes.json').read_text())
thread([[((cx+radius*x,cy,cz-radius*y),1) for y,x in path] for path in lines],rose,.226)
next(o for o in scene.objects if o.type=='CURVE' and o.active_material==rose).name='Mobicat • cat linework'
for r,w in [(.933,.21),(.977,.49)]:
    thread([[((cx+r*radius*cos(j*tau/192),cy,cz+r*radius*sin(j*tau/192)),1) for j in range(193)]],rose,w)
area((cx,211,cz),(0,108,91),(78,68),36000,(1,.024,.25))
area((cx,145,246),(cx,225,260),(151,84),64000,(.42,.85,.74))
