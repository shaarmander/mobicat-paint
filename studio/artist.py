"""Local feedback and palette API. An agent supplies paths, regions and goals."""

import json
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np

from .oil import TYPES, Board, Mark, color, encode, spectrum


class Reservoir:
    """Well-mixed stock. Its pigment state is the volume-weighted K/S vector."""

    def __init__(self, paint="ffffff", volume=0):
        self.k = spectrum(paint)
        self.ul = float(volume)
        if self.ul < 0:
            raise ValueError("Negative inventory")

    def receive(self, k, ul):
        if ul < 0:
            raise ValueError("Negative transfer")
        if ul:
            self.k = (self.k * self.ul + spectrum(k) * ul) / (self.ul + ul)
            self.ul += ul

    def transfer(self, to, ul):
        if not 0 <= ul <= self.ul:
            raise ValueError("Not enough paint")
        to.receive(self.k, ul)
        self.ul -= ul


class Rack:
    def __init__(self):
        self.tools = {t: Reservoir() for t in TYPES}
        self.waste = Reservoir()
        self.picked = 0.0

    def dip(self, tool, well, ul):
        well.transfer(self.tools[tool], ul)

    def rinse(self, tool):
        tank = self.tools[tool]
        tank.transfer(self.waste, tank.ul)

    def carry(self, board, m):
        tank = self.tools[m.tool]
        if m.other is not None:
            raise ValueError("Carry needs one mixed charge")
        mark = replace(m, paint=tank.k, load=m.load if tank.ul > 0 else 0)
        # Isolate the dose calculation so we cannot spend an absent charge.
        if tank.ul > 0:
            trial = board.mark(mark, trial=True)
            if trial.ink > tank.ul:
                lo, hi = 0.0, mark.load
                for _ in range(14):
                    dose = (hi + lo) * 0.5
                    if board.mark(replace(mark, load=dose), trial=True).ink <= tank.ul:
                        lo = dose
                    else:
                        hi = dose
                mark = replace(mark, load=lo)
        v = board.mark(mark)
        tank.ul -= v.ink
        tank.receive(v.recovered(), v.pickup)
        self.picked += v.pickup
        return v


class PaintBox:
    """Finite on-demand pigment stock for an authored piece. A well can
    supply a requested color until the total volume is exhausted. Hold
    pickup in the tool, wipe on a color change, return it to the film on
    another pass of the same color. A separate ledger records rinse waste.
    """

    def __init__(self, microliters):
        self.initial = self.available = float(microliters)
        if not np.isfinite(self.available) or self.available < 0:
            raise ValueError("Invalid supply")
        self.rack = Rack()
        self.last = {}
        self.changes = 0
        self.wipes = 0

    def plan(self, m, b):
        key = color(spectrum(m.paint)) if m.load else None
        tank = self.rack.tools[m.tool]
        same = self.last.get(m.tool) == key and key is not None
        if b.solver == "coupled":
            # The whole charge leaves the palette on dip. Returned pigment
            # stays on individual hairs until the next rinse.
            if not m.reload:
                return replace(m), self.last.get(m.tool), True
            from .medium import ferrule
            _, shape = ferrule(m.tool)
            rate = shape[0] * 2 * 14 * .001
            return replace(m, load=min(m.load, self.available / rate)), key, False
        residue = tank.ul if same else 0.0
        use = replace(m)
        if same and residue > 1.0e-8 and m.other is None:
            # Estimate the share of returned oil in the brush's fresh charge.
            path = np.asarray(m.path)
            length = np.linalg.norm(np.diff(path[:, :2], axis=0), axis=1).sum()
            dose = m.load * 0.001 * 0.25**2 * m.width * length * 0.61
            use.paint = (spectrum(m.paint) * dose + tank.k * residue) / (residue + dose)
        budget = residue + self.available
        # A stroke cannot lay more than the per-cell cap on the entire
        # canvas. Avoid an expensive speculative pass when fully funded.
        bound = 220.0 * 0.001 * (b.side * b.pitch * 0.25) ** 2
        if use.load and budget < bound:
            trial = b.mark(use, trial=True)
            if trial.ink > budget:
                lo = 0.0
                hi = use.load
                for _ in range(17):
                    mid = (lo + hi) / 2
                    if b.mark(replace(use, load=mid), trial=True).ink <= budget:
                        lo = mid
                    else:
                        hi = mid
                use.load = lo
        return use, key, same

    def commit(self, m, key, same, v):
        tool = m.tool
        tank = self.rack.tools[tool]
        if not same and tank.ul:
            self.rack.rinse(tool)
            self.wipes += 1
        if self.last.get("handle") != tool:
            self.changes += 1
        self.last["handle"] = tool
        self.last[tool] = key
        if v.fibres is not None:
            unit = v.cell_ul
            if m.reload:
                self.available -= float(v.initial_fibres[:, 0].sum(dtype=float)) * unit
                self.available = max(0, self.available)
            h = v.fibres[:, 0].astype(float)
            tank.ul = h.sum() * unit
            if tank.ul:
                tank.k = h @ v.fibres[:, 1:10] / h.sum()
            return
        returned = min(tank.ul, v.ink)
        tank.ul -= returned
        self.available -= v.ink - returned
        tank.receive(v.recovered(), v.pickup)
        if self.available < -1.0e-6:
            raise RuntimeError("Overspent pigment stock")

    def ledger(self, b):
        on_tools = sum(t.ul for t in self.rack.tools.values())
        waste = self.rack.waste.ul
        return {
            "input_ul": self.initial,
            "remaining_ul": self.available,
            "held_ul": on_tools,
            "rinse_ul": waste,
            "tool_changes": self.changes,
            "wipes": self.wipes,
            "balance_ul": self.initial - self.available - on_tools - waste - b.volume(),
        }


@dataclass
class Style:
    name: str = "Honey"
    grain: float = 0.92
    strength: float = 1.0
    slant: float = 0.0
    accent: float = 1.0

    def apply(self, m):
        return replace(
            m,
            grain=m.grain * self.grain,
            load=m.load * self.strength * (self.accent if m.tool == "liner" else 1),
            roll=m.roll + self.slant,
        )

    def write(self, p):
        Path(p).write_text(json.dumps(vars(self), indent=2))

    @classmethod
    def read(cls, p):
        return cls(**json.loads(Path(p).read_text()))


def practice(side=256):
    """Measure the 5 µm wet edge and deposit on virgin canvas. Fit a local
    two-feature inverse for each tool and report two held-out predictions."""
    data = {}
    with Board(side, span=96) as b:
        for tool in ["liner", "round", "filbert", "flat", "fan", "knife"]:
            pairs = []

            def inspect(w, pr, tool=tool):
                m = Mark([[14, 48, w], [82, 48, w]], "bc4931", tool, pressure=pr)
                v = b.mark(m, trial=True)
                x0 = side // 2 - v.box[0]
                mask = v.raw[:, x0 - 7 : x0 + 7, 3] > 5
                width = mask.sum(axis=0).mean() * b.pitch
                return float(width), v.ink

            for w in (4, 11, 21, 34):
                for pr in (0.5, 0.85):
                    width, ul = inspect(w, pr)
                    pairs.append([w, pr, width, ul])
            rows = np.asarray(pairs)
            coef = np.linalg.lstsq(
                np.column_stack((rows[:, 2], rows[:, 1], np.ones(len(rows)))), rows[:, 0], rcond=None
            )[0]
            held = []
            for w in [8.0, 25.0]:
                u = w * coef[0] + 0.7 * coef[1] + coef[2]
                held.append([w, inspect(w, 0.7)[0], inspect(u, 0.7)[0]])
            data[tool] = {"rows": pairs, "inverse": coef.tolist(), "holdout": held}
    return data


def luminance(rgb):
    return np.einsum("ijk,k->ij", rgb, [0.2126, 0.7152, 0.0722])


class Artist:
    def __init__(self, board, style=None, book=None, recorder=None, supply=None):
        self.board = board
        self.style = style or Style()
        self.book = book or practice()
        self.recorder = recorder
        self.supply = supply
        self.decisions = []
        self.memory = {}

    def prepare(self, m):
        m = self.style.apply(m)
        if m.tool in self.book and 10 <= m.width <= 34:
            a, b, c = self.book[m.tool]["inverse"]
            scale = np.clip((a * m.width + b * m.pressure + c) / m.width, 0.91, 1.12)
            m = m.scale(float(scale))
        return m

    def execute(self, m):
        if self.supply:
            m, key, same = self.supply.plan(m, self.board)
        v = self.board.mark(m)
        if self.supply:
            self.supply.commit(m, key, same, v)
        if self.recorder:
            self.recorder(self.board, m, v)
        return v

    def apply(self, m):
        return self.execute(self.prepare(m))

    def choose(self, name, choices, loss, window):
        """Loss sees only its current region, including the no-op candidate."""
        s = self.board.pitch
        x, y, r, b = np.rint(np.array(window) / s).astype(int)
        if min(x, y) < 0 or max(r, b) > self.board.side or x >= r or y >= b:
            raise ValueError("Window outside canvas")
        rgb = self.board.rgb[y:b, x:r]
        h = self.board.depth[y:b, x:r]
        scores = [float(loss(rgb, h))]
        planned = []
        for action in choices:
            m = self.prepare(action)
            planned.append(m)
            if self.supply:
                m = self.supply.plan(m, self.board)[0]
            v = self.board.mark(m, trial=True)
            a, k, w, z = v.box
            l, t, u, d = max(a, x), max(k, y), min(a + w, r), min(k + z, b)
            test = rgb.copy()
            depth = h.copy()
            if l < u and t < d:
                crop = v.raw[t - k : d - k, l - a : u - a]
                test[t - y : d - y, l - x : u - x] = encode(crop[:, :, :3])
                depth[t - y : d - y, l - x : u - x] = crop[:, :, 3]
            scores.append(float(loss(test, depth)))
        pick = int(np.argmin(scores))
        if pick:
            self.execute(planned[pick - 1])
        measured = float(loss(rgb, h))
        if abs(scores[pick] - measured) > 1e-4:
            raise RuntimeError("Committed stroke diverged")
        self.decisions.append(
            {"feature": name, "region": window, "loss": scores, "selected": pick, "observed": measured}
        )
        if pick:
            m = planned[pick - 1]
            self.memory[name] = {
                "tool": m.tool,
                "paint": color(spectrum(m.paint)),
                "load": m.load,
                "pressure": m.pressure,
            }
        return pick

    def learn_style(self):
        """Retain the load that best preserved the selected accent tests."""
        hits = [e for e in self.memory.values() if e["tool"] == "liner"]
        if hits:
            self.style.accent = float(np.median([e["load"] for e in hits]) / 42)
        return self.style


def palette_session(record=None, clean=None):
    rack = Rack()
    source = Reservoir("ed6127", 280)
    cream = Reservoir("fff4c4", 200)
    with Board(384, span=140) as b:
        recipe = [
            ("knife", source, 140, [[24, 50, 15], [48, 42, 30], [91, 66, 18]], 74),
            ("knife", cream, 130, [[120, 83, 22], [78, 56, 37], [36, 80, 30]], 71),
            ("knife", None, 0, [[49, 85, 20], [66, 57, 36], [90, 54, 27]], 0),
            ("filbert", None, 0, [[57, 80, 21], [71, 65, 29], [88, 59, 18]], 0),
            ("filbert", None, 0, [[38, 102, 5], [63, 112, 15], [106, 105, 6]], 35),
        ]
        steps = []
        for j, (tool, well, dose, path, load) in enumerate(recipe):
            if j < 3:
                rack.rinse(tool)
            if well:
                rack.dip(tool, well, dose)
            v = rack.carry(b, Mark(path, "fff4c4", tool, load, pickup=0.98))
            if record:
                record(b.image())
            tank = rack.tools[tool]
            steps.append(
                {
                    "tool": tool,
                    "charge_ul": dose,
                    "placed_ul": v.ink,
                    "lifted_ul": v.pickup,
                    "left_ul": tank.ul,
                    "tint": color(tank.k),
                    "path": path,
                }
            )
        tint = rack.tools["filbert"].k.copy()
        with Board(384, span=140) as cloth:
            line = [[26, 81, 17], [65, 58, 36], [118, 81, 11]]
            before = rack.tools["knife"].ul
            v = rack.carry(cloth, Mark(line, "ffffff", "knife", 63, pickup=0.2))
            wipe = {
                "tool": "knife",
                "path": line,
                "charge_ul": before,
                "placed_ul": v.ink,
                "left_ul": rack.tools["knife"].ul,
                "tint": color(rack.tools["knife"].k),
            }
            if clean:
                clean(cloth.image())
            wiped = cloth.volume()
        for tool in rack.tools:
            rack.rinse(tool)
        err = 480 - cream.ul - source.ul - rack.waste.ul - b.volume() - wiped
        return (
            b.image(),
            tint,
            {
                "steps": steps,
                "wipe": wipe,
                "cloth_ul": wiped,
                "film_ul": b.volume(),
                "waste_ul": rack.waste.ul,
                "balance_ul": err,
            },
        )
