"""First canvas. The artist chooses the shapes, order and review questions."""

def mass(s):
    def put(*args,**opts):
        s.apply(s.mark(*args,**opts))
    # Reserve the blue ground for water. Point the high cloud towards the light.
    put('3d7682',35,-8,12,45,15,112,7,192,0,second='295272',speed=162)
    put('76a69e',34,187,19,126,26,72,29,-14,28,second='58969b',speed=161)
    put('dec18b',32,-12,44,34,46,110,40,188,34,second='91b4a8',speed=152)
    put('f59164',31,185,56,120,56,68,62,-14,64,second='ffc77b',speed=155)
    put('ffb253',26,-12,78,37,76,133,67,186,68,second='fa9156',speed=148)
    put('ffd68a',17,182,74,137,74,91,79,36,84,-7,86,speed=150)
    put('527582',(12,10,3),-8,60,11,57,31,67,54,68,82,78,speed=118)
    put('204b63',(19,15,4),-10,68,16,68,36,74,60,76,75,84,speed=122)
    put('18314b',(21,16,5),-8,78,21,79,38,80,63,85,91,85,speed=138)
    put('5f6873',(13,9,3),185,64,158,69,142,76,124,77,104,82,speed=117)
    put('214b5c',(11,12,3),186,79,145,80,117,84,94,85,speed=128)
    put('418d8d',17,-14,94,42,94,106,92,192,88,second='317485',speed=138)
    put('337182',20,187,103,101,105,54,106,-9,109,second='246178',speed=138)
    put('1c3e5e',24,-10,129,47,126,89,120,184,119,second='24546d',speed=138)
    put('13374e',29,185,141,135,135,85,141,13,151,-14,152,second='145869',speed=149)
    put('122938',19,-6,168,32,164,93,158,154,161,192,148,speed=168)
    return s.checkpoint('The tide line',regions={'sky':(38,22,133,73),'sea':(18,92,145,143)})

def reflection(artist):
    from .director import Goal
    artist.s.note('A dark gap divides the capes. A scattering of blue dots near the left shore reads as rocks.',
                  'Keep the rocks. Try a thin warm sheen below the gap before placing the sun.')
    return artist.choose(Goal('reflected light',(78,113,104,118),.32,11,
        'For a broken reflection over wet blue, reduce transfer before changing to a lighter pigment.'),
        'fff1bc',4,69,116,86,115,112,116)

def glow(s):
    def p(*a,**kw):s.apply(s.mark(*a,**kw))
    p('ffbc77',(7,5,1.4),-8,37,30,43,59,42,76,43,flow=25)
    p('ffdaad',(3,2,1),44,48,81,45,104,40,118,40,flow=20)
    p('ffe4b0',(3,2,1),166,30,136,31,112,34,88,39,flow=15)
    p('5cb4b3',(5,5,1),-4,14,28,19,58,22,81,21,flow=13)
    p('e98368',(6,5,2),21,57,39,58,72,53,flow=29)
    p('e86d48',(9,6,1),174,57,145,55,123,56,109,56,flow=20)
    p('ffa45f',(7,5,2),29,65,63,63,86,59,116,58,flow=36)
    # Build the sun from warm to pale. Leave the horizon broken.
    p('ffe593',18,94,52,94,62,94,74,tool='soft',shape='leaf',speed=40,flow=45)
    p('fff1ac',14,93,56,93,64,93,71,tool='edge',shape='leaf',pressure=.88,flow=90)
    p('fff8c6',10,88,63,94,62,101,63,flow=81)
    p('ffca79',(3,1.6,1),72,72,95,71,112,71,flow=70)
    p('ffe7a1',2.5,59,84,81,84,111,82,129,82,flow=68)
    p('f49a59',2,127,84,109,85,63,85,flow=66)
    for y,x,r,c,f in [(88,87,17,'ffe59b',45),(91,92,12,'ffe598',75),(94,84,8,'ffa351',39),
            (97,94,16,'fa8646',32),(99,90,9,'ffe49b',56),(103,91,12,'ffd35b',47),
            (107,81,16,'f08645',28),(110,90,10,'ffcb6f',56),(113,96,5,'ffe989',65),
            (119,82,10,'ffb94c',22),(124,91,17,'ff9261',28),(127,92,6,'ffe2a1',48),
            (132,80,10,'f0935b',17),(135,100,10,'f9885b',14),(141,90,5,'ffcf70',32)]:
        p(c,2 if y%2 else 2.8,x-r,y,x-1,y-.5,x+r,y-.4,flow=f)
    for x,y,r in [(2,103,33),(115,99,44),(18,122,36),(120,116,31),(7,132,53),
                  (124,145,39),(28,143,26),(110,151,21),(46,95,22)]:
        p('73d3c2',(2.8,1.8,1),x,y,x+.5*r,y-.7,x+r,y-2.1,flow=9)
    return s.checkpoint('Sun path',regions={'sun':(80,51,106,80),'reflection':(72,90,110,136)})

def sail(a):
    s=a.s
    s.note('The reflections pull more attention than the sun in the value study. The lit water needs a scale cue.',
           'Float a small sail on the left against the cape. Give the sun one bright lower edge.')
    def p(*x,**kw):s.apply(s.mark(*x,**kw))
    p('fffbcc',(5,6,2),87,60,92,62,98,62,flow=92)
    p('ffec9a',(3,2,1),78,66,89,66,104,65,flow=63)
    p('ffc669',(5,3,1.6),37,61,60,59,79,59,flow=15)
    p('2a657a',(5,3,1),-5,24,21,23,48,25,flow=29)
    p('3b7381',(2.8,2,1),166,31,151,30,117,33,flow=33)
    p('0b2337',(3,4,2),34,101,40,102,49,102,54,100)
    p('1a2332',1.4,43,101,43,85,43,67)
    p('f9c674',(1.8,2.2,1),44,70,44.5,85,45,99)
    p('ffdd9a',(2,6,9),45,75,47,84,49,92,50,98,tool='edge',roll=43,pressure=.44)
    p('fff6ca',(1,3,6),45,73,46,83,46,93,46,99)
    p('ffc588',(1,2,2),45,98,51,98,57,97)
    p('f3b371',2.5,41,80,39,90,35,99)
    p('ffe8a5',3.4,40,87,39,95,38,99)
    p('ff9557',1.6,43,70,47,69,51,70)
    p('18263a',2,33,100,46,101,56,99)
    p('ffc473',1.3,36,100,45,100,54,99)
    p('0e2e43',(4,4,1),27,107,40,107,58,105,flow=46)
    for x,y,r in ((42,108,7),(44,111,5),(40,114,3),(44,118,2)):
        p('f9ac70',1.6,x-r,y,x+r,y-.4,flow=17)
    p('0d2531',(10,11,4),176,139,154,144,140,148,113,153)
    p('0b2232',15,169,148,143,153,127,159,93,163)
    p('071d30',9,113,169,126,165,155,162,177,152)
    p('437f7a',(4,3,1),148,147,158,144,174,141,flow=57)
    for x,y,d in [(151,148,9),(154,147,17),(156,145,13),(159,145,20),
                  (137,154,9),(140,151,13),(164,144,28)]:
        p('112333',(2.6,1.6,.7),x,y+3,x-2,y-d*.65,x-5,y-d)
    for x,y,w in [(62,30,5),(76,32,3.1),(69,26,3.3)]:
        p('142e42',1.4,x-w,y-1.7,x-1,y-.8,x,y+1.2)
        p('142e42',1.2,x,y+1,x+1,y-1.3,x+w,y-2.1)
    return s.checkpoint('The crossing',regions={'sun':(80,51,106,80),'sail':(30,68,58,109)})

def finish(a):
    s=a.s
    s.note('The sail reads as a tilted mast and the left edge of the sun flares too far.',
           'Fill out the foot of the sail. Cut back the flare and stop once the reflection is bright enough.')
    def p(*x,**kw):s.apply(s.mark(*x,**kw))
    p('ffad6d',4,68,68,75,66,84,65,flow=70)
    p('ffa366',3,67,62,78,62,85,62,flow=90)
    p('ffe590',4,88,66,91,67,96,66,flow=68)
    p('ffedb0',3,86,57,92,55,98,57,flow=69)
    p('f8be6e',3.3,47,79,50,87,58,97,flow=75)
    p('fcd383',5,46,87,49,92,53,97,flow=90)
    p('fff5ce',2.8,45,97,49,96,56,96)
    p('fff3bf',1.3,44,80,45,88,46,96)
    p('172642',1.3,42,99,42,82,42,68)
    p('ffdb89',1.3,32,99,37,93,41,86)
    p('123649',1.8,27,105,43,104,56,104)
    p('fece76',1.4,43,106,49,106,57,106)
    p('e6a054',1.2,32,111,42,110,49,110,flow=31)
    p('0b2532',3,128,158,147,154,169,150,flow=57)
    p('ffcc84',1.2,140,143,139,139,135,135,flow=44)
    p('f6ac63',1.4,152,138,149,132,147,130,flow=36)
    p('1e5165',(3.4,3,1.6),56,100,67,101,80,102,flow=57)
    p('ffcd8a',1.6,69,92,85,91,100,90,flow=57)
    p('f5b569',1.4,79,127,92,126,113,125,flow=31)
    p('ffd294',1.4,80,146,85,145,98,145,flow=29)
    # Only add another accent when the main light still needs one.
    from .vision import describe
    a.edit('Reserve the sun as the brightest area',
        lambda panel:max(0,.14-describe(panel,(80,51,106,80))['bright']),
        {'touch of ivory':s.mark('fff8da',4,88,62,94,64,99,62)},.005)
    return s.checkpoint('Low Tide',regions={'sun':(80,51,106,80),'water':(68,94,113,140)})
