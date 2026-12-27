import unittest
import numpy as np
from freeform_tools_mesh_axial import mesh_frame,auto_tolerance,deform_mesh
from freeform_tools_global_twist_core import GlobalTwistField
from freeform_tools_mesh_ffd import validate,edge_data,refine

P=np.array([(0,0,0),(10,0,0),(10,8,0),(0,8,0),(0,0,25),(10,0,25),(10,8,25),(0,8,25)],float)
F=np.array([(0,2,1),(0,3,2),(4,5,6),(4,6,7),(0,1,5),(0,5,4),(1,2,6),(1,6,5),(2,3,7),(2,7,6),(3,0,4),(3,4,7)])
class MeshAxialTests(unittest.TestCase):
    def test_identity(self):
        q,f,i=deform_mesh(P,F,GlobalTwistField(*mesh_frame(P,2),0))
        np.testing.assert_array_equal(q,P);np.testing.assert_array_equal(f,F)
    def test_coarse_and_full_turn(self):
        p0=P.copy();f0=F.copy()
        for angle in (45,-90,180,360,720):
            field=GlobalTwistField(*mesh_frame(P,2),angle)
            q,f,i=deform_mesh(P,F,field)
            self.assertGreater(len(f),len(F))
            np.testing.assert_allclose(q[:len(P)],field(P),atol=1e-10)
            self.assertLessEqual(i['error'],i['tolerance'])
            self.assertLess(abs(i['volume_error_percent']),1.)
            self.assertLessEqual(i['angular_step'],15.)
            self.assertEqual(len(q)-len(edge_data(f)[1])+len(f),2)
        np.testing.assert_array_equal(P,p0);np.testing.assert_array_equal(F,f0)
    def test_placement_and_reverse(self):
        p=P+np.array((34,-28,43))
        for axis in (0,1,2):
            field=GlobalTwistField(*mesh_frame(p,axis,True),-35)
            q,f,i=deform_mesh(p,F,field)
            fixed=p[:,axis]==p[:,axis].max()
            np.testing.assert_allclose(q[:len(p)][fixed],p[fixed],atol=1e-10)
            np.testing.assert_allclose(q[:len(p),axis],p[:,axis],atol=1e-10)
    def test_dense_small_twist_no_refinement(self):
        p,f=refine(P,F,1.)
        q,g,i=deform_mesh(p,f,GlobalTwistField(*mesh_frame(p,2),5))
        self.assertEqual(len(g),len(f));self.assertEqual(i['passes'],0)
    def test_invalid_budget(self):
        field=GlobalTwistField(*mesh_frame(P,2),90)
        with self.assertRaises(ValueError):deform_mesh(P,F[:-1],field)
        with self.assertRaises(ValueError):deform_mesh(P,F,field,limit=15)
if __name__=='__main__':unittest.main()
