"""Resident oil canvas. Coordinates in quarter mm, volume in µL, depth in µm."""

import ctypes as ct
import json
import os
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
TYPES = ("liner", "round", "filbert", "flat", "fan", "knife", "cloth")
WAVELENGTHS = np.arange(420, 661, 30)
PROFILES = json.loads(Path(__file__).with_name("profiles.json").read_text())
P = ct.c_void_p
lib = ct.CDLL(str(ROOT / "studio/libstudio.so"))
lib.create.argtypes = [ct.c_int]
lib.create.restype = P
lib.release.argtypes = [P]
lib.release.restype = None
lib.fail.restype = ct.c_char_p
lib.stroke.argtypes = [P] * 6
lib.weave.argtypes = [P, ct.c_float, P]
lib.settle.argtypes = [P] + [ct.c_int] * 4 + [ct.c_float] * 4 + [P]
lib.snapshot.argtypes = [P] + [ct.c_int] * 4 + [P, ct.c_int]


def check(err):
    if err:
        raise RuntimeError(lib.fail().decode() or "Invalid studio command")


def spectrum(value):
    """K/S from a color prior or K,S pairs on the actual nine-band grid."""
    if not isinstance(value, str):
        a = np.array(value, dtype=float)
        if a.shape == (9, 2):
            if np.min(a[:, 1]) <= 0:
                raise ValueError("Scattering must be positive")
            a = a[:, 0] / a[:, 1]
        if a.shape != (9,) or not np.isfinite(a).all() or a.min() < 0:
            raise ValueError("Invalid K/S")
        return a
    r, g, b = np.frombuffer(bytes.fromhex(value), "u1") / 255.0
    # Smooth shoulders between the three reflectance plateaus. The inverse
    # spectral problem has no unique solution for a triplet.
    x = np.array(
        [b, b, 0.89 * b + 0.11 * g, 0.13 * b + 0.87 * g, g, 0.89 * g + 0.11 * r, 0.85 * r + 0.15 * g, r, r]
    )
    y = 0.026 + 0.956 * x**1.55
    return (1 - y) ** 2 / (2 * y)


def color(k):
    a = 1 + np.asarray(k)
    band = 1 / (a + np.sqrt(a * a - 1))
    r, g, b = [
        np.dot(x, v)
        for x, v in zip(
            band.reshape(3, 3)[::-1], [[0.16, 0.59, 0.25], [0.18, 0.68, 0.14], [0.24, 0.59, 0.17]]
        )
    ]
    return encode(np.array([r, g, b])).tobytes().hex()


def encode(a):
    return np.rint(255 * np.clip((a - 0.026) / 0.956, 0, 1) ** (1 / 1.55)).astype("u1")


@dataclass
class Mark:
    path: list
    paint: object
    tool: str = "filbert"
    load: float = 46.0
    pressure: float = 0.83
    grain: float = 0.88
    pickup: float = 0.22
    body: float = 0.6
    yield_pa: float = 10
    other: object = None
    roll: float = 0
    group: str = ""
    speed: float = 105.0
    binder: float = 0.31
    drytime: float = 54000
    scatter: float = 1
    robot: object = None
    reload: bool = True

    @property
    def width(self):
        return max(p[2] for p in self.path)

    def scale(self, factor):
        return replace(self, path=[(x, y, w * factor) for x, y, w in self.path])


def spline(path):
    pts = np.asarray(path, float)
    if (
        pts.ndim != 2
        or pts.shape[1] != 3
        or len(pts) < 2
        or not np.isfinite(pts).all()
        or pts[:, 2].max() <= 0
    ):
        raise ValueError("Supply at least two (x,y,width) keys")
    e = np.pad(pts, ((1, 1), (0, 0)), mode="edge")
    pieces = []
    for a, b, c, d in zip(e, e[1:], e[2:], e[3:]):
        count = max(3, min(96, round(np.linalg.norm(c - b) / 6)))
        t = (np.arange(count) / count)[:, None]
        pieces.append(b + 0.5 * t * (c - a + t * (2 * a - 5 * b + 4 * c - d + t * (3 * b - 3 * c + d - a))))
    v = np.vstack(pieces + [pts[-1:]])
    v[:, 2] = np.maximum(v[:, 2], 0.24)
    arc = np.r_[0, np.linalg.norm(np.diff(v[:, :2], axis=0), axis=1).cumsum()]
    if arc[-1] < 0.001:
        raise ValueError("Zero length")
    u = np.gradient(v[:, :2], axis=0)
    u /= np.maximum(1e-5, np.linalg.norm(u, axis=1)[:, None])
    return np.ascontiguousarray(np.column_stack([v, arc / arc[-1], u]), dtype="f"), arc[-1]


@dataclass
class Trace:
    box: tuple
    raw: np.ndarray
    paths: np.ndarray
    guides: np.ndarray
    ink: float
    pickup: float
    seconds: float
    initial_fibres: object = None
    fibres: object = None
    steps: int = 0
    cell_ul: float = 0.0
    active_bricks: int = 0

    def recovered(self):
        amount = self.raw[:, :, 7].sum(dtype=float)
        return self.raw[:, :, 8:].sum(axis=(0, 1), dtype=float) / max(1e-9, amount)

    def region(self):
        x, y, w, h = self.box
        return np.s_[y : y + h, x : x + w]


class Board:
    def __init__(self, side=1024, span=None, opacity=0.135, solver="guide", *, compliance=1.0, step_fraction=0.72):
        self.quality = ("guide", "dense", "fine", "coupled", "studio").index(solver)
        self.brushes = {}
        self.continuation = self.more = False
        self.active_bricks = 0
        self.compliance = compliance
        self.step_fraction = step_fraction
        if span is None:
            span = side / 10 if solver in ("coupled","studio") else 1000
        if solver in ("coupled","studio") and span * 250 > side * 30.00001:
            raise ValueError("Coupled boards require <=30 um cells. Use span=side/10 for 25 um.")
        self.solver = solver
        if not 32 <= side <= 4096 or span <= 0:
            raise ValueError("Canvas dimensions")
        self.side = side
        self.pitch = span / side
        self.opacity = opacity
        self.clock = self.gross = self.pickup = 0.0
        self.number = 0
        self.sets = {}
        os.environ.setdefault("MOBICAT_CUBIN", str(ROOT / "tuft/sm_120.cubin"))
        self.ptr = lib.create(side)
        check(not self.ptr)
        self.ground = np.empty((side, side), "f")
        check(lib.weave(self.ptr, self.pitch, self.ground.ctypes.data))
        self._wet = []
        self.rgb = np.zeros((side, side, 3), "u1")
        self.depth = np.zeros((side, side), "f")
        self.rgb[:] = encode(np.array([0.6931, 0.6211, 0.55139]))

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.close()

    def close(self):
        if self.ptr:
            lib.release(self.ptr)
            self.ptr = None

    def saved(self, box, restore=None):
        if not self.ptr:
            raise RuntimeError("Closed")
        x, y, w, h = box
        a = np.empty((h, w, 44), "f") if restore is None else np.ascontiguousarray(restore, dtype="f")
        if a.shape != (h, w, 44):
            raise ValueError("Snapshot dimensions")
        check(lib.snapshot(self.ptr, x, y, w, h, a.ctypes.data, int(restore is not None)))
        return a

    def rack(self, m):
        from .medium import ferrule
        if self.quality == 4 and m.tool == 'knife':
            from .coupled import edge
            return edge(m.width, self.pitch)
        return ferrule(m.tool)

    def mark(self, m, trial=False, *, samples=0, capture=None):
        if not self.ptr:
            raise RuntimeError("Closed")
        p, length = spline(m.path)
        tool = TYPES.index(m.tool)
        w = m.width
        if not (
            0 <= m.pickup <= 1 and 0 <= m.pressure <= 2 and m.speed > 0 and 0 <= m.body <= 1 and m.load >= 0
        ):
            raise ValueError("Invalid gesture")
        residual, when = self.sets.get(m.tool, (0.0, 0.0))
        offset = residual * np.exp(-(self.clock - when) / 4.0)
        r = 0.79 * p[:, 2:3] + abs(offset) + 3 * self.pitch
        if self.quality >= 3:
            roots, shape = self.rack(m)
            if not len(roots):
                raise ValueError("Coupled mode requires a bristled brush")
            if not np.isfinite(m.speed) or not np.isfinite(m.load):
                raise ValueError("Speed and charge must be finite")
            reach = np.abs(roots[:, 1]).max() * 4 + shape[2] * .52
            r = np.hypot(w * .5 + 1.6, reach) + 12 * self.pitch
        elif samples or capture:
            raise ValueError("Live capture requires coupled mode")
        x, y = np.clip(np.floor((p[:, :2] - r).min(0) / self.pitch), 0, self.side - 1).astype(int)
        a, b = np.clip(np.ceil((p[:, :2] + r).max(0) / self.pitch), [x + 1, y + 1], self.side).astype(int)
        box = tuple(map(int, [x, y, a - x, b - y]))
        k = spectrum(m.paint)
        second = spectrum(m.other) if m.other is not None else k
        seed = self.number + 113
        controls = [
            self.pitch,
            self.clock,
            m.load,
            m.pressure,
            m.grain,
            m.pickup,
            m.body,
            m.yield_pa,
            0.4,
            offset,
            m.roll,
            w,
            220.0,
            self.opacity,
            *k,
            *second,
            *PROFILES.get(m.tool, {}).get("curve", [1.0] * 64),
        ]
        cmd = (
            np.array([self.side, *box, len(p), tool, seed], dtype="i").tobytes()
            + np.array(controls, "f").tobytes()
        )
        from .medium import ferrule

        roots, shape = self.rack(m) if self.quality else ferrule("knife")
        if not (0 <= m.binder <= 1 and 0 < m.drytime <= 1.0e10 and 0 < m.scatter <= 20):
            raise ValueError("Invalid oil recipe")
        cmd += np.array([len(roots), self.quality], "i").tobytes()
        cmd += np.array([*shape, m.binder, m.drytime, m.scatter], "f").tobytes()
        if len(cmd) != 448 or not np.isfinite(controls).all():
            raise ValueError("Invalid parameters")
        out = np.empty((b - y, a - x, 17), "f")
        guides = np.empty((len(p), 64, 4), "f")
        start = hairs = None
        steps = 0
        if trial or capture:
            saved = self.saved(box)
        try:
            if self.quality >= 3:
                from .coupled import advance
                start, hairs, steps = advance(self, m, cmd, p, roots, shape, out, guides, k, second,
                                               trial, samples, capture)
            else:
                check(lib.stroke(self.ptr, cmd, p.ctypes.data, out.ctypes.data, guides.ctypes.data, roots.ctypes.data))
        except BaseException:
            if capture and not trial:
                self.saved(box, saved)
            raise
        finally:
            if trial:
                self.saved(box, saved)
        area = (self.pitch * 0.25) ** 2 * 0.001
        t = length * 0.25 / m.speed
        if self.quality >= 3:
            t += .0108 * (2 - int(self.more) - int(self.continuation))
        v = Trace(
            box,
            out,
            p,
            guides,
            float(out[:, :, 6].sum(dtype=float) * area),
            float(out[:, :, 7].sum(dtype=float) * area),
            t, start, hairs, steps, area, self.active_bricks,
        )
        if not trial:
            self.rgb[v.region()] = encode(out[:, :, :3])
            self.depth[v.region()] = out[:, :, 3]
            if v.ink or v.pickup or (self.quality >= 3 and m.pressure > 0):
                # Batches may paint for a long time without an explicit pause.
                if self._wet and self.clock - self._wet[0][1] > 15:
                    self._wet = [item for item in self._wet if self.clock - item[1] <= 15]
                self._wet.append((box, self.clock))
            self.number += 1
            self.clock += t + 0.24
            self.gross += v.ink
            self.pickup += v.pickup
            application = 0.75 * min(26, max(3, w * 0.64)) * 0.25 * m.pressure
            if tool < 5:
                self.sets[m.tool] = (
                    float(offset * np.exp(-t / 3) + 4 * memory(application, t)),
                    self.clock,
                )
        return v

    def wait(self, seconds):
        if not np.isfinite(seconds) or seconds < 0:
            raise ValueError("Waiting time")
        if seconds == 0:
            return
        # After shear stops, follow the short relaxation window for recent
        # patches. Cure and skin continue to age lazily beyond this window.
        boxes = []
        for box, start in reversed(self._wet):
            if self.clock - start > 15:
                break
            x, y, w, h = box
            right, bottom = x + w, y + h
            # Merging only overlapping rectangles prevents double counting
            # the time interval in places touched by multiple strokes.
            j = 0
            while j < len(boxes):
                l, t, r, b = boxes[j]
                if x < r and y < b and right > l and bottom > t:
                    boxes.pop(j)
                    x, y = min(x, l), min(y, t)
                    right, bottom = max(right, r), max(bottom, b)
                    j = 0
                else:
                    j += 1
            boxes.append((x, y, right, bottom))
        for x, y, right, bottom in boxes:
            w, h = right - x, bottom - y
            buf = np.empty((h, w, 4), "f")
            check(lib.settle(self.ptr, x, y, w, h, self.pitch, self.clock,
                             min(seconds, 15), self.opacity, buf.ctypes.data))
            self.depth[y:bottom, x:right] = buf[:, :, 3]
            self.rgb[y:bottom, x:right] = encode(buf[:, :, :3])
        self.clock += seconds
        self._wet = [(box, start) for box, start in self._wet if self.clock - start < 15]

    def volume(self):
        return float(self.depth.sum(dtype=float) * 0.001 * (self.pitch * 0.25) ** 2)

    def ledger(self):
        return {
            "strokes": self.number,
            "gross_ul": self.gross,
            "pickup_ul": self.pickup,
            "film_ul": self.volume(),
            "balance_ul": self.gross - self.pickup - self.volume(),
        }

    def image(self):
        return lit(self.rgb, self.depth, self.pitch, self.ground)


def memory(lateral_mm, seconds, relaxation=3.0):
    # Empirical saturating residual for wetted nylon. Refit for a new material.
    return (
        PROFILES["bend"]["gain_mm"] * (1 - np.exp(-lateral_mm / 6.5)) * (1 - np.exp(-seconds / relaxation))
    )


def lit(rgb, height, pitch, ground=None):
    # Both fields are in micrometres. The sum is the free surface. A
    # completely filled valley with a level top casts no weave highlight.
    z = height if ground is None else height + ground
    gy, gx = np.gradient(z)
    nx = -gx / (pitch * 250)
    ny = -gy / (pitch * 250)
    nz = (1 + nx * nx + ny * ny) ** (-0.5)
    diff = nz * (0.8 - 0.42 * nx - 0.42 * ny)
    highlight = np.maximum(0, nz * (0.949 - 0.20 * nx - 0.244 * ny)) ** 68
    spec = highlight * (1 - np.exp(-height * 0.042)) * 32
    col = rgb * (0.785 + 0.263 * diff)[:, :, None] + spec[:, :, None]
    return Image.fromarray(np.clip(col, 0, 255).astype("u1"))
