import unittest
from unittest.mock import patch
import numpy as np
from freeform_tools_mesh_selection import box_hits,brush_hits,Visibility,MirrorIndex

class Selection(unittest.TestCase):
    def setUp(self):
        self.p=np.array([[0,0,1],[1,0,1],[1,1,1],[0,1,1],[0,0,2],[1,0,2],[1,1,2],[0,1,2]],float)
        self.f=np.array([[0,1,2],[0,2,3],[4,5,6],[4,6,7]])
    def test_rectangle_through(self):
        np.testing.assert_array_equal(box_hits(self.p[:,:2],[1,1],[0,0]),np.arange(8))
    def test_brush_continuity(self):
        p=np.array([[0,0],[5,0],[10,0],[5,1.1],[5,.9],[11,0]])
        np.testing.assert_array_equal(brush_hits(p,[[0,0],[10,0]],1),[0,1,2,4,5]);np.testing.assert_array_equal(brush_hits(p,[[5,0]],1),[1,4])
    def test_visible_front(self):
        v=Visibility(self.p,self.f);np.testing.assert_array_equal(v.visible(range(8)),range(4));np.testing.assert_array_equal(v.visible([1,5]),[1])
    def test_visible_back_after_camera_rotation(self):
        p=self.p.copy();p[:,2]=3-p[:,2];np.testing.assert_array_equal(Visibility(p,self.f).visible(range(8)),range(4,8))
    def test_occluder_without_selected_vertices(self):
        p=np.array([[-10,-10,1],[10,-10,1],[0,10,1],[0,0,2],[0,1,2],[1,0,2]])
        v=Visibility(p,[[0,1,2],[3,4,5]]);self.assertEqual(len(v.visible([3,4,5])),0)
    def test_perspective(self):
        p=np.array([[-1,-1,1],[1,-1,1],[0,1,2],[0,0,1.5],[0,0,1.1]])
        # At projected (0,0), perspective depth is 5/3? The ray crosses at z=1.5 exactly for this geometry? Use direct analytic plane z=1.5+y/2; at y=0 z=1.5.
        v=Visibility(p,[[0,1,2]],True);np.testing.assert_array_equal(v.visible([3,4]),[3,4]);p[3,2]=1.6;self.assertEqual(Visibility(p,[[0,1,2]],True).visible([3,4]).tolist(),[4])
    def test_camera_inside_rejected(self):
        p=self.p.copy();p[:,2]-=1;self.assertRaises(ValueError,Visibility,p,self.f,True)
    def test_mirror_offset(self):
        idx=MirrorIndex(self.p,0,.5,1e-6);self.assertEqual(idx.expand([0,2]),({0,1,2,3},0));self.assertEqual(idx.expand([]),(set(),0))
    def test_mirror_midplane_and_unmatched(self):
        p=np.array([[-1,0,0],[1,0,0],[0,3,0],[-1,2,0],[1,2.1,0]])
        idx=MirrorIndex(p,0,0,.01);self.assertEqual(idx.expand([0,2,3]),({0,1,2,3},1));self.assertEqual(MirrorIndex(p,0,0,.11).expand([3]),({3,4},0))
    def test_reciprocal_not_many_to_one(self):
        p=np.array([[-1,0,0],[-1,.1,0],[1,0,0]])
        self.assertEqual(MirrorIndex(p,0,0,.2).expand([1]),({1},1))
    def test_numpy_fallback(self):
        with patch.dict('sys.modules',{'scipy':None,'scipy.spatial':None}):self.assertEqual(MirrorIndex(self.p,0,.5,.01).expand([0,2]),({0,1,2,3},0))

if __name__=='__main__':unittest.main()
