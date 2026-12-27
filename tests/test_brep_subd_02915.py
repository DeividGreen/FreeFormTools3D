import unittest
from unittest.mock import patch
import numpy as np
from freeform_tools_brep_subd import (stencil_grids, poles_from_grids, feature_edges, Locator,
                                      inverse_fit, validate_samples, catmull_clark)
from freeform_tools_brep_general import check_edges, Patch, source_samples
from freeform_tools_brep_auto import reconstruct_auto
from freeform_tools_brep_cad import Result

V=np.array([[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]],float)*10
F=np.array([[3,2,1,0],[4,5,6,7],[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7]])
T=np.concatenate([F[:,[0,1,2]],F[:,[0,2,3]]])

class SubD(unittest.TestCase):
    def test_linear_stencils(self):
        A,G,C=stencil_grids(F,len(V)); p,f,c=V,F,set()
        for _ in range(3):p,f,c=catmull_clark(p,f,c)
        np.testing.assert_allclose(A@V,p,atol=1e-12);np.testing.assert_allclose(A.sum(1),1.)
    def test_shared_boundaries(self):
        A,G,C=stencil_grids(F,len(V));P,K,M=poles_from_grids((A@V)[G]); self.assertEqual(check_edges([Patch(tuple(c),p) for c,p in zip(C,P)]),48)
    def test_creased_cube(self):
        sharp=feature_edges(V,T);self.assertEqual(len(sharp),12)
        A,G,C=stencil_grids(F,len(V),crease=sharp);P,K,M=poles_from_grids((A@V)[G]);self.assertLess(validate_samples(P,K,M,Locator(V,T),1e-7).maximum,1e-10)
    def test_smooth_cube_rejected(self):
        A,G,C=stencil_grids(F,len(V));P,K,M=poles_from_grids((A@V)[G]);
        with self.assertRaises(ValueError):validate_samples(P,K,M,Locator(V,T),.01)
    def test_inverse_fit_improves(self):
        A,G,C=stencil_grids(F,len(V));l=Locator(V,T);s=source_samples(V,T);_,d=l.closest(A@V);x,info=inverse_fit(V,A,l,s);self.assertLessEqual(info['grid_to_mesh'],d.max()+1e-10)
    def test_dispatch_falls_back(self):
        r=Result('failed',None,np.full(len(T),-1,dtype=int)); calls=[]
        def sub(*a,**k):calls.append('subd');return r
        def general(*a,**k):calls.append(k['mode']);return r
        with patch('freeform_tools_brep_auto.analyze',return_value=object()),patch('freeform_tools_brep_auto.reconstruct',return_value=r),patch('freeform_tools_brep_subd.reconstruct_subd',side_effect=sub),patch('freeform_tools_brep_auto.reconstruct_general',side_effect=general):
            _,out,_=reconstruct_auto(V,T,.1)
        self.assertEqual(calls,['subd','adaptive','local']);self.assertIsNone(out.shape)
