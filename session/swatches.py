"""Plot the actual solver outputs at matching locations and identical scale."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import sys
W,H=1360,1232
paper='#f6f4ee';ink='#18282d';muted='#43585c';blue='#115a88'
fig=Image.new('RGB',(W,H),paper);d=ImageDraw.Draw(fig)
def caption(x,y,t,n,fill=ink,font='Inter_700Bold.ttf',anchor='lt'):
    d.text((x,y),t,fill=fill,font=ImageFont.truetype(font,n),anchor=anchor)
caption(54,46,'MOBICAT PAINT     /     BRUSH TEST     01',23,blue)
caption(52,103,'How far does the blue travel?',70,ink,'../studio/easel/CormorantGaramond_700Bold.ttf')
caption(55,197,'A filbert sweeps from wet blue into tan. Each row starts with a clean brush.',28,muted)
for left,label in [(56,'Previous solver'),(693,'Wet-on-wet solver')]:
    d.line((left,258,left+610,258),fill=ink,width=2)
    caption(left,284,label,34)
    x=left+472
    d.line((x,302,x+125,302),fill=blue,width=4)
    d.polygon([(x+129,302),(x+111,293),(x+111,311)],fill=blue)
    src=np.load(('old_' if left==56 else 'new_')+'164798.npy').view('u1').reshape(2000,2000,4)[:,:,2::-1]
    for j,(name,sy) in enumerate([('No fresh paint',880),('Light ivory load',1000),('Full ivory load',1120)]):
        y=350+259*j
        caption(left,y,name,24,muted)
        cells=src[sy-59:sy+59,818:1198]
        fig.paste(Image.fromarray(cells).resize((610,189),Image.Resampling.LANCZOS),(left,y+42))
d.line((56,1130,W-56,1130),fill='#c3c5bb',width=2)
caption(56,1160,'Simulated canvas',24,blue)
caption(304,1160,'Each view spans 47.5 mm. The brush moves left to right.',24,muted)
fig.save(sys.argv[1] if len(sys.argv)>1 else 'Pigment-Transfer.png')
