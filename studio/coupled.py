"""Native moving-window oil solver. See MILESTONE13.md for units."""
import ctypes as ct
from dataclasses import dataclass

import numpy as np

from .oil import P, check, lib

# Native callback arrays are valid only during the callback. Saved movies
# should copy only the part of the field they need.
Hook = ct.CFUNCTYPE(None, ct.c_int, ct.c_float, P, P, P)
lib.moving.argtypes = [P] * 6 + [ct.c_float] * 3 + [ct.c_int, Hook]
lib.moving.restype = ct.c_int


@dataclass
class ContactFrame:
    index: int
    phase: float
    cells: np.ndarray
    fibres: np.ndarray
    window: np.ndarray
    pose: np.ndarray


def advance(board, m, cmd, path, roots, shape, out, guides, k, other, trial, samples, capture):
    dx = board.pitch * 250
    n = len(roots)
    if not n:
        raise ValueError("Use a bristled tool for coupled oil")
    if not (0 < board.step_fraction <= 1 and 0 <= board.compliance <= 4):
        raise ValueError("Invalid step or compliance")
    if not 0 <= samples <= 1000000 or (samples and capture is None):
        raise ValueError("Supply a capture function for live samples")
    # Fresh charge scales with the area of the ferrule and immersion depth,
    # independent of the path ahead. A reused brush retains every K/S vector.
    hair = np.zeros((n, 32), 'f')
    if m.reload:
        ratio = (roots[:, 0] / shape[0] + 1) * .5
        weights = roots[:, 3] * roots[:, 4]
        hair[:, 0] = m.load * (shape[0] * 2000) * 14000 / dx**2 * weights / weights.sum()
        hair[:, 1:10] = k + ratio[:, None] * (other - k)
    elif m.tool in board.brushes:
        hair[:, :10] = board.brushes[m.tool][:, :10]
    start = hair.copy()
    errors = []

    def array(address, size):
        return np.ctypeslib.as_array((ct.c_float * size).from_address(address))

    @Hook
    def callback(index, phase, grid, fibres, step):
        if errors:
            return
        try:
            active = array(step, 16)
            frame = ContactFrame(index, phase, array(grid, board.side**2 * 44).reshape(board.side, board.side, 44),
                                 array(fibres, n * 32).reshape(n, 32), active[:4].view("i"), active[4:])
            for view in (frame.cells, frame.fibres, frame.window, frame.pose):
                view.flags.writeable = False
            capture(frame)
        except BaseException as e:
            errors.append(e)

    steps = lib.moving(board.ptr, cmd, path.ctypes.data, roots.ctypes.data, hair.ctypes.data, out.ctypes.data,
                       m.speed, board.compliance, board.step_fraction, samples, callback if samples else Hook())
    if steps < 0:
        check(steps)
    if errors:
        raise errors[0]
    # These guides are used for legacy replay output only. Contact uses the
    # full set of roots and does not consult the guide array.
    guides.fill(0)
    guides[:, :, 0] = (np.arange(64) + 0.5) / 32 - 1
    guides[:, :, 1] = m.pressure
    if not trial:
        board.brushes[m.tool] = hair.copy()
    return start, hair, steps
