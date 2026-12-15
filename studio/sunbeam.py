"""A new oil interpretation of the original authored sleeping-cat score."""

import argparse
import base64
import io
import json
import os
import time
from dataclasses import replace
from pathlib import Path

import numpy as np
from PIL import Image

from .arrange import score
from .artist import Artist, PaintBox, luminance, palette_session, practice
from .oil import Board, Mark, color, lit, spectrum


def webp(img, quality=91):
    b = io.BytesIO()
    img.save(b, format="WEBP", quality=quality, method=2)
    return base64.b64encode(b.getvalue()).decode()


def height_map(depth):
    # Encoded height in units of 1.5 micrometres. Keep it linear in WebGL.
    return Image.fromarray(np.rint(np.clip(depth / 1.5, 0, 255)).astype("u1"))


def lanes(g, ids):
    # Store all 64 positions as perturbations from the rest pitch, contact
    # weights and lag. Explicit ranges make JS decoding platform independent.
    x = np.empty((len(ids), 64, 3), "f")
    x[:, :, 0] = (g[ids, :, 0] - (np.arange(64) + 0.5) / 32 + 1) * 700 + 128
    x[:, :, 1] = g[ids, :, 1] * 128
    x[:, :, 2] = g[ids, :, 2] * 18 + 64
    return base64.b64encode(np.clip(np.rint(x), 0, 255).astype("u1").tobytes()).decode()


class Replay:
    def __init__(self, size):
        self.size = size
        self.events = []

    def __call__(self, board, m, v):
        # Record an actual post-stroke crop and arrival time of the swept
        # brush in each cell. No target image or prior finished board.
        s = self.size / board.side
        x, y, w, h = v.box
        raw = v.raw
        L, T = int(x * s), int(y * s)
        W, H = max(1, round((x + w) * s) - L), max(1, round((y + h) * s) - T)
        patch = Image.new("RGB", (W, H * 3))
        rgb = board.rgb[v.region()]
        if min(w, h) > 2:
            rgb = lit(rgb, raw[:, :, 3], board.pitch, board.ground[v.region()])
        else:
            rgb = Image.fromarray(rgb)
        patch.paste(rgb.resize((W, H), Image.Resampling.LANCZOS))
        phase = Image.fromarray((255 * raw[:, :, 4]).astype("u1")).resize((W, H), Image.Resampling.NEAREST)
        patch.paste(phase, (0, H))
        patch.paste(height_map(raw[:, :, 3]).resize((W, H), Image.Resampling.BILINEAR), (0, H * 2))
        pts = v.paths[:, 0:3].copy()
        g = v.guides
        # 3D replay uses the two outer contact boundaries, guide load
        # and bend integrated on the same path as the solver.
        idx = np.unique(np.linspace(0, len(pts) - 1, min(27, len(pts))).astype(int))
        sample = np.column_stack([pts, g[:, 0, 0], g[:, -1, 0], g[:, :, 2].mean(axis=1), v.paths[:, 3]])
        self.events.append(
            {
                "b": [L, T, W, H],
                "p": sample[idx].astype(float).round(4).tolist(),
                "tool": m.tool,
                "ink": color(spectrum(m.paint)) if m.load else "ca9567",
                "group": m.group,
                "lanes": lanes(g, idx),
                "bow": round(float(-np.min(raw[:, :, 5])) * 0.004, 5),
                "t": round(v.seconds, 4),
                "roll": m.roll,
                "force": m.pressure,
                **({"robot": m.robot} if m.robot is not None else {}),
                "film": webp(patch, 91),
            }
        )


def warm(a, fresh):
    def brush(col, *points, dose=35, tool="filbert"):
        a.apply(
            Mark(
                np.array(points).reshape(-1, 3).tolist(),
                col,
                tool,
                dose,
                grain=1.1,
                group="Reflected light",
            )
        )

    # Break the hard corner of the blanket. Tuck light under the cheek.
    brush("f9c789", 287, 562, 2, 348, 613, 33, 402, 623, 35, 457, 632, 16, 520, 636, 1)
    brush("ffe7ad", 323, 590, 2, 384, 617, 17, 449, 631, 8, 543, 640, 1)
    brush("f1b677", 344, 598, 1, 403, 617, 12, 439, 626, 5, tool="fan")
    brush("e8ac6c", 323, 676, 1, 372, 676, 22, 430, 681, 8, 492, 679, 2)
    brush("ffdb90", 323, 683, 1, 395, 686, 9, 429, 681, 1)
    brush("e9b077", 901, 794, 1, 942, 810, 35, 983, 818, 33, 1021, 810, 11)
    brush("f0c185", 785, 742, 3, 871, 760, 26, 963, 796, 36, 1035, 812, 4)
    brush("fff0c0", 551, 575, 1, 655, 563, 52, 717, 561, 52, 771, 551, 12)
    brush("ffe7b0", 591, 547, 3, 650, 521, 37, 722, 503, 55, 782, 512, 4)
    brush("fffad6", 592, 493, 2, 661, 469, 56, 708, 465, 12)
    brush("ffefbd", 611, 515, 3, 680, 486, 29, 736, 480, 3)
    brush("ffe6a1", 649, 559, 3, 712, 537, 29, 770, 533, 3, tool="fan")
    for j in range(8):
        brush(
            "fff6ce",
            631 + j * 7,
            514 + j * 5,
            1,
            709 + j * 3,
            490 + j * 6,
            5,
            788 - j,
            506 + j * 7,
            0.8,
            tool="liner",
            dose=23,
        )
    brush("febf79", 270, 648, 2, 312, 654, 23, 363, 671, 22, 393, 678, 1)
    brush("ffdf97", 281, 640, 1, 335, 656, 16, 391, 660, 13, 436, 668, 1)
    brush("bf7554", 229, 648, 1, 275, 662, 11, 325, 679, 5, 389, 684, 1)
    brush("573238", 221, 653, 1, 273, 677, 9, 335, 692, 5, 392, 689, 1)
    brush("ffcc7b", 794, 779, 3, 869, 798, 53, 967, 837, 53, 1027, 859, 5)
    brush("edbb8e", 800, 752, 4, 886, 792, 25, 986, 828, 28, 1033, 851, 1)
    brush("ffdfad", 717, 746, 1, 842, 787, 14, 984, 843, 6, tool="fan", dose=19)
    brush("f9c480", 603, 572, 1, 698, 569, 16, 778, 587, 3, tool="fan")
    brush("ffe7a3", 609, 570, 1, 686, 573, 23, 784, 565, 5)
    brush("ffebb3", 573, 571, 1, 632, 555, 21, 771, 553, 27, 827, 552, 2)
    brush("e3964f", 732, 448, 3, 758, 476, 30, 803, 536, 9, tool="fan", dose=18)
    for j in range(11):
        brush(
            "fff0b7",
            658 + j * 3,
            503 + j * 4,
            0.4,
            731 + j,
            508 + j * 4,
            4,
            805 - j * 2,
            540 + j * 3,
            0.6,
            tool="liner",
            dose=31,
        )
    # Eyelids follow the tilt of the skull. Brighten the planes that meet each lid.
    brush(fresh, 522, 373, 2, 536, 391, 34, 543, 424, 39, 542, 438, 2)
    brush("ffe6a0", 521, 378, 1, 522, 410, 18, 540, 435, 26, 579, 414, 2)
    brush("fbb865", 534, 367, 1, 540, 384, 24, 561, 415, 17, 590, 420, 1)
    brush("ffe5a4", 522, 408, 2, 541, 425, 22, 575, 425, 15, 599, 403, 3)
    brush("ffdd97", 516, 377, 1, 511, 409, 7, 520, 432, 1)
    brush("ae551f", 301, 514, 1, 352, 506, 14, 403, 496, 11, 442, 503, 1)
    brush("ffd38c", 299, 548, 1, 334, 520, 10, 384, 509, 12, 429, 506, 1)
    brush("ab592e", 338, 488, 1, 388, 494, 11, 422, 497, 4, tool="fan")
    choices = [
        (
            "left lid",
            (288, 485, 444, 534),
            [(275, 539, 0.7), (339, 510, 4.8), (400, 499, 8.2), (441, 504, 0.6)],
        ),
        (
            "right lid",
            (488, 361, 527, 440),
            [(533, 342, 0.6), (514, 377, 3), (503, 414, 6), (519, 439, 0.7)],
        ),
    ]
    brush("ffc558", 519, 351, 2, 551, 363, 21, 572, 382, 32, 597, 409, 4)
    brush("f8ae4b", 535, 366, 1, 556, 393, 15, 571, 429, 2)
    brush("ffd677", 523, 366, 1, 546, 400, 12, 554, 433, 1)
    for region, window, keys in choices:

        def loss(rgb, h):
            y = luminance(rgb)
            return abs(np.percentile(y, 4) - 44) / 125 + abs((y < 80).mean() - 0.092)

        a.choose(
            region,
            [
                Mark(keys, ink, "liner", amount, group=region).scale(w)
                for ink, amount, w in [("723323", 23, 0.8), ("3a1724", 45, 1), ("291924", 62, 1.34)]
            ],
            loss,
            window,
        )
    brush("ffe6ad", 496, 387, 1, 499, 359, 8, 515, 334, 1)
    brush("ffc078", 521, 432, 1, 538, 436, 8, 561, 432, 1)
    brush("ffd889", 349, 514, 0.2, 379, 506, 2.4, 405, 504, 0.4, tool="liner")
    brush("ffc971", 505, 420, 0.3, 511, 431, 2.2, 520, 437, 0.3, tool="liner")
    # Transparent copper hairs and tiny warm accents, anchored on the cheek.
    for j in range(7):
        brush(
            "fdb664",
            219 + 5 * j,
            459 - j * 9,
            0.3,
            289 + j * 6,
            461 - j * 8,
            3.1,
            335 + 6 * j,
            479 - j * 8,
            0.35,
            tool="liner",
            dose=16,
        )
    for j in range(5):
        brush(
            "fff2c0",
            329 + j * 11,
            625 + j * 2,
            0.5,
            394 + j * 7,
            640 + j * 2,
            2,
            474 + j * 4,
            646 + j * 2,
            0.4,
            tool="liner",
            dose=15,
        )
    for j in range(6):
        brush(
            "cc6632",
            814 + j * 6,
            520,
            0.4,
            842 + 9 * j,
            536,
            3,
            869 + j * 10,
            566,
            0.3,
            tool="liner",
            dose=24,
        )
    a.choose(
        "nose glint",
        [
            Mark([(554, 502, 1), (570, 490, w), (576, 491, 0.6)], col, "liner", d, group="Nose")
            for w, col, d in [(2, "ffad75", 39), (4, "ffeab6", 46), (7, "ffffdc", 66)]
        ],
        lambda rgb, h: abs(np.percentile(luminance(rgb), 94) - 213),
        (554, 486, 579, 503),
    )


def run(folder, side=1600, movie=0):
    folder = Path(folder)
    folder.mkdir(exist_ok=True, parents=True)
    recorder = Replay(movie) if movie else None
    start = time.monotonic()
    slabs = []
    wipes = []
    im, fresh, pal = palette_session(
        lambda image: slabs.append(webp(image)), lambda image: wipes.append(webp(image))
    )
    im.save(folder / "palette.png")
    book = practice()
    with Board(side) as b:
        a = Artist(b, book=book, recorder=recorder, supply=PaintBox(15000))
        original = list(score())
        for i, m in enumerate(original):
            if i == len(original) - 18:
                warm(a, fresh)
            if i % 100 == 0:
                print(i, round(time.monotonic() - start, 1), flush=True)
            if i < 17:
                m = replace(m, load=m.load * 0.47)
            if i == 22:
                m = replace(m, tool="knife", load=49, roll=-12)
            a.apply(m)
        a.learn_style().write(folder / "Honey.json")
        canvas = b.image()
        canvas.save(folder / "Sunbeam.png")
        report = {
            "side": side,
            "pitch_um": 250 * b.pitch,
            "solver": "studio",
            "backend": os.getenv("MOBICAT_BACKEND", "cpu"),
            "elapsed_s": time.monotonic() - start,
            "material": b.ledger(),
            "supplies": a.supply.ledger(b),
            "palette": pal,
            "practice": book,
            "decisions": a.decisions,
            "learned": a.memory,
        }
        (folder / "oil.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
        print(report["material"], a.decisions, flush=True)
        if recorder:
            data = {
                "side": movie,
                "patches": recorder.events,
                "cloth": wipes[0],
                "wipe": pal["wipe"],
                "slabs": slabs,
                "palette": webp(im),
                "steps": pal["steps"],
                "relief": webp(height_map(b.depth).resize((movie, movie), Image.Resampling.BILINEAR), 95),
                "finish": webp(canvas.resize((movie, movie), Image.Resampling.LANCZOS), 93),
            }
            (folder / "replay.json").write_text(json.dumps(data, separators=(",", ":")))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("folder")
    p.add_argument("--side", type=int, default=1600)
    p.add_argument("--movie", type=int, default=0)
    opts = p.parse_args()
    run(opts.folder, opts.side, opts.movie)
