import unittest
import numpy as np
from freeform_tools_brep_auto import recognition_settings,complete_candidate,StopReconstruction
from freeform_tools_brep_regions import analyze
from freeform_tools_brep_meridian import recognize,recognize_extended
from freeform_tools_brep_envelope import reconstruct_envelope
from freeform_tools_brep_local_refine import refine
from freeform_tools_mesh_inspect import inspect
from freeform_tools_mesh_global_audit import audit_global
from freeform_tools_mesh_fold_repair import fold_candidates
from test_mesh_iterative_repair_02922 import double_defect

class LocalNative(unittest.TestCase):
    def test_boss_with_bore(self):
        try:import FreeCAD as A;import Part
        except ImportError:self.skipTest('FreeCAD unavailable')
        for tilt in (0.,37.):
            s=Part.makeBox(30,18,5).fuse(Part.makeCylinder(6,10,A.Vector(22,9,3))).cut(Part.makeCylinder(3,14,A.Vector(22,9,0))).removeSplitter()
            s.rotate(A.Vector(),A.Vector(1,2,3),tilt)
            q,g=s.tessellate(.09)
            p,inv=np.unique(np.round(np.array([tuple(v) for v in q]),8),axis=0,return_inverse=True)
            f=inv.ravel()[np.array(g)]
            oldp,oldf=p.copy(),f.copy()
            m=analyze(p,f,recognition_settings(.5))
            m=recognize_extended(m,baseline=recognize(m) if m.cylinders else m) or m
            base=reconstruct_envelope(m);self.assertTrue(complete_candidate(base,.5,len(f)))
            r=refine(m,base)
            self.assertTrue(complete_candidate(r,.5,len(f)))
            self.assertFalse(r.shape.check(True))
            self.assertGreaterEqual(r.general['cylindrical_faces'],base.general['cylindrical_faces'])
            if tilt==0.:
                self.assertEqual(r.general['strategy'],'hybrid_local_native_bands')
                self.assertGreaterEqual(r.general['cylindrical_faces'],2)
                self.assertLess(len(r.shape.Faces),len(base.shape.Faces))
            np.testing.assert_array_equal(p,oldp);np.testing.assert_array_equal(f,oldf)
            self.assertIs(refine(m,base,seconds=0),base)
            def stop(stage):raise StopReconstruction('cancelled')
            with self.assertRaises(StopReconstruction):refine(m,base,checkpoint=stop)

class Fold(unittest.TestCase):
    def test_local_fold_two_scales_and_rotation(self):
        for scale,rotate in ((1.,False),(10.,False),(5.,True)):
            p,f=double_defect(scale)
            p[8]=np.array([1.0001,.00015,1])*scale;p[9]=np.array([-.0001,.00015,0])*scale
            if rotate:
                a=.73;R=np.array([[np.cos(a),0,np.sin(a)],[0,1,0],[-np.sin(a),0,np.cos(a)]])
                p=p@R.T+np.array([2.,-3.,1.])
            oldp,oldf=p.copy(),f.copy();r=inspect(p,f)
            a=audit_global(p,f,max_hits=100)
            r.defects['intersections']=('face',np.unique(np.asarray(a['intersections'],dtype=int)))
            out=next(fold_candidates(r,lambda _:None),None)
            self.assertIsNotNone(out)
            _,q,g,changes=out
            self.assertTrue(inspect(q,g).clean_topology)
            self.assertEqual(inspect(q,g).euler,r.euler)
            self.assertEqual(changes['global_exact_audit']['status'],'clear')
            self.assertTrue(changes['global_exact_audit']['complete'])
            np.testing.assert_array_equal(p,oldp);np.testing.assert_array_equal(f,oldf)
            self.assertFalse(list(fold_candidates(r,lambda _:None,max_steps=1)))
if __name__=='__main__':unittest.main()
