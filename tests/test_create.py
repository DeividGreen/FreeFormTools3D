import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from freeform_tools_math import plane_point, absolute_point, check_new_point

class CreateTests(unittest.TestCase):
    def test_xy(self): self.assertEqual(plane_point((1,2,10),(1,2,-10),2,3),(1,2,3))
    def test_xz(self): self.assertEqual(plane_point((4,10,7),(4,-10,7),1,2),(4,2,7))
    def test_yz(self): self.assertEqual(plane_point((10,4,7),(-10,4,7),0,-2),(-2,4,7))
    def test_oblique(self): self.assertEqual(plane_point((0,0,10),(20,10,-10),2,0),(10,5,0))
    def test_parallel(self): self.assertIsNone(plane_point((0,0,0),(5,5,0),2,2))
    def test_nearly_parallel(self): self.assertIsNone(plane_point((0,0,0),(100,0,.001),2,2))
    def test_snap(self): self.assertEqual(plane_point((2.3,-4.7,10),(2.3,-4.7,-10),2,.35,1),(2,-5,.35))
    def test_relative(self): self.assertEqual(absolute_point((5,0,8),(10,12,4),True),(15,12,12))
    def test_absolute(self): self.assertEqual(absolute_point((5,0,8),(10,12,4),False),(5,0,8))
    def test_first_relative(self): self.assertEqual(absolute_point((5,0,8),None,True),(5,0,8))
    def test_duplicate(self):
        with self.assertRaises(ValueError): check_new_point([(0,0,0),(1,2,3)],(0,0,0))
    def test_unique(self): self.assertEqual(check_new_point([(0,0,0)],(1,2,3)),(1,2,3))
    def test_out_of_range(self):
        with self.assertRaises(ValueError): absolute_point((1e8,0,0),(1,0,0),True)
if __name__=='__main__': unittest.main()
