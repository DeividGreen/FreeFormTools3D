"""Automatic policy tests; native FreeCAD operations use test doubles."""
import unittest
from unittest.mock import patch
import numpy as np
from freeform_tools_mesh_ffd import MeshField
from freeform_tools_cage_math import lattice
from freeform_tools_mesh_exact import audit_facets
from test_mesh_ffd_0271 import P,F
import test_mesh_recovery_0272 as recovery

class AutomaticTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        recovery.RecoveryTests.setUpClass();cls.a=recovery.RecoveryTests.adapter
    def setUp(self):
        self.field=MeshField(P,F,0);self.dims=(3,3,3);self.controls=lattice(self.field.bounds,self.dims);self.controls[-1]=(1,1,1.1)
    def test_auto_pass_does_not_spend_refinement_budget(self):
        with patch.object(self.a,'verified_native',return_value=('OK','')),patch('freeform_tools_mesh_adaptive.adaptive_field') as refine:
            r=self.a.validate_with_recovery(self.field,self.dims,self.controls,automatic=True,adaptive_tolerance=.001)
        refine.assert_not_called();self.assertIs(r[3],self.field)
    def test_auto_targets_confirmed_facets_first(self):
        a=self.a;calls=[]
        def native(p,f,*args):
            if p[:,2].max()>1.01 and len(f)==len(F):
                raise a.NativeMeshError(('Autointersecciones detectadas por FreeCAD.',),{'source_ids':[0,1,2,3],'repair_ids':[1,3]})
            return 'OK',''
        original=a.refine_facets
        def refine(p,f,ids):calls.append(list(ids));return original(p,f,ids)
        with patch.object(a,'verified_native',side_effect=native),patch.object(a,'refine_facets',side_effect=refine):
            r=a.validate_with_recovery(self.field,self.dims,self.controls,automatic=True,adaptive_tolerance=.001)
        self.assertEqual(calls,[[1,3]]);self.assertEqual(r[0],'OK')
    def test_auto_cad_angular_candidate(self):
        a=self.a
        def native(p,f,*args):
            if len(f)==len(F):raise a.NativeMeshError(('Autointersecciones detectadas por FreeCAD.',))
            return 'OK',''
        better=MeshField(P,F,.5)
        with patch.object(a,'verified_native',side_effect=native),patch.object(a,'is_mesh',return_value=False),patch.object(a,'source_arrays',return_value=(better.points,better.faces)) as source:
            r=a.validate_with_recovery(self.field,self.dims,self.controls,obj=object(),automatic=True)
        self.assertEqual(source.call_args.args[1:],(.02,.15));self.assertEqual(r[0],'OK')
    def test_multiple_pairs_including_unreported_partner(self):
        p=np.array([[0,0,0],[2,0,0],[0,2,0],[.5,.5,-1],[.5,.5,1],[1,.5,0],[.3,.3,-1],[.3,.3,1],[.3,1,0]],float)
        f=np.arange(9).reshape(3,3)
        result=audit_facets(p,f,[0],max_hits=8)
        self.assertEqual(result['status'],'intersection');self.assertTrue(result['complete']);self.assertEqual(set(result['intersections']),{(0,1),(0,2)})
    def test_budget_does_not_hide_confirmed_intersection(self):
        p=np.array([[0,0,0],[2,0,0],[0,2,0],[.5,.5,-1],[.5,.5,1],[1,.5,0],[.3,.3,-1],[.3,.3,1],[.3,1,0]],float)
        f=np.arange(9).reshape(3,3)
        r=audit_facets(p,f,[0],max_hits=8,max_pairs=1)
        self.assertEqual(r['status'],'intersection');self.assertFalse(r['complete'])
