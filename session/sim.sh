set -e
export OMP_NUM_THREADS=7
python score.py
cat heroes
./surface 2>log
cat log
python resolve.py
python -c 'from studio.sketchbook import journal; journal(".")'
if [[ "${MOBICAT_MODE:-}" != studio ]]; then python select_shots.py; fi
python - <<'PY'
from PIL import Image
im=Image.open('native.ppm')
im.save('Amberlight-6K.jpg',quality=96,subsampling=0)
im.resize((1050,1050),Image.Resampling.LANCZOS).save('inspect.jpg',quality=96)
PY
