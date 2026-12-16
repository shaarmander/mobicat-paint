#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p work-comparison
cp -R session/. work-comparison/
cd work-comparison
export OPENBLAS_NUM_THREADS=1
make -C .. studio14
python baseline_setup.py
g++ -I../studio/reel15 -std=c++17 -O3 -fopenmp -march=native -ffast-math surface.cpp -o baseline
bash build.sh
SWATCH=old_ SOLVER=baseline python carry_test.py
SWATCH=new_ SOLVER=surface python carry_test.py
python swatches.py
python test_wet.py
