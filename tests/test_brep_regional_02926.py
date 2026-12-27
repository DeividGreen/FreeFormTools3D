"""Independent native geometries exercising shared planar/cylindrical trims."""
import unittest
from unittest.mock import patch
import numpy as np
from freeform_tools_brep_regions import analyze,Settings
from freeform_tools_brep_auto import complete_candidate,StopReconstruction
from freeform_tools_brep_regional import reconstruct_regional
from freeform_tools_mesh_cad import native_arrays


class NativeRegional(unittest.TestCase):
    def setUp(self):
        try:
            import FreeCAD as App, Part, MeshPart
        except ImportError:
            self.skipTest('FreeCAD native libraries not available')
        self.App,self.Part,self.MeshPart=App,Part,MeshPart
        self.v=App.Vector

    def chord(self):
        p,v=self.Part,self.v
        return p.makeCylinder(10,12).cut(p.makeBox(8,24,12,v(5,-12,0))).cut(p.makeBox(20,8,3,v(-10,1,10)))

    def source(self,shape,coarse=False):
        mesh=self.MeshPart.meshFromShape(Shape=shape,LinearDeflection=.06 if coarse else .025,
                                        AngularDeflection=.3 if coarse else .12,Relative=False)
        points,faces=native_arrays(mesh)
        return points,faces,analyze(points,faces,Settings(.15,balance_radius=True,freeform=False))

    def checked(self,shape,coarse=False):
        p,f,m=self.source(shape,coarse)
        original=(p.copy(),f.copy())
        r=reconstruct_regional(m,seconds=60)
        self.assertTrue(complete_candidate(r,.15,len(f)),r.general)
        self.assertEqual(r.general['strategy'],'hybrid_regional')
        self.assertTrue(np.array_equal(p,original[0]))
        self.assertTrue(np.array_equal(f,original[1]))
        self.assertLessEqual(r.tolerance,2.01e-7)
        self.assertFalse(r.shape.check(True))
        kinds=[type(face.Surface).__name__ for face in r.shape.Faces]
        self.assertEqual(kinds.count('Cylinder'),r.general['cylindrical_faces'])
        self.assertEqual(kinds.count('Plane'),r.general['planar_faces']+r.general['faceted_faces'])
        return r

    def test_partial_cylinder_multiple_planar_trims(self):
        r=self.checked(self.chord())
        self.assertEqual(len(r.shape.Faces),8)
        self.assertEqual(r.general['cylindrical_faces'],1)

    def test_rotated_partial_cylinder(self):
        shape=self.chord();v=self.v
        shape.rotate(v(0,0,0),v(1,2,3),34);shape.translate(v(3,-4,10))
        self.assertEqual(len(self.checked(shape,True).shape.Faces),8)

    def test_periodic_inner_outer_with_rib(self):
        p,v=self.Part,self.v
        shape=p.makeCylinder(10,12).cut(p.makeCylinder(7,11,v(0,0,2)))
        shape=shape.fuse(p.makeBox(12,2,7,v(-6,-1,2))).removeSplitter()
        r=self.checked(shape)
        self.assertEqual(r.general['cylindrical_supports'],2)
        self.assertLessEqual(len(r.shape.Faces),16)

    def test_unresolved_curved_island_keeps_facets(self):
        s=self.chord().fuse(self.Part.makeSphere(1.4,self.v(-3,-4,12))).removeSplitter()
        r=self.checked(s,True)
        self.assertGreater(r.general['faceted_faces'],10)
        self.assertEqual(r.general['cylindrical_faces'],1)

    def test_unsupported_trim_never_returns_invalid_solid(self):
        p,v=self.Part,self.v
        shape=p.makeCylinder(10,12).cut(p.makeCylinder(5,12)).cut(p.makeBox(8,8,5,v(4,-4,8)))
        _,f,m=self.source(shape)
        r=reconstruct_regional(m)
        if r.shape is not None:
            self.assertTrue(complete_candidate(r,.15,len(f)),r.general)
            self.assertFalse(r.shape.check(True))
        else:
            self.assertNotEqual(r.status,'complete')
            self.assertTrue(r.general['attempts'])

    def test_cancellation(self):
        _,_,m=self.source(self.chord())
        with self.assertRaises(StopReconstruction):
            reconstruct_regional(m,checkpoint=lambda stage: (_ for _ in ()).throw(StopReconstruction('cancel')))

    def test_dispatch_regional_before_subd(self):
        from freeform_tools_brep_auto import reconstruct_auto
        from freeform_tools_brep_cad import Result
        p,f,m=self.source(self.chord())
        failed=Result('failed',None,np.full(len(f),-1,dtype=int))
        with patch('freeform_tools_brep_auto.reconstruct',return_value=failed), \
             patch('freeform_tools_brep_revolution.reconstruct_revolution',return_value=failed), \
             patch('freeform_tools_brep_cells.reconstruct_cells',return_value=failed), \
             patch('freeform_tools_brep_arrangement.reconstruct_arrangement',return_value=failed), \
             patch('freeform_tools_brep_subd.reconstruct_subd') as subd:
            _,r,report=reconstruct_auto(p,f,.15)
        subd.assert_not_called()
        self.assertTrue(complete_candidate(r,.15,len(f)),report)
        self.assertIn('Regional cylindrical hybrid: accepted',report[-1])

if __name__=='__main__':unittest.main()
