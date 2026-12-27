"""Native and dispatch regression: synthetic geometry, no named user fixtures."""
import unittest
from dataclasses import replace
import numpy as np
from freeform_tools_brep_auto import complete_candidate, recognition_settings, StopReconstruction, reconstruct_auto
from freeform_tools_brep_regions import analyze
from freeform_tools_brep_envelope import reconstruct_envelope, select_supports

def wavy_annulus(n=96, tilt=0.):
    u=np.arange(n)*2*np.pi/n
    h=10+2*np.sin(2*u)+.8*np.cos(3*u)
    p=np.vstack([np.c_[r*np.cos(u),r*np.sin(u),z] for r,z in
                 ((12,np.zeros(n)),(12,h),(8,h),(8,np.zeros(n)))])
    f=[]
    for j in range(4):
        for i in range(n):
            a=j*n+i;b=j*n+(i+1)%n;c=((j+1)%4)*n+(i+1)%n;d=((j+1)%4)*n+i
            f.extend(((a,b,c),(a,c,d)))
    c,s=np.cos(tilt),np.sin(tilt)
    return p@np.array([[c,0,s],[0,1,0],[-s,0,c]]).T+np.array([3,-7,4]),np.array(f)

class Envelope(unittest.TestCase):
    def test_native_incomplete_partition(self):
        try:
            import FreeCAD,Part
        except ImportError:self.skipTest('FreeCAD unavailable')
        for n,tilt in [(96,0.),(72,.71)]:
            p,f=wavy_annulus(n,tilt)
            m=analyze(p,f,recognition_settings(.5))
            self.assertTrue(len(m.pending))
            self.assertGreaterEqual(len(m.cylinders),2)
            result=reconstruct_envelope(m)
            self.assertTrue(complete_candidate(result,.5,len(f)),result.general)
            self.assertFalse(result.shape.check(True))
            self.assertGreaterEqual(result.general['cylindrical_faces'],2)
            self.assertLessEqual(max(result.forward.maximum,result.reverse.maximum),.5)
            self.assertGreater(result.general['retained_source_area_percent'],50)
            self.assertEqual(len(result.shape.Faces),result.general['planar_faces']+result.general['faceted_faces']+result.general['cylindrical_faces'])
            np.testing.assert_array_equal(m.points,p)
            np.testing.assert_array_equal(m.faces,f)

    def test_cancel(self):
        try:
            import FreeCAD,Part
        except ImportError:self.skipTest('FreeCAD unavailable')
        p,f=wavy_annulus()
        m=analyze(p,f,recognition_settings(.5))
        def stop(s):raise StopReconstruction('cancelled')
        with self.assertRaises(StopReconstruction):
            reconstruct_envelope(m,checkpoint=stop)

if __name__=='__main__':unittest.main()
