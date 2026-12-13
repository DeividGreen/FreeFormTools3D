import unittest
import numpy as np
from freeform_tools_smooth_local_core import profile,spline_data,smooth_extrude
from freeform_tools_general_edit_core import basis,Model
from freeform_tools_curved_local_core import inset
from freeform_tools_conform import conform
from freeform_tools_uv_core import partition
from test_curved_local import CAD,HAS
if HAS:
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder

class Math(unittest.TestCase):
    def test_profile_exact(self):
        t=np.linspace(0,1,1001)
        for s in (.1,.4,.5,.7,.8):
            k,m,u,inv=spline_data(8,s)
            np.testing.assert_allclose(basis(k,m,t)@(inv@profile(u,s)),profile(t,s),atol=1e-12)
            self.assertEqual(profile(0,s),0);self.assertEqual(profile(1,s),0);self.assertEqual(profile(.5,s),1)
            self.assertLess(float(profile(1e-6,s))/1e-6,.001)

@unittest.skipUnless(HAS,'OCP unavailable')
class Kernel(unittest.TestCase):
    def setUp(self):
        self.c=CAD();self.s=partition(self.c,BRepPrimAPI_MakeCylinder(4,10).Shape(),[0],4,2)[0]
    def check(self,s,index,d,scale=.5):
        c=self.c;r,i=smooth_extrude(c,s,index,d,scale)
        self.assertFalse(c.bop_error(r));self.assertEqual(len(c.faces(r)),len(c.faces(s))+8)
        self.assertLessEqual(i['rim'],4e-8);self.assertLessEqual(i['angle'],.5)
        self.assertGreater((c.volume(r)-c.volume(s))*d,0)
        print('smooth relief',d,scale,i)
        return r
    def test_relief(self):self.check(self.s,0,.5)
    def test_depression(self):self.check(self.s,0,-.5)
    def test_wide_plateau(self):self.check(self.s,0,.2,.7)
    def test_segmented(self):
        c=self.c;r=inset(c,self.s,0,.7);i=next(i for i,f in enumerate(c.faces(r)) if not c.planar(f) and c.rectangular(f) and len(c.face_edges(f))>4);self.check(r,i,.15)
    def test_bspline(self):
        c=self.c;m=Model(c,self.s);r,_=m.build_modifier(lambda p:p+np.array([.02,0,0])*p[...,2,None],'test');i=next(i for i,f in enumerate(c.faces(r)) if not c.planar(f) and c.rectangular(f));self.check(r,i,.2,.4)
    def test_nonuniform_polynomial(self):
        from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge,BRepBuilderAPI_MakeWire,BRepBuilderAPI_MakeFace,BRepBuilderAPI_NurbsConvert
        from OCP.BRepPrimAPI import BRepPrimAPI_MakePrism
        from OCP.gp import gp_Pnt,gp_Vec
        c=self.c;p=np.array([[0,0,0],[.6,.3,0],[1.2,-.25,0],[2.,.4,0],[2.8,-.25,0],[3.4,.15,0],[4,0,0]])
        e=c.make_edge(p,[0.,.217,.467,.781,1.],[4,1,1,1,4]);w=BRepBuilderAPI_MakeWire();w.Add(e)
        for a,b in [(p[-1],(4,4,0)),((4,4,0),(0,4,0)),((0,4,0),p[0])]:w.Add(BRepBuilderAPI_MakeEdge(gp_Pnt(*a),gp_Pnt(*b)).Edge())
        s=BRepBuilderAPI_NurbsConvert(BRepPrimAPI_MakePrism(BRepBuilderAPI_MakeFace(w.Wire()).Face(),gp_Vec(0,0,4)).Shape(),True).Shape()
        i=next(i for i,f in enumerate(c.faces(s)) if c.polynomial_spline(f) and len(c.polynomial_spline(f)[0][0])>2)
        for dist in (.27193,-.27193):
            r,info=smooth_extrude(c,s,i,dist,.65)
            self.assertTrue(info['native_knots']);self.assertLess(info['rim'],1e-10);self.assertLess(info['error'],1e-10);self.assertFalse(c.bop_error(r));self.assertEqual(len(c.faces(r)),len(c.faces(s))+8)
            self.assertGreater((c.volume(r)-c.volume(s))*dist,0)
    def test_rational_cylinder(self):
        from OCP.BRepBuilderAPI import BRepBuilderAPI_NurbsConvert
        c=self.c;s=BRepBuilderAPI_NurbsConvert(self.s,True).Shape()
        i=next(i for i,f in enumerate(c.faces(s)) if c.rectangular(f) and c.native_relief_data(f,c.bounds_uv(f)) is not None and c.native_relief_data(f,c.bounds_uv(f))[2] is not None)
        for d in (.17193,-.17193):
            r,info=smooth_extrude(c,s,i,d,.5)
            self.assertTrue(info['native_knots']);self.assertTrue(info['rational']);self.assertLess(info['rim'],1e-10);self.assertLess(info['error'],1e-10);self.assertFalse(c.bop_error(r));self.assertEqual(len(c.faces(r)),len(c.faces(s))+8)
            print('rational relief',d,info)
    def test_high_degree(self):
        from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge,BRepBuilderAPI_MakeWire,BRepBuilderAPI_MakeFace,BRepBuilderAPI_NurbsConvert
        from OCP.BRepPrimAPI import BRepPrimAPI_MakePrism
        from OCP.gp import gp_Pnt,gp_Vec
        from OCP.Geom import Geom_BSplineCurve
        from OCP.TColgp import TColgp_Array1OfPnt
        c=self.c;p=np.array([[0,0,0],[.6,.3,0],[1.2,-.25,0],[2.,.4,0],[2.8,-.25,0],[3.4,.15,0],[4,0,0]])
        a=TColgp_Array1OfPnt(1,len(p));k,m=c.arrays([0.,.217,.467,.781,1.],[4,1,1,1,4])
        for j,x in enumerate(p,1):a.SetValue(j,gp_Pnt(*x))
        curve=Geom_BSplineCurve(a,k,m,3,False);curve.IncreaseDegree(5)
        e=BRepBuilderAPI_MakeEdge(curve).Edge();w=BRepBuilderAPI_MakeWire();w.Add(e)
        for a,b in [(p[-1],(4,4,0)),((4,4,0),(0,4,0)),((0,4,0),p[0])]:w.Add(BRepBuilderAPI_MakeEdge(gp_Pnt(*a),gp_Pnt(*b)).Edge())
        s=BRepBuilderAPI_NurbsConvert(BRepPrimAPI_MakePrism(BRepBuilderAPI_MakeFace(w.Wire()).Face(),gp_Vec(0,0,4)).Shape(),True).Shape()
        i=next(i for i,f in enumerate(c.faces(s)) if c.polynomial_spline(f) and max(a[2] for a in c.polynomial_spline(f))==5)
        for d in (.17193,-.17193):
            r,info=smooth_extrude(c,s,i,d,.5)
            self.assertTrue(info['native_knots']);self.assertEqual(max(info['degree']),5);self.assertLess(info['rim'],1e-10);self.assertLess(info['error'],1e-10);self.assertFalse(c.bop_error(r));print('degree 5 relief',d,info)
    def test_reedit(self):
        c=self.c;r=self.check(self.s,0,.5);m=Model(c,conform(c,r));p=m.points.copy();p[np.argmax(p[:,0]+p[:,1]),2]+=.05;r,_=m.build(p);self.assertFalse(c.bop_error(r))
    def test_reedit_smooth(self):
        c=self.c;r=self.check(self.s,0,.5);m=Model(c,conform(c,r));p=m.points.copy();p[np.argmax(p[:,0]+p[:,1]),2]+=.05;r,i=m.build(p,smooth=True);self.assertFalse(c.bop_error(r));self.assertLessEqual(i['max_angle'],2.);print('smooth reedit',i)
    def test_invalid(self):
        for d,k in [(0,.5),(float('nan'),.5),(.1,.99),(-20,.5)]:
            with self.assertRaises(ValueError):smooth_extrude(self.c,self.s,0,d,k)
