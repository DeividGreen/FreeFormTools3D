import unittest
from unittest.mock import patch
import types
import numpy as np
from freeform_tools_mesh_exact import improper_contact,audit_facets
from freeform_tools_mesh_quality import improve_local
from freeform_tools_mesh_ffd import validate
from test_mesh_ffd_0271 import P,F
import test_mesh_recovery_0272 as recovery

class ExactTests(unittest.TestCase):
    def test_cube_contacts(self):
        self.assertEqual(audit_facets(P,F,range(len(F)))['status'],'clear')
    def test_cross(self):
        p=np.array([[0,0,0],[2,0,0],[0,2,0],[.5,.5,-1],[.5,.5,1],[1,.5,0]])
        self.assertTrue(improper_contact(p,[0,1,2],[3,4,5]))
    def test_coplanar_overlap(self):
        p=np.array([[0,0,0],[2,0,0],[0,2,0],[.5,.5,0],[1,.5,0],[.5,1,0]])
        self.assertTrue(improper_contact(p,[0,1,2],[3,4,5]))
    def test_shared_edge_overlap(self):
        p=np.array([[0,0,0],[2,0,0],[0,2,0],[.5,.5,0]])
        self.assertTrue(improper_contact(p,[0,1,2],[1,0,3]))
    def test_shared_vertex_cross(self):
        p=np.array([[0,0,0],[2,0,0],[0,2,0],[1,1,-1],[1,1,1]])
        self.assertTrue(improper_contact(p,[0,1,2],[0,3,4]))
    def test_near_but_separate(self):
        p=np.array([[0,0,0],[2,0,0],[0,2,0],[0,0,1e-14],[2,0,1e-14],[0,2,1e-14]])
        self.assertFalse(improper_contact(p,[0,1,2],[3,4,5]))
    def test_exact_touch_nonadjacent(self):
        p=np.array([[0,0,0],[2,0,0],[0,2,0],[2,0,0],[3,0,0],[2,1,0]])
        self.assertTrue(improper_contact(p,[0,1,2],[3,4,5]))
    def test_budget(self):
        self.assertEqual(audit_facets(P,F,[0],max_pairs=0)['status'],'inconclusive')
    def test_bad_ids(self):
        self.assertEqual(audit_facets(P,F,[])['status'],'inconclusive')
    def test_no_unjustified_flip(self):
        f,n=improve_local(P,F,P,[0]);self.assertEqual(n,0);np.testing.assert_array_equal(f,F)
    def test_native_second_opinion(self):
        recovery.RecoveryTests.setUpClass();a=recovery.RecoveryTests.adapter
        m=types.SimpleNamespace(Topology=(P.tolist(),F.tolist()))
        error=a.NativeMeshError(('Autointersecciones detectadas por FreeCAD.',),{'native_ids':[0], 'source_ids':[0]},m)
        with patch.object(a,'native_mesh',side_effect=error):
            with self.assertRaises(a.NativeMeshError):a.verified_native(P,F,False)
            result,note=a.verified_native(P,F,True);self.assertIs(result,m);self.assertTrue(note)
    def test_other_native_failures_block(self):
        recovery.RecoveryTests.setUpClass();a=recovery.RecoveryTests.adapter
        m=types.SimpleNamespace(Topology=(P.tolist(),F.tolist()))
        error=a.NativeMeshError(('Autointersecciones detectadas por FreeCAD.','Malla no cerrada según FreeCAD.'),{'native_ids':[0], 'source_ids':[0]},m)
        with patch.object(a,'native_mesh',side_effect=error):
            with self.assertRaises(a.NativeMeshError):a.verified_native(P,F,True)
    def test_real_crossing_blocks_secondary(self):
        recovery.RecoveryTests.setUpClass();a=recovery.RecoveryTests.adapter
        p=np.vstack((P,P+[.3,.3,.3]));f=np.vstack((F,F+len(P)))
        m=types.SimpleNamespace(Topology=(p.tolist(),f.tolist()))
        error=a.NativeMeshError(('Autointersecciones detectadas por FreeCAD.',),{'native_ids':list(range(len(f))), 'source_ids':list(range(len(f)))},m)
        with patch.object(a,'native_mesh',side_effect=error):
            with self.assertRaises(a.NativeMeshError):a.verified_native(p,f,True)
    def test_incomplete_mapping_blocks(self):
        recovery.RecoveryTests.setUpClass();a=recovery.RecoveryTests.adapter
        m=types.SimpleNamespace(Topology=(P.tolist(),F.tolist()))
        error=a.NativeMeshError(('Autointersecciones detectadas por FreeCAD.',),{'native_ids':[0,1], 'source_ids':[0]},m)
        with patch.object(a,'native_mesh',side_effect=error):
            with self.assertRaises(a.NativeMeshError):a.verified_native(P,F,True)
if __name__=='__main__':unittest.main()
