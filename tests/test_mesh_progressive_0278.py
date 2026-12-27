import unittest
from unittest.mock import patch
import numpy as np
from freeform_tools_mesh_ffd import MeshField
from freeform_tools_cage_math import lattice
from test_mesh_ffd_0271 import P,F
import test_mesh_recovery_0272 as recovery

class Progressive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        recovery.RecoveryTests.setUpClass();cls.a=recovery.RecoveryTests.adapter
    def test_two_successive_local_passes(self):
        a=self.a;field=MeshField(P,F,0);dims=(3,3,3);controls=lattice(field.bounds,dims);controls[-1]=(1,1,1.1)
        seen=[]
        def native(p,f,allow_exact=False,log=None):
            if p[:,2].max()>1.01:
                seen.append(len(f))
                if len(seen)<3:raise a.NativeMeshError(('Autointersecciones detectadas por FreeCAD.',),{'source_ids':[0],'native_ids':[0]})
            return 'OK',''
        with patch.object(a,'verified_native',side_effect=native):
            result=a.validate_with_recovery(field,dims,controls)
        self.assertEqual(len(seen),3);self.assertLess(seen[0],seen[1]);self.assertLess(seen[1],seen[2]);self.assertEqual(result[0],'OK')
        np.testing.assert_array_equal(field.faces,F)
    def test_retry_disabled(self):
        a=self.a;field=MeshField(P,F,0);dims=(3,3,3);controls=lattice(field.bounds,dims)
        with patch.object(a,'verified_native',side_effect=a.NativeMeshError(('Autointersecciones detectadas por FreeCAD.',),{'source_ids':[0]})),patch.object(a,'refine_facets') as split:
            with self.assertRaises(ValueError):a.validate_with_recovery(field,dims,controls,allow_retry=False)
        split.assert_not_called()

class BudgetPriority(unittest.TestCase):
    def test_partial_refinement_is_bounded_and_reported(self):
        from freeform_tools_mesh_adaptive import adaptive_field
        from freeform_tools_mesh_ffd import validate,MeshBudgetError
        field=MeshField(P,F,0);dims=(3,3,3);controls=lattice(field.bounds,dims);controls[14]=(.5,.5,1.4)
        with self.assertRaises(MeshBudgetError):adaptive_field(field,dims,controls,.0001,limit=20)
        m,e,n=adaptive_field(field,dims,controls,.0001,limit=20,best_effort=True)
        self.assertEqual(len(m.faces),20);self.assertGreater(e,.0001);self.assertAlmostEqual(validate(m.points,m.faces),1.)
        self.assertEqual(len(field.faces),12)
