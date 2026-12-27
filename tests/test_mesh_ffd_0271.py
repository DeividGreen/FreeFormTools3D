import unittest
import numpy as np
from freeform_tools_mesh_ffd import MeshField, validate, refine, weight_matrix, bounds
from freeform_tools_cage_math import lattice, weights, deform, offsets
from freeform_tools_math import transform_nodes

P=np.array([[0,0,0],[1,0,0],[1,1,0],[0,1,0],[0,0,1],[1,0,1],[1,1,1],[0,1,1]],float)
F=np.array([[0,2,1],[0,3,2],[4,5,6],[4,6,7],[0,1,5],[0,5,4],[1,2,6],[1,6,5],[2,3,7],[2,7,6],[3,0,4],[3,4,7]])
class MeshFFD(unittest.TestCase):
    def test_refine(self):
        p,f=refine(P,F,.19);self.assertGreater(len(f),len(F));self.assertAlmostEqual(validate(p,f),1.)
        self.assertLessEqual(np.linalg.norm(p[f]-p[f[:,[1,2,0]]],axis=2).max(),.1900001)
    def test_identity(self):
        m=MeshField(P,F,.2); d=(3,3,3);q,v,j=m.validated(d,lattice(m.bounds,d));np.testing.assert_array_equal(q,m.points);self.assertAlmostEqual(v,1);self.assertAlmostEqual(j,1)
    def test_weights(self):
        for d in ((2,2,2),(3,4,2),(4,4,4)):
            p=np.random.default_rng(42).random((20,3));w=weight_matrix(p,bounds(P),d);np.testing.assert_allclose(w,[weights(q,bounds(P),d) for q in p]);np.testing.assert_allclose(w.sum(axis=1),1)
    def test_translation(self):
        m=MeshField(P,F,.25);d=(3,3,3);c=lattice(m.bounds,d);c=transform_nodes(c,range(len(c)),delta=(4,-2,1));q,v,j=m.validated(d,c);np.testing.assert_allclose(q,m.points+[4,-2,1]);self.assertAlmostEqual(v,1)
    def test_non_linear(self):
        m=MeshField(P,F,.15);d=(3,3,3);c=lattice(m.bounds,d);c[14]=(0.5,0.5,1.4);q,v,j=m.validated(d,c);self.assertGreater(q[:,2].max(),1.08);self.assertGreater(v,1);self.assertGreater(j,0)
        np.testing.assert_allclose(q,[deform(p,m.bounds,d,offsets(lattice(m.bounds,d),c)) for p in m.points])
    def test_successive(self):
        m=MeshField(P,F,.25);d=(3,3,3);c=lattice(m.bounds,d);c[-1]=(1,1,1.15);q,v,j=m.validated(d,c);n=MeshField(q,m.faces,.25);c=lattice(n.bounds,d);c[0]=(-.1,0,0);q,v,j=n.validated(d,c);self.assertGreater(v,1)
    def test_open_rejected(self):
        with self.assertRaises(ValueError):validate(P,F[1:])
    def test_wrong_orientation(self):
        f=F.copy();f[0]=f[0,::-1]
        with self.assertRaises(ValueError):validate(P,f)
    def test_fold_rejected(self):
        m=MeshField(P,F,.3);d=(3,3,3);c=lattice(m.bounds,d);c=[(x,y,-z) for x,y,z in c]
        with self.assertRaises(ValueError):m.validated(d,c)
    def test_zero_area_pole_cleanup(self):
        f=np.vstack((F,[0,0,1]));m=MeshField(P,f,.25);self.assertAlmostEqual(m.volume,1.)
    def test_group_rotation_scaling(self):
        m=MeshField(P,F,.2);d=(3,3,3);c=lattice(m.bounds,d);ids=list(range(len(c)))
        c=transform_nodes(c,ids,angles=(12,15,8));c=transform_nodes(c,ids,factors=(1.2,.9,1.1));q,v,j=m.validated(d,c);self.assertAlmostEqual(v,1.2*.9*1.1,places=8);self.assertGreater(j,0)
    def test_limit(self):
        with self.assertRaises(ValueError):refine(P,F,.001,limit=100)
    def test_degenerate(self):
        p=P.copy();p[1]=p[0]
        with self.assertRaises(ValueError):validate(p,F)
if __name__=='__main__':unittest.main()
