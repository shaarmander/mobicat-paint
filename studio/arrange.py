"""Translate the artist's original brush score into material and path requests."""

import re

import numpy as np

from .oil import ROOT, Board, Mark, color, spectrum


def score():
    body = 0.59
    group = "gesture"
    for line in (ROOT / "Drowsy.paint").read_text().splitlines():
        row = line.split()
        if not row:
            continue
        if line.startswith("#"):
            group = line.lstrip("# ").strip()
        if row[0] == "medium":
            body = float(row[1])
        if row[0] == "brush":
            load, smear, _, roll, grain, _, pressure = map(float, row[1:])
        if row[0] == "mix":
            f = float(row[3])
            pigment = (1 - f) * spectrum(row[1]) + f * spectrum(row[2])
            row = [color(pigment)] + row[4:]
        else:
            pigment = row[0]
        if not re.fullmatch("[a-fA-F0-9]{6}", row[0]):
            continue
        path = np.array(row[2:], float).reshape(-1, 3)
        w = path[:, 2].max()
        tool = "flat" if w > 90 else "filbert" if w > 27 else "round" if w > 8 else "liner"
        if load == 0:
            tool = "cloth"
        if "Broken light" in group and load < 0.4:
            tool = "fan"
        dose = 31 * min(1.85, load) * (0.01 * float(row[1])) ** 1.6
        path[:, 2] *= 1.11 if w > 12 else 1.04
        yield Mark(
            path.tolist(),
            pigment,
            tool,
            dose,
            min(1, pressure * 0.8),
            0.68 + 0.67 * grain,
            min(1, smear * 0.56),
            body,
            10.0,
            roll=roll,
            group=group,
        )


def quick(side, output):
    with Board(side) as b:
        for n, m in enumerate(score(), 1):
            b.mark(m)
            if n % 150 == 0:
                print(n, b.ledger(), flush=True)
        b.image().save(output)
        print(b.ledger(), np.percentile(b.depth, [0, 10, 50, 98, 100]))


if __name__ == "__main__":
    import sys

    quick(int(sys.argv[1]), sys.argv[2])
