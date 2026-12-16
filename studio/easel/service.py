# Milk glass lamps suspended from the ceiling on fine brass stems
opal=glow('fff0d0',3.3)
for x,y,z,r in [(-82,79,216,9.4),(68,96,202,10.2),(-103,121,205,6.2),(91,106,223,6.5)]:
    rod((x,y,z+r),(x,y,315),.53,front)
    for h in [z+r,z+r+7]:ring((x,y,h),1.22,.41,brass)
    spin((x,y,z),(0,0,1),[(r-1.1,r*.53),(r+.12,r*.49),(r+1.65,1.44),(r+4,1.33)],brass)
    orb((x,y,z),(r,r,r),opal)
    ring((x,y,z-.12),r,.16,front)
    area((x,y,z-r-1),(x,135,109),(16,16),33500,(1,.61,.31),'DISK')
group('07 Pendants')
# Citrus, caddies, shaker tins and glassware
orange=material('ed6b16',.33,.01,.038);lime=material('819327',.45,.01,.044);lemon=material('efbf23',.41,0,.046)
copper=material('bd6d47',.22,.86)
for x,y,c in [(73,125,orange),(96,128,lime),(-119,132,lemon)]:
    spin((x,y,107.6),(0,0,1),[(0,6),(.49,7),(1,6),(2,4),(3,4),(4,8),(6,11),(9,12),(9.6,11.9),(9,11.3),(6,9)],brass)
    for i in range(6):
        a=tau*i/6
        tx=x+7*cos(a);ty=y+7*sin(a)
        orb((tx,ty,118+u(-.8,.8)),(3.59,3.59,3.73),c)
        orb((tx,ty,121.37),(.39,.39,.27),stem)
    for i in range(3):
        a=tau*i/3
        orb((x+4.2*cos(a),y+4.2*sin(a),122.6),(3.52,3.52,3.61),c)
    orb((x,y,127),(3.57,3.57,3.4),c)
for x,y in [(-65,129),(-51,134),(117,129),(124,122),(51,132),(40,135)]:
    spin((x,y,107.61),(0,0,1),[(0,2.98),(.55,3.15),(16,4.36),(17,4.44),(17.8,4.53),(18.3,4.42),(19.8,3.81),(21,2.4),(24,2.04),(24.9,1.9)],rnd.choice([steel,copper]))
    ring((x,y,125.1),4.52,.17,steel)
for x,y in [(58,119),(-114,116),(112,116),(-73,117)]:
    spin((x,y,107.54),(0,0,1),[(0,3.4),(1,3.45),(7,3.51),(7.4,3.38)],glow('ffb344',3.28))
    for j in range(11):
        a=j*tau/11
        rod((x+3.45*cos(a),y+3.45*sin(a),108),(x+3.45*cos(a),y+3.45*sin(a),114.8),.167,bronze,9)
    ring((x,y,114.75),3.4,.22,brass)
    area((x,y,116),(x,123,107),(7,7),1930,(1,.33,.1))
group('08 Bar service')
# Brass carriage clock on the bartop. Hand meshes are animated by rig.py.
xx,yy,zz=-97,120,121.3
cube(xx,yy,108.8,21,10,2.55,brass,.76)
cube(xx,yy,110.1,14,7,2.12,ebony,.51)
spin((xx,yy+3,zz),(0,-1,0),[(0,11.1),(1,11.85),(6,11.85),(7,11.1)],brass,steps=96)
ring((xx,yy-3.97,zz),10.98,.6,gilt,(0,-1,0))
spin((xx,yy-4,zz),(0,-1,0),[(0,10.5),(.18,10.5)],glow('f9dfaf',.37),steps=72)
for j in range(12):
    a=j*tau/12
    rod((xx+9.86*sin(a),115.71,zz+9.86*cos(a)),(xx+8.12*sin(a),115.71,zz+8.12*cos(a)),.31,black,9)
