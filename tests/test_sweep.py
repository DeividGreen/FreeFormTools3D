import math
import unittest
from freeform_tools_sweep_math import ordered_sections,mixed_topology

class StationTests(unittest.TestCase):
    def test_constant(self): self.assertEqual(ordered_sections([(0,'a')],100),[(0,'a')])
    def test_sort(self): self.assertEqual(ordered_sections([(100,'c'),(0,'a'),(30,'b')],100),[(0,'a'),(30,'b'),(100,'c')])
    def test_no_start(self):
        with self.assertRaises(ValueError): ordered_sections([(5,'a'),(100,'b')],100)
    def test_no_end(self):
        with self.assertRaises(ValueError): ordered_sections([(0,'a'),(50,'b')],100)
    def test_duplicate(self):
        with self.assertRaises(ValueError): ordered_sections([(0,'a'),(0,'b'),(100,'c')],100)
    def test_empty(self):
        with self.assertRaises(ValueError): ordered_sections([],100)
    def test_outside(self):
        with self.assertRaises(ValueError): ordered_sections([(0,'a'),(101,'b')],100)
    def test_nan(self):
        with self.assertRaises(ValueError): ordered_sections([(math.nan,'a')],100)
    def test_bad_path(self):
        with self.assertRaises(ValueError): ordered_sections([(0,'a')],0)
    def test_same_topology(self): self.assertFalse(mixed_topology([4,4,4]))
    def test_mismatch(self): self.assertTrue(mixed_topology([1,4]))
    def test_empty_topology(self):
        with self.assertRaises(ValueError): mixed_topology([0])

try:
    from OCP.BRepOffsetAPI import BRepOffsetAPI_MakePipeShell
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge,BRepBuilderAPI_MakeWire,BRepBuilderAPI_MakeVertex,BRepBuilderAPI_MakePolygon
    from OCP.BRepCheck import BRepCheck_Analyzer
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps
    from OCP.gp import gp_Pnt,gp_Dir,gp_Ax2,gp_Circ
    from OCP.TopAbs import TopAbs_SOLID
    from OCP.BRepBuilderAPI import BRepBuilderAPI_RightCorner
    HAS_OCC=True
except ImportError: HAS_OCC=False

@unittest.skipUnless(HAS_OCC,'Optional OCP bindings not installed')
class KernelTests(unittest.TestCase):
    def wire(self,edge): return BRepBuilderAPI_MakeWire(edge).Wire()
    def line(self,a,b): return self.wire(BRepBuilderAPI_MakeEdge(gp_Pnt(*a),gp_Pnt(*b)).Edge())
    def circle(self,p,t,r): return self.wire(BRepBuilderAPI_MakeEdge(gp_Circ(gp_Ax2(gp_Pnt(*p),gp_Dir(*t)),r)).Edge())
    def rect(self,x,w,h,angle):
        p=BRepBuilderAPI_MakePolygon(); a=math.radians(angle)
        for y,z in [(-w/2,-h/2),(w/2,-h/2),(w/2,h/2),(-w/2,h/2)]: p.Add(gp_Pnt(x,y*math.cos(a)-z*math.sin(a),y*math.sin(a)+z*math.cos(a)))
        p.Close(); return p.Wire()
    def build(self,path,records,solid=True,frenet=False):
        pipe=BRepOffsetAPI_MakePipeShell(path); pipe.SetMode(frenet); pipe.SetTransitionMode(BRepBuilderAPI_RightCorner)
        for section,pos in records: pipe.Add(section,BRepBuilderAPI_MakeVertex(gp_Pnt(*pos)).Vertex(),False,False)
        self.assertTrue(pipe.IsReady()); pipe.Build(); self.assertTrue(pipe.IsDone())
        if solid: self.assertTrue(pipe.MakeSolid())
        s=pipe.Shape(); self.assertTrue(BRepCheck_Analyzer(s).IsValid()); g=GProp_GProps()
        if solid: self.assertEqual(s.ShapeType(),TopAbs_SOLID); BRepGProp.VolumeProperties_s(s,g); self.assertGreater(g.Mass(),0)
        else: BRepGProp.SurfaceProperties_s(s,g); self.assertGreater(g.Mass(),0)
        return g
    def test_constant(self):
        path=self.line((0,0,0),(100,0,0)); g=self.build(path,[(self.circle((0,0,0),(1,0,0),5),(0,0,0))]); self.assertAlmostEqual(g.Mass(),math.pi*25*100,places=5)
    def test_taper(self):
        path=self.line((0,0,0),(100,0,0)); g=self.build(path,[(self.circle((x,0,0),(1,0,0),r),(x,0,0)) for x,r in [(0,3),(100,6)]]); self.assertAlmostEqual(g.Mass(),math.pi*100*(9+18+36)/3,places=4)
    def test_offset_three_sections(self):
        path=self.line((0,0,0),(100,0,0)); g=self.build(path,[(self.circle((x,2,0),(1,0,0),r),(x,0,0)) for x,r in [(0,3),(50,6),(100,4)]]); self.assertAlmostEqual(g.CentreOfMass().Y(),2,places=5)
    def test_shell(self):
        path=self.line((0,0,0),(100,0,0)); g=self.build(path,[(self.circle((0,0,0),(1,0,0),5),(0,0,0))],False); self.assertAlmostEqual(g.Mass(),2*math.pi*5*100,places=4)
    def test_arc(self):
        R=50; path=self.wire(BRepBuilderAPI_MakeEdge(gp_Circ(gp_Ax2(gp_Pnt(0,0,0),gp_Dir(0,0,1)),R),0,math.pi/2).Edge()); g=self.build(path,[(self.circle((R,0,0),(0,1,0),3),(R,0,0))]); self.assertAlmostEqual(g.Mass(),math.pi*9*R*math.pi/2,places=4)
    def test_reverse(self):
        path=self.line((100,0,0),(0,0,0)); g=self.build(path,[(self.circle((100,0,0),(-1,0,0),5),(100,0,0))]); self.assertAlmostEqual(g.Mass(),math.pi*25*100,places=5)
    def test_rectangle_roll(self):
        path=self.line((0,0,0),(100,0,0)); self.build(path,[(self.rect(x,w,h,a),(x,0,0)) for x,w,h,a in [(0,6,4,0),(100,10,5,20)]])

    def polygon(self,x,n,r):
        p=BRepBuilderAPI_MakePolygon()
        for i in range(n):
            a=2*math.pi*i/n
            p.Add(gp_Pnt(x,r*math.cos(a),r*math.sin(a)))
        p.Close(); return p.Wire()
    def test_circle_to_rectangle(self):
        path=self.line((0,0,0),(100,0,0))
        g=self.build(path,[(self.circle((0,0,0),(1,0,0),5),(0,0,0)),(self.rect(100,10,8,0),(100,0,0))])
        self.assertGreater(g.Mass(),7000); self.assertLess(g.Mass(),9000)
    def test_rectangle_to_circle(self):
        path=self.line((0,0,0),(100,0,0))
        g=self.build(path,[(self.rect(0,10,8,0),(0,0,0)),(self.circle((100,0,0),(1,0,0),5),(100,0,0))])
        self.assertGreater(g.Mass(),7000); self.assertLess(g.Mass(),9000)
    def test_triangle_to_hexagon(self):
        path=self.line((0,0,0),(100,0,0))
        self.build(path,[(self.polygon(0,3,5),(0,0,0)),(self.polygon(100,6,6),(100,0,0))])
    def test_three_mixed_sections(self):
        path=self.line((0,0,0),(100,0,0))
        self.build(path,[(self.circle((0,0,0),(1,0,0),4),(0,0,0)),(self.rect(50,10,8,15),(50,0,0)),(self.circle((100,0,0),(1,0,0),3),(100,0,0))])
    def test_mixed_shell(self):
        path=self.line((0,0,0),(100,0,0))
        self.build(path,[(self.circle((0,0,0),(1,0,0),5),(0,0,0)),(self.rect(100,10,8,0),(100,0,0))],False)
    def test_arc_mixed(self):
        R=100
        path=self.wire(BRepBuilderAPI_MakeEdge(gp_Circ(gp_Ax2(gp_Pnt(0,0,0),gp_Dir(0,0,1)),R),0,math.pi/2).Edge())
        p=BRepBuilderAPI_MakePolygon()
        for y,z in [(-5,-4),(5,-4),(5,4),(-5,4)]: p.Add(gp_Pnt(y,R,z))
        p.Close()
        self.build(path,[(self.circle((R,0,0),(0,1,0),5),(R,0,0)),(p.Wire(),(0,R,0))])
