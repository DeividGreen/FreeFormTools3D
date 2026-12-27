"""Common-support arrangement regression tests.

Frozen synthetic families (development and evaluation) independent of any
user STL. Source dimensions, orientation and Boolean history are used ONLY
to produce test meshes; reconstruction receives indexed points/facets.
"""
import unittest
import numpy as np
from freeform_tools_brep_auto import automatic_tolerance,complete_candidate
from freeform_tools_brep_regions import analyze,Settings
from freeform_tools_brep_arrangement import reconstruct_arrangement


def fixtures(app,part,group):
    v=app.Vector
    if group=='development':
        yield 'rectangular multi-level',part.makeBox(23,16,12).fuse(part.makeBox(13,7,9,v(4,4,9))).cut(part.makeBox(4,8,7,v(0,0,2))).removeSplitter(),15
        yield 'oblique bore in prism',part.makeBox(18,21,17).cut(part.makeCylinder(3.2,45,v(-8,8,5),v(1,.19,.28))).removeSplitter(),7
        yield 'cross cylinders union',part.makeCylinder(8,19).fuse(part.makeCylinder(3.6,15,v(0,0,10),v(1,.21,.17))).removeSplitter(),5
        yield 'clipped cone',part.makeCone(11,5,21).cut(part.makeBox(20,25,30,v(7,-12,-2))).removeSplitter(),4
    elif group=='evaluation':
        yield 'sphere perforated',part.makeSphere(12).cut(part.makeCylinder(3.1,40,v(-20,-2,1),v(1,.1,.04))).removeSplitter(),2
        yield 'crossed bores',part.makeCylinder(11,26).cut(part.makeCylinder(5,26)).cut(part.makeCylinder(2.6,28,v(-14,1,16),v(1,.22,-.1))).cut(part.makeCylinder(2.1,30,v(-2,-15,8),v(.13,1,.12))).removeSplitter(),7
        # Toroidal support without a cylindrical axis remains unrecognized in
        # this version. Included intentionally, never silently marked passed.
        yield 'clipped torus',part.makeTorus(12,3).common(part.makeBox(28,32,12,v(-15,-16,-6))).removeSplitter(),None
        yield 'perforated cone',part.makeCone(13,6,24).cut(part.makeCylinder(2.4,40,v(-20,1,11),v(1,.13,.06))).removeSplitter(),4
        yield 'noncoaxial steps',part.makeCylinder(10,8).fuse(part.makeCylinder(6,14,v(2,0,7))).fuse(part.makeBox(8,5,4,v(-3,6,2))).removeSplitter(),10
        yield 'box with two perforated bosses',part.makeBox(24,22,10).fuse(part.makeCylinder(5,9,v(7,7,9))).fuse(part.makeCylinder(4,7,v(18,15,9))).cut(part.makeCylinder(2.2,22,v(7,7,-1))).cut(part.makeCylinder(1.7,22,v(18,15,-1))).removeSplitter(),12
    else:
        raise ValueError(group)


class NativeArrangement(unittest.TestCase):
    def cases(self,group):
        try:
            import FreeCAD as app,Part as part,MeshPart
            import vtkmodules
        except ImportError:self.skipTest('FreeCAD or VTK unavailable')
        from freeform_tools_mesh_cad import native_arrays
        v=app.Vector
        for i,(name,shape,expected) in enumerate(fixtures(app,part,group)):
            with self.subTest(case=name):
                self.assertTrue(shape.isValid())
                self.assertEqual(len(shape.Solids),1)
                if i%2:
                    shape.rotate(v(),v(2,-3,1),33)
                    shape.translate(v(14,9,-7))
                p,f=native_arrays(MeshPart.meshFromShape(Shape=shape,LinearDeflection=.04 if i%2 else .025,AngularDeflection=.18,Relative=False))
                p0=p.copy();f0=f.copy()
                tol=automatic_tolerance(p,f)
                model=analyze(p,f,Settings(tol,organic_tolerance=tol,balance_radius=True,freeform=True,uv_freeform=True))
                r=reconstruct_arrangement(model)
                np.testing.assert_array_equal(p,p0)
                np.testing.assert_array_equal(f,f0)
                if expected is None:
                    # Known limit: a failure must return NO partial CAD as a
                    # success. Successful future improvements are welcome.
                    if r.status!='complete':
                        self.assertIsNone(r.shape)
                        continue
                self.assertTrue(complete_candidate(r,tol,len(f)),r.general)
                self.assertTrue(r.shape.isClosed())
                self.assertTrue(r.shape.isValid())
                self.assertFalse(r.shape.check(True))
                self.assertLessEqual(max(r.forward.maximum,r.reverse.maximum),tol)
                self.assertEqual(r.general['faceted_faces'],0)
                if expected is not None:
                    # Periodic chart splits can add a bounded number of
                    # faces without changing recovered surface support.
                    self.assertLessEqual(len(r.shape.Faces),expected+2)
                    self.assertGreaterEqual(len(r.shape.Faces),expected)
                counts={type(face.Surface).__name__ for face in r.shape.Faces}
                self.assertEqual(counts,{type(face.Surface).__name__ for face in shape.Faces})
                self.assertTrue(r.general['bop_status']=='passed')
                self.assertLess(abs(r.volume-model.volume)/model.volume,.01)

    def test_cancel_during_partition(self):
        try:
            import FreeCAD as app,Part as part,MeshPart
        except ImportError:self.skipTest('FreeCAD unavailable')
        from freeform_tools_mesh_cad import native_arrays
        from freeform_tools_brep_auto import StopReconstruction
        _,shape,_=next(fixtures(app,part,'development'))
        p,f=native_arrays(MeshPart.meshFromShape(Shape=shape,LinearDeflection=.04,AngularDeflection=.18,Relative=False))
        model=analyze(p,f,Settings(.15,organic_tolerance=.15,balance_radius=True,freeform=True,uv_freeform=True))
        def stop(stage):
            if stage.startswith('Partitioning'):
                raise StopReconstruction('test cancellation')
        with self.assertRaises(StopReconstruction):
            reconstruct_arrangement(model,checkpoint=stop)

    def test_development_families(self):
        self.cases('development')

    def test_evaluation_families(self):
        self.cases('evaluation')


if __name__=='__main__':unittest.main()
