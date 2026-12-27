import unittest
import numpy as np
from freeform_tools_mesh_elements import Elements,nearest_edge
from freeform_tools_mesh_selection import MirrorIndex,Visibility,camera_coordinates,box_hits,brush_hits
from freeform_tools_mesh_edit_core import transform,influence
from freeform_tools_mesh_ffd import validate
from test_mesh_ffd_0271 import P,F

class MeshElements(unittest.TestCase):
    def setUp(self):self.e=Elements(F,len(P))
    def test_unique_edges(self):
        self.assertEqual(len(self.e.edges),18)
        np.testing.assert_array_equal(self.e.edges[self.e.face_edges],np.sort(F[:,[[0,1],[1,2],[2,0]]],axis=2))
    def test_vertices_deduplicated(self):
        np.testing.assert_array_equal(self.e.vertices(2,[2,3]),[4,5,6,7])
        ids=self.e.face_edges[2,:2];np.testing.assert_array_equal(self.e.vertices(1,ids),[4,5,6])
        np.testing.assert_array_equal(self.e.vertices(0,[3,1,1]),[1,3]);self.assertEqual(len(self.e.vertices(2,[])),0)
        with self.assertRaises(ValueError):self.e.vertices(2,[len(F)])
    def test_face_move(self):
        ids=self.e.vertices(2,[2,3]);q=transform(P,ids,delta=(0,0,.2));np.testing.assert_array_equal(q[:4],P[:4]);np.testing.assert_allclose(q[4:],P[4:]+[0,0,.2]);self.assertAlmostEqual(validate(q,F),1.2)
    def test_edge_move_once(self):
        ids=self.e.vertices(1,self.e.face_edges[2,:2]);q=transform(P,ids,delta=(0,0,.2));np.testing.assert_allclose(q[ids],P[ids]+[0,0,.2]);self.assertGreater(validate(q,F),1)
    def test_proportional_face(self):
        ids=self.e.vertices(2,[2]);w=influence(P,ids,1.3);q=transform(P,ids,weights=w,delta=(0,0,.1));np.testing.assert_allclose(q-P,np.column_stack((w*0,w*0,w*.1)));self.assertGreater(validate(q,F),1)
    def test_rotate_scale(self):
        ids=self.e.vertices(2,range(len(F)));q=transform(P,ids,angles=(12,15,20),factors=(1.1,1.2,.9));self.assertAlmostEqual(validate(q,F),1.1*1.2*.9)
    def test_centers(self):
        np.testing.assert_allclose(self.e.centers(P,2)[2],[2/3,1/3,1]);np.testing.assert_allclose(self.e.centers(P,1),P[self.e.edges].mean(axis=1));np.testing.assert_array_equal(self.e.centers(P,0),P)
    def test_click_nearest_edge(self):
        t=[[0,0],[10,0],[0,10]]
        self.assertEqual(nearest_edge(t,[5,.1]),0);self.assertEqual(nearest_edge(t,[4.9,5]),1);self.assertEqual(nearest_edge(t,[.1,5]),2)
    def test_mirror_edge_face(self):
        p=np.array([[-1,0,0],[-1,1,0],[-1,0,1],[1,0,0],[1,1,0],[1,0,1]],float);f=np.array([[0,1,2],[3,5,4]])
        e=Elements(f,len(p));m=MirrorIndex(p,0,0,.001);self.assertEqual(e.reflected(2,[0],m),({0,1},0));i=e.lookup(1)[(0,1)];j=e.lookup(1)[(3,4)];self.assertEqual(e.reflected(1,[i],m),({i,j},0));self.assertEqual(e.reflected(0,[0],m),({0,3},0))
    def test_mirror_missing_topology(self):
        e=self.e;m=MirrorIndex(P,0,.5,.001);out,miss=e.reflected(2,[2],m);self.assertEqual(out,{2});self.assertEqual(miss,1)
    def test_centers_visibility(self):
        for mode in (1,2):
            c=self.e.centers(P,mode);cp=camera_coordinates(np.vstack((P,c)),(0,0,-1),(0,1,0));v=Visibility(cp,F)
            ids=np.arange(len(c));visible=v.visible(ids+len(P))-len(P)
            self.assertTrue(np.all(c[visible,2]>.99));self.assertEqual(len(visible),5 if mode==1 else 2)
            np.testing.assert_array_equal(box_hits(cp[len(P):,:2],[-1,-1],[1,1]),ids)
            np.testing.assert_array_equal(brush_hits(cp[len(P):,:2],[[0,0]],2),ids)
    def test_centers_perspective(self):
        c=self.e.centers(P,2);cp=camera_coordinates(np.vstack((P,c)),(0,0,-1),(0,1,0),eye=(.5,.5,5));v=Visibility(cp,F,True);visible=v.visible(np.arange(len(F))+len(P))-len(P);np.testing.assert_array_equal(visible,[2,3])

if __name__=='__main__':unittest.main()
