"""Run the original adaptive, 24-link particle solver for a complete mark.
A solved, single-colour charge on primed linen can be placed on a studio
board at its native physical scale. There is no imported colour image.
"""

import ctypes as ct
import os
import tempfile
from pathlib import Path
from unittest.mock import patch

import numpy as np

from tuft.metrics import depth
from tuft.strokes import capture, score

from .oil import P, Trace, check, color, encode, lib, spectrum, spline

lib.charge.argtypes = [P, ct.c_int, ct.c_int, ct.c_float, ct.c_float, ct.c_float, ct.c_float, P, P]


def solve(m, backend="cpu"):
    # Same four manufactured tools and surface settings as the audit.
    name = {"liner": "point", "round": "blue", "filbert": "filbert", "flat": "flat"}[m.tool]
    if not 0 < m.speed < 1e5 or not 0 <= m.pressure <= 2 or not np.isfinite(m.roll):
        raise ValueError("Invalid native gesture")
    if m.other is not None or m.load <= 0:
        raise ValueError("One loaded pigment per reference pass")
    p, length = spline(m.path)
    keys = np.asarray(m.path)
    if keys[:, :2].min() < 0 or keys[:, :2].max() >= 1000:
        raise ValueError("Expected quarter-mm coordinates on 250 mm board")
    duration = round(length * 0.25 / m.speed * 1000)
    if not 24 <= duration <= 5000:
        raise ValueError("Reference solver needs 24..5000 ms")
    prefix = score(name).split("gesture ")[0].splitlines()
    width = next(s.split()[2] for s in prefix if s.startswith("tool head"))
    lines = []
    for line in prefix:
        if line.startswith(("dip ", "side_dip ")):
            line = f"dip {color(spectrum(m.paint))} {min(m.load / 55, 1):.5f}"
        if line.startswith("recipe "):
            line = f"recipe {m.body} .32 1"
        lines.append(line)
    lines.append(f"gesture pull carry 100 {width} {duration}")
    n = min(13, len(p))
    for j, i in enumerate(np.linspace(0, len(p) - 1, n).round().astype(int)):
        x, y, w = p[i, :3]
        f = min(1, m.pressure * w / m.width) if 0 < j < n - 1 else 0
        lines.append(f"at {round(100 * j / (n - 1))} {x:.4f} {y:.4f} {f:.4f} 0 24 {m.roll:.4f}")
    with tempfile.TemporaryDirectory() as temp, patch.dict(os.environ, MOBICAT_COUPLING="adaptive"):
        out = Path(temp) / name
        capture("\n".join(lines + ["end", ""]), out, backend)
        return depth(out)


def place(b, m, profile=None, trial=False):
    if m.other is not None:
        raise ValueError("Supply one pigment")
    if b.ptr is None:
        raise RuntimeError("Closed board")
    d, data = solve(m, os.environ.get("MOBICAT_BACKEND", "cpu")) if profile is None else profile
    if d <= 0 or not len(data) or not np.isfinite(data["h"]).all() or data["h"].min() < 0:
        raise ValueError("Empty or invalid native deposit")
    x, y = [np.floor((data[k] + 0.5) / (d * b.pitch)).astype(int) for k in ("x", "y")]
    if x.min() < 0 or y.min() < 0 or max(x.max(), y.max()) >= b.side:
        raise ValueError("Deposit outside board")
    l, t = int(x.min()), int(y.min())
    w, h = int(x.max() - l + 1), int(y.max() - t + 1)
    box = l, t, w, h
    a = b.saved(box)
    raw = np.zeros((h, w, 17), "f")
    mass = np.bincount((y - t) * w + (x - l), data["h"].astype(float), minlength=w * h)
    raw[:, :, 6] = mass.reshape(h, w) / (d * b.pitch) ** 2
    p, length = spline(m.path)
    # The native height capture contains the settled footprint. Use the
    # nearest recorded path sample only to time the film replay.
    from scipy.spatial import cKDTree

    rows, cols = np.nonzero(raw[:, :, 6])
    pts = np.column_stack((cols + l + 0.5, rows + t + 0.5)) * b.pitch
    raw[:, :, 4] = 1
    raw[rows, cols, 4] = p[cKDTree(p[:, :2]).query(pts)[1], 3]
    k = np.ascontiguousarray(spectrum(m.paint), "f")
    check(
        lib.charge(
            a.ctypes.data, w, h, b.clock, b.opacity, m.drytime, m.scatter, k.ctypes.data, raw.ctypes.data
        )
    )
    guides = np.zeros((len(p), 64, 4), "f")
    guides[:, :, 0] = (np.arange(64) + 0.5) / 32 - 1
    guides[:, :, 1] = m.pressure
    volume = data["h"].sum(dtype=float) * 0.001 * (0.25 / d) ** 2
    trace = Trace(box, raw, p, guides, float(volume), 0, length * 0.25 / m.speed)
    if not trial:
        b.saved(box, a)
        b.rgb[trace.region()] = encode(raw[:, :, :3])
        b.depth[trace.region()] = raw[:, :, 3]
        b.gross += volume
        b.number += 1
        b.clock += trace.seconds + 0.24
    return trace
