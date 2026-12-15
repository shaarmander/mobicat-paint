"""CPU repeatability and optional device parity on the same wet sequence.
Warm times include launch, transfers and Python API synchronization."""

import argparse
import json
import os
import platform
import subprocess
import time
from pathlib import Path
from unittest.mock import patch

import numpy as np

from .arm import Arm
from .medium import use
from .oil import TYPES, Board, Mark


def sequence():
    arm = Arm()
    for i, tool in enumerate(TYPES):
        m = Mark(
            [(16, 21 + i * 8, 3), (44, 50 - i * 2, 22), (83, 61 - i * 6, 8)],
            "ec7130" if i % 2 else "277899",
            tool,
            0 if i == 6 else 76,
            0.72 + i * 0.04,
            pickup=0.5,
            roll=5 * i,
        )
        if i != 6:
            m = use(m, "earth" if i % 2 else "blue", "impasto" if i == 3 else "body")
        m, arm = arm.solve(m, str(i), i % 6)
        yield m


def run(seq, mode, backend, side):
    times = []
    history = []
    with patch.dict(os.environ, MOBICAT_BACKEND=backend), Board(side, 100, solver=mode) as b:
        b.mark(seq[3], trial=True)
        for m in seq:
            start = time.perf_counter()
            v = b.mark(m)
            times.append((time.perf_counter() - start) * 1e3)
            history.append(v.guides)
        report = {
            "backend": backend,
            "solver": mode,
            "wall_ms": sum(times),
            "tool_ms": dict(zip(TYPES, times)),
            "volume": b.ledger(),
        }
        state = b.saved((0, 0, side, side))
        if abs(report["volume"]["balance_ul"]) > 1e-4 or not np.isfinite(state).all():
            raise ValueError(report)
        return report, (np.concatenate(history), state[:, :, 0:30:10], b.rgb, b.depth)


def compare(a, b):
    errors = {}
    for label, x, y, tol in zip(("guides", "layer_um", "srgb", "depth_um"), a, b, (0.002, 0.08, 2, 0.08)):
        errors[label] = float(np.max(abs(x.astype(float) - y)))
        np.testing.assert_allclose(x, y, rtol=1e-5, atol=tol)
    return errors


def bench(path, side=256, cuda=False):
    out = {"platform": platform.platform(), "side": side, "runs": []}
    seq = list(sequence())
    if cuda:
        out["driver"] = subprocess.check_output(
            ["nvidia-smi", "--query-gpu=name,driver_version,memory.total", "--format=csv"], text=True
        )
    for mode in ["guide", "dense", "fine"]:
        cpu, a = run(seq, mode, "cpu", side)
        other, b = run(seq, mode, "cuda" if cuda else "cpu", side)
        out["runs"].append({"first": cpu, "second": other, "max_abs": compare(a, b)})
    path.parent.mkdir(exist_ok=True, parents=True)
    path.write_text(json.dumps(out, indent=2))
    print(path, "CUDA parity" if cuda else "CPU repeatability", "passed")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("report", type=Path)
    p.add_argument("--side", default=256, type=int)
    p.add_argument("--cuda", action="store_true")
    opt = p.parse_args()
    bench(opt.report, opt.side, opt.cuda)
