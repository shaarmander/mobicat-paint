"""Reduce the packed brush's contact onset into guide loading curves."""

import argparse
import json
from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter1d

from tuft.camera import shots
from tuft.strokes import capture, score


def bend():
    # Gülzow et al., Appl. Sci. 10, 3396, Appendix A. Calibrate only
    # against the midpoint of their approximate ensemble range (1-2 mm).
    reach = np.array([7.5, 10.5, 16.9, 19.5])
    lateral = reach / np.sqrt(2)
    shape = (1 - np.exp(-lateral / 6.5)) * (1 - np.exp(-10 / 3))
    amplitude = 1.5 / np.mean(shape)
    return {
        "source": "https://doi.org/10.3390/app10103396",
        "protocol": "wet nylon, 45 degree approach, 10 s hold",
        "travel_mm": reach.tolist(),
        "gain_mm": float(amplitude),
        "model_mm": (amplitude * shape).round(4).tolist(),
        "target_mean_mm": 1.5,
        "relax_seconds": 3,
        "scale_mm": 6.5,
    }


def profile(scene):
    observed = []
    for i, (pose, hair) in enumerate(shots(scene)):
        if pose[1] != 1:
            continue
        # Transverse density weighted by projected tip area and proximity.
        pts = hair[:, 72:75]
        z = pts[:, 2] - hair[:, 80]
        radius = np.maximum(0.01, hair[:, 80])
        mass = radius**2 * np.exp(-np.clip((z - z.min()) / 0.52, 0, 16))
        a = pts[:, 1]
        s = np.linspace(a.min() - 0.01, a.max() + 0.01, 65)
        line = np.histogram(a, bins=s, weights=mass)[0]
        if pose[2] > 0:
            observed.append(gaussian_filter1d(line / np.mean(line), 2.6))
        if len(observed) >= 12:
            break
    if len(observed) != 12:
        raise ValueError("Expected twelve loaded frames")
    return {"hairs": len(hair), "frames": 12, "curve": np.mean(observed, axis=0).round(5).tolist()}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("--run", action="store_true")
    p.add_argument("--output", type=Path, default=Path(__file__).with_name("profiles.json"))
    a = p.parse_args()
    import os

    data = {"bend": bend()}
    for name, tool in [("point", "liner"), ("blue", "round"), ("filbert", "filbert"), ("flat", "flat")]:
        scene = a.folder / (name + "-new.scene")
        if a.run:
            os.environ["MOBICAT_COUPLING"] = "adaptive"
            os.environ["MOBICAT_AUDIT_CONTACTS"] = "1"
            capture(score(name, tempo=20), scene)
        data[tool] = profile(scene)
    a.output.write_text(json.dumps(data, indent=2) + "\n")


if __name__ == "__main__":
    main()
