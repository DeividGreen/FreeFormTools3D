import unittest
import numpy as np
from freeform_tools_snap import align_axis,nearest_screen
from freeform_tools_uv_planarity import solve,contour_error
from freeform_tools_general_edit_core import Model
from test_general_edit import Adapter,HAS

class Math(unittest.TestCase):
    def test_alignment_preserves_other_axes(self):
        self.assertEqual(align_axis((4,5,6),(2,3,4),(12,13,14),1),(4,15,6))
        self.assertEqual(nearest_screen((1,2,3),[(4,(2,2,4)),(7,(20,2,3))],lambda p:p[:2],3)[1],4)
        self.assertIsNone(nearest_screen((1,2,3),[(7,(20,2,3))],lambda p:p[:2],3))
    def test_planar_crossing(self):
        p=np.array([[0,0,0],[4,0,0],[4,4,0],[0,4,0]],float);rings=[(0,1,2,3)]
        self.assertIsNone(contour_error(p,rings));q=p.copy();q[0]=[5,3,0];self.assertIsNotNone(contour_error(q,rings))
        q=solve(p,rings,[0],[6,0,0]);self.assertIsNone(contour_error(q,rings));np.testing.assert_allclose(q[0],[6,0,0]);self.assertGreater(q[1,0],4)
        with self.assertRaises(ValueError):solve(p,rings,[0],[6,0,0],scope='neighbors')
    def test_snap_reference_locked_in_planar_solve(self):
        p=np.array([[0,0,0],[4,0,0],[4,4,0],[0,4,0]],float)
        q=solve(p,[(0,1,2,3)],[0],[1,0,0],locked=[2]);np.testing.assert_allclose(q[2],p[2]);np.testing.assert_allclose(q[0],[1,0,0])
    def test_collinear_segments(self):
        p=np.array([[0,0,0],[2,0,0],[4,0,0],[4,4,0],[0,4,0]],float)
        self.assertIsNone(contour_error(p,[tuple(range(5))]));p[1,0]=5;self.assertIsNotNone(contour_error(p,[tuple(range(5))]))

@unittest.skipUnless(HAS,'OCP unavailable')
class Kernel(unittest.TestCase):
    def test_trimmed_curved_quad(self):
        from OCP.Geom import Geom_CylindricalSurface
        from OCP.Geom2d import Geom2d_TrimmedCurve
        from OCP.GCE2d import GCE2d_MakeSegment
        from OCP.gp import gp_Ax3,gp_Pnt,gp_Dir,gp_Pnt2d
        from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace,BRepBuilderAPI_MakeWire,BRepBuilderAPI_MakeEdge
        from OCP.BRepLib import BRepLib
        from OCP.BRepCheck import BRepCheck_Analyzer
        class OpenAdapter(Adapter):
            def basic(self,s):
                if not BRepCheck_Analyzer(s).IsValid():raise ValueError('invalid shape')
            def sew(self,faces):return faces[0]
        surf=Geom_CylindricalSurface(gp_Ax3(gp_Pnt(0,0,0),gp_Dir(0,0,1)),12.)
        corners=[(.1,0.),(1.2,1.),(1.,10.),(.2,8.)];wire=BRepBuilderAPI_MakeWire()
        for a,b in zip(corners,corners[1:]+corners[:1]):
            c=GCE2d_MakeSegment(gp_Pnt2d(*a),gp_Pnt2d(*b)).Value();e=BRepBuilderAPI_MakeEdge(c,surf).Edge();wire.Add(e)
        f=BRepBuilderAPI_MakeFace(surf,wire.Wire(),True).Face();BRepLib.BuildCurves3d_s(f)
        cad=OpenAdapter();m=Model(cad,f);self.assertEqual(m.specs[0][0],'trim_quad');t=m.points.copy();t[0]+=[.2,.1,.3];r,info=m.build(t);self.assertFalse(cad.bop_error(r));self.assertEqual(len(cad.edges(r)),4);self.assertLessEqual(info['error'],m.tol)

    def test_filled_cylindrical_offset(self):
        from OCP.Geom import Geom_CylindricalSurface
        from OCP.gp import gp_Ax3,gp_Pnt,gp_Dir
        from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace
        from OCP.BRepOffsetAPI import BRepOffsetAPI_MakeThickSolid
        surf=Geom_CylindricalSurface(gp_Ax3(gp_Pnt(0,0,0),gp_Dir(0,0,1)),12.)
        f=BRepBuilderAPI_MakeFace(surf,.2,1.1,0.,10.,1e-7).Face();op=BRepOffsetAPI_MakeThickSolid();op.MakeThickSolidBySimple(f,1.);self.assertTrue(op.IsDone());shape=op.Shape()
        cad=Adapter();m=Model(cad,shape);t=m.points.copy();t[0]+=[.1,.05,.1];r,info=m.build(t);self.assertFalse(cad.bop_error(r));self.assertEqual(len(cad.faces(r)),6)
