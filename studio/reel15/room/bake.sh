#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python timber.py
SIZE=100 OUTPUT=atelier.png blender -b --factory-startup --python-exit-code 1 --python atelier.py
