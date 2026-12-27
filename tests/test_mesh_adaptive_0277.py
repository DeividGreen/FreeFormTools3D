import unittest
import numpy as np
from freeform_tools_mesh_ffd import MeshField, MeshBudgetError, validate
from freeform_tools_mesh_adaptive import adaptive_field, deviation_marks
from freeform_tools_cage_math import lattice, offsets
from freeform_tools_math import transform_nodes
from test_mesh_ffd_0271 import P,F


class Adaptive(unittest.TestCase):
    def setUp(self):
        self.field=MeshField(P,F,0)
        self.dims=(3,3,3)
        self.controls=lattice(self.field.bounds,self.dims)

    def nonlinear(self):
        c=list(self.controls)
        c[14]=(.5,.5,1.4)
        return c

    def test_identity_no_refinement(self):
        m,e,n=adaptive_field(self.field,self.dims,self.controls,.001)
        self.assertIs(m,self.field);self.assertEqual(n,0);self.assertAlmostEqual(e,0)

    def test_affine_no_refinement(self):
        c=transform_nodes(self.controls,range(len(self.controls)),angles=(20,15,10),factors=(1.3,.7,1.1),delta=(2,3,4))
        m,e,n=adaptive_field(self.field,self.dims,c,.001)
        self.assertIs(m,self.field);self.assertLess(e,1e-12);self.assertEqual(n,0)

    def test_non_linear_conforming(self):
        m,e,n=adaptive_field(self.field,self.dims,self.nonlinear(),.005)
        self.assertGreater(len(m.faces),len(F));self.assertLessEqual(e,.005)
        self.assertGreater(n,0);self.assertAlmostEqual(validate(m.points,m.faces),1.)
        self.assertEqual(m.bounds,self.field.bounds)
        q,v,j=m.validated(self.dims,self.nonlinear());self.assertGreater(v,1);self.assertGreater(j,0)
        np.testing.assert_array_equal(self.field.points,P)
        np.testing.assert_allclose(q[:len(P)],self.field.deform(self.dims,self.nonlinear()))

    def test_tighter_increases_density(self):
        a,_,_=adaptive_field(self.field,self.dims,self.nonlinear(),.02)
        b,_,_=adaptive_field(self.field,self.dims,self.nonlinear(),.002)
        self.assertGreater(len(b.faces),len(a.faces))

    def test_budget_rejected_without_mutating(self):
        with self.assertRaises(MeshBudgetError):adaptive_field(self.field,self.dims,self.nonlinear(),.001,limit=12)
        self.assertEqual(len(self.field.faces),12)
        np.testing.assert_array_equal(self.field.points,P)

    def test_fold_rejected(self):
        with self.assertRaisesRegex(ValueError,'pliegues'):adaptive_field(self.field,self.dims,[(x,y,-z) for x,y,z in self.controls],.01)

    def test_pass_limit(self):
        with self.assertRaisesRegex(ValueError,'tolerancia'):adaptive_field(self.field,self.dims,self.nonlinear(),.001,max_passes=0)

    def test_metadata_preserved(self):
        self.field.cad_deflection=.02;self.field.cad_angular=.5
        m,_,_=adaptive_field(self.field,self.dims,self.nonlinear(),.005)
        self.assertEqual(m.cad_deflection,.02);self.assertEqual(m.cad_angular,.5);self.assertEqual(m.input_count,12)

    def test_invalid_tolerance(self):
        for t in (0,-1,float('nan')):
            with self.assertRaises(ValueError):adaptive_field(self.field,self.dims,self.controls,t)

class AdaptiveAdapter(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import test_mesh_recovery_0272 as recovery
        recovery.RecoveryTests.setUpClass();cls.adapter=recovery.RecoveryTests.adapter

    def test_adapter_refines_before_native_validation(self):
        from unittest.mock import patch
        field=MeshField(P,F,0);dims=(3,3,3);controls=lattice(field.bounds,dims);controls[14]=(.5,.5,1.4)
        with patch.object(self.adapter,'native_mesh',return_value='OK') as fn:
            result=self.adapter.validate_with_recovery(field,dims,controls,adaptive_tolerance=.005)
        self.assertGreater(len(result[3].faces),12)
        self.assertEqual(fn.call_count,1)
        self.assertEqual(len(fn.call_args.args[1]),len(result[3].faces))
        self.assertTrue(result[4])

    def test_native_rejection_is_not_bypassed(self):
        from unittest.mock import patch
        field=MeshField(P,F,0);dims=(3,3,3);controls=lattice(field.bounds,dims);controls[14]=(.5,.5,1.4)
        with patch.object(self.adapter,'native_mesh',side_effect=self.adapter.NativeMeshError(('Autointersecciones detectadas por FreeCAD.',))):
            with self.assertRaisesRegex(ValueError,'No se ha creado ninguna malla'):
                self.adapter.validate_with_recovery(field,dims,controls,allow_retry=False,adaptive_tolerance=.005)
        self.assertEqual(len(field.faces),12)

if __name__=='__main__':unittest.main()
