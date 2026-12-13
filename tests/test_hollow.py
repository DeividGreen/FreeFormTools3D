"""Exercise production multicontour classification and hollow sweep with real OCC.
The adapter substitutes OCP for FreeCAD's Python wrappers; GUI not tested.
"""
import math
import unittest
from types import SimpleNamespace
from freeform_tools_hollow import loops_and_face, hollow_sweep
try:
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge, BRepBuilderAPI_MakeWire, BRepBuilderAPI_MakeFace, BRepBuilderAPI_MakePolygon, BRepBuilderAPI_MakeVertex, BRepBuilderAPI_RightCorner
    from OCP.BRepOffsetAPI import BRepOffsetAPI_MakePipeShell
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut
    from OCP.BRepCheck import BRepCheck_Analyzer
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps
    from OCP.gp import gp_Pnt, gp_Dir, gp_Ax2, gp_Circ
    from OCP.TopAbs import TopAbs_WIRE, TopAbs_FACE, TopAbs_EDGE, TopAbs_SOLID
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopoDS import TopoDS, TopoDS_Compound
    from OCP.BRep import BRep_Builder
    HAS_OCC=True
except ImportError: HAS_OCC=False

class HollowOCC(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not HAS_OCC: raise unittest.SkipTest('OCP not installed')
    class Identity:
        def inverse(self): return self
        def multVec(self,p): return p
    class Shape:
        def __init__(self,s): self.s=s; self.Placement=HollowOCC.Identity()
        @property
        def ShapeType(self): return 'Wire' if self.s.ShapeType()==TopAbs_WIRE else 'Other'
        def isNull(self): return self.s.IsNull()
        def isValid(self): return BRepCheck_Analyzer(self.s).IsValid()
        def isClosed(self): return self.s.Closed()
        def elements(self,kind):
            it=TopExp_Explorer(self.s,kind); a=[]
            while it.More(): a.append(HollowOCC.Shape(it.Current())); it.Next()
            return a
        Wires=property(lambda s:s.elements(TopAbs_WIRE)); Faces=property(lambda s:s.elements(TopAbs_FACE)); Edges=property(lambda s:s.elements(TopAbs_EDGE)); Solids=property(lambda s:s.elements(TopAbs_SOLID))
        def props(self,volume=False):
            g=GProp_GProps(); (BRepGProp.VolumeProperties_s if volume else BRepGProp.SurfaceProperties_s)(self.s,g); return g
        Area=property(lambda s:s.props().Mass()); Volume=property(lambda s:s.props(True).Mass())
        @property
        def CenterOfMass(self):
            p=self.props().CentreOfMass(); return SimpleNamespace(x=p.X(),y=p.Y(),z=p.Z())
        def distToShape(self,other):
            d=BRepExtrema_DistShapeShape(self.s,other.s); d.Perform(); return (d.Value(),)
        def cut(self,other):
            c=BRepAlgoAPI_Cut(self.s,other.s); c.Build(); return HollowOCC.Shape(c.Shape())
    @staticmethod
    def face(w): return HollowOCC.Shape(BRepBuilderAPI_MakeFace(TopoDS.Wire_s(w.s)).Face())
    Face = face
    @classmethod
    def makeFace(cls,wires,method):
        # Test adapter: subtract planar interior faces. Actual FreeCAD uses Bullseye.
        f=sorted([cls.face(w) for w in wires],key=lambda q:q.Area,reverse=True)
        result=f[0]
        for h in f[1:]: result=result.cut(h)
        return result
    @classmethod
    def compound(cls,wires):
        c=TopoDS_Compound(); b=BRep_Builder(); b.MakeCompound(c)
        for w in wires: b.Add(c,w.s)
        return cls.Shape(c)
    def circle(self,r,z=0,x=0,y=0):
        e=BRepBuilderAPI_MakeEdge(gp_Circ(gp_Ax2(gp_Pnt(x,y,z),gp_Dir(0,0,1)),r)).Edge(); return self.Shape(BRepBuilderAPI_MakeWire(e).Wire())
    def rectangle(self,w,h,z=0,x=0,y=0):
        p=BRepBuilderAPI_MakePolygon()
        for a,b in [(-w/2,-h/2),(w/2,-h/2),(w/2,h/2),(-w/2,h/2)]: p.Add(gp_Pnt(x+a,y+b,z))
        p.Close(); return self.Shape(p.Wire())
    def line(self): return BRepBuilderAPI_MakeWire(BRepBuilderAPI_MakeEdge(gp_Pnt(0,0,0),gp_Pnt(0,0,100)).Edge()).Wire()
    def pipe(self,part,spine,records,solid,frenet,transition,vertex_at):
        b=BRepOffsetAPI_MakePipeShell(spine); b.SetMode(frenet); b.SetTransitionMode(BRepBuilderAPI_RightCorner)
        for _,(_,w,p) in records: b.Add(TopoDS.Wire_s(w.s),vertex_at(p),False,False)
        self.assertTrue(b.IsReady()); b.Build(); self.assertTrue(b.IsDone()); self.assertTrue(b.MakeSolid()); return self.Shape(b.Shape())
    def run_sweep(self,sections,solid=True):
        records=[(z,(None,shape,(0,0,z))) for z,shape in sections]
        return hollow_sweep(self,self.line(),records,solid,False,1,lambda p:BRepBuilderAPI_MakeVertex(gp_Pnt(*p)).Vertex(),self.pipe)
    def test_annular_area_and_order(self):
        s=self.compound([self.circle(7),self.circle(10)])
        w,f=loops_and_face(self,s); self.assertEqual(len(w),2); self.assertAlmostEqual(f.Area,math.pi*51,places=7); self.assertAlmostEqual(self.face(w[0]).Area,math.pi*100,places=7)
    def test_eccentric_centroid(self):
        s=self.compound([self.circle(10),self.circle(2,x=3)])
        _,f=loops_and_face(self,s); self.assertAlmostEqual(f.CenterOfMass.x,-12/96,places=7)
    def test_two_holes_sorted(self):
        s=self.compound([self.circle(2,x=4),self.circle(10),self.circle(2,x=-4)])
        w,_=loops_and_face(self,s); self.assertEqual(len(w),3); self.assertAlmostEqual(self.face(w[1]).CenterOfMass.x,-4); self.assertAlmostEqual(self.face(w[2]).CenterOfMass.x,4)
    def test_touching_rejected(self):
        with self.assertRaisesRegex(ValueError,'tocarse'): loops_and_face(self,self.compound([self.circle(10),self.circle(2,x=8)]))
    def test_disconnected_rejected(self):
        with self.assertRaises(ValueError): loops_and_face(self,self.compound([self.circle(10),self.circle(2,x=20)]))
    def test_constant_tube(self):
        s=self.run_sweep([(0,self.compound([self.circle(10),self.circle(7)]))]); self.assertAlmostEqual(s.Volume,math.pi*51*100,places=5)
    def test_taper(self):
        s=self.run_sweep([(0,self.compound([self.circle(10),self.circle(7)])),(100,self.compound([self.circle(15,100),self.circle(9,100)]))]); self.assertAlmostEqual(s.Volume,math.pi*100*((100+150+225)-(49+63+81))/3,places=4)
    def test_two_channels(self):
        s=self.run_sweep([(0,self.compound([self.rectangle(20,12),self.circle(2,x=-5),self.circle(3,x=5)]))]); self.assertAlmostEqual(s.Volume,(240-13*math.pi)*100,places=5)
    def test_mixed_contours(self):
        s=self.run_sweep([(0,self.compound([self.circle(10),self.circle(3)])),(100,self.compound([self.rectangle(20,16,100),self.rectangle(6,5,100)]))]); self.assertTrue(s.isValid()); self.assertGreater(s.Volume,0)
    def test_different_hole_counts(self):
        with self.assertRaisesRegex(ValueError,'mismo número'): self.run_sweep([(0,self.compound([self.circle(10),self.circle(7)])),(100,self.circle(10,100))])
    def test_surface_rejected(self):
        with self.assertRaisesRegex(ValueError,'sólido cerrado'): self.run_sweep([(0,self.compound([self.circle(10),self.circle(7)]))],False)
    def test_curved_tube(self):
        R=50.; path=BRepBuilderAPI_MakeWire(BRepBuilderAPI_MakeEdge(gp_Circ(gp_Ax2(gp_Pnt(0,0,0),gp_Dir(0,0,1)),R),0,math.pi/2).Edge()).Wire()
        def section(r):
            e=BRepBuilderAPI_MakeEdge(gp_Circ(gp_Ax2(gp_Pnt(R,0,0),gp_Dir(0,1,0)),r)).Edge(); return self.Shape(BRepBuilderAPI_MakeWire(e).Wire())
        records=[(0,(None,self.compound([section(5),section(3)]),(R,0,0)))]
        s=hollow_sweep(self,path,records,True,False,1,lambda p:BRepBuilderAPI_MakeVertex(gp_Pnt(*p)).Vertex(),self.pipe)
        self.assertAlmostEqual(s.Volume,math.pi*16*R*math.pi/2,places=4)
    def test_nested_island_rejected(self):
        with self.assertRaises(ValueError): loops_and_face(self,self.compound([self.circle(10),self.circle(7),self.circle(2)]))
