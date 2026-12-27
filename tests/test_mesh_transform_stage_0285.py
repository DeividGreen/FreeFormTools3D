import unittest
import numpy as np
from freeform_tools_mesh_transform_stage import TransformStage,neutral
from freeform_tools_mesh_edit_core import influence,transform
from freeform_tools_mesh_selection import MirrorIndex
from test_mesh_ffd_0271 import P,F
from freeform_tools_mesh_ffd import validate

class Stage(unittest.TestCase):
    def test_move_absolute(self):
        s=TransformStage(P,[1,5],0)
        np.testing.assert_allclose(s.preview([2,0,0])[s.ids],P[s.ids]+[2,0,0])
        np.testing.assert_allclose(s.preview([3,0,0])[s.ids],P[s.ids]+[3,0,0])
        np.testing.assert_array_equal(s.preview([0,0,0]),P)
    def test_modes_match_core(self):
        ids=[0,3,7];w=influence(P,ids,1.3)
        for mode,values in enumerate(([.1,-.2,.3],[20,35,-12],[1.2,.8,1.4])):
            s=TransformStage(P,ids,mode,w);np.testing.assert_allclose(s.preview(values),transform(P,ids,weights=w,**{('delta','angles','factors')[mode]:values}),atol=1e-12)
    def test_baseline_frozen(self):
        p=P.copy();s=TransformStage(p,[1],0);p[:]=0
        np.testing.assert_allclose(s.preview([0,1,0])[1],P[1]+[0,1,0]);np.testing.assert_array_equal(s.preview(neutral(0)),P)
    def test_new_stage_adds(self):
        s=TransformStage(P,[1],0);q=s.preview([2,0,0]);r=TransformStage(q,[1],0).preview([3,0,0]);np.testing.assert_allclose(r[1],P[1]+[5,0,0])
    def test_invalid_factors(self):
        s=TransformStage(P,[1],2)
        for v in ([0,1,1],[-1,1,1],[1,np.nan,1]):
            with self.assertRaises(ValueError):s.preview(v)
    def test_mirror_axes_modes_sides(self):
        for axis in range(3):
            m=MirrorIndex(P,axis,.5,1e-6);ids=list(range(len(P)));partners=m.nearest(ids)
            for side in (-1,1):
                for mode,vals in enumerate(([.1,.2,-.12],[15,-24,8],[1.2,.8,1.1])):
                    s=TransformStage(P,ids,mode,mirror=m,side=side);q=s.preview(vals);r=q.copy();r[:,axis]=1-r[:,axis]
                    np.testing.assert_allclose(q[partners],r,atol=1e-12)
    def test_mirror_translation_directions(self):
        m=MirrorIndex(P,0,.5,1e-6);s=TransformStage(P,[0,1],0,mirror=m,side=1);q=s.preview([.2,.3,0]);np.testing.assert_allclose(q[[0,1]],P[[0,1]]+[[-.2,.3,0],[.2,.3,0]])
    def test_mirror_local_scale_pivots(self):
        p=np.array([[-2,0,0],[-2,2,0],[2,0,0],[2,2,0]],float);m=MirrorIndex(p,0,0,1e-6);q=TransformStage(p,range(4),2,mirror=m).preview([1,2,1]);np.testing.assert_allclose(q,[[-2,-1,0],[-2,3,0],[2,-1,0],[2,3,0]])
    def test_center_plane(self):
        p=np.array([[-1,0,0],[1,0,0],[0,2,0]],float);m=MirrorIndex(p,0,0,.01)
        for mode,v in enumerate(([2,1,0],[0,0,30],[2,1.3,1])):
            q=TransformStage(p,[0,1,2],mode,mirror=m).preview(v);self.assertEqual(q[2,0],0)
    def test_missing_partner(self):
        m=MirrorIndex(P,0,.5,1e-6)
        with self.assertRaises(ValueError):TransformStage(P,[1],0,mirror=m)
    def test_approximate_pair_preserves_neutral(self):
        p=np.array([[-1,.01,0],[1,0,0]],float);m=MirrorIndex(p,0,0,.02);s=TransformStage(p,[0,1],0,mirror=m);np.testing.assert_array_equal(s.preview([0,0,0]),p);np.testing.assert_allclose(s.preview([.2,0,0]),[[-1.2,.01,0],[1.2,0,0]])
    def test_proportional_mirror(self):
        from freeform_tools_mesh_ffd import refine
        p,f=refine(P,F,.2);m=MirrorIndex(p,0,.5,1e-8);i=np.argmin(np.linalg.norm(p-[1,.5,.5],axis=1));ids=sorted(m.expand([i])[0]);w=influence(p,ids,.4);s=TransformStage(p,ids,0,w,m);q=s.preview([.12,0,0]);np.testing.assert_array_equal(q[w==0],p[w==0]);self.assertGreater(validate(q,f),1.)
        partners=m.nearest(range(len(p)));r=q.copy();r[:,0]=1-r[:,0];np.testing.assert_allclose(q[partners],r,atol=1e-12)

if __name__=='__main__':unittest.main()
