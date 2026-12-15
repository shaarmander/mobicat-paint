"""Export the manufactured brushes from the four native MPC6 contact runs."""

import sys
from pathlib import Path

import numpy as np

from tuft.camera import section, shots


def extract(scene):
    roots = section(scene)
    _, h = next((p, h) for p, h in shots(scene) if p[1] == 1)
    length = np.linalg.norm(np.diff(h[:, :75].reshape(-1, 25, 3), axis=1), axis=2).sum(axis=1) * 0.25
    return np.column_stack((roots, h[:, 80] * 0.25, length))


if __name__ == "__main__":
    for name, tool in zip(("point", "blue", "filbert", "flat"), ("liner", "round", "filbert", "flat")):
        r = extract(Path(sys.argv[1]) / (name + "-new.scene"))
        np.savetxt(
            Path(__file__).with_name(tool + ".csv"),
            r,
            fmt="%.6f",
            delimiter=",",
            header="x_mm,y_mm,base_radius_mm,tip_radius_mm,length_mm",
        )
        print(tool, r.min(0), r.max(0))
