import unittest
import numpy as np
from freeform_tools_general_edit_core import Model,curve_on_surface_only
from test_general_edit import HAS,Adapter

ISSUE='BOP check found the following errors:\nError in Edge: BOPAlgo_InvalidCurveOnSurface\nError in Face: BOPAlgo_InvalidCurveOnSurface'

class Diagnostic(unittest.TestCase):
    def test_exact_native_error(self):
        self.assertTrue(curve_on_surface_only(ISSUE))
        for bad in ('', 'BOP', ISSUE+'\nError in Face: BOPAlgo_SelfIntersect', 'BOPAlgo_InvalidCurveOnSurface'):
            self.assertFalse(curve_on_surface_only(bad))

@unittest.skipUnless(HAS,'OCP unavailable')
class Recovery(unittest.TestCase):
    def offset(self):
        from OCP.Geom import Geom_CylindricalSurface
        from OCP.gp import gp_Ax3,gp_Pnt,gp_Dir
        from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace
        from OCP.BRepOffsetAPI import BRepOffsetAPI_MakeThickSolid
        surf=Geom_CylindricalSurface(gp_Ax3(gp_Pnt(0,0,0),gp_Dir(0,0,1)),12.)
        face=BRepBuilderAPI_MakeFace(surf,.2,1.1,0.,10.,1e-7).Face()
        op=BRepOffsetAPI_MakeThickSolid();op.MakeThickSolidBySimple(face,1.);self.assertTrue(op.IsDone())
        from OCP.BRepLib import BRepLib
        from OCP.TopoDS import TopoDS
        solid=TopoDS.Solid_s(op.Shape());self.assertTrue(BRepLib.OrientClosedSolid_s(solid));return solid
    def run_recovery(self,issue,fail_rebuilt=False):
        shape=self.offset()
        class DiagnosticAdapter(Adapter):
            def bop_error(self,s):
                if s.IsSame(shape):return issue
                if fail_rebuilt:return 'BOPAlgo_SelfIntersect'
                return super().bop_error(s)
        cad=DiagnosticAdapter();m=Model(cad,shape);target=m.points.copy();target[0]+=[.1,.05,.1]
        return m,target
    def test_recovery_with_simulated_source_diagnostic(self):
        m,target=self.run_recovery(ISSUE);result,info=m.build(target)
        self.assertIn('source_recovery_error',info);self.assertFalse(Adapter().bop_error(result));self.assertEqual(len(Adapter().faces(result)),6)
        self.assertLessEqual(info['source_recovery_error'],m.tol)
    def test_mixed_error_still_rejected(self):
        m,target=self.run_recovery(ISSUE+'\nError in Face: BOPAlgo_SelfIntersect')
        with self.assertRaisesRegex(ValueError,'original no supera BOP'):m.build(target)
    def test_invalid_baseline_still_rejected(self):
        m,target=self.run_recovery(ISSUE,True)
        with self.assertRaisesRegex(ValueError,'No se pudo recuperar'):m.build(target)
