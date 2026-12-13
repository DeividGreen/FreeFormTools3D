import sys
import math
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from freeform_tools_math import axis_parameter, segment_distance, chain_segments, arrow_rotation

class MathTests(unittest.TestCase):
    def test_x(self):
        self.assertAlmostEqual(axis_parameter((0,0,0),(1,0,0),(5,3,7),(5,3,-7)),5)
    def test_z(self):
        self.assertAlmostEqual(axis_parameter((3,4,10),(0,0,1),(3,-5,18),(3,5,18)),8)
    def test_oblique(self):
        self.assertAlmostEqual(axis_parameter((2,0,0),(1,0,0),(6,2,3),(10,4,6)),0)
    def test_parallel(self):
        self.assertIsNone(axis_parameter((0,0,0),(1,0,0),(1,1,1),(2,1,1)))
    def test_hit(self):
        self.assertEqual(segment_distance((5,3),(0,0),(10,0)),(3,0.5))
    def test_chain(self):
        a=(0,0,0); b=(1,0,0); c=(1,0,2); d=(5,2,0)
        chain=chain_segments([(c,b),(d,c),(a,b)])
        self.assertIn(chain,[[a,b,c,d],[d,c,b,a]])
    def test_branch(self):
        with self.assertRaises(ValueError):
            chain_segments([((0,0,0),(1,0,0)),((1,0,0),(2,0,0)),((1,0,0),(1,1,0))])
    def test_disconnected(self):
        with self.assertRaises(ValueError):
            chain_segments([((0,0,0),(1,0,0)),((5,0,0),(6,0,0))])
    def test_arrow_rotations(self):
        # Rodrigues rotation of the cone's native +Y direction.
        for i, expected in enumerate(((1,0,0),(0,1,0),(0,0,1))):
            with self.subTest(axis=i):
                (x,y,z), angle = arrow_rotation(i)
                self.assertAlmostEqual(x*x+y*y+z*z, 1.)
                c, s = math.cos(angle), math.sin(angle)
                result = (-z*s+x*y*(1-c), c+y*y*(1-c), x*s+z*y*(1-c))
                for a,b in zip(result,expected):
                    self.assertAlmostEqual(a,b)
if __name__=='__main__': unittest.main()
