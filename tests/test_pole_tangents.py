import math
import unittest
from freeform_tools_pole_tangent_math import adjust_poles, endpoint_data
from freeform_tools_spline_math import knot_data

P=[(0,0,0),(20,0,40),(50,30,10),(80,40,0),(100,10,20)]

class PoleTests(unittest.TestCase):
    def test_initial_data(self):
        a,b=endpoint_data(P); self.assertAlmostEqual(a[1],math.sqrt(2000)); self.assertAlmostEqual(b[1],math.sqrt(1700))
        self.assertAlmostEqual(math.hypot(*a[0]),1); self.assertAlmostEqual(math.hypot(*b[0]),1)
    def test_noop(self): self.assertEqual(adjust_poles(P,*endpoint_data(P)),P)
    def test_start(self): self.assertEqual(adjust_poles(P,((0,0,4),15)),[P[0],(0,0,15),*P[2:]])
    def test_end_forward(self): self.assertEqual(adjust_poles(P,end=((0,1,0),25)),[*P[:3],(100,-15,20),P[-1]])
    def test_both(self): self.assertEqual(adjust_poles(P,((1,0,0),20),((0,0,-1),10)),[P[0],(20,0,0),P[2],(100,10,30),P[-1]])
    def test_length_only(self):
        u,d=endpoint_data(P)[0]; q=adjust_poles(P,(u,d*2)); self.assertEqual(q[0],P[0]); self.assertAlmostEqual(math.dist(q[0],q[1]),d*2)
    def test_negative_direction(self): self.assertEqual(adjust_poles(P,((-1,0,0),20))[1],(-20,0,0))
    def test_three_one_end(self): self.assertEqual(adjust_poles(P[:3],((1,0,0),15)),[P[0],(15,0,0),P[2]])
    def test_three_conflicting(self):
        with self.assertRaises(ValueError): adjust_poles(P[:3],((1,0,0),15),((1,0,0),15))
    def test_three_compatible(self):
        p=[(0,0,0),(5,5,0),(10,0,0)]; self.assertEqual(adjust_poles(p,((1,0,0),5),((1,0,0),5)),[(0,0,0),(5,0,0),(10,0,0)])
    def test_two(self):
        with self.assertRaises(ValueError): endpoint_data(P[:2])
    def test_invalid_length(self):
        for d in [0,-1,math.inf,math.nan,1e-8]:
            with self.assertRaises(ValueError): adjust_poles(P,((1,0,0),d))
    def test_zero_direction(self):
        with self.assertRaises(ValueError): adjust_poles(P,((0,0,0),20))
    def test_duplicate(self):
        with self.assertRaises(ValueError): adjust_poles(P,((50,30,10),math.hypot(50,30,10)))
    def test_nonfinite_direction(self):
        with self.assertRaises(ValueError): adjust_poles(P,((math.inf,0,0),20))
    def test_translation_invariant(self):
        shift=(9,24,-33); s=lambda p:tuple(a+b for a,b in zip(p,shift)); setting=((0,0,1),12)
        self.assertEqual(adjust_poles([s(p) for p in P],setting),[s(p) for p in adjust_poles(P,setting)])

try:
    from OCP.Geom import Geom_BSplineCurve
    from OCP.TColgp import TColgp_Array1OfPnt
    from OCP.TColStd import TColStd_Array1OfReal,TColStd_Array1OfInteger
    from OCP.gp import gp_Pnt,gp_Vec
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge
    from OCP.BRepCheck import BRepCheck_Analyzer
    HAS_OCC=True
except ImportError: HAS_OCC=False

@unittest.skipUnless(HAS_OCC,'Optional OpenCascade Python bindings not installed')
class KernelTests(unittest.TestCase):
    def run_case(self,p,degree,s,e):
        q=adjust_poles(p,s,e); d,m,k=knot_data(len(q),degree)
        poles=TColgp_Array1OfPnt(1,len(q)); knots=TColStd_Array1OfReal(1,len(k)); mults=TColStd_Array1OfInteger(1,len(m))
        for i,v in enumerate(q,1): poles.SetValue(i,gp_Pnt(*v))
        for i,(a,b) in enumerate(zip(k,m),1): knots.SetValue(i,a); mults.SetValue(i,b)
        c=Geom_BSplineCurve(poles,knots,mults,d,False)
        self.assertTrue(BRepCheck_Analyzer(BRepBuilderAPI_MakeEdge(c).Edge()).IsValid())
        for idx,u in ((0,c.FirstParameter()),(-1,c.LastParameter())):
            pt=gp_Pnt(); deriv=gp_Vec(); c.D1(u,pt,deriv); deriv.Normalize()
            self.assertLess(pt.Distance(gp_Pnt(*p[idx])),1e-8)
            target=endpoint_data(q)[0 if idx==0 else 1][0]
            self.assertGreater(deriv.Dot(gp_Vec(*target)),1-1e-10)
    def test_degree_two(self): self.run_case(P,2,((0,0,1),15),((1,0,0),30))
    def test_degree_three(self): self.run_case(P,3,((0,0,1),15),((1,0,0),30))
    def test_degree_four(self): self.run_case(P,4,((0,0,1),15),((1,0,0),30))
    def test_degree_five(self): self.run_case(P+[(150,10,20)],5,((0,0,1),15),((1,0,0),30))
    def test_three(self): self.run_case(P[:3],3,((1,0,0),15),None)
