"""Common CAD gate keeps true errors blocking, with legacy/open isolation."""
import unittest
from types import SimpleNamespace
from freeform_tools_organic_policy import operation_bop,solid_bop,store_warnings
from freeform_tools_curved_local_core import validated
from freeform_tools_prepare_core import normalize
from freeform_tools_diagnostics import with_source_diagnostic
from test_crease_bop_02959 import Shape,WARN,OTHER,CRITICAL
class Adapter:
    def basic(self,s):pass
    def solid_bop(self,s):return solid_bop(s)
    def bop_error(self,s):
        try:return str(s.check(True) or '')
        except ValueError as exc:return str(exc)
    def faces(self,s):return s.Faces
    def split_face(self,f):return [f]
    def has_c0_edges(self,s):return False
class Obj:
    def addProperty(self,*args):self.FFT3DGeometryWarnings=[];return self
    def setEditorMode(self,*a):pass
class Policy(unittest.TestCase):
    def test_native_gate(self):
        for state in (WARN,OTHER,'Error in Edge: BOPAlgo_TooSmallEdge','Error in Face: BOPAlgo GeomAbs_C0'):
            self.assertEqual(operation_bop(Adapter(),Shape(state)),[state])
        self.assertEqual(validated(Adapter(),Shape(WARN)),[WARN])
        for shape in (Shape(WARN+'\n'+CRITICAL),Shape('Error in Face: Unknown'),Shape(WARN,closed=False),Shape(WARN,valid=False),Shape(WARN,basic_report=['bad']),Shape(volume=0)):
            with self.assertRaises(ValueError):operation_bop(Adapter(),shape)
    def test_open_and_legacy_keep_contract(self):
        cad=Adapter();cad.allow_open=True
        with self.assertRaises(ValueError):operation_bop(cad,Shape(WARN))
        cad=SimpleNamespace(basic=lambda s:None,bop_error=lambda s:WARN)
        with self.assertRaises(ValueError):operation_bop(cad,Shape(WARN))
    def test_prepare_no_c0(self):
        s=Shape(WARN)
        q,i=normalize(Adapter(),s)
        self.assertIs(q,s);self.assertEqual(i['warnings'],[WARN]);self.assertTrue(i['no_change'])
        with self.assertRaises(ValueError):normalize(Adapter(),Shape(WARN+'\n'+CRITICAL))
    def test_diagnostics(self):
        def fail():raise ValueError('operation did not work')
        with self.assertRaisesRegex(ValueError,'válido con avisos'):with_source_diagnostic(Shape(WARN),fail)
        with self.assertRaisesRegex(ValueError,'ORIGINAL no supera'):with_source_diagnostic(Shape(CRITICAL),fail)
        with self.assertRaisesRegex(ValueError,'original supera BOP'):with_source_diagnostic(Shape(),fail)
    def test_saved_warnings(self):
        o=Obj();self.assertEqual(store_warnings(o,[WARN,WARN]),[WARN])
        self.assertEqual(store_warnings(o,[OTHER],merge=True),[WARN,OTHER])
        self.assertEqual(store_warnings(o,[]),[]);self.assertEqual(o.FFT3DGeometryWarnings,[])
if __name__=='__main__':unittest.main()
