import unittest
from unittest.mock import patch
import numpy as np
from freeform_tools_mesh_edit_core import influence,transform,front_facet
from freeform_tools_mesh_ffd import validate,refine
from freeform_tools_math import transform_nodes
from test_mesh_ffd_0271 import P,F

class DirectEdit(unittest.TestCase):
    def test_move_single(self):
        q=transform(P,[6],delta=(0,0,.2));np.testing.assert_array_equal(q[:6],P[:6]);np.testing.assert_array_equal(q[7],P[7]);np.testing.assert_allclose(q[6],P[6]+[0,0,.2]);self.assertGreater(validate(q,F),1)
    def test_all_translation(self):
        q=transform(P,range(8),delta=(3,-2,1));np.testing.assert_allclose(q,P+[3,-2,1]);self.assertAlmostEqual(validate(q,F),1)
    def test_proportional_matches_cad_math(self):
        for falloff in ('smooth','linear'):
            for args in ({'delta':(.1,.2,.3)},{'angles':(10,20,30)},{'factors':(1.2,.9,1.3)}):
                np.testing.assert_allclose(transform(P,[4,5],radius=1.5,falloff=falloff,**args),transform_nodes(P.tolist(),[4,5],radius=1.5,falloff=falloff,**args),atol=1e-12)
    def test_unchanged_outside(self):
        p,f=refine(P,F,.14);i=np.argmin(np.linalg.norm(p-[.5,.5,1.],axis=1));q=transform(p,[int(i)],radius=.4,delta=(0,0,.12));outside=np.linalg.norm(p-p[i],axis=1)>=.4;np.testing.assert_array_equal(q[outside],p[outside]);self.assertGreater(validate(q,f),1)
    def test_scale_and_rotate(self):
        q=transform(P,range(8),angles=(20,15,8),factors=(1.2,.9,1.1));self.assertAlmostEqual(validate(q,F),1.2*.9*1.1)
    def test_radius_zero(self):np.testing.assert_array_equal(influence(P,[1,5],0),[0,1,0,0,0,1,0,0])
    def test_fallback(self):
        rng=np.random.default_rng(42);p=rng.random((900,3));ids=list(range(0,900,23));w=influence(p,ids,.2)
        with patch.dict('sys.modules',{'scipy':None,'scipy.spatial':None}):np.testing.assert_allclose(influence(p,ids,.2),w,atol=1e-12)
    def test_cached_weights(self):
        w=influence(P,[0,1],1.2);np.testing.assert_array_equal(transform(P,[0,1],delta=(1,0,0),weights=w),transform(P,[0,1],delta=(1,0,0),radius=1.2))
    def test_invalid(self):
        for ids in ([],[-1],[8]):
            with self.assertRaises(ValueError):transform(P,ids)
        with self.assertRaises(ValueError):transform(P,[0],factors=(0,1,1))
        with self.assertRaises(ValueError):influence(P,[0],-1)
    def test_front_hit(self):
        i,q=front_facet(P,F,[.2,.3,2],[0,0,-1]);self.assertTrue(i in (2,3));np.testing.assert_allclose(q,[.2,.3,1])
        i,q=front_facet(P,F,[.2,.3,-1],[0,0,1]);self.assertTrue(i in (0,1));np.testing.assert_allclose(q,[.2,.3,0])
        self.assertIsNone(front_facet(P,F,[2,2,2],[0,0,-1]))
    def test_degenerate_rejected(self):
        q=transform(P,[0],delta=(1,0,0));self.assertRaises(ValueError,validate,q,F)
if __name__=='__main__':unittest.main()
