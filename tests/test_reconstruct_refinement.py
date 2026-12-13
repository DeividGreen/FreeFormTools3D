"""Optional regression from user-exported geometry; no private BRep bundled."""
import json, os, tempfile, unittest, zipfile
from test_reconstruct import CAD,HAS
from freeform_tools_reconstruct_core import reconstruct, selected, _fit

@unittest.skipUnless(HAS,'OCP unavailable')
class Exported(unittest.TestCase):
    def load(self,env):
        from OCP.BRep import BRep_Builder
        from OCP.BRepTools import BRepTools
        from OCP.TopoDS import TopoDS_Shape
        path=os.environ.get(env)
        if not path:self.skipTest('External diagnostic fixture not distributed')
        with tempfile.TemporaryDirectory() as td,zipfile.ZipFile(path) as z:
            j=json.loads(z.read('case.json'));s=TopoDS_Shape()
            self.assertTrue(BRepTools.Read_s(s,z.extract('solid.brep',td),BRep_Builder()))
        return CAD(),s,j
    def test_new_organic_cube(self):
        c,s,j=self.load('FFT3D_RECON_ORGANIC_CUBE')
        out,i=reconstruct(c,s,j['selection'],j['mode'],j['interior_tolerance_mm'],j['crest_limit_deg'])
        self.assertEqual(i['after'],j['source_faces']-1)
        self.assertLessEqual(i['error'],j['interior_tolerance_mm'])
        self.assertLessEqual(i['rim'],j['rim_tolerance_mm'])
        self.assertLessEqual(i['crease_after'],.2)
        self.assertLessEqual(i['perimeter_angle'],.2)
        self.assertLessEqual(i['volume_check']['delta'],i['volume_check']['limit'])
        print('organic cube',i)
    def test_grip_fixed_boundary_still_rejected(self):
        c,s,j=self.load('FFT3D_RECON_GRIP_RIM')
        fs,ids,edges,internal=selected(c,s,j['selection'])
        with self.assertRaisesRegex(ValueError,'Reconstrucción insuficiente'):
            _fit(c,fs[ids[0]],fs[ids[1]],[edges[k] for k in internal],j['interior_tolerance_mm'],j['crest_limit_deg'])
