"""Amber Hour. Authored paths in an oil session, independent of any target image."""
from .director import Goal
from .vision import hierarchy,contour

def bed(s):
    def p(*a,**kw):s.apply(s.mark(*a,**kw))
    # Indigo and peacock blue. Preserve warm light for the area under the chin.
    p('234665',45,-15,108,35,66,75,21,143,-20,second='162c51',speed=218)
    p('234260',38,52,94,102,60,169,23,246,6,second='427c91',speed=209)
    p('539994',36,279,10,205,22,140,49,101,74,second='2b617a',speed=229)
    p('204464',37,107,62,156,52,216,52,281,37,second='306078',speed=189)
    p('236175',28,262,63,216,69,161,65,110,72,second='338590',speed=184)
    p('244257',29,128,94,196,88,234,95,271,93,speed=177)
    p('487c8c',(15,14,5),-14,87,36,47,46,19,89,-9,speed=168)
    p('102942',18,90,-8,80,19,61,48,19,73,1,92,speed=187)
    p('59a59c',(12,9,2),80,49,138,18,195,8,257,-13,flow=27,speed=185)
    p('26718b',(8,6,1.3),-9,41,16,21,22,-8,flow=24)
    p('0b2439',42,0,145,37,196,76,223,189,265,second='10243e',speed=178)
    p('224762',39,-18,190,42,227,113,260,second='162f49',speed=180)
    p('10243b',30,-24,216,31,250,74,273,speed=213)
    p('2b5c6e',23,119,212,170,223,222,249,276,253,second='13354d',speed=183)
    p('153047',17,90,222,171,246,229,272,speed=175)
    p('4a8087',15,3,137,34,150,59,174,76,192,speed=143)
    p('456475',(11,8,3),7,176,14,193,52,218,98,226,flow=28)
    p('b37254',30,76,182,134,189,192,204,271,230,second='945455',speed=181)
    p('ffc580',27,78,170,127,169,197,186,279,215,second='ee9c65',speed=198)
    p('f7cd8d',(14,10,4),83,177,128,178,174,187,222,205,flow=40)
    return s.checkpoint('Evening folds',regions={'blanket':(158,19,220,60)})

def transfer(a):
    s=a.s
    s.note('Blue folds above the head already have a strong value break. A bright line could compete with the face.',
           'Borrow the thin reflection from Low Tide for the upper fold. Check full flow on an isolated copy.')
    return a.choose(Goal('reflected light',(177,43,206,48),.32,11,
             'Let the cool fold show through the warm light.'),'ffeab2',4,
             167,48,184,46,201,45,217,43,flows=(100,),learn=False)

def mass(s):
    def p(*a,**kw):s.apply(s.mark(*a,**kw))
    # Rust half-tones and the shadow trapped between paw and cheek.
    p('67353b',27,62,150,105,149,151,154,211,178,second='472741',speed=164)
    p('964628',36,273,146,232,124,201,111,158,113,second='cc6b2d',speed=164)
    p('ba5930',33,269,170,219,150,174,136,second='803638',speed=165)
    p('ee8b36',28,169,99,208,103,248,113,277,127,second='e76f2a',speed=165)
    p('cb6528',19,185,159,212,166,266,191,second='9f4231',speed=163)
    # Skull tilted into a foreleg, ear on the left tucked beneath the blanket.
    p('923d27',36,55,133,70,112,108,87,137,94,second='ce6626',speed=133)
    p('c65b20',36,64,136,94,121,130,110,153,113,second='b14e20',speed=134)
    p('a04627',28,59,124,87,142,134,147,170,143,speed=142)
    p('d77528',30,58,116,87,90,110,81,145,89,165,108,second='f6ae48',speed=130)
    p('ef9031',17,67,104,97,78,117,72,140,78,155,91,speed=139)
    p('b84b22',(4,14,21),26,106,38,112,49,127,57,140,tool='edge',pressure=.83)
    p('ef8b34',(3,9,14),26,106,45,105,68,109,tool='edge',pressure=.52)
    p('713535',(4,10,13),34,111,48,119,61,132)
    p('e68234',(6,12,17),103,28,105,44,101,63,95,79,tool='edge',pressure=.71)
    p('8f3526',(2.6,7,10),103,39,102,55,98,67,95,74,tool='edge',roll=67)
    p('ffcf75',(3,8,16),104,32,110,51,116,69,120,82,tool='edge',pressure=.63)
    # Value planes. Let the warm violet light turn under the chin.
    p('e4954b',27,87,130,101,128,118,120,143,112,second='fcb354',speed=130)
    p('ffca74',19,101,85,119,92,139,110,151,117,speed=142)
    p('f7bb57',24,123,84,145,88,157,105,165,126,second='ffdf93',speed=129)
    p('ffe5a7',29,153,117,163,123,171,136,198,141,second='ffcc86',speed=123)
    p('ffd693',23,120,137,145,140,165,130,178,112,speed=163)
    p('ffefc1',20,150,104,159,102,174,108,185,125,speed=125)
    p('b46d4e',13,112,144,128,151,150,151,161,146,flow=60)
    p('7b4043',9,84,149,108,147,136,151,161,149,flow=60)
    # The paw turns under the cheek.
    p('d69557',24,63,162,94,166,128,163,170,169,213,182,second='aa5841',speed=119)
    p('ffc177',20,218,174,181,160,147,157,97,159,71,151,second='ffe2a4',speed=155)
    p('ffe7ac',21,66,165,64,155,74,150,95,155,speed=110)
    p('ffdea6',(11,13,3),73,150,90,151,115,156,156,157,188,152,flow=52,speed=154)
    return s.checkpoint('Leaning into the paw',regions={'cheek':(112,109,162,149),'paw':(66,154,136,169)})

def turn(s):
    s.note('Both ears have blue holes and the stripe of blue at the far cheek splits the face.',
           'Close those holes with warm reflected color. Let the body recede and carve the tabby pattern along the skull.')
    def p(*a,**kw):s.apply(s.mark(*a,**kw))
    p('b56137',15,104,51,106,63,108,75,pressure=.84)
    p('d98a52',9,110,57,110,70,114,79)
    p('4c2b36',(1.7,5,9),104,41,102,60,96,73)
    p('eb8158',(2,5,7),104,43,106,62,103,74)
    p('ffdf8b',(1,4,8),104,27,108,48,112,64,119,76)
    p('fff3ba',(1,2,1),104,28,106,45,108,62,106,71,flow=70)
    p('b76741',14,37,111,53,114,64,121)
    p('6f3533',(3,9,13),30,108,48,118,60,135)
    p('e28555',(1,3,7),31,107,44,112,54,120)
    p('ffb447',(1,4,2),23,105,38,104,53,106,68,110)
    p('6c2b26',(12,8,3),49,122,58,113,70,110)
    p('e7a45f',16,126,101,139,113,150,122,156,132)
    p('df8b44',14,137,117,139,107,145,98)
    p('ffe09a',14,144,124,151,110,160,104)
    p('863a26',(8,13,5),196,106,188,119,192,133,208,151,flow=52)
    p('ffc454',(7,12,4),203,104,201,116,210,135,226,149,flow=47)
    p('8b3a2b',(11,8,2),231,114,223,126,224,138,235,154)
    p('f99c37',(9,14,3),247,116,241,131,245,145,258,158)
    p('e68731',16,184,129,205,149,211,169,second='fdb640',flow=37)
    p('9e4533',(6,12,4),264,163,244,175,209,173,flow=65)
    p('ffbe58',(3,6,2),176,98,198,99,229,105,262,117,flow=62)
    p('ffe89e',(2,5,1),181,104,181,117,193,132,flow=32)
    p('ffb640',(4,9,2),55,120,76,110,97,106,111,111)
    p('692a22',(5,7,2),57,103,68,105,81,110,91,111)
    p('a33719',(10,8,1),69,95,78,98,91,105,106,110)
    p('f29026',(6,8,2),81,93,92,96,109,107)
    p('b34c1f',(3,7,1.5),85,82,100,89,112,103)
    p('873329',(5,5,1),97,78,107,86,115,99,flow=77)
    p('ffcb68',(8,5,2),98,76,110,83,116,96)
    p('c45626',(5,6,1),124,73,117,84,118,99)
    p('fcac46',(9,8,3),146,82,133,81,123,93)
    p('c96528',(4,6,1),144,84,136,87,127,97)
    p('fff4c9',(3,12,15),115,92,119,104,133,114,144,123)
    p('ffdb91',(8,6,2),107,93,113,105,131,115)
    p('fff2c7',(4,8,10),164,102,150,113,146,127)
    p('fdd795',(7,12,6),111,116,122,116,137,128)
    p('a15130',(10,13,8),61,133,74,124,93,121,108,123)
    p('f2932e',(1,8,6),58,135,78,131,90,125,104,122)
    p('ac5123',(4,9,2),61,141,78,139,91,132,99,124)
    p('ffc168',(2,8,8),78,140,96,137,108,128,114,118)
    p('743734',(2,6,4),96,143,121,145,137,149,159,147)
    p('cf894e',(4,13,8),111,124,114,135,126,139,144,136)
    return s.checkpoint('Warm and cool planes',regions={'brow':(71,80,115,115),'muzzle':(118,114,152,149)})

def sleep(a):
    s=a.s
    s.note('The tabby marks are louder than the soft planes. A tiny dark seam still breaks through near the nose.',
           'Soften the brow, place the nose over the seam and judge a curved near eyelid against the light above it.')
    def p(*args,**kw):s.apply(s.mark(*args,**kw))
    p('ffc663',(5,10,2),81,90,100,101,109,111,flow=21)
    p('fda347',(5,8,3),67,112,87,111,103,112,flow=26)
    p('f9a346',(2,5,2),139,83,129,91,124,104,flow=30)
    p('fff1b2',(2,5,1),105,78,114,86,117,101)
    p('fff3cf',(4,7,8),123,109,135,116,140,123)
    p('ffd88e',(3,5,1),102,113,115,115,130,121)
    p('79352a',(1,4,2),133,89,127,98,126,104,130,108,flow=65)
    p('441f25',(1,2.1,.9),134,88,129,96,127,103,130,108,136,109,tool='tip',pressure=.79)
    p('ffc45e',(1.5,2,.8),137,90,132,97,131,103,134,106)
    p('ffc25b',(1.5,4,1),68,118,84,113,95,112,105,115)
    p('93462e',(1.6,5,1),64,126,80,119,94,116,105,117,110,119,flow=43)
    def eyelid(color,tool,width,flow):
        return s.mark(color,width,67,125,79,120,91,117,102,117,109,119,tool=tool,flow=flow,pressure=.77)
    def loss(v):
        gap=contour(v,(88,113,99,115),(88,116,99,118.5))
        return abs(.36-gap)
    result=a.edit('Quiet near eyelid',loss,{
        'thin':eyelid('47212a','tip',(1,1.6,.65),47),
        'umber':eyelid('421f24','round',(1,2.5,1),80),
        'bold':eyelid('26172a','round',(2,4,2),100)},.015,box=(57,105,116,132))
    print(result)
    p('ffe6aa',(2,4,6),109,122,119,127,127,132,135,135)
    p('ffd189',(4,8,4),112,131,118,137,131,140,140,139)
    p('fff5d5',(3,8,9),155,115,149,126,150,138)
    p('efb978',(3,5,1),153,114,144,117,143,125,flow=51)
    p('853638',(1,3,1),145,118,145,126,142,131,137,132,131,130)
    p('bd5045',(3,7,2),133,129,138,126,145,120)
    p('f39478',(2,6,1),132,127,137,124,144,119)
    p('ed8069',(3,4,1),137,126,143,127,146,132,147,134)
    p('762531',(1,1.8,.7),142,124,144,121,145,122,145,125,tool='tip')
    p('69262a',1.6,136,130,140,129,142,130,tool='tip',pressure=.78)
    p('ffcf9c',1.5,134,125,138,122,143,120,tool='tip',flow=66)
    p('9e5043',(1,1.8,.8),144,129,147,134,147,137,tool='tip')
    p('703332',(1,2,.8),147,135,144,139,138,142,130,143,119,141,tool='tip',pressure=.83)
    p('99443a',1.25,147,135,150,137,154,137,158,135,tool='tip')
    p('ffedc1',(1.5,3,2),125,145,134,146,143,143,147,139)
    p('fffbdd',(1,4,2),150,140,156,140,163,134)
    return s.checkpoint('Closed eyes',regions={'eye':(68,103,112,129),'nose':(131,118,148,135),'back':(182,101,239,156)})

def soften(a):
    s=a.s
    s.note('The selected eyelid has the value gap I wanted at its center but the outer end looks heavy. The paw merges into the cushion.',
           'Cut into the outer end with warm fur and separate the underside of the paw with a violet shadow.')
    def p(*args,**kw):s.apply(s.mark(*args,**kw))
    def accent(panel):
        outer=contour(panel,(68,120,77,122),(68,124,77,126.5))
        center=contour(panel,(88,113,99,115),(88,116,99,118.5))
        return abs(outer-.15)+.5*abs(center-.36)
    def narrow(color,width,flow):
        return s.mark(color,width,59,129,69,127,80,122,91,119,104,119,flow=flow,tool='round')
    print(a.edit('Taper toward the outer corner',accent,{
        'soft':narrow('e88438',(4,3,1),12),'cut':narrow('f39232',(7,5,2),48),
        'light':narrow('ffbf65',(7,6,2),100)},.01,box=(57,105,116,132)))
    p('b56137',(2,3,1),56,126,66,123,74,121,82,118)
    p('d57531',(1,4,1),61,129,71,129,88,122,flow=33)
    p('fec367',(1,2,1),79,123,91,120,100,120,flow=53)
    p('66302a',(1.3,2.8,.9),134,89,129,96,128,103,131,107,tool='round',pressure=.48)
    p('e7843e',(2,3,.9),138,89,132,98,131,102)
    p('fa9a88',(2,3,1),133,128,138,125,143,123,flow=70)
    p('ae4d49',(2,2,1),135,129,140,127,144,128,flow=38)
    p('fff5cc',(2,4,2),120,138,130,141,141,138,flow=45)
    p('f7bd7b',(3,4,1),104,128,113,126,124,129,flow=51)
    p('fff0c7',(2,6,4),147,119,158,110,169,109,flow=54)
    p('ffebaf',(3,9,4),153,146,167,139,175,123,174,114,flow=69)
    p('fac073',(1,6,2),170,110,179,126,176,138,flow=41)
    p('aa5b41',(2,5,2),168,143,184,144,196,153,204,164,flow=35)
    p('88463d',(1,6,2),58,163,73,172,97,174,139,171,182,179,209,191,flow=63)
    p('74333c',(3,5,1),74,173,95,175,127,172,149,173)
    p('bf7849',(2,8,4),89,171,123,168,163,169,207,183)
    p('f2af66',(3,8,6),97,170,115,166,154,165,185,172,205,181)
    p('ac664d',(3,7,1),61,167,62,154,69,148,77,146,flow=75)
    p('ffd28a',(2,9,8),83,148,73,150,67,157,66,164,72,169)
    p('ffd188',(4,9,6),104,153,88,152,80,159,78,166,83,171)
    p('ffd894',(9,7,2),109,155,94,160,92,168,98,172)
    p('a86049',(1,2.6,.8),78,170,76,164,79,158,85,154,flow=50)
    p('bd7249',(1,2.7,1),91,172,89,166,92,161,98,158,flow=61)
    p('fff0ba',(2,6,4),64,157,71,150,80,148,99,152,120,155)
    p('ffebb4',(1,4,2),79,160,84,155,92,154,105,155)
    p('fff2c2',(1,5,3),92,163,99,158,108,157,127,158)
    p('ffe5a9',(1.3,6,3),113,152,138,153,168,150,192,158,215,176,flow=75)
    p('d28448',(3,9,2),201,156,211,169,214,181,214,186,flow=34)
    light=a.choose(Goal('scattered light',(116,151,139,155),.43,15,
                 'Catch the ridge directly below the muzzle.'),'fff9d8',4,
                 104,151,118,153,137,153,157,150,flows=(65,24,10,5,0))
    print(light['chosen'])
    return s.checkpoint('Resting on a paw',regions={'eye':(68,103,112,129),'paw':(64,147,125,176)})

def glints(a):
    s=a.s
    s.note('The paw reads now. The paired parallel lines on the shoulder compete with it. The forehead stripes feel flat.',
           'Fold the stripes into the coat, then draw stray hairs with the small sable and rigger. Keep the long whiskers for last.')
    def p(*args,**kw):s.apply(s.mark(*args,**kw))
    p('da7630',(8,19,5),207,115,225,144,235,167,246,177,second='ec9848',flow=23)
    p('bb562a',(3,12,3),183,120,195,135,206,151,flow=48)
    p('f39c36',(2,8,3),180,126,198,141,204,157,flow=32)
    p('d97f32',(3,9,1),220,126,229,144,247,153,flow=38)
    p('ffa944',(2,5,1),188,103,202,105,223,114,flow=48)
    p('c76831',(3,11,1),215,174,227,163,242,162,261,145,flow=51)
    p('07405a',(2,12,4),-4,124,20,137,46,156,67,193,96,212,flow=47)
    p('152b43',(5,14,3),10,131,34,145,61,183,87,199,flow=61)
    p('224563',(7,18,5),57,190,82,203,106,223,119,257,second='0c2037',flow=73)
    p('315b72',(7,15,3),77,194,102,211,136,230,180,267,flow=36)
    p('16314a',(4,13,7),133,217,187,230,230,244,269,265,flow=40)
    p('f5b977',(3,7,2),89,180,130,184,177,193,235,221,flow=36)
    p('ffdb89',(2,4,1),185,186,209,194,237,206,flow=34)
    p('874027',(3,5,1),65,97,75,95,81,90,100,95,flow=33)
    p('ef8e31',(2,4,2),59,102,70,97,87,106,flow=41)
    p('ffbd58',(1,4,1),72,88,77,87,83,89,93,97)
    p('ffcb70',(1,3,1),81,80,86,82,97,90)
    p('ffcd64',(1,3,1),119,70,129,72,139,77,149,88)
    p('e27f3b',(1,4,1),54,118,61,111,73,109)
    p('faad4d',(1,2,1),38,113,54,111,71,112,tool='tip')
    p('ffe6a8',(1,2,1),102,42,103,56,101,68,98,74,tool='tip')
    p('ffe493',(1,2,1),105,29,109,46,117,55,tool='tip',flow=56)
    p('ffe8a7',1.1,111,43,113,52,118,62,122,64,tool='tip',service='keep',flow=47)
    p('fff2b2',1,104,30,108,39,110,48,tool='tip',service='keep')
    p('ffcd78',(2,4,1),110,58,116,67,121,70)
    p('fff4bd',(1.4,2,.6),109,65,116,74,119,82,tool='tip')
    p('ffce6a',1.3,117,72,123,69,130,70,tool='tip')
    p('e27f2f',(2,4,1),125,78,130,75,141,83)
    p('ffe698',(2,3,1),134,82,142,86,149,93)
    p('e99d47',(1,4,1),87,102,101,104,112,111,flow=36)
    p('ffedac',1.5,91,110,100,111,109,116,tool='tip',flow=55)
    p('83462c',(1,3,1),73,127,87,123,100,122,flow=38)
    p('ffcf76',1.3,63,134,76,130,86,126,tool='tip',flow=39)
    p('ffe7a8',1.2,74,140,93,134,101,128,tool='tip')
    p('b25126',(1,3,1),81,141,95,138,108,127,flow=28)
    p('ffefb7',(1,3,1),68,149,79,145,94,149,109,152)
    p('ffdf8c',1.5,67,158,75,153,85,152,tool='tip')
    p('ffebbb',(1,3,1),131,158,155,156,175,159,191,163,flow=63)
    p('ffe9a9',1.4,162,145,172,137,177,128,tool='tip')
    p('ffc367',1.45,170,142,181,133,182,125,tool='tip',flow=61)
    p('ffefd0',(2,4,1),157,120,167,113,177,114,flow=73)
    return s.checkpoint('Fold and fur',regions={'face':(72,86,158,146),'coat':(181,104,250,158)})

def whiskers(a):
    s=a.s
    def p(*args,**kw):s.apply(s.mark(*args,**kw))
    # Whisker pads, small pigment breaks around the nose and a few long arcs.
    for x,y in [(121,135),(116,131),(127,134),(123,138),(155,128),(157,124)]:
        p('944326',1,x,y,x+1.55,y-.63,tool='tip',pressure=.52,flow=28,speed=42)
    p('fff8da',1.2,136,123,139,122,tool='tip',flow=51)
    p('ffd290',(1.2,3,.9),127,132,134,134,140,133,flow=46)
    p('fff1c2',(1.2,2.8,1),153,134,163,128,170,118,flow=60)
    w=a.choose(Goal('whisker',(64,133,86,136.5),.46,14,
         'An ivory whisker glances across the shadow below the near eye.'),'fffad5',.75,
         118,133,99,133,78,134,57,137,33,143,brush='pen',pressure=.63,
         flows=(100,47,23,9),speed=70)
    print(w['chosen'])
    p('ffe5ae',.7,120,135,100,135,79,138,60,144,48,152,tool='pen',pressure=.64,flow=49)
    p('fff8d1',.73,119,138,100,139,80,144,66,153,tool='pen',pressure=.68,flow=65)
    p('ffeab6',.68,115,131,91,128,75,127,58,128,44,131,tool='pen',pressure=.56,flow=40)
    p('fffde7',.7,156,126,166,114,177,106,195,100,217,98,tool='pen',pressure=.72,flow=68)
    p('fff6cc',.6,156,130,171,120,186,115,203,114,tool='pen',pressure=.6,flow=46)
    p('fff5c8',.61,153,123,166,104,178,96,192,90,tool='pen',pressure=.62,flow=62)
    p('fff6be',.65,111,100,105,84,94,66,86,58,tool='pen',pressure=.55,flow=54)
    p('ffd583',.65,108,104,99,93,86,82,73,76,tool='pen',pressure=.64,flow=40)
    p('fffada',.55,145,98,154,84,157,69,tool='pen',pressure=.63,flow=58)
    p('ffc96c',.55,142,98,148,85,148,73,tool='pen',pressure=.56,flow=45)
    return s.checkpoint('Fine sable',regions={'muzzle':(110,115,163,148),'whiskers':(45,125,87,152)})

def finish(a):
    s=a.s
    s.note('The shoulder and paw meet in a hard V. Their value jump is almost as strong as the darkest part of the face.',
           'Try two ways of losing that edge, protecting the contrast between face and coat. Leave the rest quiet.')
    def turn(v):
        gap=contour(v,(202,172,210,175),(212,173,220,176))
        ratio=hierarchy(v,(70,87,159,145),(177,109,248,172))['contrast_ratio']
        return abs(gap-.17)+.22*max(0,1.6-ratio)
    def group(flow):
        return (s.mark('c76d39',16,250,158,232,166,214,174,flow=flow,tool='soft')+
                s.mark('e3994f',(3,13,4),195,139,207,156,213,167,219,175,flow=flow,tool='edge'))
    print(a.edit('Lose the shoulder edge',turn,{'skim':group(12),'scumble':group(42),
         'glaze':s.mark('e39843',19,233,147,222,159,212,172,209,176,flow=26,tool='belly')},.01,box=(176,136,249,194)))
    return s.checkpoint('Amber Hour',regions={'face':(70,87,159,145),'coat':(177,109,248,172),'paw':(61,148,175,173)})
