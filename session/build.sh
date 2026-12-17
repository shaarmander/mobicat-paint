set -eu
python setup.py
# Compile extra gesture controls only when the planner requests them.
# Even a small difference can change a thresholded transfer decision.
flags=()
if [[ "${MOBICAT_CROSSFLOW:-0}" == 1 ]] || python - <<'PY'
from pathlib import Path
import json,sys
p=Path("plan.json")
sys.exit(0 if p.exists() and json.loads(p.read_text()).get("technique")=="modeled" else 1)
PY
then
    flags+=(-DMOBICAT_MODELING)
fi
if grep -q '"atelier": 18' plan.json 2>/dev/null;then flags+=(-DMOBICAT_ATELIER);fi
g++ -I../studio/reel15 -std=c++17 -O3 -fopenmp -ffast-math -march=native "${flags[@]}" surface.cpp -o surface
