set -eu
python setup.py
g++ -I../studio/reel15 -std=c++17 -O3 -fopenmp -ffast-math -march=native surface.cpp -o surface
