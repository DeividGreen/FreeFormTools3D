import unittest
from unittest.mock import patch
import numpy as np
from freeform_tools_brep_scaffold import scaffolds, fingerprint, vtk_backend
from freeform_tools_brep_general import _geometry
from test_brep_general_0299 import torus

class ScaffoldTests(unittest.TestCase):
    def test_duplicates_and_recovery(self):
        p,f=torus(24,12); q,g=torus(8,4)
        seen=[]; failed=[]; calls=[]
        def native(n): calls.append(n); return p,f
        def ev(k,**fields): seen.append(k)
        with patch('freeform_tools_brep_scaffold.vtk_backend',return_value=lambda p,f,n:(q,g)):
            out=list(scaffolds(p,f,[32,64,128],native,_geometry,128,lambda s:None,failed.append,ev))
        self.assertEqual(len(out),1)
        self.assertEqual(out[0][3],'vtk')
        self.assertEqual(calls,[32,64])
        self.assertIn('scaffold_duplicate',seen)
        self.assertIn('scaffold_skipped',seen)
    def test_native_first(self):
        p,f=torus(24,12); q,g=torus(8,4)
        with patch('freeform_tools_brep_scaffold.vtk_backend') as b:
            out=list(scaffolds(p,f,[64],lambda n:(q,g),_geometry,128,lambda s:None,lambda s:None))
        b.assert_not_called(); self.assertEqual(out[0][3],'native')
    def test_missing_vtk(self):
        p,f=torus(24,12); errors=[]
        with patch('freeform_tools_brep_scaffold.vtk_backend',side_effect=ImportError('not installed')):
            out=list(scaffolds(p,f,[32,64,128],lambda n:(p,f),_geometry,128,lambda s:None,errors.append))
        self.assertFalse(out); self.assertTrue(any('unavailable' in x for x in errors))
    def test_vtk_topology(self):
        try: dec=vtk_backend()
        except ImportError: self.skipTest('optional VTK absent')
        p,f=torus(32,16); q,g=dec(p,f,256)
        self.assertLess(len(g),len(f)); self.assertEqual(_geometry(q,g)[-1],_geometry(p,f)[-1])
    def test_invalid_fallback_rejected(self):
        p,f=torus(24,12); q,g=torus(8,4)
        bad=g.copy(); bad[0]=bad[1]
        errors=[]
        with patch('freeform_tools_brep_scaffold.vtk_backend',return_value=lambda p,f,n:(q,bad if n==64 else g)):
            out=list(scaffolds(p,f,[64,128],lambda n:(p,f),_geometry,128,lambda s:None,errors.append))
        self.assertEqual(len(out),1)
        self.assertTrue(any('vtk scaffold target 64' in x for x in errors))
        self.assertEqual(out[0][3],'vtk')
    def test_cancel(self):
        from freeform_tools_brep_auto import StopReconstruction
        p,f=torus(24,12)
        def stop(s):raise StopReconstruction('cancelled')
        with self.assertRaises(StopReconstruction):
            list(scaffolds(p,f,[64],lambda n:(p,f),_geometry,128,stop,lambda s:None))

if __name__=='__main__':unittest.main()
