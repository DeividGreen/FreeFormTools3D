"""Re-use a native spline shared by rectangular trimmed subfaces."""
import os,json,zipfile,tempfile,unittest
import numpy as np
from unittest.mock import patch
import test_simplify_surface as fixture
from test_simplify_surface import SimplifyCAD,HAS
from freeform_tools_reconstruct_core import reconstruct,selected,_mapping,_oriented_data
from freeform_tools_reconstruct_grid import lattice,shared_support_candidate

class Endpoints(unittest.TestCase):
    def test_segment_endpoint_rounding(self):
        class CAD:
            def bounds_uv(self,f):return 0.,1.,0.,1.
            def native_relief_data(self,f,b):return (([1.1e-12,.3,1-1e-11],[4,2,4],3),([0.,1.],[4,4],3),None)
        c=CAD();d=_oriented_data(c,None,_mapping(None,c,0));self.assertEqual(d[0][0],[0.,.3,1.]);self.assertEqual(d[0][1],[4,2,4])
    def test_real_domain_mismatch_rejected(self):
        class CAD:
            def bounds_uv(self,f):return 0.,1.,0.,1.
            def native_relief_data(self,f,b):return (([.001,1.],[4,4],3),([0.,1.],[4,4],3),None)
        c=CAD();self.assertIsNone(_oriented_data(c,None,_mapping(None,c,0)))

@unittest.skipUnless(HAS,'OCP unavailable')
class Shared(unittest.TestCase):
    def fixture(self):
        from OCP.BRepAdaptor import BRepAdaptor_Surface
        from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace
        from OCP.GeomAbs import GeomAbs_BSplineSurface
        c,s,name=fixture.Simplify().fixture(curved=True,elevate=True);fs=c.faces(s);i=int(name[4:])-1;f=fs[i];surf=BRepAdaptor_Surface(f).BSpline();a,b,d,e=c.bounds_uv(f);u=(a+b)/2;v=(d+e)/2
        parts=[]
        for box in [(a,u,d,v),(a,u,v,e),(u,b,d,v),(u,b,v,e)]:
            g=BRepBuilderAPI_MakeFace(surf,*box,1e-7).Face();g.Orientation(f.Orientation());parts.append(g)
        r=c.sew_organic(fs[:i]+fs[i+1:]+parts,1e-6)
        names=['Face%d'%(j+1) for j,g in enumerate(c.faces(r)) if BRepAdaptor_Surface(g).GetType()==GeomAbs_BSplineSurface]
        self.assertEqual(len(names),4);return c,r,names
    def test_shared_four(self):
        c,s,names=self.fixture();out,i=reconstruct(c,s,names,'organic',.02,3,.5,1e-6)
        self.assertIn('soporte B-spline común',i['method']);self.assertEqual(i['after'],6);self.assertLess(i['rim'],1e-6);self.assertFalse(c.bop_error(out))
    def test_nonidentical_rejected(self):
        c,s,names=self.fixture();fs,ids,edges,internal=selected(c,s,names);es=[edges[j] for j in internal];cells,nx,ny,crest=lattice(c,[fs[i] for i in ids],es,3,2,True,1e-6)
        actual=c.spline_support_signature;f=cells[0,0][0]
        with patch.object(c,'spline_support_signature',side_effect=lambda g:actual(g) if c.same(f,g) else ('different',)):
            self.assertIsNone(shared_support_candidate(c,cells,nx,ny,es,crest,.02,1e-6))
    def test_external_diagnostic(self):
        path=os.environ.get('FFT3D_RECON_SHARED_GRIP')
        if not path:self.skipTest('External diagnostic fixture not distributed')
        from OCP.BRep import BRep_Builder
        from OCP.BRepTools import BRepTools
        from OCP.TopoDS import TopoDS_Shape
        with zipfile.ZipFile(path) as z,tempfile.TemporaryDirectory() as td:
            s=TopoDS_Shape();self.assertTrue(BRepTools.Read_s(s,z.extract('solid.brep',td),BRep_Builder()));d=json.loads(z.read('case.json'))
        c=SimplifyCAD()
        for names in (d['selection'],d['selection'][:2]):
            out,i=reconstruct(c,s,names,'organic',.02,3,.5,1e-6)
            self.assertIn('soporte B-spline común',i['method']);self.assertEqual(i['after'],d['source_faces']-len(names)+1);self.assertLessEqual(i['rim'],1e-6);self.assertFalse(c.bop_error(out))
