"""Oil recipes. Rheology controls are illustrative. Reflectance is R-infinity."""

from dataclasses import dataclass, replace
from functools import lru_cache
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree


@lru_cache(None)
def ferrule(tool):
    if tool in ("knife", "cloth"):
        return np.empty((0, 13), "f"), [1.0, 1.0, 1.0]
    filename = "flat" if tool == "fan" else tool
    roots = np.loadtxt(Path(__file__).with_name(filename + ".csv"), delimiter=",")
    roots = roots[roots[:, 0].argsort()]
    g = np.empty((len(roots), 13), "f")
    g[:, :5] = roots
    g[:, 5:].view("i")[:] = cKDTree(roots[:, :2]).query(roots[:, :2], k=9)[1][:, 1:]
    g.setflags(write=False)
    return g, [
        float(abs(roots[:, 0]).max() + roots[:, 2].mean()),
        float(roots[:, 2].mean()),
        float(roots[:, 4].max()),
    ]


@dataclass(frozen=True)
class Medium:
    body: float
    yield_pa: float
    binder: float
    skin_h: float
    scatter: float


RECIPES = {
    "white": Medium(0.84, 19, 0.22, 14, 1.3),
    "earth": Medium(0.69, 11, 0.29, 6, 0.93),
    "blue": Medium(0.49, 8, 0.37, 21, 0.75),
    "lake": Medium(0.36, 6, 0.46, 30, 0.53),
    "black": Medium(0.8, 14, 0.32, 41, 1.06),
}


def use(m, pigment, method="body"):
    r = RECIPES[pigment]
    m = replace(
        m, body=r.body, yield_pa=r.yield_pa, binder=r.binder, drytime=3600 * r.skin_h, scatter=r.scatter
    )
    if method == "glaze":
        return replace(
            m, body=0.19, yield_pa=3, load=min(10, m.load), binder=0.64, pickup=0.04, scatter=0.21
        )
    if method == "scumble":
        return replace(m, grain=2.1, load=min(17, m.load), pickup=0.04, binder=0.16, body=0.94)
    if method == "impasto":
        return replace(m, load=max(103, m.load), body=0.95, yield_pa=24, binder=0.17)
    if method != "body":
        raise ValueError(method)
    return m


def reflectance(file):
    """CSV columns nm and calibrated opaque drawdown reflectance fraction."""
    a = np.loadtxt(file, delimiter=",", ndmin=2)
    if (
        a.shape[1] != 2
        or len(a) < 9
        or not np.isfinite(a).all()
        or np.any(np.diff(a[:, 0]) <= 0)
        or a[0, 0] > 420
        or a[-1, 0] < 660
        or a[:, 1].min() <= 0
        or a[:, 1].max() > 1
    ):
        raise ValueError("Supply ordered 420..660 nm, R in (0,1]")
    r = np.interp(np.arange(420, 661, 30), a[:, 0], a[:, 1])
    return (1 - r) ** 2 / (2 * r)


def relight(board, light=(-0.46, -0.53, 0.87), view=(0, 0, 1), age_h=0):
    """GGX dielectric lobe with Smith masking. Read only, including time.
    Normal slopes use physical height and pitch. Surface roughness is a
    phenomenological function of mobile oil, skin and exposed textile.
    """
    from PIL import Image

    def unit(v):
        v = np.asarray(v, float)
        if v.shape != (3,) or not np.isfinite(v).all() or v[2] <= 0:
            raise ValueError("Direction above linen")
        return (v / np.linalg.norm(v)).astype("f")

    if not np.isfinite(age_h) or age_h < 0:
        raise ValueError("Invalid age")
    l = unit(light)
    v = unit(view)
    h = unit(l + v)
    frost = 0.037 + (1 - 0.037) * (1 - np.dot(h, v)) ** 5
    n = board.side
    rgb = np.empty_like(board.rgb)
    for y in range(0, n, 96):
        end = min(n, y + 96)
        top = max(0, y - 1)
        bottom = min(n, end + 1)
        a = board.saved((0, top, n, bottom - top))
        section = slice(y - top, end - top)
        dz = board.depth[top:bottom]
        gy, gx = np.gradient(dz + a[:, :, 30] * np.exp(-dz / 120))
        nx = -gx[section] / (250 * board.pitch)
        ny = -gy[section] / (250 * board.pitch)
        nz = 1 / np.sqrt(1 + nx * nx + ny * ny)

        def cosine(u, nx=nx, ny=ny, nz=nz):
            return np.clip(nz * (nx * u[0] + ny * u[1] + u[2]), 0.0001, 1)

        NoL, NoV, NoH = map(cosine, [l, v, h])
        s = a[section]
        elapsed = np.maximum(0, board.clock + age_h * 3600 - s[:, :, 34])
        wet = (1 - s[:, :, 38]) * np.exp(-elapsed / np.maximum(1, s[:, :, 40]))
        cover = 1 - np.exp(-dz[section] / 20)
        oil = np.minimum(1, s[:, :, 39] * 2.8) * wet * cover
        rough = 0.66 - 0.15 * cover - 0.31 * oil
        alpha2 = rough**4
        D = alpha2 / (np.pi * (NoH**2 * (alpha2 - 1) + 1) ** 2)

        def smith(x, alpha2=alpha2):
            return 2 * x / (x + np.sqrt(alpha2 + (1 - alpha2) * x * x))

        glint = D * frost * smith(NoL) * smith(NoV) / (4 * NoV)
        base = (board.rgb[y:end].astype("f") / 255) ** 2.2
        energy = base * (0.4 + 0.73 * (1 - frost) * NoL[:, :, None]) + glint[:, :, None] * 0.69
        rgb[y:end] = np.rint(255 * np.clip(energy, 0, 1) ** (1 / 2.2))
    return Image.fromarray(rgb)
