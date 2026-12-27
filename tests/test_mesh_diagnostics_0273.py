import json
import os
import tempfile
import unittest
from unittest.mock import patch
import types
import numpy as np
from freeform_tools_mesh_ffd import MeshField, refine_facets, validate
from freeform_tools_cage_math import lattice
from test_mesh_ffd_0271 import P,F
import test_mesh_recovery_0272 as recovery

class DiagnosticsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        recovery.RecoveryTests.setUpClass();cls.adapter=recovery.RecoveryTests.adapter

    def test_local_refine_conforming(self):
        p,f=refine_facets(P,F,[0,3]);self.assertGreater(len(f),len(F));self.assertLess(len(f),len(F)*4)
        self.assertAlmostEqual(validate(p,f),1.)
        with self.assertRaises(ValueError):refine_facets(P,F,[0],limit=len(F))

    def test_native_mapping_reordered(self):
        a=self.adapter
        order=np.arange(len(P))[::-1];f=np.argsort(order)[F[::-1]]
        m=types.SimpleNamespace(Topology=(P[order].tolist(),f.tolist()),CountFacets=len(f),getSelfIntersections=lambda:((0,3),(3,2)))
        info=a.intersection_details(m,P,F)
        self.assertEqual(info['native_ids'],[0,2,3]);self.assertEqual(info['source_ids'],[8,9,11])

    def test_local_retry(self):
        a=self.adapter;m=MeshField(P,F,0);d=(3,3,3);c=lattice(m.bounds,d);c[-1]=(1,1,1.1)
        def native(p,f):
            if len(f)==len(F) and p[:,2].max()>1.01:
                raise a.NativeMeshError(('Autointersecciones detectadas por FreeCAD.',),{'native_ids':[0], 'source_ids':[0]})
            return 'OK'
        log=[]
        with patch.object(a,'native_mesh',side_effect=native):r=a.validate_with_recovery(m,d,c,log=log.append)
        self.assertEqual(r[0],'OK');self.assertEqual(r[3].bounds,m.bounds)
        self.assertTrue(any('local' in l for l in log));self.assertTrue(any('Intersection region' in l for l in log))

    def test_alternate_not_invoked_automatically(self):
        a=self.adapter;m=MeshField(P,F,0);d=(3,3,3);c=lattice(m.bounds,d);c[-1]=(1,1,1.1)
        q,g=refine_facets(P,F,[0])
        def native(p,f):
            if len(f)==len(F):raise a.NativeMeshError(('Autointersecciones detectadas por FreeCAD.',))
            return 'OK'
        with patch.object(a,'native_mesh',side_effect=native),patch.object(a,'is_mesh',return_value=False),patch.object(a,'source_arrays',return_value=(P,F)),patch.object(a,'alternate_arrays',return_value=(q,g)) as alt:
            with self.assertRaises(ValueError):a.validate_with_recovery(m,d,c,obj=object())
        alt.assert_not_called()

    def test_diagnostic_file(self):
        a=self.adapter;m=MeshField(P,F,0);d=(3,3,3);c=lattice(m.bounds,d);c[-1]=(1,1,1.1)
        with tempfile.TemporaryDirectory() as tmp:
            path=os.path.join(tmp,'mesh.npz')
            with patch.object(a,'native_mesh',side_effect=[None,a.NativeMeshError(('Autointersecciones detectadas por FreeCAD.',),{'native_ids':[1,2],'source_ids':[1,2]})]):a.save_diagnostic(path,m,d,c)
            with np.load(path,allow_pickle=False) as z:
                np.testing.assert_array_equal(z['faces'],m.faces);np.testing.assert_allclose(z['deformed'],m.deform(d,c));self.assertEqual(json.loads(str(z['diagnostic']))['deformed']['source_ids'],[1,2])

if __name__=='__main__':unittest.main()
