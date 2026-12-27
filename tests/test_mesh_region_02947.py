import unittest
import numpy as np
from test_mesh_axial_02945 import P,F
from freeform_tools_mesh_region_core import region_field,cut_region,deform_region,split_plane
from freeform_tools_mesh_ffd import validate,edge_data,refine

def euler(p,f):return len(p)-len(edge_data(f)[1])+len(f)
def area(p,f):
    t=p[f]
    return np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1).sum()/2
def assert_no_cross(test,p,f,axis,level):
    z=p[f,axis]-level
    test.assertFalse(np.any((z.min(axis=1)<-1e-10)&(z.max(axis=1)>1e-10)))

class RegionMeshTests(unittest.TestCase):
    def test_exact_zero_angle_cut(self):
        for axis in (0,1,2):
            field=region_field(P,axis,30,70,0)
            q,f,i=deform_region(P,F,field)
            self.assertGreater(len(f),len(F))
            np.testing.assert_array_equal(q[:len(P)],P)
            for x in (.3,.7):
                level=P[:,axis].min()+np.ptp(P[:,axis])*x
                assert_no_cross(self,q,f,axis,level)
                self.assertGreaterEqual(sum(np.isclose(q[:,axis],level)),4)
            self.assertAlmostEqual(area(P,F),area(q,f),places=9)
            self.assertAlmostEqual(validate(q,f),validate(P,F),places=9)
            self.assertEqual(euler(q,f),2)
            self.assertEqual(i['error'],0)
    def test_existing_plane_vertices(self):
        p,f=refine(P,F,10)
        q,g=split_plane(p,f,2,12.5)
        validate(q,g)
        assert_no_cross(self,q,g,2,12.5)
        self.assertEqual(len(np.unique(q,axis=0)),len(q))
        r,h=split_plane(q,g,2,12.5)
        np.testing.assert_array_equal(q,r);np.testing.assert_array_equal(g,h)
        # One existing vertex and one crossing edge on each affected face.
        p=P.copy();p[4,2]=12.5
        q,g=split_plane(p,F,2,12.5)
        self.assertAlmostEqual(validate(p,F),validate(q,g),places=8)
        assert_no_cross(self,q,g,2,12.5)
    def test_rigid_protected_regions(self):
        p=P+np.array((27,-4,45))
        for reverse in (False,True):
            field=region_field(p,2,25,70,-90,reverse)
            cp,cf=cut_region(p,F,field)
            q,g,i=deform_region(p,F,field)
            np.testing.assert_allclose(q[:len(cp)],field(cp),atol=1e-10)
            lo,hi=51.25,62.5
            fixed=cp[:,2]>=hi-1e-10 if reverse else cp[:,2]<=lo+1e-10
            moved=cp[:,2]<=lo+1e-10 if reverse else cp[:,2]>=hi-1e-10
            np.testing.assert_allclose(q[:len(cp)][fixed],cp[fixed],atol=1e-10)
            r=cp[moved]-field.base;z=r@field.axis
            radial=r-z[:,None]*field.axis
            expected=field.base+z[:,None]*field.axis+np.cross(field.axis,radial)*-1
            np.testing.assert_allclose(q[:len(cp)][moved],expected,atol=1e-10)
            for level in (lo,hi):assert_no_cross(self,q,g,2,level)
            for select in (lambda a:a.max(axis=1)<=lo+1e-10,lambda a:a.min(axis=1)>=hi-1e-10):
                self.assertAlmostEqual(area(cp,cf[select(cp[cf,2])]),area(q,g[select(q[g,2])]),places=7)
            self.assertEqual(euler(q,g),2)
            self.assertLessEqual(i['error'],i['tolerance'])
    def test_narrow_band(self):
        field=region_field(P,2,45,55,60)
        q,g,i=deform_region(P,F,field)
        self.assertGreater(len(g),i['cut_triangles'])
        for level in (11.25,13.75):assert_no_cross(self,q,g,2,level)
        self.assertLessEqual(i['error'],i['tolerance'])
    def test_invalid_budget(self):
        for a,b in ((0,90),(10,100),(70,30),(10,10)):
            with self.assertRaises(ValueError):region_field(P,2,a,b,0)
        field=region_field(P,2,30,70,0)
        with self.assertRaises(ValueError):deform_region(P,F,field,limit=15)
        with self.assertRaises(ValueError):deform_region(P,F[:-1],field)
        with self.assertRaises(ValueError):region_field(P,2,20,80,181)
if __name__=='__main__':unittest.main()
