"""Render the offline WebGL viewer locally with the authored dolly track."""

import base64
import io
import os
import sys
import time
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright


def browser(pw, url, width, height, film=True):
    b = pw.chromium.launch(
        executable_path=os.getenv("MOBICAT_CHROME"),
        args=["--enable-unsafe-swiftshader", "--use-gl=angle", "--use-angle=swiftshader"],
    )
    p = b.new_page(viewport={"width": width, "height": height})
    p.on("pageerror", lambda e: print("JS", e, flush=True))
    p.on("console", lambda x: print(x.type, x.text[:650], flush=True) if x.type == "error" else None)
    p.goto(Path(url).resolve().as_uri() + ("?film" if film else ""))
    p.wait_for_function("window.ready===true", timeout=25000)
    return p


def shot(p, i, c, pal=None):
    data = p.evaluate("([t,c,p])=>window.shoot(t,c,p)", [i, c, pal])
    return Image.open(io.BytesIO(base64.b64decode(data))).convert("RGB")


def samples(url, dest):
    with sync_playwright() as pw:
        p = browser(pw, url, 660, 720)
        for i, c, pa in [
            (0, [55, 0, 1610, -16, 30], None),
            (130.45, [0, 0, 1290, 20, 23], None),
            (490.6, [40, 46, 820, -16, 38], None),
            (647.7, [120, -50, 640, 34, 43], None),
            (713, [0, 0, 1200, -13, 20], None),
            (640, [765, -117, 780, 11, 32], 2.44),
        ]:
            t = time.monotonic()
            im = shot(p, i, c, pa)
            im.save(dest / f"p{int(i)}.jpg", quality=95)
            print(i, time.monotonic() - t, flush=True)
        for i in range(8):
            t = time.monotonic()
            im = shot(p, 249 + i * 0.14, [50, 40, 950, -20, 38])
            print(time.monotonic() - t, flush=True)
        p.context.browser.close()


if __name__ == "__main__":
    samples(sys.argv[1], Path(sys.argv[2]))
