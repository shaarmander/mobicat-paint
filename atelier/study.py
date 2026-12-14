"""Run the two original oil paintings and export a portable experience book."""
from pathlib import Path
import argparse
import time
import json
from .easel import Easel
from .director import Artist
from .experience import Notebook
from . import tide, amber


def paint(root):
    root.mkdir(parents=True,exist_ok=False)
    db=root/'memory.db'
    start=time.monotonic()
    with Easel(root/'tide',168,'102c45') as sea:
        a=Artist(sea,Notebook(db),'Low Tide')
        tide.mass(sea)
        tide.reflection(a)
        tide.glow(sea)
        tide.sail(a)
        tide.finish(a)
    middle=time.monotonic()
    print('Low Tide complete',round(middle-start,1),'seconds',flush=True)
    with Easel(root/'amber',256,'11243d') as cat:
        b=Artist(cat,Notebook(db),'Amber Hour')
        amber.bed(cat)
        result=amber.transfer(b)
        if not result['source']:raise RuntimeError('Missing lesson')
        amber.mass(cat)
        amber.turn(cat)
        amber.sleep(b)
        amber.soften(b)
        amber.glints(b)
        amber.whiskers(b)
        amber.finish(b)
    end=time.monotonic()
    print('Amber Hour complete',round(end-middle,1),'seconds',flush=True)
    Notebook(db).export(root/'lessons')
    (root/'timings.json').write_text(json.dumps(dict(tide_seconds=middle-start,
            amber_seconds=end-middle),indent=2))


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('directory',type=Path)
    paint(cli.parse_args().directory)
