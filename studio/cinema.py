"""Phone edit from recorded brush events. No reference photographs in the renderer."""

import itertools
import json
import math
import subprocess as sp
import sys
import time
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from atelier.movie import soundtrack

from .bundle import build
from .exhibit import PALETTES
from .film import browser, shot, sync_playwright

W, H = 720, 896
STYLE = {
    "Nocturne": ("Nocturne", "A study in rim light", "f5c270", (0.47, 0.48)),
    "Citrus": ("Citrus", "Porcelain and peel", "ff9853", (0.65, 0.55)),
    "After-Rain": ("After Rain", "Lanterns on wet stone", "f07e65", (0.54, 0.61)),
}
SEQUENCES = {"Nocturne": [44, 107, 341, 388, 431]}


def pick(events, name):
    if name in SEQUENCES:
        return SEQUENCES[name]
    keys = {
        "Citrus": ["Porcelain", "Orchard", "Orchard", "Cut fruit", "Blossom"],
        "After-Rain": [
            "Eaves",
            "Wet pavement",
            "Strings of lanterns",
            "Under the umbrella",
            "Under the umbrella",
        ],
    }[name]
    result = []
    for i, key in enumerate(keys):

        def cost(e, i=i):
            p = e["p"]
            x, y, w, *_ = p[len(p) // 2]
            dist = sum(math.hypot(a[0] - b[0], a[1] - b[1]) for a, b in itertools.pairwise(p))
            return (
                abs(w - [75, 50, 37, 32, 6][i])
                + abs(dist - [375, 230, 208, 180, 110][i]) * 0.25
                + 0.035 * math.hypot(x - 500, y - 500)
            )

        indexes = [
            j for j, e in enumerate(events) if e["group"] == key and (not result or j > result[-1] + 6)
        ]
        if i < 4 and key == keys[i + 1]:
            indexes = indexes[: len(indexes) // 2]
        result.append(min(indexes, key=lambda j: cost(events[j])))
    return result


def shots(events, title):
    count = len(events)
    # Several high-speed passages alternate with full, real-time contacts.
    prev = 0
    for j, k in enumerate(pick(events, title)):
        rotation = 1 if j % 2 == 0 else -1
        wide = [(15, -9, 1360, 8 * rotation, 21), (0, 0, 1270, -5 * rotation, 16)]
        steps = min(47, max(16, round((k - prev) * 0.34)))
        for f in range(steps):
            u = f / steps
            at = prev + (k - prev) * u
            yield at, [a + (b - a) * u for a, b in zip(*wide)] + [1], 0
        total = [42, 36, 42, 40, 45][j]
        for f in range(total):
            t = f / (total - 1)
            u = t * t * (3 - 2 * t)
            yield (
                k + 0.243 + 0.755 * (0.25 * t + 0.75 * u),
                [None, None, 855 - 32 * j - 102 * u, rotation * (19 - 37 * u), 36 - 13 * u],
                1,
            )
        prev = k + 1
    for f in range(44):
        t = f / 44
        yield prev + (count - prev) * t, [0, 0, 1260 - t * 64, 13 - 14 * t, 25 - 16 * t, 1], 0
    for f in range(32):
        t = f / 31
        yield count, [0, 0, 1195 - 44 * t, -1, 9 * (1 - t)], 0


def font(name, size):
    return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVu" + name + ".ttf", size)


def write(im, name, idx, n, caption):
    title, _desc, col, _ = STYLE[name]
    plate = Image.new("RGB", (W, H), "#141619")
    plate.paste(im, (0, 0))
    pen = ImageDraw.Draw(plate)
    color = "#" + col
    pen.rectangle((0, 798, W, 800), fill="#363737")
    pen.rectangle((0, 798, int(W * idx / n), 800), fill=color)
    pen.text((28, 811), title, font=font("Serif", 32), fill="#f7eedc")
    pen.text((30, 855), caption, font=font("Sans", 19), fill="#dcd8cb")
    pen.text(
        (W - 29, 819), "M O B I C A T    /    1 2", font=font("Sans-Bold", 14), fill=color, anchor="ra"
    )
    pen.text((W - 29, 854), f"{idx:03d}  /  {n}", font=font("SansMono", 18), fill="#f7eedc", anchor="ra")
    return plate


def paintfilm(root, name):
    start = time.monotonic()
    folder = root / name
    events = json.loads((folder / "replay.json").read_text())["patches"]
    print(name, len(events), pick(events, name), flush=True)
    url = root / (name + ".html")
    build(folder, url)
    count = len(events)
    levels = []
    _title, desc, _col, (cx, cy) = STYLE[name]
    with sync_playwright() as pw:
        tab = browser(pw, url, W, 800)
        errors = []
        tab.on("pageerror", lambda x: errors.append(str(x)))
        tab.context.set_offline(True)
        with sp.Popen(
            [
                "ffmpeg",
                "-nostdin",
                "-v",
                "error",
                "-y",
                "-f",
                "rawvideo",
                "-pix_fmt",
                "rgb24",
                "-s",
                f"{W}x{H}",
                "-r",
                "24",
                "-i",
                "-",
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                "-profile:v",
                "baseline",
                "-level",
                "3.1",
                "-threads",
                "2",
                "-pix_fmt",
                "yuv420p",
                "-crf",
                "18",
                folder / "cut.mp4",
            ],
            stdin=sp.PIPE,
        ) as enc:

            def frame(im, i, label, level):
                plate = write(im, name, i, count, label)
                enc.stdin.write(plate.tobytes())
                levels.append(level)

            for n, (at, c, active) in enumerate(shots(events, name)):
                im = shot(tab, at, c)
                k = min(count - 1, int(at))
                e = events[k]
                label = (
                    (e["group"] + "   /   " + e["tool"])
                    if active
                    else (e["group"] if at < count else "Oil on linen")
                )
                frame(im, min(k + 1, count), label, 0.65 if active else (0.04 if at >= count else 0.26))
                if n % 60 == 0:
                    print(name, n, round(time.monotonic() - start, 1), flush=True)
            # The final still comes from the uncompressed simulation output.
            img = Image.open(root / (name + ".png"))
            for n in range(69):
                u = min(1, n / 52)
                u = u * u * (3 - 2 * u)
                ratio = 0.47 + 0.53 * u
                x, y = (1 - ratio) * cx, (1 - ratio) * cy
                crop = tuple(v * img.width for v in [x, y, x + ratio, y + ratio])
                view = Image.new("RGB", (W, 800), "#141619")
                view.paste(img.resize((W, W), Image.Resampling.LANCZOS, crop), (0, 40))
                frame(view, count, desc, 0.0)
            enc.stdin.close()
            if enc.wait():
                raise RuntimeError("Encoding failed")
        tab.context.browser.close()
        if errors:
            raise RuntimeError(errors)
    soundtrack(folder, levels)
    sp.run(
        [
            "ffmpeg",
            "-nostdin",
            "-y",
            "-v",
            "error",
            "-i",
            folder / "cut.mp4",
            "-i",
            folder / "sound.wav",
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-b:a",
            "128k",
            "-movflags",
            "+faststart",
            root / (name + ".mp4"),
        ],
        check=True,
    )
    print(name, len(levels), round(time.monotonic() - start, 1), flush=True)


if __name__ == "__main__":
    for name in sys.argv[2:] or PALETTES:
        paintfilm(Path(sys.argv[1]), name)
