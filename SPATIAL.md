# 3D replay

The camera follows an editable [artist project](ARTIST.md). It preserves the original board size while rendering views at a different resolution. No photograph, prepainted target, external model or graphics service is needed.

## Run

Install the Python dependencies in ARTIST.md, FFmpeg, Make and a C++17 compiler with OpenMP. The HTML viewer needs Pillow with WebP support. Build from the repository root.

```sh
make mobicat-paint view3d
make test-spatial
python3 spatial.py Night-Watch.json orbit.mp4
python3 spatial.py Night-Watch.json inspect.html
```

Supply your own saved JSON and unused output paths. Open the self-contained HTML in a WebGL browser. Drag to rotate, pinch or scroll to zoom, and double-tap to recenter. Pause and scrub to inspect one moment. Choose **Brush** to follow the tip, **Top** to look straight down, or **Orbit** to reset.

In Python, call `s.spatial('study.html')` or `s.spatial('study.mp4')` on a live Studio. MCP clients can call **replay_3d** with a fresh name. HTML is the default. Set interactive to false for MP4. Building larger projects can take several minutes and needs temporary disk space. The regular timelapse command and CLI remain available.

## Camera direction

The following settings reproduce the camera moves in the Night Watch study. The film's separate music and sound design are outside the exporter.

```python
from pathlib import Path
from artist import Project
from spatial import export

p = Project.model_validate_json(Path('Night-Watch.json').read_bytes())
export(p, 'study.mp4', speed=4.75, rates={
    15:.57, 38:.36, 123:.19, 124:.65, 172:.18, 173:.44,
    248:.19, 326:.27, 327:.6
}, closeups=[
    (15,15,418,29,57), (38,38,312,-22,53), (123,124,132,18,59),
    (172,173,149,-30,55), (248,248,124,14,58), (326,327,108,-12,61)
])
```

Rates multiply playback speed relative to the original movement and include the preceding lifted reach. The default limits gestures under 180 ms to 1.5×. Close-ups use the first and last stroke numbers, field width in board units, azimuth and inclination from overhead in degrees. The camera tracks a smoothed mean of the fiber tips. Output runs at 24 fps.

## What is physical

- The native solver records all nine positions per fiber, tip pigments and film load. The board is a sequence of changed rectangles including RGB, local paint height and wet film sampled when updated. Camera position has no effect on the paint.
- The film renderer projects real strand positions, builds the clamp and lacquered handle as depth-tested meshes and casts a filtered brush shadow. The board has thickness. A shallow height field and a lighting approximation give ridges highlights. The wood, metal and lighting are illustrative.
- The offline WebGL viewer trades detail for portability. It stores up to 80 representative strands per frame, a simpler shadow and compressed WebP canvas patches on a flat surface. It supports free orbit and silent scrubbing. It does not rerun the solver.
- Lifted travel uses the existing analytical height arc and relaxed strand shape. Tool changes and loading are instantaneous. Explicit drying waits advance the solver without adding idle video. Only fiber brushes are supported in this view. There is no simulated hand or palette.

The temporary MPC1 stream is an internal, little-endian renderer interchange. Keep the JSON as the editable source. Do not use untrusted binary captures as input.
