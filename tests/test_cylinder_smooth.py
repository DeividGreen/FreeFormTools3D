import math,unittest
from test_general_edit import Adapter,HAS
from freeform_tools_cylinder_smooth import smooth_cylinder
from freeform_tools_general_edit_core import Model
from freeform_tools_conform import conform
if HAS:
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder,BRepPrimAPI_MakeBox
    from OCP.BRepFilletAPI import BRepFilletAPI_MakeFillet
    from OCP.BRepAdaptor import BRepAdaptor_Curve,BRepAdaptor_Surface
    from OCP.GeomAbs import GeomAbs_Circle,GeomAbs_Cylinder
    from OCP.gp import gp_Ax2,gp_Pnt,gp_Dir

class CylinderAdapter(Adapter):
    def make_line(self,a,b):
        from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge
        return BRepBuilderAPI_MakeEdge(gp_Pnt(*a),gp_Pnt(*b)).Edge()
    def cylinder_rims(self,s):
        fs=self.faces(s);cs=[BRepAdaptor_Surface(f).Cylinder() for f in fs if BRepAdaptor_Surface(f).GetType()==GeomAbs_Cylinder]
        if len(fs)!=3 or len(cs)!=1:return None
        es=[e for e in self.edges(s) if BRepAdaptor_Curve(e).GetType()==GeomAbs_Circle]
        if len(es)!=2:return None
        c=[BRepAdaptor_Curve(e).Circle() for e in es];r=cs[0].Radius();h=c[0].Location().Distance(c[1].Location())
        if not math.isclose(self.volume(s),math.pi*r*r*h,rel_tol=1e-6):return None
        return r,h,es
    def round_rims(self,s,r,es):
        f=BRepFilletAPI_MakeFillet(s)
        for e in es:f.Add(r,e)
        f.Build()
        if not f.IsDone():raise ValueError('fillet failed')
        return f.Shape()

@unittest.skipUnless(HAS,'OCP unavailable')
class Kernel(unittest.TestCase):
    def setUp(self):self.c=CylinderAdapter()
    def run_case(self,s,strength):
        out,i=smooth_cylinder(self.c,s,range(3),2,2,strength,False,())
        self.assertEqual(i['method'],'cylinder_round');self.assertFalse(self.c.bop_error(out));self.assertLess(i['max_angle'],.1)
        self.assertLess(self.c.volume(out),self.c.volume(s));self.assertGreater(len(self.c.faces(out)),5)
        self.assertEqual(len(Model(self.c,conform(self.c,out)).faces),i['after'])
        print(i,flush=True);return out,i
    def test_round_full(self):
        s=BRepPrimAPI_MakeCylinder(2,10).Shape();out,i=self.run_case(s,1);self.assertAlmostEqual(i['radius'],1.)
    def test_half_and_short(self):
        s=BRepPrimAPI_MakeCylinder(5,2).Shape();out,i=self.run_case(s,.5);self.assertAlmostEqual(i['radius'],.25)
    def test_rotated(self):
        s=BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(4,8,-3),gp_Dir(1,2,3)),3,12).Shape();self.run_case(s,1)
    def test_round_reedit(self):
        import numpy as np
        s=BRepPrimAPI_MakeCylinder(2,10).Shape();out,i=self.run_case(s,1)
        m=Model(self.c,out);p=m.points.copy();j=np.argmin(abs(p[:,2]-5)+abs(p[:,0]-2));p[j,0]+=.05
        r,info=m.build(p,smooth=True)
        self.assertFalse(self.c.bop_error(r));self.assertLessEqual(info['error'],m.tol);self.assertLess(info['max_angle'],2.)
    def test_cap_quad_move_scale(self):
        import numpy as np
        from freeform_tools_math import transform_nodes
        from freeform_tools_general_edit_core import linear_parts
        s,_=self.run_case(BRepPrimAPI_MakeCylinder(2,10).Shape(),1)
        m=Model(self.c,s);self.assertEqual(len(m.faces),34)
        self.assertTrue(all(g is not None for g in m.samples(5)[2]))
        ids=tuple(np.where((m.points[:,2]>9.99)&(m.points[:,0]>.2))[0]);self.assertEqual(len(ids),2)
        for smooth in (False,True):
            for factors,delta in (((1.,1.,1.),(0,0,.2)),((1.1,1.1,1.1),(0,0,0))):
                p=transform_nodes(m.points,ids,delta=delta,factors=factors,radius=1.447)
                r,info=m.build(p,linear_parts(m.points,ids,(0,0,0),factors,1.447),smooth)
                self.assertLessEqual(info['error'],m.tol)
                if smooth:self.assertLess(info['max_angle'],2.)
                # build validates BOP before returning.
                self.assertEqual(len(self.c.faces(r)),len(m.faces))
    def test_dispatch_guards(self):
        s=BRepPrimAPI_MakeCylinder(2,10).Shape()
        for ids,strength,protect,manual in [(range(3),1,True,()),(range(3),1,False,(0,)),([0],1,False,()),(range(3),0,False,())]:
            self.assertIsNone(smooth_cylinder(self.c,s,ids,2,2,strength,protect,manual))
        b=BRepPrimAPI_MakeBox(2,2,2).Shape();self.assertIsNone(smooth_cylinder(self.c,b,range(6),2,2,1,False,()))
