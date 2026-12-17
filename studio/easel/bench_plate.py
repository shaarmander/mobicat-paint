"""Bake just the empty shelf. The reel supplies tubes and wet paint at exposure time."""
import os
from pathlib import Path
root=Path(__file__).resolve().parent
__file__=str(root/'bar.py')
os.environ['VIEWS']='hero,detail'
os.environ['SKIP']='1'
exec((root/'bar.py').read_text())
for name,top,bottom in [('hero',1312,1592),('detail',1310,1750)]:
    shoot(name)
    scene.render.use_border=True
    scene.render.use_crop_to_border=True
    scene.render.border_min_x=0
    scene.render.border_max_x=1
    scene.render.border_min_y=(1920-bottom+.1)/1920
    scene.render.border_max_y=(1920-top+.1)/1920
    scene.render.filepath=str(root/(name+'-shelf.png'))
    bpy.ops.render.render(write_still=True)
