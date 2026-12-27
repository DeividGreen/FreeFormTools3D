import unittest
from unittest.mock import patch
from freeform_tools_mesh_ffd import MeshField, MeshBudgetError
from test_mesh_ffd_0271 import P,F
import test_mesh_recovery_0272 as recovery

class BudgetRecovery(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        recovery.RecoveryTests.setUpClass();cls.a=recovery.RecoveryTests.adapter
    def test_refinement_budget_can_retry_base_mesh(self):
        a=self.a;messages=[];base=MeshField(P,F,0)
        with patch.object(a,'source_arrays',return_value=(P,F)),patch.object(a,'MeshField',side_effect=[MeshBudgetError('budget'),base]) as build:
            r=a.recovery_cad_field(object(),.02,.5,.1,messages.append)
        self.assertIs(r,base);self.assertEqual(r.cad_angular,.5);self.assertEqual(r.max_edge,0)
        self.assertEqual(build.call_args_list[1].args[2],0.);self.assertTrue(messages)
    def test_other_errors_never_relax(self):
        a=self.a
        with patch.object(a,'source_arrays',return_value=(P,F)),patch.object(a,'MeshField',side_effect=ValueError('bad topology')) as build:
            with self.assertRaisesRegex(ValueError,'bad topology'):a.recovery_cad_field(object(),.02,.5,.1)
        self.assertEqual(build.call_count,1)
    def test_source_budget_not_relaxed(self):
        a=self.a
        with patch.object(a,'source_arrays',side_effect=MeshBudgetError('source too large')),patch.object(a,'MeshField') as build:
            with self.assertRaises(MeshBudgetError):a.recovery_cad_field(object(),.02,.5,.1)
        build.assert_not_called()
