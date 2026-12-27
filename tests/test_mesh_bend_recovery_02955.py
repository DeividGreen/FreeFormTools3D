"""Label fallback and controlled recovery tests."""
import sys,types,unittest
from unittest.mock import patch
import numpy as np
from test_mesh_bend_02954 import P,F
from freeform_tools_bend_core import BendField
from freeform_tools_mesh_axial import mesh_frame
from freeform_tools_mesh_bend_core import deform_bend_mesh
from freeform_tools_mesh_bend_label import source_label
from freeform_tools_mesh_bend_recovery import verified_bend

class BrokenLabel:
    Name='ImportedMesh'
    @property
    def Label(self):raise RuntimeError('UTF8 conversion failure at PropertyString::getPyObject()')

class LabelTests(unittest.TestCase):
    def test_imported_label(self):
        self.assertEqual(source_label(BrokenLabel()),'ImportedMesh')
        self.assertEqual(source_label(types.SimpleNamespace(Label='Empuñadura — edición',Name='Mesh')),'Empuñadura — edición')
        self.assertEqual(source_label(types.SimpleNamespace(Label='broken\udcff',Name='Mesh')),'Mesh')
    def test_unrelated_error(self):
        class Obj:
            @property
            def Label(self):raise RuntimeError('other error')
        with self.assertRaises(RuntimeError):source_label(Obj())

class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.field=BendField(*mesh_frame(P,2),35,[1,0,0])
        self.tol=.06
        self.q,self.f,self.info,self.p=deform_bend_mesh(P,F,self.field,self.tol,return_reference=True)
        self.calls=[]
    def module(self,fail_always=False,other=False):
        mod=types.ModuleType('freeform_tools_mesh_cad')
        class NativeMeshError(ValueError):
            def __init__(self):
                self.failures=('Other defect',) if other else ('Autointersecciones detectadas por FreeCAD.',)
                self.details={'source_ids':[0,1]};super().__init__('simulated native contact')
        def verify(p,f,**kw):
            self.calls.append((p.copy(),f.copy()))
            if len(self.calls)==1 or (fail_always and len(self.calls)%2==1):raise NativeMeshError()
            return object(),''
        mod.NativeMeshError=NativeMeshError;mod.verified_native=verify;mod.report_intersections=lambda *a:None
        return mod
    def test_refine_reference_not_deformed(self):
        with patch.dict(sys.modules,{'freeform_tools_mesh_cad':self.module()}):
            _,_,info=verified_bend(P,F,self.field,self.tol)
        self.assertEqual(len(self.calls),3)
        p,f=self.calls[1];q,g=self.calls[2]
        self.assertGreater(len(f),len(self.f))
        np.testing.assert_array_equal(f,g);np.testing.assert_allclose(q,self.field(p))
        np.testing.assert_array_equal(p[:len(self.p)],self.p)
        self.assertEqual(info['contact_refinement_passes'],1)
    def test_persistent_contact_rejected(self):
        mod=self.module(True)
        with patch.dict(sys.modules,{'freeform_tools_mesh_cad':mod}):
            with self.assertRaises(mod.NativeMeshError):verified_bend(P,F,self.field,self.tol,max_retries=2)
        self.assertEqual(len(self.calls),5)
    def test_other_defect_not_retried(self):
        mod=self.module(other=True)
        with patch.dict(sys.modules,{'freeform_tools_mesh_cad':mod}):
            with self.assertRaises(mod.NativeMeshError):verified_bend(P,F,self.field,self.tol)
        self.assertEqual(len(self.calls),1)
if __name__=='__main__':unittest.main()
