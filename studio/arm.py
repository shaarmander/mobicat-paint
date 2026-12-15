"""Reduced actuator model. Lengths in mm, joint dynamics in SI units.
A user supplies the desired mark. The actual path, load and replay come
from the same force-limited solution. Planning never mutates the arm.
"""

import itertools
import math
from dataclasses import dataclass, replace

import numpy as np

from .oil import TYPES, spline


def clamp(x, a, b):
    return max(a, min(x, b))


# Clockwise palette wells, towel, tool stand and canvas in room.js space.
SLOTS = [
    (-799, 25, 108),
    (-724, 31, 108),
    (-649, 37, 108),
    (637, 422, 130),
    (659, 421, 130),
    (681, 420, 130),
    (703, 419, 130),
]
WELLS = [
    (776 + 134 * (j % 3 - 1) + y * 0.159, -124 + y * 0.987 - 21 * (j % 3 - 1), 3)
    for j, y in enumerate((253, 253, 253, -225, -225, -225))
]
WIPE = (708, -658, -15)


def trip(start, end, last, tool, change_ink, well):
    # Each pair of contact poses is joined by a minimum jerk flight.
    events = [("lift", start)]
    if last and last != tool:
        events += [("park", SLOTS[TYPES.index(last)])]
    if last != tool:
        events += [("take", SLOTS[TYPES.index(tool)])]
    if change_ink:
        events += [("wipe", (617, -654, -15)), ("wipe", WIPE), ("load", WELLS[well])]
    events.append(("land", end))
    path = []
    elapsed = 0
    for (st, a), (op, b) in itertools.pairwise(events):
        # Duration from peak speed and acceleration bounds for the quintic.
        dist = math.dist(a, b) * 0.25
        wipe = op == st == "wipe"
        lift = 0 if wipe else max(32, min(208, dist * 1.1 + 30))
        dt = max(0.15, 1.875 * dist / 530, math.sqrt(5.78 * dist / 3600), math.sqrt(lift * 0.004))
        for j in range(0 if not path else 1, 11):
            t = j * 0.1
            v = t**3 * (10 + t * (6 * t - 15))
            x, y, z = [i + (k - i) * v for i, k in zip(a, b)]
            z += lift * (4 * t * (1 - t)) ** 3
            path.append(
                [
                    round(elapsed + dt * t, 4),
                    round(x, 3),
                    round(y, 3),
                    round(z, 3),
                    op if j == 10 else "move",
                ]
            )
        elapsed += dt
    return path


@dataclass(frozen=True)
class Arm:
    tool: str = ""
    color: str = ""
    end: tuple = (-720.0, 30.0, 160.0)
    slip: float = 0
    yaw: float = 0
    grip: float = 1.0
    friction: float = 0.46

    def solve(self, m, ink, well):
        if not (
            math.isfinite(m.speed)
            and m.speed > 0
            and 0 <= m.pressure <= 2
            and math.isfinite(m.roll)
            and 0 <= self.grip <= 8
            and 0 <= self.friction <= 2
        ):
            raise ValueError("Invalid actuator inputs")
        raw, length = spline(m.path)
        if length * 0.25 / m.speed > 120:
            raise ValueError("Subdivide motor gestures longer than 120 seconds")
        # Keep bends and local width keys, and place force samples in time.
        ids = np.unique(np.linspace(0, len(raw) - 1, min(len(raw), 26)).round().astype(int))
        path = raw[ids].astype(float)
        tt = path[:, 3] * length * 0.25 / m.speed
        x, y = path[0, :2]
        changed = m.tool != self.tool
        regrip = changed or abs(self.slip) > 0.75
        flight = trip(
            self.end, (x - 500, 500 - y, 0), self.tool, m.tool, changed or self.color != ink, well
        )
        slip = 0 if regrip else self.slip
        # Three torque controlled flexors, a spring pad on each phalanx
        # and one compliant wrist hinge. Tendon moment arms in metres.
        q = [0.009] * 3
        v = [0.0] * 3
        forces = [0.0] * 3
        wrist = rate = spin = force = 0.0
        roll = self.yaw
        key = math.radians(clamp(m.roll, -65, 65))
        # Approach from above before the first sample.
        t0 = -0.045
        points = []
        states = []
        for target, (_, _, width, phase, ux, uy) in zip(tt, path):
            steps = max(1, math.ceil((target - t0) * 500))
            dt = (target - t0) / steps
            demand = m.pressure * (0.24 + 0.76 * width / m.width)
            for _ in range(steps):
                for k, lever in enumerate((0.021, 0.017, 0.016)):
                    tau = min(0.105, (0.018 + 0.018 * demand) * self.grip * (1.18 if k == 0 else 1))
                    compression = max(0, q[k] * lever)
                    f = max(0, 22000 * compression + 7 * lever * v[k])
                    acc = (tau - f * lever - 0.0018 * v[k]) / 1.4e-5
                    v[k] = clamp(v[k] + dt * acc, -7, 7)
                    q[k] = clamp(q[k] + dt * v[k], 0, 0.024)
                    forces[k] = 22000 * q[k] * lever
                capacity = self.friction * sum(forces)
                torque = clamp(0.087 * demand - 1.4 * wrist - 0.019 * rate, -0.19, 0.19)
                # Contact torque = 78 mm lever × brush/canvas spring force.
                rate = clamp(rate + dt * (torque - 2.32 * wrist) / 0.00019, -4.6, 4.6)
                wrist = clamp(wrist + rate * dt, 0, 0.052)
                load = 2.32 * wrist / 0.078
                slip = clamp(slip + dt * max(0, load - capacity) * 14, 0, 4)
                force = min(load, capacity)
                spin = clamp(spin + dt * (0.8 * (key - roll) - 0.044 * spin) / 0.00057, -5.2, 5.2)
                roll = clamp(roll + spin * dt, -1.14, 1.14)
            j = len(points)
            x, y = path[j, :2]
            gain = clamp(force / max(0.01, demand * 0.696), 0, 1.25)
            lag = 4 * (slip * 0.36 + rate * 0.067)
            lateral = 3.4 * math.sin(roll - key)
            points.append(
                (
                    float(x - ux * lag + uy * lateral),
                    float(y - uy * lag - ux * lateral),
                    float(max(0.24, width * (0.55 + 0.45 * math.sqrt(gain)))),
                )
            )
            states.append([float(phase), force, slip, roll, wrist, *forces])
            t0 = target
        actual = float(
            np.mean(
                [st[1] / (0.696 * (0.24 + 0.76 * float(s[2]) / m.width)) for st, s in zip(states, path)]
            )
        )
        motion = {
            "force": np.round(states, 6).tolist(),
            "travel": flight,
            "reset": regrip,
            "previous": self.tool,
        }
        solved = replace(
            m, path=points, pressure=clamp(actual, 0, 2), roll=math.degrees(roll), robot=motion
        )
        return solved, replace(
            self,
            tool=m.tool,
            color=ink,
            slip=slip,
            yaw=roll,
            end=(points[-1][0] - 500, 500 - points[-1][1], 0),
        )
