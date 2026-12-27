import unittest
import numpy as np
from freeform_tools_cage_rigid import RigidField,parse_groups,merged_boxes
class RigidTests(unittest.TestCase):
    def test_groups(self):
        self.assertEqual(parse_groups('Face1,Face2; Face3'),(('Face1','Face2'),('Face3',)))
        with self.assertRaises(ValueError):parse_groups('Face1:X')
    def test_identity(self):
        p=np.random.default_rng(42).normal(size=(50,3))
        f=RigidField(lambda p:p,[([-1,-1,-1],[1,1,1],[0])],2)
        np.testing.assert_allclose(f(p),p,atol=1e-12)
    def test_independent_rotation_and_rigidity(self):
        def raw(p):
            x,y,z=np.asarray(p).T
            return np.array([x*(1+.1*z)+.05*z*z,y,z]).T
        f=RigidField(raw,[([-1,-1,0],[1,1,0],[0]),([-1,-1,10],[1,1,10],[1])],8)
        for z in [0,10]:
            p=np.array([[-1,-1,z],[1,1,z],[0,0,z]])
            q=f(p);np.testing.assert_allclose(np.linalg.norm(q-q[0],axis=1),np.linalg.norm(p-p[0],axis=1))
        self.assertFalse(np.allclose(f.poses[0][4],f.poses[1][4]))
    def test_overlap_merge(self):
        f=RigidField(lambda p:2*p,[([0,0,0],[1,1,1],[0]),([1,1,1],[2,2,2],[1])],2)
        self.assertEqual(len(f.poses),1)
        p=np.array([[0,0,0],[2,2,2]])
        self.assertAlmostEqual(np.linalg.norm(f(p)[1]-f(p)[0]),np.linalg.norm(p[1]-p[0]))
    def test_far_field(self):
        p=np.array([[10,10,10]])
        f=RigidField(lambda p:2*p,[([0,0,0],[1,1,1],[0])],2)
        np.testing.assert_allclose(f(p),2*p)
if __name__=='__main__':unittest.main()
