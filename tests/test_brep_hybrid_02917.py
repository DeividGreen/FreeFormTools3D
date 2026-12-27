import unittest
from dataclasses import replace
from types import SimpleNamespace
import numpy as np
from freeform_tools_brep_regions import analyze,Settings,Region,Plane
from freeform_tools_brep_fallback import planar_partition,TARGETS
from freeform_tools_brep_hybrid import prepare
from freeform_tools_brep_plane_preserve import restore_planes
from test_brep_cylinder_0292 import band


def capped():
    p,f=band(n=64)
    n=len(p)//2
    p=np.vstack([p,[0,0,-5],[0,0,5]])
    a=np.arange(n);b=(a+1)%n
    f=np.vstack([f,np.c_[b,a,np.full(n,2*n)],np.c_[a+n,b+n,np.full(n,2*n+1)]])
    return p,f

class Hybrid(unittest.TestCase):
    def test_complete_rims_and_original_partition(self):
        p,f=capped();m=analyze(p,f,Settings(.05,balance_radius=True));r,rings=planar_partition(p,f)
        h,rr=prepare(m,r,rings)
        self.assertIsNotNone(h);self.assertEqual(len(h.cylinders),1);self.assertEqual(len(h.regions),3)
        self.assertEqual(len(rr),2);self.assertEqual(len(h.pending),0)
        np.testing.assert_array_equal(np.sort(np.concatenate([x.indices for x in h.regions])),np.arange(len(f)))
        np.testing.assert_array_equal(h.points,p)
    def test_pending_rim_is_not_replaced(self):
        p,f=capped();m=analyze(p,f,Settings(.05,balance_radius=True));r,rings=planar_partition(p,f)
        k=m.cylinders[0];b=m.borders.copy();mask=(b[:,2]==k)|(b[:,3]==k)
        b[mask,2:]=np.where(b[mask,2:]==k,k,-1)
        h,_=prepare(replace(m,borders=b),r,rings);self.assertIsNone(h)
    def test_plane_restore_bounded(self):
        p=np.array([[0,0,0],[1,0,0],[1,1,0],[0,1,0],[.5,.5,0]],float)
        f=np.array([[0,1,4],[1,2,4],[2,3,4],[3,0,4]])
        r=Region(np.arange(4),1.,Plane(np.zeros(3),np.array([0.,0.,1.]),0.,0.))
        m=SimpleNamespace(points=p,faces=f,regions=[r]);q=p.copy();q[:,2]=[.001,-.002,.003,.001,-.001]
        qp,n=restore_planes(m,q,f,.05);self.assertEqual(n,4);np.testing.assert_allclose(qp[:,2],0.)
        self.assertLessEqual(np.max(np.linalg.norm(qp-q,axis=1)),.0125)
        far=q+[3,0,0];qp,n=restore_planes(m,far,f,.05);self.assertEqual(n,0);np.testing.assert_array_equal(qp,far)
    def test_old_targets_retained(self):
        self.assertEqual(TARGETS[-4:],(1024,2048,4096,6000));self.assertIn(500,TARGETS)

if __name__=='__main__':unittest.main()
