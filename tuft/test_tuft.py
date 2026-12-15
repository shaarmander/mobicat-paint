"""Integration checks against the oil solver, plus the real spatial stream."""
import os,re,subprocess as sp,unittest
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
from practice.brushes import ROOT,RACK,Move
from .camera import section,shots,overlaps
from .strokes import score,capture
from .session import PhysicalEasel

def run(text,**env):
    return sp.run([ROOT/'tuft-paint','1000',os.devnull,'meter','oil'],input=text,
                  env={**os.environ,'MOBICAT_BACKEND':'cpu','OMP_NUM_THREADS':'3',**env},
                  text=True,capture_output=True,timeout=70)

def number(log,key):
    return float(re.search(r'\b'+key+r'([\d.e+\-]+)',log)[1])

class Tuft(unittest.TestCase):
    def test_rack(self):
        q='support tight 4\noil_solver 1000\nsurface3d\ntuft packed\n'
        for name,(d,h,m,n,w) in RACK.items():
            q+=f'fibers {n}\ntool {name} {d} {h} {m} {w}\n'
        p=run(q)
        self.assertEqual(p.returncode,0,p.stderr)
        counts=list(map(int,re.findall(r'PACK hairs=(\d+)',p.stderr)))
        self.assertEqual(len(counts),len(RACK))
        self.assertGreater(counts[2],4096)
        self.assertTrue(all(0<float(f)<.92 for f in re.findall(r' fill=(\S+)',p.stderr)))

    def test_packing(self):
        with TemporaryDirectory() as folder:
            for mode in ['old','new']:
                path=Path(folder)/('point-'+mode+'.scene')
                capture(score('point',mode=='new',tempo=2),path)
                roots=section(path)
                self.assertEqual(len(roots),5 if mode=='old' else 19)
                self.assertEqual(overlaps(roots),7 if mode=='old' else 0)
                if mode=='new':
                    self.assertGreater(np.std(roots[:,2]),.0001)
                    for p,h in shots(path):
                        if p[1]!=1:continue
                        self.assertTrue(np.all(h[:,80]<h[:,79]))
                        v=h[:,:75].reshape(-1,25,3)
                        self.assertLess(np.max(abs((v[:,0]-p[5:8])@p[8:11])),.0001)
                        self.assertTrue(np.isfinite(v).all())

    def test_wet_and_dry(self):
        for name,c in [('point',0),('point',.58),('dry',.58)]:
            p=run(score(name,cohesion=c))
            self.assertEqual(p.returncode,0,p.stderr)
            self.assertLess(number(p.stderr,'relative mass error '),.00001)
            self.assertEqual(number(p.stderr,'exchanged_uL=')>0,c>0 and name!='dry')
            self.assertEqual(number(p.stderr,'deposited_uL=')>0,name!='dry')

    def test_determinism(self):
        p,q=[run(score('blue'),OMP_NUM_THREADS=str(i)) for i in [1,4]]
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertEqual((p.stdout,p.stderr),(q.stdout,q.stderr))

    def test_errors(self):
        for text,env in [(score('point').replace('tuft packed','tuft packed .001 12'),{}),
                         (score('blue'),{'MOBICAT_BACKEND':'typo'}),
                         (score('point'),{'MOBICAT_BACKEND':'cuda','MOBICAT_CUBIN':'/missing.cubin'})]:
            p=run(text,**env)
            self.assertNotEqual(p.returncode,0)
            self.assertRegex(p.stderr,'diameter_mm|MOBICAT_BACKEND|CUDA')

    def test_agent(self):
        with TemporaryDirectory() as folder:
            with PhysicalEasel(Path(folder)/'check',side=48,backend='cpu') as easel:
                cmd=Move('tip',speed=95).gesture([(484,500),(516,500)],'af3b26')
                v=easel.look(cmd)
                self.assertEqual(easel.look().strokes,0)
                easel.apply(cmd)
                self.assertTrue(v.deposit>0)
                np.testing.assert_array_equal(easel.look().height,v.height)
            self.assertIn('TUFT backend=cpu',easel.log.read_text())
