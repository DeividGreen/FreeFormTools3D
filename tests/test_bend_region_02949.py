import unittest
import numpy as np
from freeform_tools_bend_region import ProtectedBendField,preview_region
class ProtectedFieldTests(unittest.TestCase):
    def f(self,angle=90,reverse=False):
        return ProtectedBendField([0,0,100] if reverse else [0,0,0],[0,0,-1] if reverse else [0,0,1],100,angle,[1,0,0],.2,.7)
    def test_rigid_ends_and_transformed_sections(self):
        for reverse in (False,True):
            f=self.f(80,reverse)
            p=f.full_base+np.array([[2,3,3],[5,1,7],[-2,4,0.]])*np.array([1,1,-1 if reverse else 1])
            np.testing.assert_allclose(f(p),p,atol=1e-12)
            q=f.full_base+np.array([[2,3,90],[5,1,100],[-2,4,75.]])*np.array([1,1,-1 if reverse else 1])
            np.testing.assert_allclose(np.linalg.norm(q[:,None]-q[None,:],axis=-1),np.linalg.norm(f(q)[:,None]-f(q)[None,:],axis=-1),atol=1e-10)
            for s in (0,f.length):
                p=f.base+s*f.axis+3*f.direction+4*f.side
                np.testing.assert_allclose(f(p),f.arc(p),atol=1e-12)
    def test_identity_radius_and_limits(self):
        f=self.f(0);p=np.array([[4,5,6],[-1,8,100]])
        np.testing.assert_array_equal(f(p),p)
        self.assertAlmostEqual(self.f().radius,50/(np.pi/2));self.assertEqual(self.f().levels(),(2,[20.,70.]))
        self.assertAlmostEqual(self.f(reverse=True).levels()[1][0],30.)
    def test_invalid_span(self):
        for lo,hi in ((.8,.2),(0,.5),(.2,1),(.4,.4)):
            with self.assertRaises(ValueError):ProtectedBendField([0,0,0],[0,0,1],100,90,[1,0,0],lo,hi)
    def test_preview_cuts_before_nonlinear_field(self):
        p=np.array([[0,0,0],[1,0,0],[0,0,100.]])
        field=self.f();q,faces=preview_region(p,[[0,1,2]],field)
        for level in field.levels()[1]:
            z=q[faces,2]-level
            self.assertFalse(np.any((z.min(axis=1)<-1e-8)&(z.max(axis=1)>1e-8)))
            self.assertTrue(np.any(np.isclose(q[:,2],level)))
if __name__=='__main__':unittest.main()
