import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from freeform_tools_math import view_plane, remove_node, insert_node

class EditTests(unittest.TestCase):
    def setUp(self): self.points=[(0,0,0),(10,0,0),(10,10,5),(20,10,5)]
    def test_top(self): self.assertEqual(view_plane((0,0,1),0),2)
    def test_bottom(self): self.assertEqual(view_plane((0,0,-1),0),2)
    def test_front(self): self.assertEqual(view_plane((0,-1,0),2),1)
    def test_rear(self): self.assertEqual(view_plane((0,1,0),2),1)
    def test_right(self): self.assertEqual(view_plane((1,0,0),2),0)
    def test_left(self): self.assertEqual(view_plane((-1,0,0),2),0)
    def test_oblique(self): self.assertEqual(view_plane((1,1,1),1),1)
    def test_zero(self): self.assertEqual(view_plane((0,0,0),0),0)
    def test_nearly_axis(self): self.assertEqual(view_plane((.001,0,-1),1),2)
    def test_remove_middle(self): self.assertEqual(remove_node(self.points,1),[self.points[i] for i in [0,2,3]])
    def test_remove_endpoint(self): self.assertEqual(remove_node(self.points,0),self.points[1:])
    def test_remove_minimum(self):
        with self.assertRaises(ValueError): remove_node(self.points[:2],1)
    def test_insert_midpoint(self): self.assertEqual(insert_node(self.points,1),self.points[:2]+[(10,5,2.5)]+self.points[2:])
    def test_insert_fraction(self): self.assertEqual(insert_node(self.points,1,.25)[2],(10,2.5,1.25))
    def test_insert_endpoint(self):
        with self.assertRaises(ValueError): insert_node(self.points,1,1)
    def test_no_mutation(self):
        old=list(self.points); insert_node(self.points,0); remove_node(self.points,1); self.assertEqual(old,self.points)
    def test_insert_duplicate(self):
        with self.assertRaises(ValueError): insert_node([(0,0,0),(10,0,0),(5,0,0)],0)
    def test_remove_invalid(self):
        with self.assertRaises(ValueError): remove_node(self.points,4)
    def test_insert_invalid(self):
        with self.assertRaises(ValueError): insert_node(self.points,3)
