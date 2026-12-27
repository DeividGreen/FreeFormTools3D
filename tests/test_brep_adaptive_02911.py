"""Conforming red/green splits and oversampled constrained local atlas."""
import unittest
import numpy as np
from freeform_tools_brep_general import ProjectionTree, _geometry, check_edges, reverse_samples
from freeform_tools_brep_adaptive import refine_scaffold, AdaptiveFitter, adaptive_patches
from test_brep_general_0299 import torus, ocp_shape

class Adaptive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p,cls.f=torus(8,4)
        q,g=torus(96,48);cls.tree=ProjectionTree(q[g])

    def test_refine_preserves_closed_topology(self):
        for marked in ([0],[0,1],[0,2,5],range(len(self.f))):
            p,f=refine_scaffold(self.p,self.f,marked,self.tree)
            self.assertGreater(len(f),len(self.f))
            self.assertEqual(_geometry(p,f)[-1],0)

    def test_refine_not_global(self):
        p,f=refine_scaffold(self.p,self.f,[0],self.tree)
        self.assertEqual(len(f),len(self.f)+6)
        self.assertTrue(np.array_equal(p[:len(self.p)],self.p))

    def test_fit_and_cache(self):
        fitter=AdaptiveFitter(self.tree,.25)
        patches,bad,_=fitter.fit(self.p,self.f)
        self.assertFalse(bad)
        self.assertEqual(check_edges(patches),384)
        second,bad,_=fitter.fit(self.p,self.f)
        self.assertFalse(bad)
        for a,b in zip(patches,second):self.assertTrue(np.array_equal(a.net,b.net))
        self.assertLess(reverse_samples(patches,self.tree,.25).maximum,.25)
        try:from OCP.BRepCheck import BRepCheck_Analyzer
        except ImportError:return
        self.assertTrue(BRepCheck_Analyzer(ocp_shape(patches)).IsValid())

    def test_coarse_source_bad_charts_are_not_accepted(self):
        # Preserve the original failing geometry as a negative regression:
        # sampled normal reversals on a coarse faceted source are not cured
        # by permitting invalid charts or widening the requested tolerance.
        q,g=torus(32,16);tree=ProjectionTree(q[g])
        _,bad,_=AdaptiveFitter(tree,.25).fit(self.p,self.f)
        self.assertTrue(bad)
        with self.assertRaisesRegex(ValueError,'budget exhausted'):
            list(adaptive_patches(self.p,self.f,tree,.25,max_triangles=64))

    def test_budget_and_feedback(self):
        from unittest.mock import patch
        with patch.object(AdaptiveFitter,'fit',return_value=([],{0:2.},{0:'error'})):
            with self.assertRaisesRegex(ValueError,'budget exhausted'):
                list(adaptive_patches(self.p,self.f,self.tree,.1,max_triangles=64))
        feedback=[]
        with patch.object(AdaptiveFitter,'fit',return_value=([],{},{})):
            it=adaptive_patches(self.p,self.f,self.tree,.1,feedback=feedback)
            _,meta=next(it);self.assertEqual(meta['scaffold'],64)
            feedback.append(self.p[0]);_,meta=next(it)
            self.assertEqual(meta['scaffold'],70)
            it.close()

if __name__=='__main__':unittest.main()
