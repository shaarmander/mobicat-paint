"""A short, uncaptioned hand study. Reuses the studio cuts and adds two orbits."""

import subprocess as sp
import sys
from pathlib import Path

from PIL import Image

from atelier.movie import soundtrack

from .film import browser, shot, sync_playwright


def capture_hand(url, folder):
    folder.mkdir(parents=True, exist_ok=True)
    shots = [
        (695, 92, [820, 103, 28], [730, -18, 30]),
        (202, 72, [750, -37, 24], [685, 11, 19]),
    ]
    with sync_playwright() as pw:
        p = browser(pw, url, 832, 896)
        for scene, (stroke, count, start, end) in enumerate(shots):
            for i in range(count):
                path = folder / f"{scene}-{i:03}.jpg"
                if path.exists():
                    continue
                t = i / (count - 1)
                f = t * t * (3 - 2 * t)
                u = t * 0.85 + 0.15 * f
                angle = [None, None, *[a + (b - a) * u for a, b in zip(start, end, strict=True)]]
                im = shot(p, stroke + 0.002 + 0.996 * f, angle)
                im.save(path, quality=97, subsampling=0)
        p.context.browser.close()


def edit(frames, folder, target):
    # Use the same 24 fps clock as the full film. No intervening title cards.
    clips = [
        (frames, "01", 24),
        (frames, "21", 50),
        (frames, "04", 42),
        (frames, "06", 42),
        (folder, "1", 72),
        (folder, "0", 92),
        (frames, "19", 66),
    ]
    levels = []
    files = []
    for parent, prefix, length in clips:
        files.extend(parent / f"{prefix}-{i:03}.jpg" for i in range(length))
        levels.extend([0.35 if prefix != "19" else 0.0] * length)
    soundtrack(folder, levels)
    args = [
        "ffmpeg",
        "-nostdin",
        "-y",
        "-v",
        "error",
        "-f",
        "rawvideo",
        "-s",
        "768x832",
        "-r",
        "24",
        "-pix_fmt",
        "rgb24",
        "-i",
        "-",
        "-i",
        folder / "sound.wav",
        "-c:v",
        "libx264",
        "-crf",
        "17",
        "-preset",
        "fast",
        "-threads",
        "4",
        "-pix_fmt",
        "yuv420p",
        "-profile:v",
        "baseline",
        "-level",
        "3.1",
        "-movflags",
        "+faststart",
        "-c:a",
        "aac",
        "-b:a",
        "128k",
        target,
    ]
    with sp.Popen(args, stdin=sp.PIPE) as proc:
        for path in files:
            with Image.open(path) as im:
                rgb = im.convert("RGB").resize((768, 832), Image.Resampling.LANCZOS)
                proc.stdin.write(rgb.tobytes())
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("Hand film encoding failed")


if __name__ == "__main__":
    viewer, frames, target = map(Path, sys.argv[1:])
    capture_hand(viewer, frames / "tour")
    edit(frames, frames / "tour", target)
