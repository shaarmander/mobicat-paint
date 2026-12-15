"""Build both physical and reference variants without modifying old calibration inputs."""
import os,sys
from pathlib import Path
import shutil
import subprocess as sp
import tempfile
root=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as folder:
    for source in [*root.glob('*.h'),root/'mobicat-paint.cpp']:
        shutil.copy2(source,folder)
    for p in ['practice/portrait.patch','tuft/physical.patch']:
        sp.run(['git','apply','--no-index',root/p],cwd=folder,check=True)
    probe='--probe' in sys.argv
    if probe:shutil.copy2(root/'tuft/probe.cpp',folder)
    sp.run([os.getenv('CXX','g++'),'-O3','-std=c++17','-Wall','-Wextra','-fopenmp',
            '-DCANVAS_3B','-DOIL_STATION','-I',root,'probe.cpp' if probe else 'mobicat-paint.cpp','-ldl',
            '-o',root/('tuft-probe' if probe else 'tuft-paint')],cwd=folder,check=True)
