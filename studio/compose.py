"""An agent exercise in planning an oil study from motifs, without a target.
The solver never sees the composition objective or the candidate list."""

import json
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np

from .artist import Artist, Board, Mark, Style, luminance, practice

# Sky, clouds, horizon, land, sea, shallows, reflected light, sun and sail.
PALETTES = {
    "Amber": "20324e 70516c f28b51 241f39 28345b 416b82 ffab58 fff8c1 fff3d6",
    "Opal": "23446b 7987ad fab09b 2e3657 285175 439598 ffcea4 fff4cd f8f2da",
    "Mulberry": "382145 99405c f05a39 261d34 36213f 5c3859 ff9750 ffe792 ffdb92",
}


@dataclass(frozen=True)
class Plan:
    sun: int
    level: int
    boat: int
    palette: str
    tool: str
    boat_first: bool
    seed: int


def draft(a, plan, finish=False):
    rng = np.random.default_rng(plan.seed)
    J = rng.uniform
    s, h, b = plan.sun, plan.level, plan.boat
    A, B, C, D, E, F, G, H, I = PALETTES[plan.palette].split()

    def path(ink, pts, tool="filbert", dose=50, pickup=0.25, other=None):
        a.apply(Mark(pts, ink, tool, dose, 0.89, 1.07, pickup, other=other))

    def sweep(ink, x, y, length, width, tool="filbert", dose=45):
        angle = J(-0.05, 0.045) * length
        path(
            ink,
            [
                (x, y, 0.1 * width),
                (x + length * 0.31, y + J(-0.25, 0.25) * width, width),
                (x + length * 0.74, y + 0.76 * angle, 0.75 * width),
                (x + length, y + angle, 0.045 * width),
            ],
            tool,
            dose,
        )

    # Block from the zenith toward the light. Horizontal strokes in the sea.
    for j in range(6):
        y = h * j / 5
        path(
            [A, A, B, B, C, C][j],
            [(-95, y + J(-53, 4), 199), (533, y + J(-28, 20), 261), (1071, y + J(-31, 32), 230)],
            "flat",
            62,
            0.53,
            [A, B, B, C, G, G][j],
        )
    for j in range(11):
        y = J(10, h - 95)
        start = J(-350, 745)
        sweep(B if y < h * 0.48 else C, start, y, J(320, 790), J(26, 99), "filbert", J(18, 47))
    sy = h - 113
    for radius, col in [(127, G), (97, H), (77, H)]:
        path(col, [(s - 6, sy + 2, radius), (s + 6, sy, radius)], "round", 65, 0.04)
    for j in range(2):
        x = -110 if not j else 1100
        d = 1 if not j else -1
        reach = s - 22 if not j else 1000 - s - 22
        path(
            D,
            [
                (x, h - 23, 188),
                (x + d * reach * 0.48, h - 60, 157),
                (x + d * reach * 0.72, h - 11, 100),
                (x + d * (reach + 100), h + 7, 8),
            ],
            "flat",
            58,
        )
    for j in range(7):
        y = h + 48 + (1000 - h) * j / 6
        path(
            E,
            [(-89, y, 134), (490, y + J(-7, 7), 133), (1050, y, 163)],
            "flat",
            59,
            0.17,
            F if j < 4 else D,
        )
    ly = h + 129

    def ship():
        path(
            D,
            [(b - 118, ly - 11, 2), (b - 76, ly + 3, 38), (b + 65, ly + 5, 32), (b + 114, ly - 18, 2)],
            "round",
        )
        path(D, [(b, ly, 6), (b, ly - 268, 3)], "liner", 65)
        for k in range(5):
            path(
                I,
                [
                    (b - 6, ly - 246 + k * 8, 0.8),
                    (b - 17 - k * 6, ly - 132, 22 + k * 3),
                    (b - 9 - k * 19, ly - 35, 23),
                ],
                "filbert",
                66,
                0.04,
            )
        path(G, [(b + 10, ly - 205, 1), (b + 29, ly - 107, 39), (b + 46, ly - 44, 62)], "filbert", 55)
        path(H, [(b + 8, ly - 207, 0.5), (b + 58, ly - 60, 10), (b + 71, ly - 37, 2)], "round")

    if plan.boat_first:
        ship()
    for j in range(58 if finish else 23):
        y = J(h + 9, 1030)
        u = (y - h) / (1000 - h)
        spread = 17 + 111 * u
        x = s + rng.normal() * spread * 0.68
        span = J(0.19, 1.32) * (96 + spread)
        sweep([G, C, H, G][j % 4], x - span * 0.51, y, span, J(8, 25), plan.tool, J(28, 68))
    if finish:
        for j in range(67):
            x = J(-80, 1000)
            y = J(h + 18, 1020)
            if abs(x - s) < 80:
                continue
            sweep([D, F, A, F][j % 4], x, y, J(61, 345), J(3, 31), "filbert", J(24, 54))
        for j in range(19):
            sweep(G if j % 2 else H, s + J(-74, 33), J(h, h + 193), J(45, 166), J(2, 8), "liner", 66)
    if not plan.boat_first:
        ship()
    if finish:
        for j in range(17):
            sweep(I if j % 4 == 0 else D, b + J(-94, 46), ly + J(29, 226), J(24, 92), J(4, 15), "round", 41)
        for j in range(4):
            x = s + np.sign(b - s) * (112 + j * 36)
            y = sy + J(-131, -56)
            path(
                D,
                [
                    (x - 22, y - 8, 0.3),
                    (x - 9, y - 6, 4),
                    (x, y, 0.8),
                    (x + 12, y - 9, 3),
                    (x + 22, y - 12, 0.2),
                ],
                "liner",
                55,
            )
        path(G, [(b, ly - 253, 7), (b + 40, ly - 265, 11), (b + 59, ly - 257, 0.3)], "round")


def judge(rgb, p):
    # Favor separated warm light and readable sails in a cool surrounding field.
    v = luminance(rgb)
    x = np.arange(len(rgb)) * 1000 / len(rgb)

    def near(s, h, w):
        return v[np.ix_(abs(x - h) < w, abs(x - s) < w)]

    boat = near(p.boat, p.level + 7, 112)
    sun = near(p.sun, p.level - 113, 52)
    contrast = np.percentile(boat, 91) - np.percentile(boat, 12)
    cool = (rgb[:, :, 2].astype(float) - rgb[:, :, 0]).mean()
    weight = np.maximum(0, v - 134)
    center = (weight * x).sum() / max(1, weight.sum())
    return float(
        contrast
        + 0.68 * sun.mean()
        + 0.28 * cool
        - 0.092 * abs(center - 500)
        - 0.26 * max(0, 320 - abs(p.boat - p.sun))
    )


def plan_study(book, style, count=12):
    rng = np.random.default_rng(18)
    trials = []
    for i in range(count):
        sun = int(rng.integers(205, 455))
        boat = int(rng.integers(526, 812))
        if i % 2:
            boat, sun = 1000 - boat, 1000 - sun
        p = Plan(
            sun,
            int(rng.integers(386, 581)),
            boat,
            list(PALETTES)[i % 3],
            ["knife", "round"][i // 2 % 2],
            i % 4 in [0, 3],
            27 + i,
        )
        with Board(136) as b:
            draft(Artist(b, style, book), p)
            trials.append((judge(b.rgb, p), p))
    return sorted(trials, key=lambda x: -x[0])


def main(out, profile):
    out.mkdir(exist_ok=True, parents=True)
    book = practice()
    style = Style.read(profile)
    trials = plan_study(book, style)
    with Board(1536) as b:
        draft(Artist(b, style, book), trials[0][1], True)
        b.image().save(out / "Last-Light.png")
        report = {
            "candidates": [{"score": x, "plan": asdict(p)} for x, p in trials],
            "style": vars(style),
            "material": b.ledger(),
        }
        (out / "plans.json").write_text(json.dumps(report, indent=2) + "\n")
        print(trials[0], b.ledger())


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
