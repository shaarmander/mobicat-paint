# Studio H-frame, adjustable top shoe, brass travel hardware.
angle=math.radians(5.5)
def rail(x,y,z,w,d,h,m,b=.19):
    o=cube(x,y+(z-125)*math.tan(angle),z,w,d,h,m,b)
    o.rotation_euler.x=-angle
    return o
for x in [-34,34]:
    cube(x,5,4.5,7.9,76,6.7,oakX,.51)
    for y in [-24,34]:
        cube(x,y,.9,7,8,1.85,black,.34)
        rod((x,y,7.85),(x,y,8.2),1.17,brass)
    rail(x,6.6,92,6,6,171,oak,.38)
    rail(x,3.51,44,1.6,.32,54,pole,.06)
    for z in range(23,57,5):
        y=3.51+(z-125)*math.tan(angle)
        rod((x,y,z),(x,y-.4,z),.58,black)
    for z in [15,46]:
        y=3.51+(z-125)*math.tan(angle)
        rod((x,y+.5,z),(x,y-1,z),1.05,brass)
    rod((x,7,114),(x,36,7),2.1,pole)
    rod((x,20,65),(x,36,7),1.2,brass)
for z in (14,60,153):rail(0,6.6,z,68,4.8,7,oakX)
rail(0,6.4,112,9,5.8,159,oak,.34)
rail(0,3.44,112,1.77,.5,148,pole,.23)
for z in range(40,162,3):rail(0,3.14,z,1.86,.54,.61,brass,.1)
rail(0,1.7,185,14,6.2,17.5,oak,.76)
rail(0,-.4,178,27,9.4,3.65,oakX,.28)
rail(0,-1.0,176.2,25,7,.59,pole,.08)
for x in [-9,9]:
    rod((x,0,178.15),(x,-.9,178.15),.65,brass)
rod((0,4.8,186),(0,1.4,186),2.9,brass)
rod((0,1.45,186),(0,-1.28,186),2.5,black,12)
rod((0,-1.35,186),(0,-1.52,186),1.05,brass)
rail(0,1.6,71,108,14,4.8,oakX,.38)
rail(0,1.4,73.61,107.2,13.9,.55,wal,.09)
rail(0,3,65,91,6,8.6,oakX,.37)
for x in [-49,-27,27,49]:rod((x,-10.6,71),(x,-11.02,71),.75,brass)
text_obj('MOBICAT',(0,-11.08,71.22),3.48,pole,1.3)
panel=rail(0,1.58,125,102,3.16,102.45,silk,.23)
# Bench with tempered mixing palette
cube(0,-24,55.3,96,46,3,oakX,.4)
cube(0,-46.55,54,96,1.2,3.7,oakX,.25)
cube(0,-26,57.11,87,37,.6,material('877262',.27,.1,.025),.29)
for x in (-34,34):
    rod((x,-30,53.8),(x,-2.2,32),1.14,brass)
    cube(x,-19,52.4,3.21,31.5,3.14,oakX,.25)
# Tubes and paint are placed by the exposure renderer.
# Brass cups with real brush geometry
cx,cy=38,-18
spin((cx,cy,56.8),(0,0,1),[(0,4.2),(1.2,4.41),(12,4.77),(12.4,4.8),(12.61,4.61),(12,4.31),(1.2,4)],brass)
ring((cx,cy,69.13),4.76,.23,gilt)
spin((cx,cy,56.8),(0,0,1),[(10.7,4.4),(10.86,4.5)],material('463218',.15,.45))
