import unittest
import numpy as np
from freeform_tools_mesh_geodesic import SurfaceGraph
from freeform_tools_mesh_edit_core import influence
from freeform_tools_mesh_transform_stage import TransformStage,mirror_weights
from freeform_tools_mesh_selection import MirrorIndex
from freeform_tools_mesh_elements import Elements
from test_mesh_ffd_0271 import P,F

class Geodesic(unittest.TestCase):
    def setUp(self):
        # U-fold: opposite sheets only 0.1 apart, connected at the far end.
        self.p=np.array([[0,0,0],[1,0,0],[2,0,0],[2,.1,0],[1,.1,0],[0,.1,0]],float)
        self.g=SurfaceGraph([[0,1],[1,2],[2,3],[3,4],[4,5]],6)
    def test_no_jump(self):
        w=self.g.influence(self.p,[0],1.5,'linear');self.assertAlmostEqual(w[1],1/3);self.assertEqual(w[5],0);self.assertGreater(influence(self.p,[0],1.5)[5],.9)
    def test_multisource(self):
        d=self.g.distances(self.p,[0,5],3);np.testing.assert_allclose(d,[0,1,2,2,1,0])
    def test_disconnected(self):
        g=SurfaceGraph([[0,1],[2,3]],4);p=self.p[:4];self.assertEqual(g.influence(p,[0],100)[2],0)
    def test_fallback_matches(self):
        for r in (.01,1.1,3,100):
            np.testing.assert_allclose(self.g.influence(self.p,[0,2],r,accelerated=False),self.g.influence(self.p,[0,2],r))
    def test_radius_and_zero_edges(self):
        p=self.p.copy();p[1]=p[0];np.testing.assert_allclose(self.g.distances(p,[0],3,False),self.g.distances(p,[0],3,True));self.assertEqual(self.g.influence(p,[0],0).sum(),1)
    def test_transform_outside_radius(self):
        w=self.g.influence(self.p,[0],1.5);q=TransformStage(self.p,[0],0,w).preview([0,0,.4]);np.testing.assert_array_equal(q[2:],self.p[2:]);self.assertAlmostEqual(q[0,2],.4)
    def test_new_stage_current_lengths(self):
        p=self.p.copy();p[1]=[1.9,0,0];self.assertEqual(self.g.influence(p,[0],1.5)[1],0)
    def test_edge_and_face_seeds(self):
        e=Elements(F,len(P));g=SurfaceGraph(e.edges,len(P))
        for mode in (1,2):
            ids=e.vertices(mode,[0,1]);w=g.influence(P,ids,1.4);np.testing.assert_array_equal(w[ids],1.)
    def test_duplicates_isolated(self):
        g=SurfaceGraph([[0,1],[1,0],[1,1]],3);self.assertEqual(len(g.src),2);self.assertEqual(g.influence(self.p[:3],[0],3)[2],0)

class PersistentMirror(unittest.TestCase):
    def test_repeated_approximate_pair(self):
        p=np.array([[-2,.01,0],[-2,1.01,0],[2,0,0],[2,1,0]],float);m=MirrorIndex(p.copy(),0,0,.02);ids=list(range(4))
        q=TransformStage(p,ids,2,mirror=m).preview([1,4,1])
        with self.assertRaises(ValueError):TransformStage(q,ids,0,mirror=MirrorIndex(q,0,0,.02))
        r=TransformStage(q,ids,0,mirror=m).preview([.3,.1,0]);np.testing.assert_allclose(r-q,[[-.3,.1,0],[-.3,.1,0],[.3,.1,0],[.3,.1,0]])
        t=TransformStage(r,ids,1,mirror=m).preview([0,0,15]);self.assertTrue(np.isfinite(t).all())
    def test_weights_match(self):
        p=np.array([[-2,0,0],[2,0,0],[-2,1,0],[2,1.01,0]],float);m=MirrorIndex(p,0,0,.02)
        np.testing.assert_allclose(mirror_weights([1,1,.4,.6],m),[1,1,.6,.6]);np.testing.assert_allclose(mirror_weights([1,1,0,.6],m),[1,1,.6,.6]);s=TransformStage(p,[0,1],0,[1,1,.4,.6],m);q=s.preview([.5,0,0]);np.testing.assert_allclose(q-p,[[-.5,0,0],[.5,0,0],[-.3,0,0],[.3,0,0]])
    def test_stable_side_labels_even_if_crossed(self):
        p=np.array([[-1,0,0],[1,0,0]],float);m=MirrorIndex(p.copy(),0,0,.01);q=TransformStage(p,[0,1],0,mirror=m).preview([-2,0,0]);r=TransformStage(q,[0,1],0,mirror=m).preview([2,0,0]);np.testing.assert_allclose(r,p)
    def test_new_selection_still_checked(self):
        p=np.array([[-1,0,0],[1,0,0],[1,1,0]],float);m=MirrorIndex(p.copy(),0,0,.01)
        with self.assertRaises(ValueError):TransformStage(p,[0,1,2],0,mirror=m)

if __name__=='__main__':unittest.main()
