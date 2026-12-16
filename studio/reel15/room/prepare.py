"""Pack the Cycles background as little-endian BGRX for the overhead renderer."""
from pathlib import Path
import os
import sys
import numpy as np
from PIL import Image

ROOM = Path(__file__).resolve().parent

def prepare(folder):
    folder = Path(folder)
    packed = folder / "room.bgra"
    if os.getenv("MOBICAT_ROOM", "walnut") == "legacy":
        packed.unlink(missing_ok=True)
        return
    path = ROOM / "atelier.png"
    with Image.open(path) as im:
        if im.size != (1080,1920):
            raise ValueError("Bake the studio at 100% resolution")
        bg = np.zeros((1920,1080,4),dtype=np.uint8)
        bg[:,:,:3] = np.asarray(im.convert("RGB"))[:,:,::-1]
    bg.tofile(packed)

if __name__ == "__main__":
    prepare(sys.argv[1] if len(sys.argv)>1 else ".")
