import ast
import math
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
from freeform_tools_spline_math import knot_data, sample_curve

P=[(0,0,0),(20,0,40),(50,30,10),(80,40,0),(100,10,20)]
BASE=Path(__file__).resolve().parents[1]

def load_defs(file,names,env):
    tree=ast.parse((BASE/file).read_text(encoding='utf-8'))
    nodes=[n for n in tree.body if isinstance(n,(ast.ClassDef,ast.FunctionDef)) and n.name in names]
    exec(compile(ast.Module(body=ast.parse("from freeform_tools_i18n import text as _fftr, texts as _fflist, add_choices as _ffchoices, choice as _ffchoice").body+nodes,type_ignores=[]),file,'exec'),env)
    return env

class KnotTests(unittest.TestCase):
    def test_degree_clamped(self): self.assertEqual(knot_data(3,3),(2,[3,3],[0.,1.]))
    def test_cubic(self): self.assertEqual(knot_data(5,3),(3,[4,1,4],[0.,.5,1.]))
    def test_knots_consistent(self):
        for n in range(2,30):
            for p in (2,3,4,5):
                degree,mults,knots=knot_data(n,p)
                self.assertEqual(sum(mults),n+degree+1)
                self.assertEqual(len(mults),len(knots))
                self.assertEqual(mults[0],degree+1); self.assertEqual(mults[-1],degree+1)
                self.assertTrue(all(b>a for a,b in zip(knots,knots[1:])))
    def test_invalid_count(self):
        for n in (0,1,-1,2.5):
            with self.assertRaises(ValueError): knot_data(n)
    def test_invalid_degree(self):
        for p in (0,1,6):
            with self.assertRaises(ValueError): knot_data(5,p)

class SampleTests(unittest.TestCase):
    def test_endpoints(self):
        for p in (2,3,4,5):
            q=sample_curve(P,p); self.assertEqual(q[0],P[0]); self.assertEqual(q[-1],P[-1]); self.assertEqual(len(q),97)
    def test_quadratic_bezier(self):
        q=sample_curve([(0,0,0),(10,20,30),(20,0,0)],2,2)
        self.assertEqual(q[1],(10,10,15))
    def test_cubic_bezier(self):
        q=sample_curve(P[:4],3,2)
        self.assertEqual(q[1],tuple((a+3*b+3*c+d)/8 for a,b,c,d in zip(*P[:4])))
    def test_line(self): self.assertEqual(sample_curve([(0,0,0),(10,20,30)],3,2)[1],(5,10,15))
    def test_convex_hull_bounds(self):
        for p in sample_curve(P):
            for i,v in enumerate(p): self.assertTrue(min(x[i] for x in P)-1e-10<=v<=max(x[i] for x in P)+1e-10)
    def test_translation(self):
        d=(14,-23,41); q=sample_curve([tuple(a+b for a,b in zip(p,d)) for p in P])
        for a,b in zip(sample_curve(P),q):
            for x,y,z in zip(a,b,d): self.assertAlmostEqual(x+z,y)
    def test_internal_pole_not_interpolated(self): self.assertTrue(all(math.dist(p,P[1])>1 for p in sample_curve(P)))
    def test_invalid_coordinates(self):
        with self.assertRaises(ValueError): sample_curve([(0,0,0),(float('nan'),0,0)])
    def test_deformation_changes_curve_not_endpoints(self):
        p=P[:]; p[2]=(50,30,60); a=sample_curve(P); b=sample_curve(p)
        self.assertEqual(a[0],b[0]); self.assertEqual(a[-1],b[-1]); self.assertGreater(b[48][2],a[48][2])

class ObjectTests(unittest.TestCase):
    def setUp(self):
        self.part=Mock(); self.edge=Mock(); self.edge.isNull.return_value=False; self.edge.isValid.return_value=True; self.edge.Length=20
        self.curve=self.part.BSplineCurve.return_value; self.curve.toShape.return_value=self.edge
        self.env=load_defs('freeform_tools_spline_object.py',['build_edge','SplineProxy','is_spline','linked_splines'],dict(Part=self.part,knot_data=knot_data,TYPE='FFT3D_BSpline'))
    def test_exact_kernel_arguments(self):
        self.assertEqual(self.env['build_edge'](P,3),(self.edge,3)); self.curve.buildFromPolesMultsKnots.assert_called_once_with(P,[4,1,4],[0.,.5,1.],False,3)
    def test_invalid_edge(self):
        self.edge.isValid.return_value=False
        with self.assertRaises(ValueError): self.env['build_edge'](P,3)
    def test_link_filter(self):
        wire=SimpleNamespace(InList=[]); curve=SimpleNamespace(Proxy=SimpleNamespace(Type='FFT3D_BSpline'),PropertiesList=['ControlPolygon'],ControlPolygon=wire); wire.InList=[curve,SimpleNamespace(Proxy=None)]
        self.assertEqual(self.env['linked_splines'](wire),[curve])
    def test_execute_regenerates(self):
        place=Mock(); place.multVec.side_effect=lambda p:p; place.inverse.return_value=place
        wire=SimpleNamespace(Proxy=SimpleNamespace(Type='Wire'),Closed=False,Points=P,Placement=place)
        obj=SimpleNamespace(ControlPolygon=wire,Placement=place,Degree=3,EffectiveDegree=0)
        proxy=self.env['SplineProxy'].__new__(self.env['SplineProxy']); proxy.execute(obj)
        self.assertIs(obj.Shape,self.edge); self.assertEqual(obj.EffectiveDegree,3)
        wire.Points=P[:3]; proxy.execute(obj); self.assertEqual(obj.EffectiveDegree,2)
    def test_missing_control_clears_shape(self):
        obj=SimpleNamespace(ControlPolygon=None)
        proxy=self.env['SplineProxy'].__new__(self.env['SplineProxy'])
        with self.assertRaises(ValueError): proxy.execute(obj)
        self.assertIs(obj.Shape,self.part.Shape.return_value)

if __name__=='__main__': unittest.main()
