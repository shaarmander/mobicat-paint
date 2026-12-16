#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
SIZE=100 SAMPLES=52 VIEWS=hero,detail blender -b --factory-startup --python-exit-code 1 --python bar.py
