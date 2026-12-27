"""Independent native CAD fixtures and validation policy tests for 0.29.28."""
import unittest
from types import SimpleNamespace
import numpy as np
from freeform_tools_brep_validation import check_bop,check_topology
from freeform_tools_brep_auto import complete_candidate,automatic_tolerance
from freeform_tools_brep_regions import analyze,Settings
from freeform_tools_brep_meridian_cad import reconstruct_meridian

class PolicyTests(unittest.TestCase):
    def test_scale_and_local_feature_cap(self):
        shape=SimpleNamespace(Edges=[SimpleNamespace(Length=2.),SimpleNamespace(Length=8.)],
                              getTolerance=lambda mode: .000006)
        self.assertAlmostEqual(check_topology(shape,.3)[1],.03)
        shape.Edges.append(SimpleNamespace(Length=.001))
        self.assertAlmostEqual(check_topology(shape,.3)[1],.00005)
        shape.getTolerance=lambda mode:.002
        with self.assertRaises(ValueError):check_topology(shape,.3)

    def test_curve_surface_advisory_only(self):
        class Shape:
            def check(self,advanced):
                if advanced:raise ValueError('BOP check found the following errors:\nError in Edge: BOPAlgo_InvalidCurveOnSurface\nError in Face: BOPAlgo_InvalidCurveOnSurface\n')
        s=Shape()
        with self.assertRaises(ValueError):check_bop(s)
        self.assertEqual(len(check_bop(s,advisory=True)),2)

    def test_mixed_critical_and_unknown_rejected(self):
        class Shape:
            def check(self,advanced):
                raise ValueError('BOP check found the following errors:\nError in Edge: BOPAlgo_InvalidCurveOnSurface\nError in Edge: BOPAlgo SelfIntersect\n')
        with self.assertRaises(ValueError):check_bop(Shape(),advisory=True)

    def test_basic_validity_mandatory(self):
        class Shape:
            def check(self,advanced):
                if advanced:raise ValueError('Error in Edge: BOPAlgo_InvalidCurveOnSurface')
                raise ValueError('Self-intersecting wire')
        with self.assertRaises(ValueError):check_bop(Shape(),advisory=True)


class NativeMeridian(unittest.TestCase):
    def test_unseen_fillet_and_tab(self):
        try:
            import FreeCAD as A,Part as P,MeshPart
            import vtkmodules
        except ImportError:self.skipTest('FreeCAD or VTK unavailable')
        from freeform_tools_mesh_cad import native_arrays
        v=A.Vector
        for radius,height,fillet,rot,deflection in ((10.,18.,2.,False,.035),(17.,12.,1.4,True,.024)):
            with self.subTest(radius=radius,rotated=rot):
                tube=P.makeCylinder(radius,height).cut(P.makeCylinder(radius*.48,height))
                edges=[e for e in tube.Edges if type(e.Curve).__name__=='Circle' and abs(e.Curve.Radius-radius)<1e-6 and e.CenterOfMass.z>height*.9]
                tube=tube.makeFillet(fillet,edges)
                shape=tube.fuse(P.makeBox(radius*.8,radius*.45,height*.17,v(radius*.65,-radius*.225,0))).removeSplitter()
                if rot:shape.rotate(v(),v(2,-1,3),34);shape.translate(v(3,-9,12))
                p,f=native_arrays(MeshPart.meshFromShape(Shape=shape,LinearDeflection=deflection,AngularDeflection=.22,Relative=False))
                p0=p.copy();f0=f.copy()
                tol=automatic_tolerance(p,f)
                model=analyze(p,f,Settings(tol,organic_tolerance=tol,balance_radius=True,freeform=True,uv_freeform=True))
                r=reconstruct_meridian(model)
                self.assertTrue(complete_candidate(r,tol,len(f)),r.general)
                self.assertEqual(r.general['toroidal_faces'],1)
                self.assertEqual(r.general['faceted_faces'],0)
                self.assertEqual(r.general['bop_status'],'passed')
                self.assertFalse(r.shape.check(True))
                self.assertLessEqual(max(r.forward.maximum,r.reverse.maximum),tol)
                np.testing.assert_array_equal(p,p0);np.testing.assert_array_equal(f,f0)


if __name__=='__main__':unittest.main()
