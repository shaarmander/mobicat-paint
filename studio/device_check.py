"""Check the CUDA path against the CPU on a real device. Fail if unavailable."""

import os
import time
from itertools import islice
from unittest.mock import patch

import numpy as np

from .arrange import score
from .oil import Board, Mark


def reference(backend):
    with patch.dict(os.environ, MOBICAT_BACKEND=backend):
        start = time.monotonic()
        with Board(512) as b, Board(64, span=100) as probe:
            mark = Mark([[14, 45, 21], [81, 51, 24]], "e37324")
            for m in islice(score(), 32):
                b.mark(m)
                probe.mark(mark, trial=True)
            q = b.mark(Mark([[180, 95, 36], [350, 388, 55]], "f5b122", other="d75234"))
            state = b.saved((0, 0, 512, 512))
            print(backend, time.monotonic() - start, b.ledger(), flush=True)
            return q.guides, state[:, :, 0:30:10], b.depth, b.rgb


def main():
    cpu = reference("cpu")
    gpu = reference("cuda")
    for name, x, y, eps in zip(("guides", "columns", "height", "color"), cpu, gpu, (1e-4, 0.05, 0.05, 1)):
        delta = np.max(np.abs(x.astype(float) - y))
        print(name, "max difference", delta)
        np.testing.assert_allclose(x, y, atol=eps, rtol=1e-5)
    print("Studio CPU / CUDA comparison passed")


if __name__ == "__main__":
    main()
