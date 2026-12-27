import time,unittest
import numpy as np
from freeform_tools_mesh_inspect import inspect,orient_single
from freeform_tools_mesh_spatial_cap import minimum_area_disk,close_spatial_rims
from freeform_tools_mesh_repair import face_delta,validate_boundary_additions
from freeform_tools_mesh_progressive import simple_loops
from freeform_tools_mesh_global_audit import audit_global
from test_mesh_union_02923 import P,F,pair

def warped_prism(n):
    t=np.arange(n)*2*np.pi/n
    # General spatial rim, not fitted to any real input.
    xy=np.c_[3*np.cos(t),2*np.sin(t)]
    top=np.c_[xy,4+.5*np.cos(2*t)+.3*np.sin(3*t)]
    p=np.vstack((np.c_[xy,np.zeros(n)],top,[[0,0,0]]))
    f=[]
    for i in range(n):
        j=(i+1)%n;f.extend([[i,j,j+n],[i,j+n,i+n],[2*n,j,i]])
    return p,np.array(f)

class SpatialTests(unittest.TestCase):
    def test_scale_density_rigid_transform(self):
        for n in (9,32,89):
            for scale in (.1,1,10):
                p,f=warped_prism(n)
                a=.43;R=np.array([[np.cos(a),0,np.sin(a)],[0,1,0],[-np.sin(a),0,np.cos(a)]])
                p=p@R.T*scale+[7,-4,2]
                r=inspect(p,f);q,g,count=close_spatial_rims(p,f,r,time.monotonic()+15,lambda s:None)
                self.assertEqual(count,n-2);self.assertEqual(len(face_delta(p,f,q,g)[0]),0)
                g,_=orient_single(q,g);self.assertTrue(inspect(q,g).clean_topology)
                proof=audit_global(q,g,max_seconds=15)
                self.assertTrue(proof['complete']);self.assertEqual(proof['status'],'clear')
    def test_collinear_rejected(self):
        p=np.c_[np.arange(6),np.zeros((6,2))]
        with self.assertRaises(ValueError):minimum_area_disk(p,np.arange(6),time.monotonic()+3)
    def test_planar_deferred(self):
        p,f=P,F[:-2];r=inspect(p,f)
        q,g,n=close_spatial_rims(p,f,r,time.monotonic()+3,lambda s:None)
        self.assertEqual(n,0)
    def test_intersection_rejected(self):
        p,f=warped_prism(12)
        # Obstacle through proposed cap. It must not be silently ignored.
        p=np.vstack((p,[[0,-.2,2],[0,.2,6],[1,0,6]]))
        f=np.vstack((f,[[len(p)-3,len(p)-2,len(p)-1]]))
        r=inspect(p,f);q,g,n=close_spatial_rims(p,f,r,time.monotonic()+10,lambda s:None)
        self.assertEqual(n,0)

if __name__=='__main__':unittest.main()
