"""Compare 5.1 and adaptive runs on identical drive signals and packed roots."""

import argparse
import json
import os
import re
from pathlib import Path

import numpy as np

from tuft.comparison import measure, names, shots
from tuft.strokes import capture, score

from .oil import PROFILES


def matched(prev, next_):
    if prev.with_suffix(".paint").read_bytes() != next_.with_suffix(".paint").read_bytes():
        raise ValueError("Input scores differ")
    for a, b in zip(shots(prev), shots(next_), strict=True):
        np.testing.assert_array_equal(a[0][0:2], b[0][0:2])
        if a[0][1] == 1:
            np.testing.assert_allclose(a[0][3:14], b[0][3:14], rtol=1.0e-6, atol=1.0e-5)
            np.testing.assert_allclose(a[1][:, :3], b[1][:, :3], atol=1.0e-4)
            np.testing.assert_array_equal(a[1][:, 79:], b[1][:, 79:])


def audit(prev, adaptive):
    report = {}
    for name in names:
        paths = [folder / (name + "-new.scene") for folder in (prev, adaptive)]
        matched(*paths)
        one, two = map(measure, paths)
        stats = re.search(r"ADAPTIVE (.+)", paths[1].with_suffix(".log").read_text())[1]
        two["contacts"] = {k: int(v) for k, v in re.findall(r"(\w+)=(\d+)", stats)}
        report[name] = {"v51": one, "adaptive": two}
        print(name, one["peak_at_paint_um"], two["peak_at_paint_um"], two["peak_after_oil_um"], flush=True)
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("dest", type=Path)
    p.add_argument("--run", action="store_true", help="Generate the eight CPU reference scenes first")
    a = p.parse_args()
    prev = a.root / "baseline"
    adaptive = a.root / "adaptive"
    if a.run:
        os.environ["MOBICAT_AUDIT_CONTACTS"] = "1"
        for name in names:
            for flag, folder in [("on", prev), ("adaptive", adaptive)]:
                os.environ["MOBICAT_COUPLING"] = flag
                capture(score(name, tempo=20), folder / (name + "-new.scene"))
    study = json.loads((a.root / "study/oil.json").read_text())
    held = np.array([z for rows in study["practice"].values() for z in rows["holdout"]])
    err = np.mean(abs(held[:, 1:] - held[:, :1]), axis=0) * 0.25
    study["holdout_width_mae_mm"] = {"uncorrected": err[0], "corrected": err[1], "cases": len(held)}
    result = {
        "schema": "mobicat.studio.8.1",
        "study": study,
        "method": "Same score, handle motion and ferrule packing. Each checked peak includes initialization and all integration substeps. Recorded samples use a separate closest-pair scan per link on the saved frames. Residuals in micrometers. Volume in microliters. Prediction precedes resolution. Scripted pressure, no physical brush measurements.",
        "packed": audit(prev, adaptive),
        "guide_profiles": PROFILES,
    }
    second = a.root / "study/plans.json"
    if second.exists():
        result["composition"] = json.loads(second.read_text())
    a.dest.write_text(json.dumps(result, allow_nan=False, indent=2) + "\n")


if __name__ == "__main__":
    main()
