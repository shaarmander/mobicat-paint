"""Check actual hair motion, stage-level contact bounds and wet transport."""
import os
import struct
import subprocess as sp
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np
from practice.brushes import ROOT
from .comparison import measure,probe
from .audit import record
from .strokes import capture,score
from .test_tuft import number,run


def depths(x,radii,axis=(0,0,-1)):
    h=np.zeros((len(x),81),'<f4')
    h[:,:75]=x.reshape(len(x),-1)
    h[:,79:]=radii
    stream=struct.pack('<i3f',len(x),*axis)+h.tobytes()
    raw=sp.check_output([ROOT/'tuft-inspect'],input=stream)
    return np.frombuffer(raw,'<f4').reshape(len(x),24,4)[:,:,0]


class Coupling(unittest.TestCase):
    def test_load_and_recovery(self):
        _,_,free=probe(-1)
        np.testing.assert_array_equal(free[:,1:],0)
        _,old,baseline=probe(0)
        force,q,d=probe(1)
        self.assertAlmostEqual(float(force[90]),.18)
        self.assertGreater(d[90,-1],1.45*baseline[90,-1])
        self.assertGreater(d[90,-1]/d[90,0],.8)
        self.assertTrue(np.all(np.diff(d[90])<0))
        self.assertLess(np.max(abs(d[-1])),1.)
        lengths=np.linalg.norm(np.diff(q,axis=2),axis=-1)
        np.testing.assert_allclose(lengths,16/24,atol=2e-6)
        np.testing.assert_array_equal(q[:,:,:2],np.broadcast_to(q[0,:,:2],q[:,:,:2].shape))
        self.assertLess(np.diff(old[:,:,-1,0],axis=1).min()*250,100)
        self.assertGreater(np.diff(q[:,:,-1,0],axis=1).min()*250,124.7)
        np.testing.assert_array_equal(probe(1)[1],q)

    def test_tapered_segments(self):
        rods=np.zeros((3,25,3))
        rods[:,:,2]=np.arange(25)
        rods[:, :,0]=np.array([0,.44,1.1])[:,None]
        for axis in [(0,0,-1),(.8,.6,0),(2,4,9)]:
            v=depths(rods,.25,axis)
            np.testing.assert_allclose(v[:2],15.,atol=1e-4)
            np.testing.assert_array_equal(v[-1],0)
        v=depths(rods,[.25,.1])
        self.assertAlmostEqual(float(v.max()),15,places=4)
        self.assertEqual(v[:,6:].max(),0)

    def test_interior_and_broadphase(self):
        # Crossing midway along two skew links that are far apart in index.
        rods=np.zeros((201,25,3))
        rods[:,:,2]=np.arange(25)-12.5
        rods[:,:,0]=np.arange(len(rods))[:,None]*.9
        rods[1:-1,:,0]+=15
        rods[-1]=rods[0][:,::-1]
        rods[-1,:,1]=.3
        v=depths(rods,.25)
        self.assertAlmostEqual(float(v[0,12]),50,places=3)
        self.assertAlmostEqual(float(v[-1,12]),50,places=3)
        self.assertEqual(v[1:-1].max(),0)

    def test_matched_oil(self):
        with TemporaryDirectory() as tmp:
            for mode in ['previous','on']:
                path=Path(tmp)/(mode+'.scene')
                with patch.dict(os.environ,MOBICAT_COUPLING=mode,MOBICAT_AUDIT_CONTACTS='1'):
                    capture(score('point',tempo=3),path)
                m=measure(path)
                self.assertEqual(m['checks_per_stage'],186)
                self.assertEqual(m['root_overlaps'],0)
                self.assertEqual(m['vertical_reversals'],0)
                self.assertLess(m['mass_balance_error'],1e-5)
                self.assertGreater(m['deposited_uL'],0)
                if mode=='previous':
                    self.assertGreater(m['peak_after_oil_um'],20)
                else:
                    self.assertLess(m['peak_after_oil_um'],1.)
                    self.assertLess(m['peak_at_paint_um'],2.)
                    self.assertGreater(record(path)['shear_mm'],0)

    def test_substeps(self):
        for hz in (2000,4000):
            text=score('point').replace('oil_solver 1000',f'oil_solver {hz}')
            p=run(text,MOBICAT_COUPLING='on',MOBICAT_AUDIT_CONTACTS='1')
            self.assertEqual(p.returncode,0,p.stderr)
            self.assertEqual(number(p.stderr,'checks='),1+185*(hz//1000))
            self.assertLess(number(p.stderr,'settled_peak_um='),1.)
            self.assertLess(number(p.stderr,'paint_peak_um='),1.)
            self.assertLess(number(p.stderr,'relative mass error '),1e-5)
            self.assertGreater(number(p.stderr,'deposited_uL='),0)

    def test_switches(self):
        p=run(score('point'),MOBICAT_COUPLING='typo')
        self.assertNotEqual(p.returncode,0)
        self.assertIn('MOBICAT_COUPLING',p.stderr)
        p=run(score('point',cohesion=0),MOBICAT_COUPLING='on')
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertIn('shear_pairs=0 ',p.stderr)
        self.assertIn('COUPLED corrections=',p.stderr)


if __name__=='__main__':
    unittest.main()
