"""Independent native geometry and protected residual boundary regressions."""
import unittest
import numpy as np
from freeform_tools_brep_regions import analyze,Settings
from freeform_tools_brep_auto import complete_candidate,StopReconstruction
from freeform_tools_brep_cells import reconstruct_cells,winding
from freeform_tools_brep_protected import reconstruct_protected,simplify_patch
from freeform_tools_mesh_cad import native_arrays

class ProtectedBoundary(unittest.TestCase):
    def test_decimator_cannot_move_boundary(self):
        p=np.array([[0,0,0],[1,0,0],[1,1,0],[0,1,0],[.5,.5,0]],float)
        f=np.array([[0,1,4],[1,2,4],[2,3,4],[3,0,4]])
        h=np.array([[0,1,2],[0,2,3]])
        def moved(q,g,t):
            r=q[:4].copy();r[0,0]=.01
            return r,h
        with self.assertRaisesRegex(ValueError,'changed source coordinates'):
            simplify_patch(p,f,2,moved)
        def lost(q,g,t):return q[:3],np.array([[0,1,2]])
        with self.assertRaisesRegex(ValueError,'altered the protected interface'):
            simplify_patch(p,f,2,lost)
        out=simplify_patch(p,f,2,lambda q,g,t:(q[:4],h))
        np.testing.assert_array_equal(out,h)

class NativeProtected(unittest.TestCase):
    def setUp(self):
        try:
            import FreeCAD as A,Part as P,MeshPart
            import vtkmodules
        except ImportError:self.skipTest('FreeCAD or VTK unavailable')
        self.P,self.A,self.v,self.mesh=P,A,A.Vector,MeshPart

    def model(self,s,angle,tol=.18):
        p,f=native_arrays(self.mesh.meshFromShape(Shape=s,LinearDeflection=.012,AngularDeflection=angle,Relative=False))
        m=analyze(p,f,Settings(tol,organic_tolerance=tol,balance_radius=True,freeform=True,uv_freeform=True))
        return p,f,m

    def verify(self,p,f,m,r,strategy):
        self.assertTrue(complete_candidate(r,m.settings.tolerance,len(f)),r.general)
        self.assertEqual(r.general['strategy'],strategy)
        self.assertFalse(r.shape.check(True))
        self.assertLessEqual(r.tolerance,2.01e-7)
        self.assertEqual(sum(type(face.Surface).__name__=='Cylinder' for face in r.shape.Faces),r.general['cylindrical_faces'])

    def test_cells_rotated_slit(self):
        for i,(r,h,width,angle) in enumerate([(10,15,.8,.15),(13,8,2,.22)]):
            p,v=self.P,self.v
            s=p.makeCylinder(r,h).cut(p.makeCylinder(r*.58,h)).cut(p.makeBox(r+2,width,h+2,v(0,-width/2,-1)))
            if i:s.rotate(v(),v(2,-1,3),33);s.translate(v(3,-9,12))
            a,b,m=self.model(s,angle)
            result=reconstruct_cells(m,seconds=40)
            self.verify(a,b,m,result,'hybrid_cells')
            self.assertEqual(len(result.shape.Faces),6)
            self.assertEqual(result.general['cylindrical_faces'],2)

    def test_dense_curve_and_planes(self):
        p,v=self.P,self.v
        s=p.makeCylinder(10,12).cut(p.makeBox(8,24,12,v(5,-12,0))).cut(p.makeBox(20,8,3,v(-10,1,10)))
        s=s.fuse(p.makeSphere(1.4,v(-3,-4,12))).removeSplitter()
        a,b,m=self.model(s,.13,.15)
        original=(a.copy(),b.copy())
        r=reconstruct_protected(m,seconds=75)
        self.verify(a,b,m,r,'hybrid_protected')
        self.assertEqual(r.general['cylindrical_faces'],1)
        self.assertGreaterEqual(r.general['protected_planes'],7)
        self.assertLess(r.general['residual_simplified_triangles'],r.general['residual_source_triangles'])
        np.testing.assert_array_equal(a,original[0]);np.testing.assert_array_equal(b,original[1])

    def test_winding_cube(self):
        a,b,m=self.model(self.P.makeBox(5,6,7),.2)
        self.assertAlmostEqual(winding(a[b],np.array([2.,3.,4.])),1.,places=10)
        self.assertAlmostEqual(winding(a[b],np.array([10.,12.,14.])),0.,places=10)

    def test_cell_cancellation(self):
        p,v=self.P,self.v
        s=p.makeCylinder(13,8).cut(p.makeCylinder(7.54,8)).cut(p.makeBox(15,2,10,v(0,-1,-1)))
        a,b,m=self.model(s,.22)
        with self.assertRaises(StopReconstruction):
            reconstruct_cells(m,checkpoint=lambda stage: (_ for _ in ()).throw(StopReconstruction('cancel')))

if __name__=='__main__':unittest.main()
