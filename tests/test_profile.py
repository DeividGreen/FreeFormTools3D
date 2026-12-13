import ast
import math
import unittest
from pathlib import Path
from types import SimpleNamespace
from freeform_tools_profile_math import *

class FrameTests(unittest.TestCase):
    def assertVec(self,a,b):
        for x,y in zip(a,b): self.assertAlmostEqual(x,y,places=9)
    def test_x(self):
        x,y,z,fb=frame((1,0,0)); self.assertVec(x,(0,1,0)); self.assertVec(y,(0,0,1)); self.assertVec(z,(1,0,0)); self.assertFalse(fb)
    def test_vertical(self):
        x,y,z,fb=frame((0,0,1)); self.assertTrue(fb); self.assertVec(cross(x,y),z)
    def test_negative_vertical(self):
        x,y,z,fb=frame((0,0,-1)); self.assertTrue(fb); self.assertVec(cross(x,y),z)
    def test_orthonormal(self):
        for tangent in [(1,2,3),(-1,5,0),(0,1,1),(3,-6,9)]:
            for ref in REFERENCES:
                for r in [-180,-45,0,37,90,360]:
                    x,y,z,_=frame(tangent,ref,r); self.assertVec(cross(x,y),z)
                    for v in (x,y,z): self.assertAlmostEqual(norm(v),1)
                    for u,v in [(x,y),(y,z),(x,z)]: self.assertAlmostEqual(dot(u,v),0)
    def test_roll(self):
        x,y,z,_=frame((1,0,0),REFERENCES[0],90); self.assertVec(x,(0,0,1)); self.assertVec(y,(0,-1,0))
    def test_invalid_tangent(self):
        with self.assertRaises(ValueError): frame((0,0,0))
    def test_invalid_nan(self):
        with self.assertRaises(ValueError): frame((math.nan,0,1))

class StationTests(unittest.TestCase):
    def test_start(self): self.assertEqual(station([30,40,50],MODES[0],0),(0,0.,0.,120))
    def test_end(self): self.assertEqual(station([30,40,50],MODES[0],100),(2,50,120,120))
    def test_percent(self): self.assertEqual(station([30,40,50],MODES[0],50),(1,30.,60.,120))
    def test_distance(self): self.assertEqual(station([30,40,50],MODES[1],80),(2,10,80,120))
    def test_joint(self): self.assertEqual(station([30,40,50],MODES[1],30),(1,0.,30,120))
    def test_outside(self):
        for mode,v in [(MODES[0],101),(MODES[1],-1),(MODES[1],121),(MODES[1],math.nan)]:
            with self.assertRaises(ValueError): station([30,40,50],mode,v)
    def test_degenerate(self):
        for lengths in ([],[0],[1,0],[math.inf]):
            with self.assertRaises(ValueError): station(lengths,MODES[0],50)
    def test_chain(self): self.assertEqual(chain_directions([((0,0,0),(1,0,0)),((2,0,0),(1,0,0)),((2,0,0),(3,0,0))]),[False,True,False])
    def test_reversed_first(self): self.assertEqual(chain_directions([((1,0,0),(0,0,0)),((1,0,0),(2,0,0))]),[True,False])
    def test_disconnected(self):
        with self.assertRaises(ValueError): chain_directions([((0,0,0),(1,0,0)),((2,0,0),(3,0,0))])
    def test_closed(self):
        with self.assertRaises(ValueError): chain_directions([((0,0,0),(1,0,0)),((1,0,0),(0,0,0))])

# Exercise the exact sampling wrapper with OpenCascade adapters using the
# same parameter/arc-length/tangent semantics as FreeCAD's C++ methods.
try:
    from OCP.BRepAdaptor import BRepAdaptor_Curve
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge
    from OCP.GCPnts import GCPnts_AbscissaPoint
    from OCP.gp import gp_Pnt,gp_Vec,gp_Dir,gp_Ax2,gp_Circ
    from OCP.GeomAPI import GeomAPI_Interpolate
    from OCP.TColgp import TColgp_HArray1OfPnt
    HAS_OCC=True
except ImportError: HAS_OCC=False

class EdgeAdapter:
    def __init__(self,edge):
        self.ad=BRepAdaptor_Curve(edge); self.FirstParameter=self.ad.FirstParameter(); self.LastParameter=self.ad.LastParameter(); self.Length=GCPnts_AbscissaPoint.Length_s(self.ad)
    @staticmethod
    def asvec(v): return SimpleNamespace(x=v.X(),y=v.Y(),z=v.Z())
    def valueAt(self,u): return self.asvec(self.ad.Value(u))
    def tangentAt(self,u):
        p=gp_Pnt(); v=gp_Vec(); self.ad.D1(u,p,v); v.Normalize(); return self.asvec(v)
    def getParameterByLength(self,d):
        a=GCPnts_AbscissaPoint(self.ad,d,self.FirstParameter); assert a.IsDone(); return a.Parameter()

@unittest.skipUnless(HAS_OCC,'Optional OCP bindings not installed')
class KernelTests(unittest.TestCase):
    def sample(self,edges,mode,val,reverse=False):
        tree=ast.parse((Path(__file__).resolve().parents[1]/'freeform_tools_profile_object.py').read_text()); nodes=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ('xyz','sample_path')]
        env=dict(ordered_path=lambda obj:edges,station=station,mul=mul); exec(compile(ast.Module(body=nodes,type_ignores=[]),'profile','exec'),env)
        return env['sample_path'](None,mode,val,reverse)
    def line(self,a,b): return EdgeAdapter(BRepBuilderAPI_MakeEdge(gp_Pnt(*a),gp_Pnt(*b)).Edge())
    def assertVec(self,a,b):
        for x,y in zip(a,b): self.assertAlmostEqual(x,y,places=7)
    def test_spatial_line(self):
        edge=self.line((0,0,0),(10,20,20)); p,t,d,L=self.sample([(edge,False)],MODES[0],50); self.assertVec(p,(5,10,10)); self.assertVec(t,(1/3,2/3,2/3)); self.assertAlmostEqual(L,30)
    def test_chain(self):
        a=self.line((0,0,0),(30,0,0)); b=self.line((30,40,0),(30,0,0)); c=self.line((30,40,0),(30,40,50)); edges=[(a,False),(b,True),(c,False)]
        p,t,d,L=self.sample(edges,MODES[0],50); self.assertVec(p,(30,30,0)); self.assertVec(t,(0,1,0)); self.assertAlmostEqual(L,120)
    def test_reverse(self):
        a=self.line((0,0,0),(30,0,0)); b=self.line((30,0,0),(30,40,0)); p,t,d,L=self.sample([(a,False),(b,False)],MODES[1],10,True); self.assertVec(p,(30,30,0)); self.assertVec(t,(0,-1,0))
    def test_arc(self):
        c=gp_Circ(gp_Ax2(gp_Pnt(0,0,0),gp_Dir(0,0,1)),10); e=EdgeAdapter(BRepBuilderAPI_MakeEdge(c,0,math.pi/2).Edge()); p,t,d,L=self.sample([(e,False)],MODES[0],50); v=math.sqrt(50); self.assertVec(p,(v,v,0)); self.assertVec(t,(-math.sqrt(.5),math.sqrt(.5),0)); self.assertAlmostEqual(L,5*math.pi)
    def test_spline(self):
        a=TColgp_HArray1OfPnt(1,5)
        for i,p in enumerate([(0,0,0),(30,15,20),(55,40,-5),(90,20,20),(120,0,0)],1): a.SetValue(i,gp_Pnt(*p))
        i=GeomAPI_Interpolate(a,False,1e-7); i.Perform(); e=EdgeAdapter(BRepBuilderAPI_MakeEdge(i.Curve()).Edge()); p,t,d,L=self.sample([(e,False)],MODES[0],35); x,y,z,_=frame(t,REFERENCES[0],23); self.assertAlmostEqual(dot(x,t),0); self.assertAlmostEqual(dot(y,t),0); self.assertAlmostEqual(d,L*.35); self.assertVec(z,t)
