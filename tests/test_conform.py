import unittest
import numpy as np
from freeform_tools_conform import conform
from freeform_tools_general_edit_core import Model,linear_parts
from test_general_edit import Adapter,HAS
if HAS:
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder,BRepPrimAPI_MakeBox
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut
    from freeform_tools_uv_core import partition

@unittest.skipUnless(HAS,'OCP unavailable')
class Conform(unittest.TestCase):
    def setUp(self):self.c=Adapter()
    def cylinder(self):return BRepPrimAPI_MakeCylinder(10,30).Shape()
    def test_no_change_curved_only(self):
        s=partition(self.c,self.cylinder(),[0],4,3)[0];self.assertIs(conform(self.c,s),s)
    def test_cylinder_all(self):
        c=self.c;s=partition(c,self.cylinder(),range(3),4,3)[0];self.assertEqual(len(c.faces(s)),36)
        with self.assertRaises(ValueError):Model(c,s)
        r=conform(c,s);self.assertEqual(len(c.faces(r)),60);self.assertAlmostEqual(c.adaptive_volume(s),c.adaptive_volume(r),delta=1e-5);self.assertFalse(c.bop_error(r));self.assertIs(conform(c,r),r)
        m=Model(c,r);p=m.points.copy();i=np.where((abs(p[:,2]-10)<1e-6)&(p[:,0]>9))[0][0];p[i,0]+=1
        out,info=m.build(p);self.assertFalse(c.bop_error(out));self.assertLessEqual(info['error'],info['tolerance'])
        self.assertEqual(len(c.faces(out)),60);m2=Model(c,out);p2=m2.points.copy();i=np.argmin(np.linalg.norm(p2-p[i],axis=1));p2[i,0]+=.1;out,_=m2.build(p2);self.assertFalse(c.bop_error(out))
    def test_ring_scale(self):
        c=self.c;s=partition(c,self.cylinder(),range(3),4,3)[0];m=Model(c,conform(c,s));p=m.points.copy();ids=tuple(np.where(abs(p[:,2]-10)<1e-6)[0]);p[list(ids),:2]*=1.1
        out,_=m.build(p,linear_parts(m.points,ids,(0.,0.,0.),(1.1,1.1,1.)));self.assertFalse(c.bop_error(out))
    def test_tube_all(self):
        c=self.c;s=BRepAlgoAPI_Cut(self.cylinder(),BRepPrimAPI_MakeCylinder(6,30).Shape()).Shape();r=partition(c,s,range(len(c.faces(s))),4,3)[0];r2=conform(c,r);self.assertEqual(len(c.faces(r2)),100);self.assertAlmostEqual(c.adaptive_volume(r),c.adaptive_volume(r2),delta=1e-5)
        m=Model(c,r2);p=m.points.copy();i=np.where((p[:,2]>1)&(p[:,2]<29)&(p[:,0]>8))[0][0];p[i,0]+=.15;out,_=m.build(p);self.assertFalse(c.bop_error(out))
    def test_loft_all(self):
        from test_cap_edit import grip,CapCAD
        c=self.c;s=grip(CapCAD());r=partition(c,s,range(len(c.faces(s))),2,2)[0];r2=conform(c,r);self.assertEqual(len(c.faces(r2)),16)
        m=Model(c,r2);p=m.points.copy();i=np.where((p[:,2]>1)&(p[:,2]<p[:,2].max()-1))[0][0];p[i,0]+=.15;out,_=m.build(p);self.assertFalse(c.bop_error(out))
    def test_cap_planar_and_nonplanar(self):
        c=self.c;s=partition(c,self.cylinder(),[0],4,3)[0];m=Model(c,s)
        p=m.points.copy();i=np.argmax(p[:,2]+.01*p[:,0]);p[i,2]+=1;out,info=m.build(p);self.assertFalse(c.bop_error(out));self.assertLess(info['error'],info['tolerance']);self.assertEqual(len(c.faces(out)),len(m.faces))
        self.assertTrue(any(not c.planar(f) for f in c.faces(out) if all(abs(np.asarray(c.nodes(f))[:,2]-30)<1.1)))
    def test_limit(self):
        c=self.c;s=partition(c,self.cylinder(),range(3),4,3)[0]
        with self.assertRaisesRegex(ValueError,'supera'):conform(c,s,limit=40)
