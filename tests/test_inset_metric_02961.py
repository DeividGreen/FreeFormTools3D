import math,unittest
import numpy as np
from freeform_tools_curved_local_core import metric_cells,cells
class Surface:
    def __init__(self,taper=0):self.taper=taper
    def rectangular(self,f):return True
    def face_edges(self,f):return list(range(4))
    def bounds_uv(self,f):return (0,math.pi/2,0,20)
    def point(self,f,u,v):
        r=10+self.taper*v
        return (r*math.cos(u),r*math.sin(u),v)
class TestMetricInset(unittest.TestCase):
    def test_cylinder(self):
        ds,(lo,hi)=metric_cells(Surface(),None,1)
        self.assertEqual(len(ds),9)
        np.testing.assert_allclose(ds[4],(.1,math.pi/2-.1,1,19),atol=.00001)
        self.assertAlmostEqual(lo,1,places=5);self.assertAlmostEqual(hi,1,places=5)
        self.assertNotEqual(cells(Surface(),None,.7)[4],ds[4])
    def test_taper(self):
        ds,(lo,hi)=metric_cells(Surface(-.2),None,1)
        self.assertLess(lo,1);self.assertGreater(hi,1)
        self.assertLess(ds[4][0],ds[4][1]);self.assertLess(ds[4][2],ds[4][3])
    def test_excess(self):
        with self.assertRaises(ValueError):metric_cells(Surface(),None,15)
        with self.assertRaises(ValueError):metric_cells(Surface(),None,0)
