import ast
import math
import unittest
from pathlib import Path
from types import SimpleNamespace
from freeform_tools_profile_math import *

class AnchorTests(unittest.TestCase):
    def assertVec(self,a,b):
        for x,y in zip(a,b): self.assertAlmostEqual(x,y,places=9)
    def test_origin(self): self.assertEqual(anchor_xy(ANCHORS[0]),(0,0))
    def test_box(self): self.assertEqual(anchor_xy(ANCHORS[1],(20,40,10,30)),(30,20))
    def test_centroid(self): self.assertEqual(anchor_xy(ANCHORS[2],centroid=(7,11)),(7,11))
    def test_custom(self): self.assertEqual(anchor_xy(ANCHORS[3],custom=(-3,25)),(-3,25))
    def test_vertex(self): self.assertEqual(anchor_xy(ANCHORS[4],vertex=(20,30)),(20,30))
    def test_invalid(self):
        for m in ['invalid',ANCHORS[1],ANCHORS[2],ANCHORS[4]]:
            with self.assertRaises(ValueError): anchor_xy(m)
        with self.assertRaises(ValueError): anchor_xy(ANCHORS[3],custom=(math.nan,0))
    def test_old_profile(self):
        p=(12,35,100); x,y,z,_=frame((2,3,4),roll=45)
        self.assertVec(profile_origin(p,x,y,(0,0),(0,0)),p)
    def test_anchor_on_path(self):
        p=(12,35,100); x,y,z,_=frame((2,3,4),roll=45); a=(30,20)
        o=profile_origin(p,x,y,a,(0,0)); self.assertVec(add(o,add(mul(x,a[0]),mul(y,a[1]))),p)
    def test_offsets_rolled(self):
        p=(12,35,100); a=(30,20); dx,dy=5,-3
        for tangent in [(1,0,0),(0,0,1),(2,3,4),(-2,-3,-4)]:
            for roll in (-180,-90,0,45,90,180):
                x,y,z,_=frame(tangent,roll=roll); o=profile_origin(p,x,y,a,(dx,dy)); q=add(o,add(mul(x,a[0]),mul(y,a[1]))); v=sub(q,p)
                self.assertAlmostEqual(dot(v,x),dx); self.assertAlmostEqual(dot(v,y),dy); self.assertAlmostEqual(dot(v,z),0)
    def test_invalid_offset(self):
        with self.assertRaises(ValueError): profile_origin((0,0,0),(1,0,0),(0,1,0),(0,0),(math.inf,0))

class CompatibilityTests(unittest.TestCase):
    def extract(self,*names,**env):
        tree=ast.parse((Path(__file__).resolve().parents[1]/'freeform_tools_profile_object.py').read_text()); nodes=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in names]; exec(compile(ast.Module(body=nodes,type_ignores=[]),'profile','exec'),env); return env
    def test_old_settings(self):
        obj=SimpleNamespace(Path=1,Kind='Círculo',SourceSketch=None,PositionMode=MODES[0],Percent=50,Reverse=False,ReferenceAxis=REFERENCES[0],Roll=SimpleNamespace(Value=0),Radius=SimpleNamespace(Value=5),Width=SimpleNamespace(Value=10),Height=SimpleNamespace(Value=6))
        f=self.extract('settings',MODES=MODES,ANCHORS=ANCHORS)['settings']; self.assertEqual(f(obj)[11:],(ANCHORS[0],0.,0.,1,0.,0.))
    def test_settings_new(self):
        obj=SimpleNamespace(Path=1,Kind='Círculo',SourceSketch=None,PositionMode=MODES[0],Percent=50,Reverse=False,ReferenceAxis=REFERENCES[0],Roll=SimpleNamespace(Value=0),Radius=SimpleNamespace(Value=5),Width=SimpleNamespace(Value=10),Height=SimpleNamespace(Value=6),AnchorMode=ANCHORS[3],AnchorX=-12,AnchorY=20,AnchorVertex=2,OffsetX=5,OffsetY=-3)
        f=self.extract('settings',MODES=MODES,ANCHORS=ANCHORS)['settings']; self.assertEqual(f(obj)[11:],(ANCHORS[3],-12.,20.,2,5.,-3.))
    def test_vertex_index(self):
        f=self.extract('section_anchor',ANCHORS=ANCHORS,anchor_xy=anchor_xy,sketch_vertices=lambda s:[(3,4,0),(8,9,0)])['section_anchor']; self.assertEqual(f(None,None,ANCHORS[4],0,0,2),(8,9))
        for index in (0,3,-1):
            with self.assertRaises(ValueError): f(None,None,ANCHORS[4],0,0,index)
    def test_migration_idempotent(self):
        class Obj:
            def __init__(self): self.PropertiesList=[]
            def addProperty(self,typ,name,*args): self.PropertiesList.append(name)
        obj=Obj(); f=self.extract('ensure_anchor_properties',ANCHORS=ANCHORS)['ensure_anchor_properties']; f(obj); self.assertEqual(obj.AnchorMode,ANCHORS[0]); self.assertEqual(obj.OffsetY,0); obj.AnchorMode=ANCHORS[2]; obj.OffsetY=-3; f(obj); self.assertEqual(obj.AnchorMode,ANCHORS[2]); self.assertEqual(obj.OffsetY,-3); self.assertEqual(len(obj.PropertiesList),6)

try:
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakePolygon,BRepBuilderAPI_MakeFace
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps
    from OCP.gp import gp_Pnt
    HAS_OCC=True
except ImportError: HAS_OCC=False

@unittest.skipUnless(HAS_OCC,'Optional OCP bindings not installed')
class AreaTests(unittest.TestCase):
    extract=CompatibilityTests.extract
    # Use a real OCC face centroid for a displaced asymmetric triangle.
    def test_triangle_centroid(self):
        poly=BRepBuilderAPI_MakePolygon()
        for p in [(20,10,0),(50,10,0),(20,40,0)]: poly.Add(gp_Pnt(*p))
        poly.Close(); face=BRepBuilderAPI_MakeFace(poly.Wire()).Face(); props=GProp_GProps(); BRepGProp.SurfaceProperties_s(face,props); center=props.CentreOfMass()
        part=SimpleNamespace(Face=lambda s: SimpleNamespace(CenterOfMass=SimpleNamespace(x=center.X(),y=center.Y())))
        f=self.extract('section_anchor',ANCHORS=ANCHORS,anchor_xy=anchor_xy,Part=part)['section_anchor']; a=f(None,None,ANCHORS[2],0,0,1); self.assertAlmostEqual(a[0],30); self.assertAlmostEqual(a[1],20)
