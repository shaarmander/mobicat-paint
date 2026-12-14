"""Five-material replay with the measured pose, load and paint budget."""
from pathlib import Path
import runpy
import tempfile

import numpy as np
from canvas import capture, ROOT

study = runpy.run_path(str(ROOT/'material-study.py'))
audit = runpy.run_path(str(ROOT/'test-canvas.py'))['audit']
with tempfile.TemporaryDirectory() as folder:
    scene = Path(folder)/'five.scene'
    capture((ROOT/'Materials.paint').read_text(), scene, 'tight', 8)
    audit(scene)
    rows = study['measure'](scene)
    assert np.isfinite(rows).all()
    assert (np.diff(rows[:, [11, 13, 14]], axis=0) >= 0).all()
    assert np.all(rows[-1, 11:] > 0)
    assert rows[-1, 10] < .05
    bare, primer, oil, body, dry = study['summarize'](rows)
    assert bare > primer > oil and body > oil and dry > oil
    assert np.all(rows[60:340, 1] > 0)
    assert np.allclose(rows[60:340, 4], .73)
    assert np.all(rows[60:340, 2] == 84)
    print('Continuous mixed-surface stroke passed')
