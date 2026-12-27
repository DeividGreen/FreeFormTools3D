import unittest
import numpy as np
from freeform_tools_cage_rigid import RigidField

class ProfileTests(unittest.TestCase):
    def setUp(self):
        self.b=[([-2,-2,0],[2,2,0],[0]),([-2,-2,20],[2,2,20],[1])]
        def raw(p):
            x,y,z=np.asarray(p).T
            return np.stack((x*(1+.045*z)+.045*z*z,y*(1-.02*z),z),axis=-1)
        self.raw=raw
    def test_low_identical_and_old_compatible(self):
        p=np.random.default_rng(42).uniform([ -2,-2,0],[2,2,20],(50,3))
        np.testing.assert_array_equal(RigidField(self.raw,self.b,5,21)(p),RigidField(self.raw,self.b,5)(p))
    def test_two_sections(self):
        old=RigidField(self.raw,self.b,42)
        new=RigidField(self.raw,self.b,42,21)
        for z in (0,5,10,15,20):
            p=np.array([[-2,0,z],[2,0,z],[0,-2,z],[0,2,z]])
            q=new(p)
            np.testing.assert_allclose(np.linalg.norm(q[0]-q[1]),4,atol=1e-10)
            np.testing.assert_allclose(np.linalg.norm(q[2]-q[3]),4,atol=1e-10)
            if z in (0,20):np.testing.assert_allclose(q,old(p),atol=1e-10)
        p=np.array([[-2,0,10],[2,0,10]])
        self.assertGreater(abs(np.linalg.norm(old(p)[0]-old(p)[1])-4),.001)
    def test_other_groups_unchanged(self):
        p=np.array([[1.,2.,3.]])
        for b in (self.b[:1],self.b+[([8,8,8],[9,9,9],[2])]):
            np.testing.assert_array_equal(RigidField(self.raw,b,42,21)(p),RigidField(self.raw,b,42)(p))
    def test_batched_and_single(self):
        f=RigidField(self.raw,self.b,42,21);p=np.array([[1.,2.,3.],[0,0,10.]])
        np.testing.assert_allclose(f(p),np.array([f(x) for x in p]))
if __name__=='__main__':unittest.main()
