"""Agent-facing paint, critique, pause, and memory on a force-driven board."""

import json
from dataclasses import replace
from pathlib import Path

import numpy as np

from .arm import Arm
from .artist import Artist, PaintBox, Style, luminance
from .oil import Board, Mark, color, spectrum


def train():
    # Paint a practice board before deriving relative tool gains.
    result = {}
    for tool in ["liner", "round", "filbert", "flat", "fan", "knife"]:
        ratios = []
        with Board(224, 128, solver="dense") as b:
            for y, w, p in [(16, 6, 0.5), (50, 17, 0.82), (98, 35, 1.0)]:
                m, _ = Arm().solve(Mark([(19, y, w), (105, y, w)], "c85038", tool, pressure=p), "c85038", 3)
                b.mark(m)
                band = b.depth[round((y - w * 0.68) / b.pitch) : round((y + w * 0.68) / b.pitch), 70:155]
                ratios.append(float(np.mean((band > 5).sum(0)) * b.pitch / w))
        result[tool] = {"samples": 3, "width": float(np.median(ratios)), "swatches": ratios}
    return result


class Painter(Artist):
    """Use mark coordinates in quarter mm. A proposed action has no side effects."""

    def __init__(self, board, experience, palette, recorder=None, style=None):
        super().__init__(
            board, style=style or Style(), book=experience, recorder=recorder, supply=PaintBox(60000)
        )
        self.arm = Arm()
        self.palette = np.array([list(bytes.fromhex(s)) for s in palette])
        self.after = {}
        self.force = []
        self._pending_travel = None

    def prepare(self, m):
        m = self.style.apply(m)
        if m.tool in self.book:
            k = self.book[m.tool]["width"]
            m = m.scale(float(np.clip(k**-0.44, 0.93, 1.16)))
        ink = color(spectrum(m.paint))
        well = int(np.argmin(np.linalg.norm(self.palette - list(bytes.fromhex(ink)), axis=1)))
        solved, arm = self.arm.solve(m, ink, well)
        self.after[id(solved.robot)] = arm
        return solved

    def choose(self, *args, **kwargs):
        # The trial describes the instant of lift. Compare it to the real
        # deposit before letting oil flow during the next arm movement.
        self._pending_travel = 0.0
        try:
            picked = super().choose(*args, **kwargs)
            self.board.wait(self._pending_travel)
            return picked
        finally:
            self._pending_travel = None
            self.after.clear()

    def execute(self, m):
        v = super().execute(m)
        self.arm = self.after.pop(id(m.robot))
        self.after.clear()
        travel = m.robot["travel"][-1][0]
        if self._pending_travel is None:
            self.board.wait(travel)
        else:
            self._pending_travel += travel
        self.force.append([float(max(st[i] for st in m.robot["force"])) for i in (1, 2, 5, 6, 7)])
        # Learn width only from sufficiently long unsaturated strokes.
        if m.tool in self.book and m.load > 26 and m.width > 3 * self.board.pitch:
            pts = np.array(m.path)
            length = np.linalg.norm(np.diff(pts[:, :2], axis=0), axis=1)
            if (
                sum(length) > m.width * 3
                and np.all(pts[:, :2] > m.width)
                and np.all(pts[:, :2] < 1000 - m.width)
            ):
                area = np.dot(length, 0.5 * (pts[:-1, 2] + pts[1:, 2]))
                width = float((v.raw[:, :, 6] > 5).sum() * self.board.pitch**2 / area)
                item = self.book[m.tool]
                item["width"] += 0.036 * (np.clip(width, 0.62, 1.18) - item["width"])
                item["samples"] += 1
        return v

    def consider(self, m, intent="light", strength=0.8):
        # Competing tools, widths and a no-op. Only look at the local painting.
        pts = np.array(m.path)
        a, b = np.maximum(0, pts[:, :2].min(0) - m.width - 8).astype(int)
        x, y = np.minimum(1000, pts[:, :2].max(0) + m.width + 8).astype(int)
        if x - a < 14 or y - b < 14:
            return 0
        choices = [
            replace(m.scale(f), tool=tool, load=m.load * d)
            for f, d, tool in [
                (0.67, 0.82, "liner"),
                (1.0, 1.0, m.tool),
                (1.33, 1.32, "round" if m.width < 30 else "filbert"),
            ]
        ]

        def loss(rgb, h):
            values = luminance(rgb)
            value = np.percentile(values, 96 if intent == "light" else 4)
            target = 40 + 193 * strength if intent == "light" else 175 - 156 * strength
            return abs(value - target) + 0.07 * max(0, float(h.max()) - 320)

        result = self.choose(m.group, choices, loss, list(map(int, [a, b, x, y])))
        self.after.clear()
        return result

    def save(self, path):
        Path(path).write_text(json.dumps(self.book, indent=2))

    def observe(self):
        return self.board.image(), self.board.depth.copy(), self.board.ledger()

    def rest(self, hours):
        self.board.wait(hours * 3600)

    def suggest(self, region, paint, *, count=4, reach=54, width=7, focus=None):
        """Propose tapered turns from the current brushwork. No target image.
        The agent chooses a region, color, scale and optional focal point.
        Returns editable Mark objects. Calling this never spends paint.
        """
        from scipy.ndimage import gaussian_filter

        b = self.board
        x, y, r, d = np.rint(np.asarray(region) / b.pitch).astype(int)
        if not (0 <= x < r <= b.side and 0 <= y < d <= b.side and min(r - x, d - y) >= 5):
            raise ValueError("Choose an interior region at least five pixels wide")
        if not (1 <= count <= 64 and reach > 0 and width > 0):
            raise ValueError("Invalid number or scale of accents")
        s = max(0.75, width / (2 * b.pitch))
        h = b.depth[y:d, x:r]
        lum = luminance(b.rgb[y:d, x:r])
        gy, gx = np.gradient(gaussian_filter(lum, s))
        strength = np.hypot(gx, gy)
        cy, cx = np.indices(h.shape)
        # A glaze can follow a boundary. A piled-up ridge is less
        # desirable as a place to try yet another opaque mark.
        priority = strength / (1 + (h / 210) ** 2)
        if focus is not None:
            fx, fy = np.asarray(focus) / b.pitch - [x, y]
            priority *= np.exp(-((cx - fx) ** 2 + (cy - fy) ** 2) / (2 * (reach / b.pitch) ** 2))
        proposals = []
        for _ in range(count):
            j, i = np.unravel_index(priority.argmax(), priority.shape)
            if priority[j, i] < 0.3:
                break
            half = 0.5 * reach / b.pitch
            center = np.array([i, j], float)
            tangent = np.array([-gy[j, i], gx[j, i]]) / strength[j, i]

            def step(sign, center=center, tangent=tangent, half=half):
                a, k = np.rint(
                    np.clip(center + sign * 0.5 * half * tangent, [0, 0], np.array(h.shape[::-1]) - 1)
                ).astype(int)
                turn = np.array([-gy[k, a], gx[k, a]]) / max(0.001, strength[k, a])
                if turn @ tangent < 0:
                    turn = -turn
                return np.clip(
                    center + sign * half * (0.64 * tangent + 0.36 * turn),
                    [0, 0],
                    np.array(h.shape[::-1]) - 1,
                )

            path = [
                (*((p + [x + 0.5, y + 0.5]) * b.pitch), width * t)
                for p, t in [(step(-1), 0.13), (center, 1.0), (step(1), 0.06)]
            ]
            proposals.append(Mark(path, paint, "liner" if width < 9 else "round", group="Edge accent"))
            priority[(cx - i) ** 2 + (cy - j) ** 2 < half**2] = 0
        return proposals
