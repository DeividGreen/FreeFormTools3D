import ast
import math
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
from freeform_tools_interpolation_math import MODES, TYPE, prepare, linked_interpolated, normalized

P=[(0,0,0),(30,15,20),(55,40,-5),(90,20,20),(120,0,0)]
BASE=Path(__file__).resolve().parents[1]

class DirectionTests(unittest.TestCase):
    def test_auto(self):
        pts,vs,flags=prepare(P); self.assertEqual(pts,P); self.assertFalse(any(flags)); self.assertEqual(vs,[(0.,0.,0.)]*len(P))
    def test_segment(self):
        _,vs,flags=prepare(P,MODES[1],MODES[1]); self.assertEqual(flags,[True,False,False,False,True]); self.assertEqual(vs[0],normalized((30,15,20))); self.assertEqual(vs[-1],normalized((30,-20,-20)))
    def test_manual(self):
        _,vs,flags=prepare(P,MODES[2],MODES[2],(0,0,20),(0,-3,0)); self.assertEqual(vs[0],(0,0,1)); self.assertEqual(vs[-1],(0,-1,0)); self.assertEqual(sum(flags),2)
    def test_one_end(self):
        for sm,em,flags in [(MODES[0],MODES[1],[False]*4+[True]),(MODES[1],MODES[0],[True]+[False]*4)]: self.assertEqual(prepare(P,sm,em)[2],flags)
    def test_translation(self):
        shift=(100,20,-30); q=[tuple(a+b for a,b in zip(p,shift)) for p in P]; self.assertEqual(prepare(P,MODES[1],MODES[1])[1:],prepare(q,MODES[1],MODES[1])[1:])
    def test_reject_duplicate(self):
        for q in [P[:2],P+[P[0]],P+[(math.nan,0,0)],P[:2]+[(1,2)]]:
            with self.assertRaises(ValueError): prepare(q)
    def test_invalid_manual(self):
        for p in [(0,0,0),(math.inf,0,0),(1,2)]:
            with self.assertRaises(ValueError): prepare(P,MODES[2],start=p)
    def test_ignore_inactive_vector(self): self.assertFalse(any(prepare(P,start=(0,0,0))[2]))
    def test_bad_mode(self):
        with self.assertRaises(ValueError): prepare(P,'unknown')
    def test_link(self):
        wire=SimpleNamespace(InList=[]); o=SimpleNamespace(Proxy=SimpleNamespace(Type=TYPE),ControlPolygon=wire,PropertiesList=['ControlPolygon']); wire.InList=[o,SimpleNamespace(Proxy=None)]; self.assertEqual(linked_interpolated(wire),[o])

class WrapperTests(unittest.TestCase):
    def setUp(self):
        tree=ast.parse((BASE/'freeform_tools_interpolation_object.py').read_text()); node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='build_edge'); self.part=Mock(); self.curve=self.part.BSplineCurve.return_value; self.edge=self.curve.toShape.return_value; self.edge.isNull.return_value=False; self.edge.isValid.return_value=True; self.edge.Length=20
        env=dict(App=SimpleNamespace(Vector=lambda *p:p),Part=self.part,MODES=MODES,prepare=prepare); exec(compile(ast.Module(body=[node],type_ignores=[]),'interpolation','exec'),env); self.build=env['build_edge']
    def test_auto_kernel(self):
        self.assertIs(self.build(P),self.edge); self.curve.interpolate.assert_called_once_with(Points=P,PeriodicFlag=False,Tolerance=1e-7)
    def test_single_tangent_kernel(self):
        self.build(P,MODES[2],MODES[0],(0,0,2)); kw=self.curve.interpolate.call_args.kwargs; self.assertEqual(kw['TangentFlags'],[True,False,False,False,False]); self.assertEqual(kw['Tangents'][0],(0,0,1)); self.assertIs(kw['Scale'],True)
    def test_invalid_edge(self):
        self.edge.isValid.return_value=False
        with self.assertRaises(ValueError): self.build(P)

try:
    from OCP.GeomAPI import GeomAPI_Interpolate, GeomAPI_ProjectPointOnCurve
    from OCP.TColgp import TColgp_HArray1OfPnt,TColgp_Array1OfVec
    from OCP.TColStd import TColStd_HArray1OfBoolean
    from OCP.gp import gp_Pnt,gp_Vec
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge
    from OCP.BRepCheck import BRepCheck_Analyzer
    HAS_OCC=True
except ImportError: HAS_OCC=False

@unittest.skipUnless(HAS_OCC,'Optional OpenCascade Python bindings not installed')
class KernelTests(unittest.TestCase):
    def run_case(self,p,sm,em,s=(1,0,0),e=(1,0,0)):
        pts,vs,flags=prepare(p,sm,em,s,e); n=len(pts); arr=TColgp_HArray1OfPnt(1,n); tang=TColgp_Array1OfVec(1,n); fl=TColStd_HArray1OfBoolean(1,n)
        for i,(q,v,f) in enumerate(zip(pts,vs,flags),1): arr.SetValue(i,gp_Pnt(*q)); tang.SetValue(i,gp_Vec(*v)); fl.SetValue(i,f)
        interp=GeomAPI_Interpolate(arr,False,1e-7)
        if any(flags): interp.Load(tang,fl,True)
        interp.Perform(); self.assertTrue(interp.IsDone()); c=interp.Curve(); edge=BRepBuilderAPI_MakeEdge(c).Edge(); self.assertTrue(BRepCheck_Analyzer(edge).IsValid())
        for q in p:
            proj=GeomAPI_ProjectPointOnCurve(gp_Pnt(*q),c); self.assertGreater(proj.NbPoints(),0); self.assertLess(proj.LowerDistance(),1e-6)
        for i,u in [(0,c.FirstParameter()),(-1,c.LastParameter())]:
            if flags[i]:
                point=gp_Pnt(); d=gp_Vec(); c.D1(u,point,d); d.Normalize(); self.assertGreater(d.Dot(gp_Vec(*vs[i])),1-1e-8)
    def test_auto(self): self.run_case(P,MODES[0],MODES[0])
    def test_manual_both(self): self.run_case(P,MODES[2],MODES[2],(1,0,0),(1,0,0))
    def test_segment_both(self): self.run_case(P,MODES[1],MODES[1])
    def test_single_start(self): self.run_case(P,MODES[2],MODES[0],(1,0,0))
    def test_single_end(self): self.run_case(P,MODES[0],MODES[2],e=(1,0,0))
    def test_three(self): self.run_case(P[:3],MODES[1],MODES[1])
    def test_moved_nodes(self): self.run_case(P[:2]+[(55,40,50)]+P[3:],MODES[1],MODES[1])
