import math
import unittest
from types import SimpleNamespace as NS
from unittest.mock import Mock, call
from freeform_tools_sweep_advanced import (parse_order, remap_loops, direction, encode_orders,
    decode_orders, object_options, ADVANCED_MODES)
from freeform_tools_sweep_api import build_pipe
from freeform_tools_hollow import hollow_sweep
import test_hollow as h

class SettingsTests(unittest.TestCase):
    def test_auto(self): self.assertEqual(parse_order('',3),(1,2,3))
    def test_manual(self): self.assertEqual(parse_order('3, 1, 2',3),(3,1,2))
    def test_invalid_orders(self):
        for s in ['1,1','0,1','1,3','1','a,2','1.5,2','1,2,']:
            with self.subTest(s=s),self.assertRaises(ValueError): parse_order(s,2)
    def test_permutation(self): self.assertEqual(remap_loops(['out','a','b','c'],[2,3,1]),['out','b','c','a'])
    def test_stale_count(self):
        with self.assertRaises(ValueError): remap_loops(['out','a'],[2,1])
    def test_legacy_defaults(self): self.assertEqual(object_options(NS()),dict(mode=ADVANCED_MODES[0],binormal=(0,0,1),guide=None,guide_reverse=False,orders={}))
    def test_roundtrip(self): self.assertEqual(decode_orders(encode_orders({'P2':(2,1),'P1':(1,2),'P3':None})),{'P1':[1,2],'P2':[2,1]})
    def test_bad_json(self):
        for text in ['[]','{"P":1}','{"P":[true]}']:
            with self.subTest(text=text),self.assertRaises(ValueError): decode_orders(text)
    def test_direction(self): self.assertEqual(direction((3,4,0)),(.6,.8,0.))
    def test_bad_direction(self):
        for v in [(0,0,0),(1,2),(math.nan,0,1)]:
            with self.subTest(v=v),self.assertRaises(ValueError): direction(v)
    def test_explicit_binormal(self):
        b=Mock(); part=NS(BRepOffsetAPI=NS(MakePipeShell=lambda _:b))
        build_pipe(part,'spine',[(0,('p','wire','pt'))],True,False,1,lambda p:p,frame=('binormal','axis'))
        self.assertEqual(b.method_calls[0],call.setBiNormalMode('axis')); b.setFrenetMode.assert_not_called()
    def test_explicit_guide(self):
        b=Mock(); part=NS(BRepOffsetAPI=NS(MakePipeShell=lambda _:b))
        build_pipe(part,'spine',[(0,('p','wire','pt'))],True,False,1,lambda p:p,frame=('guide','rail'))
        self.assertEqual(b.method_calls[0],call.setAuxiliarySpine('rail',True,0)); b.setFrenetMode.assert_not_called()
    def test_missing_binding(self):
        part=NS(BRepOffsetAPI=NS(MakePipeShell=lambda _:NS()))
        with self.assertRaisesRegex(ValueError,'binormal'):build_pipe(part,'spine',[],True,False,1,lambda p:p,frame=('binormal','axis'))

@unittest.skipUnless(h.HAS_OCC,'OCP not installed')
class RealGeometry(unittest.TestCase):
    def setUp(self): self.a=h.HollowOCC()
    def wire(self,a,b):return h.BRepBuilderAPI_MakeWire(h.BRepBuilderAPI_MakeEdge(h.gp_Pnt(*a),h.gp_Pnt(*b)).Edge()).Wire()
    def adapter(self):
        from OCP.BRepFill import BRepFill_NoContact
        class Pipe:
            def __init__(self,spine): self.b=h.BRepOffsetAPI_MakePipeShell(spine)
            def setFrenetMode(self,v):self.b.SetMode(v)
            def setBiNormalMode(self,v):self.b.SetMode(h.gp_Dir(*v))
            def setAuxiliarySpine(self,w,ratio,contact):self.b.SetMode(w,ratio,BRepFill_NoContact)
            def setTransitionMode(self,v):self.b.SetTransitionMode(h.BRepBuilderAPI_RightCorner)
            def add(self,w,v,c,r):self.b.Add(h.TopoDS.Wire_s(w.s),v,c,r)
            def isReady(self):return self.b.IsReady()
            def build(self):self.b.Build()
            def makeSolid(self):return self.b.MakeSolid()
            def shape(self):return h.HollowOCC.Shape(self.b.Shape())
        return NS(BRepOffsetAPI=NS(MakePipeShell=Pipe))
    def build(self,records,frame,spine=None):
        return build_pipe(self.adapter(),spine if spine is not None else self.a.line(),records,True,False,1,lambda p:h.BRepBuilderAPI_MakeVertex(h.gp_Pnt(*p)).Vertex(),frame=frame)
    def test_binormal_rectangular_straight(self):
        s=self.build([(0,(None,self.a.rectangle(10,6),(0,0,0)))],('binormal',(1,0,0)))
        self.assertTrue(s.isValid()); self.assertAlmostEqual(s.Volume,6000,places=5)
    def test_guide_rectangular_straight(self):
        s=self.build([(0,(None,self.a.rectangle(10,6),(0,0,0)))],('guide',self.wire((20,0,0),(20,0,100))))
        self.assertTrue(s.isValid()); self.assertAlmostEqual(s.Volume,6000,places=5)
    def test_guide_rotates_section(self):
        from OCP.BRep import BRep_Tool
        from OCP.TopAbs import TopAbs_VERTEX
        guide=self.wire((20,0,0),(0,20,100))
        s=self.build([(0,(None,self.a.rectangle(10,6),(0,0,0)))],('guide',guide))
        self.assertTrue(s.isValid())
        it=h.TopExp_Explorer(s.s,TopAbs_VERTEX); end=[]
        while it.More():
            p=BRep_Tool.Pnt_s(h.TopoDS.Vertex_s(it.Current()))
            if abs(p.Z()-100)<1e-5: end.append((p.X(),p.Y()))
            it.Next()
        self.assertGreaterEqual(len(end),4)
        self.assertAlmostEqual(max(x for x,y in end)-min(x for x,y in end),6,places=4)
        self.assertAlmostEqual(max(y for x,y in end)-min(y for x,y in end),10,places=4)
    def test_guide_multisection(self):
        s=self.build([(0,(None,self.a.rectangle(10,6),(0,0,0))),(100,(None,self.a.rectangle(20,12,100),(0,0,100)))],('guide',self.wire((20,0,0),(20,0,100))))
        self.assertTrue(s.isValid()); self.assertAlmostEqual(s.Volume,14000,places=4)
    def test_binormal_curved(self):
        R=50.; path=h.BRepBuilderAPI_MakeWire(h.BRepBuilderAPI_MakeEdge(h.gp_Circ(h.gp_Ax2(h.gp_Pnt(0,0,0),h.gp_Dir(0,0,1)),R),0,math.pi/2).Edge()).Wire()
        p=h.BRepBuilderAPI_MakePolygon()
        for x,z in [(46,-3),(54,-3),(54,3),(46,3)]: p.Add(h.gp_Pnt(x,0,z))
        p.Close(); w=self.a.Shape(p.Wire())
        s=self.build([(0,(None,w,(R,0,0)))],('binormal',(0,0,1)),path)
        self.assertTrue(s.isValid()); self.assertTrue(math.isclose(s.Volume,48*R*math.pi/2,rel_tol=1e-6))
    def test_guide_hollow(self):
        part=self.a; api=self.adapter(); guide=self.wire((20,0,0),(20,0,100))
        def pipe(_,spine,records,solid,frenet,transition,vertex_at): return build_pipe(api,spine,records,solid,frenet,transition,vertex_at,frame=('guide',guide))
        section=part.compound([part.circle(10),part.circle(7)])
        s=hollow_sweep(part,part.line(),[(0,(NS(Name='P1'),section,(0,0,0)))],True,False,1,lambda p:h.BRepBuilderAPI_MakeVertex(h.gp_Pnt(*p)).Vertex(),pipe)
        self.assertTrue(s.isValid());self.assertTrue(math.isclose(s.Volume,math.pi*51*100,rel_tol=1e-6))
    def test_manual_channels_preserve_volume(self):
        a=self.a; sections=[]
        for z,name in [(0,'P1'),(100,'P2')]:
            shape=a.compound([a.rectangle(20,12,z),a.circle(2,z,x=-5),a.circle(3,z,x=5)])
            if z:
                # Simulate final profile local axes rotated 180 degrees, while the actual world holes are unchanged.
                class Flip:
                    def inverse(self):return self
                    def multVec(self,p):return NS(x=-p.x,y=-p.y,z=p.z)
                shape.Placement=Flip()
            sections.append((z,(NS(Name=name),shape,(0,0,z))))
        s=hollow_sweep(a,a.line(),sections,True,False,1,lambda p:h.BRepBuilderAPI_MakeVertex(h.gp_Pnt(*p)).Vertex(),a.pipe,channel_orders={'P2':[2,1]})
        self.assertTrue(s.isValid()); self.assertAlmostEqual(s.Volume,(240-13*math.pi)*100,places=4)
    def test_bad_mapping_rejected_before_kernel(self):
        a=self.a; shape=a.compound([a.rectangle(20,12),a.circle(2,x=-5),a.circle(3,x=5)])
        pipe=Mock()
        with self.assertRaises(ValueError):hollow_sweep(a,a.line(),[(0,(NS(Name='P'),shape,(0,0,0)))],True,False,1,lambda p:p,pipe,channel_orders={'P':[1,1]})
        pipe.assert_not_called()
