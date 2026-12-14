# Physical toolkit

In the studio, choose **Blank canvas**, enable **Capture stroke timing** and **Keep paint between strokes**, then select a head. Choose a hair material, wear and width for a brush. Knife, sponge and rag have fixed materials. The recipe keeps a separate paint inventory for each combination. Rags start clean. Select **Rinse** to clean a tool and **Dip** to load it. Legacy presets still adjust stroke settings independently of the physical head.

## Reproduce the studies

Run these commands from the repository root with Python 3, Make and a C++17 compiler.

```sh
make
python3 toolkit-study.py compare | ./mobicat-paint 1000 compare.ppm
python3 toolkit-study.py compare fan | ./mobicat-paint 1000 fan.ppm
python3 toolkit-study.py press round sable | ./mobicat-paint 1000 press.ppm trace > round.txt
python3 toolkit-study.py surfaces | ./mobicat-paint 1000 surfaces.ppm meter > tools.csv
python3 toolkit-cat.py > eight.paint
./mobicat-paint 1080 cat.ppm video oil cat.csv < eight.paint | \
  ffmpeg -f rawvideo -pix_fmt rgb24 -s 1080x1080 -r 24 -i - -c:v libx264 -pix_fmt yuv420p cat.mp4
```

The final command requires FFmpeg and a new CSV path. The movie is the raw cat time lapse. The presentation adds a separate camera, captions, time remapping and audio.

- **Compare** uses the same normalized gesture, nominal load, diameter and nylon material. Run one named shape at a time to center each on a fresh board as in the film. The combined score stacks the six marks. Automatic sample count and pressure-to-depth response vary by head.
- **Press** gives a brush 180 representative fibers and drives it down, across and up in 180 ms. The film uses flat hog, round sable and filbert mixed. The trace contains the coordinates of all nine nodes of each strand at every step. Column five of the frame header counts fibers with active canvas contacts. The handles and ferrules in the film are illustrations.
- **Surfaces** draws two knife marks, presses a sponge five times and pulls a fresh rag through wet paint. Meter output counts contact elements for these tools in the same columns used for fibers. A negative net paint value indicates pickup. Fiber trace and record modes require a brush.
- **Cat** keeps the original 637 authored paths. The script groups them into 59 passes based on painting task and adapts pressure, tilt and roll for fixed widths. Seven brushes and one cloth replace the 22 widths selected by the previous script. There are 58 changes after the initial selection, compared with 506 before. Cleaning, dipping and returning to the same tool do not count as changes. The table of passes is hand-authored. Neither script evaluates an image.

## Score syntax

```text
tool portrait 65 filbert mixed 0.15
dip 166284 1.5
gesture pull carry 100 65 600
at 0 130 500 0 0 15 0
at 45 450 475 .82 0 10 18
at 100 830 550 0 0 16 63
end
tool cloth 80 rag cotton
gesture lift carry 100 80 330
at 0 470 410 0 90 5 0
at 50 470 485 .78 90 5 0
at 100 470 560 0 90 5 0
end
```

Use `tool name width shape material [wear]` with a unique name per specification. Repeat the same definition to retrieve a tool with its inventory. The two-argument form keeps the original crowned head. All [brush service commands](MEMORY.md) work with the new tools.

| Component | Choices |
|---|---|
| Head | round, flat, bright, filbert, fan, rigger, mop, dagger, deerfoot, comb |
| Hair | hog, sable, squirrel, nylon, goat, mixed (hog and sable) |
| Initial wear | 0 to 1, default 0 |
| Other tools | knife steel, sponge foam, rag cotton |

## Model and limits

A head assigns root positions, free lengths and directions. Local bend resistance scales with relative modulus times the fourth power of the tapered diameter, with a lower bound for solver stability. Materials also affect curvature, liquid capacity, refill and transfer. Split tips use two deposition sites sharing a strand. Wear is an initial condition affecting lengths, curl, flagging and fan grouping. It does not accumulate during use.

The blade uses an edge with local spring compliance, angle-sensitive pickup and forward displacement. Its push follows the commanded yaw. Foam and cloth use sampled height fields with local pressure and finite wet storage. These tools share the canvas and volume audit. The blade has no plate mesh and the cloth has no yarn simulation. Named materials are illustrative relative settings without empirical calibration. This milestone retains the existing pigment, film and nearest-tip interaction models.

Use `make test` for the native regression suite and `bash test-ui.sh` for the simulated pointer test against the local studio server.
