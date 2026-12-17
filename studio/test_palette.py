"""Exercise the compiled mixing glass on the same C++ path the film uses."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import unittest
from PIL import Image

ROOT = Path(__file__).resolve().parent / "easel"

class PaletteTest(unittest.TestCase):
    def test_palette_transfer(self):
        with TemporaryDirectory() as tmp:
            exe = Path(tmp) / "test-palette"
            subprocess.run(["g++","-O2","-std=c++17",ROOT/"test_palette.cpp","-o",exe],check=True)
            subprocess.run([exe],check=True)

    def test_missing_shelf(self):
        from unittest.mock import patch
        from studio.easel import schedule
        with TemporaryDirectory() as tmp, patch.object(schedule,'ROOT',Path(tmp)):
            self.assertFalse(schedule.shelf_ready())
            for name in ('hero','detail'):
                (Path(tmp)/(name+'-shelf.png')).touch()
            self.assertTrue(schedule.shelf_ready())

    def test_clean_shelf_sizes(self):
        from studio.easel.schedule import shelf_ready
        if not shelf_ready():
            self.skipTest("Optional Cycles crops have not been generated")
        for name,height in (("hero",280),("detail",440)):
            with Image.open(ROOT / (name+"-shelf.png")) as plate:
                self.assertEqual(plate.size,(1080,height))
