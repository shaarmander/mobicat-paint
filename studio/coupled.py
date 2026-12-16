"""Native moving-window oil solver. See MILESTONE13.md for units."""
import ctypes as ct
from dataclasses import dataclass

import numpy as np

from .oil import P, check, lib

# Native callback arrays are valid only during the callback. Saved movies
# should copy only the part of the field they need.
Hook = ct.CFUNCTYPE(None, ct.c_int, ct.c_float, P, P, P)
lib.moving.argtypes = [P] * 6 + [ct.c_float] * 3 + [ct.c_int, Hook, ct.c_int, ct.c_int, P]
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
    hair = np.zeros((n, 60), 'f')
    if m.reload:
        ratio = (roots[:, 0] / shape[0] + 1) * .5
        weights = roots[:, 3] * roots[:, 4]
        hair[:, 0] = m.load * (shape[0] * 2000) * 14000 / dx**2 * weights / weights.sum()
        hair[:, 1:10] = k + ratio[:, None] * (other - k)
    elif m.tool in board.brushes:
        old = board.brushes[m.tool]
        if len(old) != n:
            raise ValueError("Reload the blade when changing its width")
        end = 60 if board.continuation else 10
        hair[:, :end] = old[:, :end]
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
                                 array(fibres, n * 60).reshape(n, 60), active[:4].view("i"), active[4:])
            for view in (frame.cells, frame.fibres, frame.window, frame.pose):
                view.flags.writeable = False
            capture(frame)
        except BaseException as e:
            errors.append(e)

    active = np.zeros(1, "i")
    steps = lib.moving(board.ptr, cmd, path.ctypes.data, roots.ctypes.data, hair.ctypes.data, out.ctypes.data,
                       m.speed, board.compliance, board.step_fraction, samples, callback if samples else Hook(),
                       board.continuation, board.more, active.ctypes.data)
    board.active_bricks = int(active[0])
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
    if board.quality == 3:
        return start[:,:32], hair[:,:32], steps
    return start, hair, steps


def edge(width, pitch):
    """Finite volumes along the edge, sharing one rigid handle."""
    n = min(4096,max(4,int(np.ceil(width / pitch))))
    a = np.zeros((n,13), "f")
    half = width * .125
    a[:,0] = ((np.arange(n)+.5)/n*2-1)*half
    a[:,2:4] = half/n
    a[:,4] = 6
    return a, [half, half/n, 6]
