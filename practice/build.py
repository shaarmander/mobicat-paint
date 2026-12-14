"""Build the Night Watch oil profile in isolation. Keep 3E.1 defaults intact."""
from pathlib import Path
import os
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]

if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        for src in [*ROOT.glob("*.h"), ROOT/"mobicat-paint.cpp"]:
            shutil.copy2(src, work)
        subprocess.run(["git","apply","--no-index",ROOT/"practice/portrait.patch"],cwd=tmp,check=True)
        subprocess.run([os.environ.get("CXX","g++"), "-O3", "-std=c++17", "-Wall", "-Wextra",
                        "-DCANVAS_3B","-DOIL_STATION","-I",ROOT, work/"mobicat-paint.cpp",
                        "-o",ROOT/"practice-paint"],cwd=tmp,check=True)
