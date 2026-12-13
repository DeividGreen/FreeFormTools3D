"""Local volume check and optional reproduction of exported user cases."""
import os,json,tempfile,unittest,zipfile
import numpy as np
from test_reconstruct import CAD,HAS
from freeform_tools_reconstruct_volume import local_volume_delta
from freeform_tools_reconstruct_core import reconstruct

@unittest.skipUnless(HAS,'OCP unavailable')
class Kernel(unittest.TestCase):
    def test_local_flux_rejects_real_change(self):
        from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
        c=CAD();s=BRepPrimAPI_MakeBox(10,10,10).Shape();fs=c.faces(s);top=next(f for f in fs if c.bounds(f)[2]>9.99)
        outside=[f for f in fs if not c.same(f,top)]
        def patch(h):
            p=np.array([[[10*i/3,10*j/3,10+(h if i in (1,2) and j in (1,2) else 0)] for j in range(4)] for i in range(4)])
            return c.make_patch(top,p,[0,1],[4,4],[0,1],[4,4])
        a=patch(0.);b=patch(.1)
        r=c.sew(outside+[b]);self.assertFalse(c.bop_error(r))
        with self.assertRaisesRegex(ValueError,'volumen local excesiva'):
            local_volume_delta(c,[a],outside,c.faces(r),b,.01)
    def test_local_flux_accepts_identical(self):
        from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
        c=CAD();s=BRepPrimAPI_MakeBox(10,10,10).Shape();fs=c.faces(s);top=next(f for f in fs if c.bounds(f)[2]>9.99)
        p=np.array([[[10*i/3,10*j/3,10] for j in range(4)] for i in range(4)])
        a=c.make_patch(top,p,[0,1],[4,4],[0,1],[4,4]);outside=[f for f in fs if not c.same(f,top)]
        r=c.sew(outside+[a]);delta,unc=local_volume_delta(c,[a],outside,c.faces(r),a,.001)
        self.assertLess(delta+unc,1e-6)
    def _export_case(self,var):
        from OCP.BRep import BRep_Builder
        from OCP.BRepTools import BRepTools
        from OCP.TopoDS import TopoDS_Shape
        path=os.environ.get(var)
        if not path:self.skipTest('External diagnostic fixture not distributed')
        with tempfile.TemporaryDirectory() as td,zipfile.ZipFile(path) as z:
            d=json.loads(z.read('case.json'));s=TopoDS_Shape();self.assertTrue(BRepTools.Read_s(s,z.extract('solid.brep',td),BRep_Builder()))
            c=CAD();out,info=reconstruct(c,s,d['selection'],d['mode'],d['interior_tolerance_mm'],d['crest_limit_deg']);print('exported case',info)
            self.assertEqual(info['after'],d['source_faces']-1);self.assertLessEqual(info['rim'],d['rim_tolerance_mm']);self.assertLessEqual(info['error'],d['interior_tolerance_mm']);self.assertLessEqual(abs(c.adaptive_volume(out)-c.adaptive_volume(s)),info['volume_check']['limit'])
            return info
    def test_exported_grip(self):
        self.assertEqual(self._export_case('FFT3D_RECON_GRIP')['volume_check']['method'],'integración local por nudos')
    def test_exported_cube(self):
        self._export_case('FFT3D_RECON_CUBE')

class RimDirections(unittest.TestCase):
    def test_corner_direction(self):
        from freeform_tools_reconstruct_core import _rim_join_angles
        def at(u,v):return np.array([u,v,0. if u<=.5 else (u-.5)*.1])
        a,b=_rim_join_angles(at,.5)
        self.assertAlmostEqual(a,np.degrees(np.arctan(.1)),places=5);self.assertAlmostEqual(a,b,places=5)
