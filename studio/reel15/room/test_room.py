import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image
from .prepare import prepare, ROOM


class RoomTests(unittest.TestCase):
    def test_plate_is_registered(self):
        with Image.open(ROOM/"atelier.png") as plate:
            self.assertEqual(plate.size,(1080,1920))
            rgb = np.asarray(plate.convert("RGB"), dtype=float)
        # Known canvas edges, in the calibrated overhead view.
        for a,b in ((rgb[955:965,38:48],rgb[955:965,62:72]),
                    (rgb[455:465,520:560],rgb[480:490,520:560]),
                    (rgb[1458:1468,520:560],rgb[1429:1439,520:560])):
            self.assertGreater(b.mean()-a.mean(),35)

    def test_cache_and_fallback(self):
        with tempfile.TemporaryDirectory() as folder:
            with patch.dict(os.environ, MOBICAT_ROOM='walnut'):
                prepare(folder)
                dst = Path(folder)/"room.bgra"
                packed = np.fromfile(dst,dtype="uint8").reshape(1920,1080,4)
                with Image.open(ROOM/"atelier.png") as im:
                    np.testing.assert_array_equal(packed[:,:,:3][:,:,::-1], np.asarray(im.convert('RGB')))
                self.assertEqual(packed[:,:,3].max(),0)
            with patch.dict(os.environ, MOBICAT_ROOM='legacy'):
                prepare(folder)
                self.assertFalse(dst.exists())
