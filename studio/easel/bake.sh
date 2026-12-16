#!/usr/bin/env bash
set -eu
src="$(cd "$(dirname "$0")" && pwd)"
g++ -O3 -std=c++17 -ffast-math -march=native -fopenmp "$src/atlas.cpp" -o atlas
./atlas
python "$src/materials.py"
