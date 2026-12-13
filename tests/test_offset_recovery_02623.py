"""Regression of closed-shell offsets and native curve-on-surface recovery."""
import os, tempfile, unittest, zipfile
import numpy as np
from test_general_edit import Adapter, HAS, Model, shapes

if HAS:
    from OCP.BRep import BRep_Builder, BRep_Tool
    from OCP.BRepTools import BRepTools
    from OCP.BRepLib import BRepLib
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeSolid, BRepBuilderAPI_MakeFace
    from OCP.BRepOffsetAPI import BRepOffsetAPI_MakeThickSolid
    from OCP.BRepCheck import BRepCheck_Analyzer
    from OCP.BOPAlgo import BOPAlgo_ArgumentAnalyzer
    from OCP.Geom import Geom_SphericalSurface
    from OCP.gp import gp_Ax3, gp_Pnt, gp_Dir
    from OCP.TopoDS import TopoDS, TopoDS_Shape
    from OCP.TopAbs import TopAbs_SHELL

class DiagnosticAdapter(Adapter):
    def bop_error(self,s):
        a=BOPAlgo_ArgumentAnalyzer();a.SetShape1(s);a.SelfInterMode=True;a.ContinuityMode=True;a.CurveOnSurfaceMode=True;a.Perform()
        if a.HasErrors():return 'BOP internal error'
        return '\n'.join('Error in Face: '+str(x.GetCheckStatus()).split('.')[-1] for x in a.GetCheckResult()) if a.HasFaulty() else ''

@unittest.skipUnless(HAS,'OCP unavailable')
class OffsetRegression(unittest.TestCase):
    def edit_poles(self,s):
        c=DiagnosticAdapter();m=Model(c,s);self.assertEqual(len(m.pole_edges),2)
        target=m.points.copy();target[0,2]+=.2
        r,info=m.build(target);self.assertFalse(c.bop_error(r));self.assertTrue(BRepCheck_Analyzer(r).IsValid());self.assertEqual(len(c.faces(r)),5)
        self.assertEqual(len(c.nodes(r)),6);self.assertLessEqual(info['error'],m.tol)
    def test_synthetic_spherical_offset(self):
        import math
        surf=Geom_SphericalSurface(gp_Ax3(gp_Pnt(0,0,0),gp_Dir(0,0,1)),5.)
        face=BRepBuilderAPI_MakeFace(surf,0.,2*math.pi/3,-math.pi/2,-math.pi/6,1e-7).Face()
        op=BRepOffsetAPI_MakeThickSolid();op.MakeThickSolidBySimple(face,1.6);self.assertTrue(op.IsDone())
        shell=TopoDS.Shell_s(shapes(op.Shape(),TopAbs_SHELL)[0]);self.assertTrue(BRep_Tool.IsClosed_s(shell))
        s=BRepBuilderAPI_MakeSolid(shell).Solid();self.assertTrue(BRepLib.OrientClosedSolid_s(s));self.edit_poles(s)
    def load(self,env,member):
        path=os.environ.get(env)
        if not path:self.skipTest('External user fixture not distributed')
        with tempfile.TemporaryDirectory() as td:
            with zipfile.ZipFile(path) as z:p=z.extract(member,td)
            s=TopoDS_Shape();self.assertTrue(BRepTools.Read_s(s,p,BRep_Builder()));return s
    def test_user_closed_shell(self):
        shell=TopoDS.Shell_s(self.load('FFT3D_SPHERE_FIXTURE','Offset001.Shape.brp'));self.assertTrue(BRep_Tool.IsClosed_s(shell))
        s=BRepBuilderAPI_MakeSolid(shell).Solid();self.assertTrue(BRepLib.OrientClosedSolid_s(s));self.edit_poles(s)
    def test_user_mouse_invalid_pcurves(self):
        from freeform_tools_general_edit_core import curve_on_surface_only
        s=self.load('FFT3D_MOUSE_FIXTURE','Offset.Shape.brp');c=DiagnosticAdapter();self.assertTrue(curve_on_surface_only(c.bop_error(s)))
        m=Model(c,s);i=int(np.argmin(np.linalg.norm(m.points-[8.1050736,3.16363767,3.79801946],axis=1)));target=m.points.copy();target[i,2]+=2.1892
        r,info=m.build(target);self.assertIn('source_recovery_error',info);self.assertFalse(c.bop_error(r));self.assertEqual(len(c.faces(r)),6)
