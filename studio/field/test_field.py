import unittest
import numpy as np
from .prepare import cameras

class TestCamera(unittest.TestCase):
    def test_push_and_drift(self):
        a=np.array(list(cameras([(2,0,112,0),(0,0,7,-1),(0,8,200,-1),(0,9,315,-1)])))
        self.assertEqual(a.shape,(634,6))
        self.assertGreater(a[118,0],1.6*a[0,0])
        self.assertGreater(a[118,3],a[0,3])
        self.assertGreater(a[:,0].max(),a[-1,0])
        self.assertLess(np.abs(np.diff(a[:,0])).max(),.015)
        self.assertTrue(np.all(np.abs(a[:,4:])<=(a[:,3:4]-1)*[540,960]+1))
    def test_limit(self):
        for count in [0,1,2160]:
            with self.assertRaises(ValueError):
                list(cameras([(0,0,count,-1),(0,15,200,-1)]))
