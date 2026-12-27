import unittest
import numpy as np
from freeform_tools_mesh_selection import camera_coordinates,mirror_tolerance,Visibility,MirrorIndex,brush_hits,box_hits

class SelectionRegression(unittest.TestCase):
    def setUp(self):
        self.p=np.array([[-1,-1,-1],[1,-1,-1],[1,-1,1],[-1,-1,1],[-1,1,-1],[1,1,-1],[1,1,1],[-1,1,1]],float)
        self.f=np.array([[0,1,2],[0,2,3],[4,5,6],[4,6,7]])
    def test_ortho_signed_depth(self):
        cp=camera_coordinates(self.p,(0,1,0),(0,0,1))
        self.assertLess(cp[:,2].min(),0)
        self.assertGreater(cp[:,2].max(),0)
        v=Visibility(cp,self.f)
        np.testing.assert_array_equal(v.visible(range(8)),range(4))
    def test_ortho_reverse_view(self):
        cp=camera_coordinates(self.p,(0,-1,0),(0,0,1))
        np.testing.assert_array_equal(Visibility(cp,self.f).visible(range(8)),range(4,8))
    def test_ortho_relative_depth_translation(self):
        cp=camera_coordinates(self.p+np.array([2e5,-3e5,1e6]),(0,1,0),(0,0,1))
        np.testing.assert_array_equal(Visibility(cp,self.f).visible(range(8)),range(4))
    def test_perspective_optical_center(self):
        cp=camera_coordinates(self.p,(0,1,0),(0,0,1),eye=(0,-6,0))
        self.assertTrue(np.all(cp[:,2]>0))
        np.testing.assert_array_equal(Visibility(cp,self.f,True).visible(range(8)),range(4))
    def test_perspective_behind_eye_rejected(self):
        cp=camera_coordinates(self.p,(0,1,0),(0,0,1),eye=(0,0,0))
        with self.assertRaises(ValueError):Visibility(cp,self.f,True)
    def test_camera_basis_normalization(self):
        cp=camera_coordinates(self.p,(0,8,0),(0,1,3))
        np.testing.assert_allclose(cp,camera_coordinates(self.p,(0,1,0),(0,0,1)))
        with self.assertRaises(ValueError):camera_coordinates(self.p,(0,1,0),(0,2,0))
    def test_tessellation_relative_mirror_tolerance(self):
        p=np.array([[-1,0,0],[-1,1,0],[-1,0,1],[1,.02,0],[1,1,0],[1,0,1]])
        f=np.array([[0,1,2],[3,4,5]])
        old=np.linalg.norm(np.ptp(p,axis=0))*1e-4
        self.assertEqual(MirrorIndex(p,0,0,old).expand([0]),({0},1))
        self.assertEqual(MirrorIndex(p,0,0,mirror_tolerance(p,f)).expand([0]),({0,3},0))
    def test_brush_and_rectangle_use_same_visibility(self):
        cp=camera_coordinates(self.p,(0,1,0),(0,0,1));v=Visibility(cp,self.f)
        xy=cp[:,:2]
        a=brush_hits(xy,[[0,0]],2);b=box_hits(xy,[-1,-1],[1,1])
        np.testing.assert_array_equal(v.visible(a),range(4));np.testing.assert_array_equal(v.visible(b),range(4))
