# Painting with an agent

The agent chooses the subject, colors, gestures and when to look again. The SDK sends those decisions to the same CPU renderer as the local studio. It accepts no target image. A single Python process or local MCP connection owns one live canvas.

## Install

From this branch on Linux, install a C++17 compiler, Make, Python 3.11 or newer, venv and FFmpeg. The core renderer remains independent of the agent packages.

```sh
make
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-artist.txt
make test-artist
```

## Connect an MCP client

Adapt these absolute paths to your checkout. The output directory can be anywhere you choose. Use one server per artist.

```json
{
  "mcpServers": {
    "mobicat-paint": {
      "command": "/absolute/path/mobicat-paint/.venv/bin/python",
      "args": ["/absolute/path/mobicat-paint/artist_server.py"],
      "env": {"MOBICAT_STUDIO": "/absolute/path/my-paintings"}
    }
  }
}
```

The server uses the Python MCP SDK and stdio. No model key, hosted inference or web endpoint is needed. It serializes writes to the live renderer. Use a trusted local folder. Server operations can be computationally expensive, especially full replay, so allow a longer timeout for large paintings.

| Tool | Use |
|---|---|
| new_canvas | Choose size (128–2048), medium (oil, acrylic, gouache, watercolor), grip (normal, firm, loose, off). |
| paint | Apply 1–64 ordered actions. Validate the complete batch before changing the canvas. |
| observe | See a PNG. Optionally supply a board crop [left, top, right, bottom] and a pixel limit. |
| inspect_studio | Read elapsed time, held tool, inventory, wet load, stroke count and notes. |
| checkpoint | Write a new named JSON project, including the entire action history. |
| resume | Replay a named checkpoint. Use replace_current=true to discard an open canvas after saving. |
| export_png | Save a clean, full-resolution painting. |
| timelapse | Replay the session to a new MP4. Set speed between 0.25 and 32. Disable side_view for a square movie. |
| replay_3d | Export a brush-only HTML replay, or use interactive=false for an orbit movie. See [3D replay](SPATIAL.md). |

Call new_canvas, then pass this object to paint. Observe the result before deciding what to do next.

```json
{
  "actions": [
    {"op":"note","text":"A single blue curl. Save space for a warm reflection."},
    {"op":"tool","name":"tide","width":86,"head":"filbert","material":"nylon"},
    {"op":"dip","color":"14495a","second":"489687","fraction":0.25,"dose":2},
    {"op":"stroke","points":[[100,580,0],[300,370,0.8],[600,490,1],[880,320,0]],"turn":28,"ms":820}
  ]
}
```

## Paint with Python

```python
from artist import Studio, Note, Service

with Studio(900, 'oil', 'normal') as s:
    s.tool('tide', 86, 'filbert', 'nylon')
    s.dip('14495a', 2, second='489687', fraction=.25)
    s.stroke([(100,580,0), (300,370,.8), (600,490,1), (880,320,0)], turn=28, ms=820)
    print(s.inspect())
    s.observe((100,250,900,700), limit=480).save('detail.png')
    s.apply(Service(op='wipe', amount=.65), Note(text='Leave the upper edge alone.'))
    s.save('tide.json')

with Studio.load('tide.json') as s:
    s.dip('ffbd70')
    s.stroke([(220,640,0), (330,600,.57), (550,645,0)], technique='scumble')
    s.observe().save('tide.png')
    s.movie('tide.mp4', speed=1.5)
```

The same dictionaries used by MCP work in Python via `s.apply(*actions)`. A project is a versioned list of data, not executable code. For a handoff, move the JSON into the next server's output directory and call resume with its stem. Use a fresh name for each save. Names must start with a letter and contain at most 31 letters, digits, underscores or hyphens.

## Gesture vocabulary

The board is 1000 units square, with positive y downward. Each [x, y, pressure] triple specifies an intended unbent tip position and pressure (0–1). End at zero to lift. Use 2–80 points over 100–6000 ms. Segment durations follow path length with a minimum interval for stationary points. Tilt, clockwise yaw, roll and total turn are degrees. Omit yaw to follow the path. A dab can repeat coordinates with varying pressure.

- A **tool** starts empty. Repeat its exact specification to pick it up again. See [head and material combinations](TOOLKIT.md). The rack holds 32 tools.
- A **dip** loads a six-digit hex pigment. A second pigment and fraction use the existing three-band mixture. Wipe removes a wet fraction, stir mixes retained paint, rinse clears it.
- A **stroke** accepts pull, dab, glaze, feather or scumble. These affect pickup, flex, spread and transfer. Control the path, pressure and actual brush load separately. Technique names alone never generate additional marks.
- A **wait** advances simulated drying by 1–30000 ms. A **note** records an intention or critique without changing paint.

## What the movie measures

The 24 fps camera samples actual segment positions and contact counts during strokes. A projected handle, ferrule, hair shading and shadow illustrate that data. Between marks, XY and orientation follow the arm model. Lift height is an analytic arc and the hair relaxes to a rest shape. Direct grip skips arm travel. Pad tools show geometric proxies. The optional panel shows a brush-aligned view with compressed travel height. The last frames hold the clean canvas.

Time compression can skip brief gestures. Explicit drying waits are cut from playback. Paint service and tool changes are instantaneous. The engine does not simulate a visible hand, palette surface or dipping motion yet. The original CLI video mode remains a clean RGB stream. Use the SDK or MCP for animated brush movies.

Checkpoints store decisions and replay the physics to reconstruct canvas, rack, arm and elapsed time. Replay requires the same engine revision and resolution for reproducibility. Floating point behavior can vary across machines. The server does not save automatically on exit.
