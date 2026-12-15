"""Study alternatives, execute one, and export the observed studio session."""

import argparse
import json
import time
from pathlib import Path

import numpy as np
from PIL import Image

from .artist import luminance, palette_session
from .exhibit import PALETTES, Easel, citrus, night, rain
from .oil import Board
from .painter import Painter, train
from .sunbeam import Replay, height_map, webp


def compose(work):
    plans = []
    for i, (dx, dy) in enumerate([(0, 0), (-29, 33), (24, -31), (-21, -19)]):
        p = Easel(None, 56 + i, dx, dy, False)
        p.draft = []
        work(p)
        with Board(128) as b:
            for m in p.draft:
                b.mark(m)
            L = luminance(b.rgb)
            y, x = np.indices(L.shape) / 128.0
            gy, gx = np.gradient(L)
            mass = np.hypot(gy, gx)
            mass /= max(mass.sum(), 1e-8)
            balance = abs((mass * x).sum() - 0.49) + abs((mass * y).sum() - 0.48)
            rim = mass[(x < 0.055) | (x > 0.945) | (y < 0.055) | (y > 0.945)].sum()
            contrast = L.std() / 80.0
            plans.append(
                {"dx": dx, "dy": dy, "seed": 56 + i, "score": float(contrast - 0.65 * balance - 0.56 * rim)}
            )
    return sorted(plans, key=lambda p: -p["score"])


def run(dest, name, work, side, movie, solver, book):
    start = time.monotonic()
    folder = dest / name
    folder.mkdir(parents=True, exist_ok=True)
    choices = compose(work)
    print(name, choices, flush=True)
    plan = choices[0]
    palette = PALETTES[name].split()
    rec = Replay(movie) if movie else None
    slabs = []
    wipes = []
    im, _, pal = palette_session(
        lambda image: slabs.append(webp(image)), lambda image: wipes.append(webp(image))
    )
    with Board(side, solver=solver) as b:
        a = Painter(b, book, palette, rec)
        before = json.loads(json.dumps(book))
        p = Easel(a, plan["seed"], plan["dx"], plan["dy"])
        work(p)
        canvas = b.image()
        canvas.save(dest / (name + ".png"))
        ledger = a.supply.ledger(b)
        report = {
            "title": name,
            "side": side,
            "engine": solver,
            "elapsed": time.monotonic() - start,
            "plans": choices,
            "material": b.ledger(),
            "box": ledger,
            "choices": a.decisions,
            "max_force_N_slip_mm_pads_N": np.max(a.force, axis=0).tolist(),
            "experience_before": before,
            "experience_after": book,
        }
        assert abs(ledger["balance_ul"]) < 0.01 and np.isfinite(b.depth).all() and b.depth.min() >= 0
        (dest / (name + ".json")).write_text(json.dumps(report, indent=2, allow_nan=False))
        a.save(dest / "Notebook.json")
        print(name, round(report["elapsed"], 1), report["material"], len(a.decisions), flush=True)
        if rec:
            data = {
                "title": name,
                "wells": palette,
                "side": movie,
                "patches": rec.events,
                "cloth": wipes[0],
                "wipe": pal["wipe"],
                "slabs": slabs,
                "palette": webp(im),
                "steps": pal["steps"],
                "relief": webp(height_map(b.depth).resize((movie, movie)), 95),
                "finish": webp(canvas.resize((movie, movie), Image.Resampling.LANCZOS), 95),
            }
            (folder / "replay.json").write_text(json.dumps(data, separators=(",", ":")))
    return report


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("--side", type=int, default=1600)
    p.add_argument("--movie", type=int, default=960)
    p.add_argument("--solver", choices=["guide", "dense", "fine"], default="dense")
    p.add_argument("--only", choices=PALETTES)
    p.add_argument("--memory", type=Path)
    opt = p.parse_args()
    book = json.loads(opt.memory.read_text()) if opt.memory else train()
    for title, work in [("Nocturne", night), ("Citrus", citrus), ("After-Rain", rain)]:
        if not opt.only or title == opt.only:
            run(opt.folder, title, work, opt.side, opt.movie, opt.solver, book)
