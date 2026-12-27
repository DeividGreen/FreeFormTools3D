"""Independent geometries; no user mesh or fitted parameters."""
import unittest
import numpy as np
from freeform_tools_mesh_inspect import inspect, degenerate_mask
from freeform_tools_mesh_repair import candidates,face_delta,validate_boundary_additions
from freeform_tools_mesh_global_audit import audit_global
from freeform_tools_mesh_progressive import progressive_candidate

def cube(n=3):
    p=[];f=[]
    for axis in range(3):
        other=[i for i in range(3) if i!=axis]
        for side in (0,1):
            x,y=np.meshgrid(np.linspace(0,20,n+1),np.linspace(0,20,n+1),indexing='ij')
            q=np.zeros((x.size,3));q[:,axis]=20*side;q[:,other]=np.column_stack((x.ravel(),y.ravel()))
            a=(np.arange(n)[:,None]*(n+1)+np.arange(n)[None,:]).ravel();b=a+n+1;c=b+1;d=a+1
            g=np.vstack((np.column_stack((a,b,c)),np.column_stack((a,c,d))))
            cross=np.cross(q[g[0,1]]-q[g[0,0]],q[g[0,2]]-q[g[0,0]])
            if cross[axis]*(2*side-1)<0:g=g[:,::-1]
            f.append(g+len(p)*(n+1)**2);p.append(q)
    p,inv=np.unique(np.vstack(p),axis=0,return_inverse=True)
    return p,inv.ravel()[np.vstack(f)]

def tj(p,f,i):
    a,b,c=f[i];q=np.vstack((p,(p[a]+p[b])/2))
    return q,np.vstack((np.delete(f,i,axis=0),[a,len(p),c],[len(p),b,c]))

class ProgressiveTests(unittest.TestCase):
    def repair(self,p,f):
        r=inspect(p,f)
        result=progressive_candidate(r,None,None,lambda _:None)
        self.assertIsNotNone(result)
        q,g,info=result;self.assertTrue(inspect(q,g).clean_topology)
        self.assertEqual(audit_global(q,g,use_shapely=False)['status'],'clear')
        return q,g,info
    def test_t_junction_scale_orientation_density(self):
        for n in (1,3,7):
            for scale in (.1,1,10):
                with self.subTest(n=n,scale=scale):
                    p,f=cube(n);p=p[:,[2,0,1]]*scale+np.array([3,-7,11]);q,g=tj(p,f,n*n)
                    a,b,info=self.repair(q,g);self.assertTrue(any('T-junction' in x for x in info['progressive_steps']))
                    self.assertAlmostEqual(inspect(a,b).signed_volume/(8000*scale**3),1,places=10)
    def test_multiple_defects(self):
        p,f=cube(4);q,g=tj(p,f,20)
        g=np.delete(g,90,axis=0);g[30]=g[30][::-1];g=np.vstack((g,g[12]))
        a,b,info=self.repair(q,g)
        self.assertGreaterEqual(len(info['progressive_steps']),3)
        self.assertAlmostEqual(inspect(a,b).signed_volume,8000.)
    def test_whole_caps(self):
        for n in (1,4,18):
            p,f=cube(n);g=f[:-2*n*n];q,h,_=self.repair(p,g)
            self.assertAlmostEqual(inspect(q,h).signed_volume,8000.)
            self.assertEqual(len(face_delta(p,g,q,h)[0]),0)
    def test_flap(self):
        p,f=cube(3);a,b,c=f[19];q=np.vstack((p,(p[a]+p[b])/2+[-.6,.3,.2]));g=np.vstack((f,[a,b,len(p)]))
        a,b,_=self.repair(q,g);self.assertAlmostEqual(inspect(a,b).signed_volume,8000.)
        self.assertEqual(len(face_delta(p,f,a,b)[0]),0)
    def test_multiset(self):
        p,f=cube();r,a=face_delta(p,np.vstack((f,f[10])),p,f)
        self.assertEqual(len(r),1);self.assertEqual(len(a),0)
    def test_small_valid_triangles(self):
        t=np.array([[[0,0,0],[1e-8,0,0],[0,1e-8,0]],[[0,0,0],[1,0,0],[2,0,0]]])
        self.assertEqual(degenerate_mask(t).tolist(),[False,True])
    def test_large_inspection(self):
        p,f=cube(159);self.assertGreater(len(f),300000);r=inspect(p,f)
        self.assertTrue(r.clean_topology)
        from freeform_tools_mesh_ffd import arrays,MeshBudgetError
        with self.assertRaises(MeshBudgetError):arrays(p,f)
    def test_no_intervention_on_thin_closed_mesh(self):
        p,f=cube(2);p[:,2]*=1e-4;r=inspect(p,f)
        self.assertTrue(r.clean_topology);self.assertIsNone(progressive_candidate(r,None,None,lambda _:None))
    def test_disconnected_and_cavity_preserved(self):
        p,f=cube(1)
        for q,g in [(np.vstack((p,p+30)),np.vstack((f,f+len(p)))),(np.vstack((p,p*.2+8)),np.vstack((f,f[:,::-1]+len(p))))]:
            r=inspect(q,g);self.assertIsNone(progressive_candidate(r,None,None,lambda _:None))
    def test_boundary_validation_reject_unattached(self):
        p,f=cube(1);q=np.vstack((p,p*.1+30));g=np.vstack((f,f+len(p)))
        with self.assertRaises(ValueError):validate_boundary_additions(inspect(p,f[:-2]),q,g)
    def test_cancel_before_candidates(self):
        p,f=cube();r=inspect(p,f)
        def stop(_):raise InterruptedError()
        with self.assertRaises(InterruptedError):next(candidates(r,None,None,lambda _:None,progress=stop))

if __name__=='__main__':unittest.main()
