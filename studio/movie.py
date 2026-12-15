"""Assemble the native microscope view, studio playback and a still."""

import subprocess as sp
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps

from atelier.movie import soundtrack
from practice.movie import FAINT, FPS, GOLD, WHITE, H, W, clip, label, page, tag

from .take import CUTS


# Titles stay in place through the jump cuts.
def card(raw, code, title, copy, progress=None):
    im = page()
    tag(im, code)
    im.paste(ImageOps.fit(raw, (W, 922), method=Image.Resampling.LANCZOS), (0, 88))
    if progress is not None:
        pen = ImageDraw.Draw(im)
        pen.line((0, 1011, W * progress, 1011), fill=GOLD, width=4)
    label(im, 38, 1055, title, 45, WHITE, "s")
    label(im, 40, 1114, copy, 28, FAINT)
    return im


def sequence(frames, packed, canvas):
    groups = [
        (0, 0, "OIL STUDY    /    08", "Sunbeam", "A sleeping cat in 713 strokes of simulated oil."),
        (
            1,
            1,
            "01   /   PALETTE",
            "Apricot and cream",
            "Two small piles of oil meet under a palette knife.",
        ),
        (
            2,
            3,
            "03   /   DRAWING",
            "Find the silhouette",
            "Seventeen lines set the tilt of the head and the paw.",
        ),
        (4, 5, "04   /   GROUND", "Start with indigo", "The portrait uses 64 guides across each brush."),
        (
            6,
            7,
            "05   /   BLOCK-IN",
            "The first warm shapes",
            "Turn the edge of a flat brush into the fold of the ear.",
        ),
        (8, 9, "06   /   LIGHT", "Shape the forehead", "Broad planes first. Let the wet edges mix."),
        (
            10,
            11,
            "07   /   EXPRESSION",
            "A curve for the closed eye",
            "Ease up on the round brush to taper the line.",
        ),
        (
            12,
            14,
            "08   /   REFLECTIONS",
            "Light under the chin",
            "A few warm strokes tie the fur to the blanket.",
        ),
        (
            15,
            16,
            "09   /   FEEDBACK",
            "Three trials for each detail",
            "The artist revises one eyelid and keeps the other.",
        ),
        (17, 18, "10   /   FINISH", "Whiskers", "A light touch with the liner catches the sun."),
        (19, 19, "12   /   THE CANVAS", "Sunbeam", "Oil on simulated linen   /   25 × 25 cm"),
    ]
    for lo, hi, code, title, copy in groups:
        if lo == 2:
            for j, action, detail in [
                (20, "Wipe the blade", "The oil left on the knife transfers to a folded cloth."),
                (21, "Pick up the mixture", "The filbert lifts 0.38 µL, then pulls a test stroke."),
            ]:
                for frame in sorted(frames.glob(f"{j:02}-*.jpg")):
                    yield card(Image.open(frame), "01   /   PALETTE", action, detail), 0.33
            for i, raw in enumerate(clip(packed)):
                if i < 76:
                    a, b = (
                        "Inside a loaded filbert",
                        "1,260 individual hairs. Each bends along 24 segments.",
                    )
                else:
                    a, b = "When wet hairs meet", "Peak overlap at transfer fell from 6.78 to 0.82 µm."
                yield card(raw, "02   /   PACKED TEST", a, b), (0.52 if i < 117 else 0.02)
        if lo == 19:
            for frame in sorted(frames.glob("22-*.jpg")):
                yield (
                    card(
                        Image.open(frame),
                        "11   /   PAINT HEIGHT",
                        "Light across the ridges",
                        "Low-angle light with paint height exaggerated 7×.",
                    ),
                    0.01,
                )
        for j in range(lo, hi + 1):
            count, a, b, *_ = CUTS[j]
            for k in range(count):
                rgb = Image.open(frames / f"{j:02}-{k:03}.jpg")
                prog = None if j < 2 or j == 19 else (a + (b - a) * k / (count - 1)) / 713
                yield (
                    card(rgb, code, title, copy, prog),
                    (0.0 if j in [0, 19] else 0.13 if CUTS[j][3][-1] == 1 else 0.41),
                )
    pic = Image.open(canvas)
    last = card(pic, "MOBICAT STUDIO    /    08", "Sunbeam", "713 strokes   /   2,048 × 2,048   /   CPU")
    # Preserve the complete canvas at the end of the orbit.
    last.paste(ImageOps.fit(pic, (W, W), method=Image.Resampling.LANCZOS), (0, 117))
    d = ImageDraw.Draw(last)
    d.rectangle((0, 88, W, 116), fill=last.getpixel((0, 0)))
    d.rectangle((0, 981, W, 1009), fill=last.getpixel((0, 0)))
    for _ in range(72):
        yield last, 0.0


def edit(frames, packed, canvas, dest):
    dest.mkdir(parents=True, exist_ok=True)
    levels = []
    with sp.Popen(
        [
            "ffmpeg",
            "-y",
            "-nostdin",
            "-v",
            "error",
            "-f",
            "rawvideo",
            "-s",
            f"{W}x{H}",
            "-r",
            str(FPS),
            "-pix_fmt",
            "rgb24",
            "-i",
            "-",
            "-threads",
            "4",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "16",
            "-pix_fmt",
            "yuv420p",
            frames / "silent.mp4",
        ],
        stdin=sp.PIPE,
    ) as proc:
        for im, amp in sequence(frames, packed, canvas):
            proc.stdin.write(im.tobytes())
            levels.append(amp)
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("Video encoding failed")
    soundtrack(frames, levels)
    for mobile in [False, True]:
        target = dest / ("Sunbeam-Mobile.mp4" if mobile else "Sunbeam.mp4")
        opts = (
            [
                "-vf",
                "scale=648:864:flags=lanczos",
                "-c:v",
                "libx264",
                "-threads",
                "4",
                "-profile:v",
                "baseline",
                "-level",
                "3.1",
                "-preset",
                "fast",
                "-crf",
                "20",
            ]
            if mobile
            else ["-c:v", "copy"]
        )
        sp.run(
            [
                "ffmpeg",
                "-y",
                "-nostdin",
                "-v",
                "error",
                "-i",
                frames / "silent.mp4",
                "-i",
                frames / "sound.wav",
                *opts,
                "-c:a",
                "aac",
                "-b:a",
                "128k",
                "-movflags",
                "+faststart",
                target,
            ],
            check=True,
        )
        print(target, len(levels) / FPS)


if __name__ == "__main__":
    edit(*map(Path, sys.argv[1:]))
