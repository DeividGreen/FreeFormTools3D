import json, tempfile, os, unittest, types
from unittest.mock import patch
import numpy as np
from freeform_tools_mesh_ffd import MeshField
from freeform_tools_cage_math import lattice
from test_mesh_ffd_0271 import P,F
import test_mesh_recovery_0272 as recovery

class NewDiagnosticsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        recovery.RecoveryTests.setUpClass();cls.a=recovery.RecoveryTests.adapter
    def test_exact_disabled_is_explicit(self):
        a=self.a;err=a.NativeMeshError(('Autointersecciones detectadas por FreeCAD.',));log=[]
        with patch.object(a,'native_mesh',side_effect=err):
            with self.assertRaises(a.NativeMeshError):a.verified_native(P,F,False,log.append)
        self.assertIn('disabled',err.details['exact_reason'])
    def test_native_snapshot(self):
        a=self.a;field=MeshField(P,F,0);dims=(3,3,3);c=lattice(field.bounds,dims)
        m=types.SimpleNamespace(Topology=(P.tolist(),F.tolist()))
        err=a.NativeMeshError(('Autointersecciones detectadas por FreeCAD.',),{'native_ids':[0],'source_ids':[0]},m)
        with tempfile.TemporaryDirectory() as tmp:
            path=os.path.join(tmp,'mesh.npz')
            with patch.object(a,'native_mesh',side_effect=[None,err]):a.save_diagnostic(path,field,dims,c,True,False)
            with np.load(path,allow_pickle=False) as data:
                self.assertTrue(data['exact_enabled']);self.assertFalse(data['retry_enabled'])
                np.testing.assert_array_equal(data['deformed_native_faces'],F)
                self.assertEqual(json.loads(str(data['diagnostic']))['deformed']['exact_audit']['status'],'clear')
    def test_finer_cad_first(self):
        a=self.a;field=MeshField(P,F,0);better=MeshField(P,F,.5);dims=(3,3,3);c=lattice(field.bounds,dims)
        def native(p,f):
            if len(f)==len(F):raise a.NativeMeshError(('Autointersecciones detectadas por FreeCAD.',))
            return 'OK'
        obj=object()
        with patch.object(a,'native_mesh',side_effect=native),patch.object(a,'is_mesh',return_value=False),patch.object(a,'source_arrays',return_value=(better.points,better.faces)) as source:
            result=a.validate_with_recovery(field,dims,c,obj,.05)
        source.assert_called_once_with(obj,.02,.5)
        self.assertEqual(result[0],'OK')
