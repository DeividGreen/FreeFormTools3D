"""Independent synthetic fixtures; no user meshes or proprietary STEP files."""
import unittest
import numpy as np
from freeform_tools_brep_regions import analyze,Settings
from freeform_tools_brep_freeform import retry_pending_bands
from freeform_tools_brep_meridian import secondary_axes,recognize_extended,recognize
def lobed(n=96,h=40):
 u=np.arange(n)*2*np.pi/n;t=np.linspace(0,1,h+1)[:,None]
 r=3+np.sin(np.pi*t)**2*(.45*np.cos(8*u+.7*t)+.18*np.sin(3*u+8*t))
 p=np.stack((r*np.cos(u)+.25*t, r*np.sin(u),np.broadcast_to(12*t,r.shape)),axis=-1).reshape(-1,3)
 f=[]
 for j in range(h):
  for i in range(n):
   a=j*n+i;b=j*n+(i+1)%n;f.extend([(a,b,b+n),(a,b+n,a+n)])
 p=np.vstack((p,[0,0,0],[.25,0,12]));a=len(p)-2;b=a+1
 for i in range(n):
  j=(i+1)%n; f.extend([(a,j,i),(b,h*n+i,h*n+j)])
 return p,np.array(f)
def stadium(n=36):
 # capsule with two different centers, tangent to parallel sides.
 theta=np.linspace(-np.pi/2,np.pi/2,n+1)
 xy=np.vstack((np.c_[2+np.cos(theta),np.sin(theta)],np.c_[-2-np.cos(theta),-np.sin(theta)]))
 N=len(xy);p=np.vstack((np.c_[xy,np.zeros(N)],np.c_[xy,np.full(N,5.)], [0,0,0],[0,0,5]))
 f=[]
 for a in range(N):
  b=(a+1)%N;f.extend([(a,b,b+N),(a,b+N,a+N),(2*N,b,a),(2*N+1,a+N,b+N)])
 return p,np.array(f)

class ExpandedRecognition(unittest.TestCase):
    def test_independent_axis_and_invariance(self):
        p,f=stadium()
        for angle,scale in [(0.,1.),(.71,1.),(.47,1.8)]:
            c,s=np.cos(angle),np.sin(angle)
            R=np.array([[c,0,s],[0,1,0],[-s,0,c]])
            q=p@R.T*scale+np.array([3,5,-2])
            faces=f[np.random.default_rng(42).permutation(len(f))]
            m=analyze(q,faces,Settings(.02*scale))
            labels=m.labels.copy()
            self.assertTrue(len(m.pending))
            r=recognize_extended(m)
            self.assertIsNotNone(r)
            self.assertEqual(len(r.pending),0)
            self.assertEqual(sorted(x.surface.kind for x in r.regions),
                             ['cylinder','cylinder','plane','plane','plane','plane'])
            np.testing.assert_array_equal(m.labels,labels)
            np.testing.assert_array_equal(m.faces,faces)

    def test_both_directions_and_native_validation(self):
        p,f=lobed()
        cfg=Settings(.10,organic_tolerance=.10,freeform=True,uv_freeform=True,balance_radius=True)
        m=analyze(p,f,cfg)
        self.assertTrue(len(m.pending))
        labels=m.labels.copy()
        q=retry_pending_bands(m)
        self.assertIsNotNone(q)
        self.assertEqual(len(q.pending),0)
        self.assertEqual(len(q.regions),3)
        self.assertEqual(q.settings,cfg)
        self.assertLessEqual(q.regions[-1].surface.peak,cfg.tolerance)
        np.testing.assert_array_equal(m.labels,labels)
        self.assertTrue(all(x is y for x,y in zip(m.regions,q.regions)))
        try:
            import FreeCAD,Part
        except ImportError:
            return
        from freeform_tools_brep_cad import reconstruct
        from freeform_tools_brep_auto import complete_candidate
        r=reconstruct(q)
        self.assertTrue(complete_candidate(r,cfg.tolerance,len(f)),r.issues)
        self.assertEqual(len(r.shape.Faces),3)
        self.assertFalse(r.shape.check(True))

if __name__ == '__main__':
    unittest.main()
