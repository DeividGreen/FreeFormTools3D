import unittest
import numpy as np
from freeform_tools_bend_core import BendField
from freeform_tools_bend_region import ProtectedBendField
from freeform_tools_bend_free import FreePlaneField
from freeform_tools_mesh_bend_core import deform_bend_mesh,partition
from freeform_tools_mesh_ffd import validate,edge_data,refine
from freeform_tools_mesh_axial import mesh_frame

P=np.array([[0,0,0],[10,0,0],[10,8,0],[0,8,0],[0,0,50],[10,0,50],[10,8,50],[0,8,50]],float)
F=np.array([[0,2,1],[0,3,2],[4,5,6],[4,6,7],[0,1,5],[0,5,4],[1,2,6],[1,6,5],[2,3,7],[2,7,6],[3,0,4],[3,4,7]])
def euler(p,f):return len(p)-len(edge_data(f)[1])+len(f)
class MeshBend(unittest.TestCase):
    def check_field(self,field,p=P,f=F):
        before=p.copy();faces=f.copy()
        q,g,info=deform_bend_mesh(p,f,field)
        validate(q,g);self.assertEqual(euler(q,g),euler(p,f))
        np.testing.assert_array_equal(p,before);np.testing.assert_array_equal(f,faces)
        self.assertLessEqual(info['error'],info['tolerance'])
        self.assertGreater(len(g),len(f))
        return q,g,info
    def test_total_and_successive(self):
        for direction in ([1,0,0],[0,1,0]):
            q,g,_=self.check_field(BendField(*mesh_frame(P,2),60,direction))
            self.check_field(BendField(*mesh_frame(q,2),-25,[1,0,0]),q,g)
    def test_rigid_parallel(self):
        for reverse in (False,True):
            field=ProtectedBendField(*mesh_frame(P,2,reverse),45,[1,0,0],.22,.81)
            self.rigid(field)
    def rigid(self,field):
        p,f=partition(P,F,field)
        q,g,_=self.check_field(field)
        np.testing.assert_allclose(q[:len(p)],field(p),atol=1e-10)
        if isinstance(field,FreePlaneField):
            a,b=field.distances(p);fixed=a<=1e-10;mobile=b<=1e-10
        else:
            t=(p-field.base)@field.axis;fixed=t<=1e-10;mobile=t>=field.length-1e-10
        np.testing.assert_allclose(q[:len(p)][fixed],p[fixed],atol=1e-10)
        x,y=p[mobile],q[:len(p)][mobile]
        np.testing.assert_allclose(np.linalg.norm(x[:,None]-x,axis=-1),np.linalg.norm(y[:,None]-y,axis=-1),atol=1e-10)
    def test_independent(self):
        self.rigid(FreePlaneField([5,4,10],[.2,0,1],[5,4,40],[-.25,.1,-1],35,[1,0,0]))
    def test_identity_budget(self):
        q,g,i=deform_bend_mesh(P,F,BendField(*mesh_frame(P,2),0,[1,0,0]))
        np.testing.assert_array_equal(q,P);np.testing.assert_array_equal(g,F)
        q,g,i=deform_bend_mesh(P,F,BendField(*mesh_frame(P,2),30,[1,0,0]),tolerance=.00001,limit=12)
        self.assertTrue(i['warnings']);validate(q,g)
    def test_bad_geometry(self):
        with self.assertRaises(ValueError):deform_bend_mesh(P,F[:-1],BendField(*mesh_frame(P,2),20,[1,0,0]))
        with self.assertRaises(ValueError):deform_bend_mesh(P,F,BendField(*mesh_frame(P,0),180,[0,0,1]))
        with self.assertRaises(ValueError):deform_bend_mesh(P,F,FreePlaneField([5,4,-10],[0,0,1],[5,4,40],[0,0,-1],20,[1,0,0]))
if __name__=='__main__':unittest.main()
