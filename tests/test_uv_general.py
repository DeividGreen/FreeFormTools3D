import math,os,unittest,zipfile,tempfile
from freeform_tools_uv_core import grid,partition
from test_prepare import HAS,Adapter,shapes
class Grid(unittest.TestCase):
    def test_cells(self):self.assertEqual(grid((2,6,0,9),2,3),[(2,4,0,3),(2,4,3,6),(2,4,6,9),(4,6,0,3),(4,6,3,6),(4,6,6,9)])
    def test_invalid(self):
        for n,m in [(1,1),(0,2),(17,1),(2.5,2)]:
            with self.assertRaises(ValueError):grid((0,1,0,1),n,m)
        with self.assertRaises(ValueError):grid((0,math.inf,0,1),2,2)
if HAS:
    from OCP.BRep import BRep_Tool,BRep_Builder
    from OCP.BRepTools import BRepTools
    from OCP.BRepAdaptor import BRepAdaptor_Surface
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Common,BRepAlgoAPI_Cut
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox,BRepPrimAPI_MakeCylinder,BRepPrimAPI_MakeSphere,BRepPrimAPI_MakeCone
    from OCP.GeomAbs import GeomAbs_BSplineSurface,GeomAbs_Plane,GeomAbs_Cylinder
    from OCP.TopoDS import TopoDS,TopoDS_Shape
    from OCP.TopAbs import TopAbs_WIRE,TopAbs_EDGE,TopAbs_SOLID,TopAbs_VERTEX
    from OCP.BRepCheck import BRepCheck_Analyzer
class UVAdapter(Adapter):
    def bounds_uv(self,f):return BRepTools.UVBounds_s(f)
    def equivalent(self,a,b):
        for x,y in [(a,b),(b,a)]:
            r=BRepAlgoAPI_Cut(x,y);r.Build()
            if not r.IsDone() or shapes(r.Shape(),TopAbs_SOLID):raise ValueError('not equivalent')
    def full_patch(self,f,cell):
        a=BRepAdaptor_Surface(f);s=BRep_Tool.Surface_s(f)
        if a.GetType()==GeomAbs_BSplineSurface and not s.IsUPeriodic() and not s.IsVPeriodic():
            s=a.BSpline().Copy();s.Segment(*cell)
        g=BRepBuilderAPI_MakeFace(s,*cell,1e-7).Face();g.Orientation(f.Orientation())
        if not BRepCheck_Analyzer(g).IsValid():raise ValueError('patch invalid')
        return g
    def rectangular(self,f):
        if len(shapes(f,TopAbs_WIRE))!=1:return False
        a,b,c,d=self.bounds_uv(f)
        try:
            if not math.isclose(self.area(self.full_patch(f,(a,b,c,d))),self.area(f),rel_tol=1e-6,abs_tol=1e-8):return False
            eps=max(b-a,d-c)*1e-7
            for e in shapes(f,TopAbs_EDGE):
                e=TopoDS.Edge_s(e);pc=BRep_Tool.CurveOnSurface_s(e,f,0.,0.);lo,hi=BRep_Tool.Range_s(e,f)
                uv=[pc.Value(lo+(hi-lo)*i/16).Coord() for i in range(17)]
                if not any(all(abs(p[k]-v)<=eps for p in uv) for k,v in ((0,a),(0,b),(1,c),(1,d))):return False
            return True
        except Exception:return False
    def patch(self,f,cell,full):
        g=self.full_patch(f,cell)
        if full:return [g]
        h=BRepAlgoAPI_Common(f,g).Shape()
        if h.IsNull():return []
        if not BRepCheck_Analyzer(h).IsValid():raise ValueError('trim invalid')
        out=self.faces(h)
        for q in out:q.Orientation(f.Orientation())
        return out
    def sew(self,faces):
        s=super().sew(faces)
        if len(shapes(s,TopAbs_VERTEX))>500 or len(shapes(s,TopAbs_EDGE))>1500:raise ValueError('limits')
        return s

@unittest.skipUnless(HAS,'OCP unavailable')
class Kernel(unittest.TestCase):
    def setUp(self):self.c=UVAdapter()
    def check(self,s,ids,nu,nv,expected=None):
        c=self.c;r,info=partition(c,s,ids,nu,nv);self.assertFalse(c.bop_error(r));self.assertTrue(BRepCheck_Analyzer(r).IsValid());self.assertAlmostEqual(c.adaptive_volume(r),c.adaptive_volume(s),delta=max(.0001,abs(c.adaptive_volume(s))*1e-8))
        if expected is not None:self.assertEqual(info['after'],expected)
        return r
    def curved(self,s):return [i for i,f in enumerate(self.c.faces(s)) if BRepAdaptor_Surface(f).GetType()!=GeomAbs_Plane]
    def test_cube(self):self.check(BRepPrimAPI_MakeBox(10,20,30).Shape(),list(range(6)),2,3,36)
    def test_cylinder(self):
        s=BRepPrimAPI_MakeCylinder(10,30).Shape();r=self.check(s,self.curved(s),4,3,14);self.assertEqual(sum(BRepAdaptor_Surface(f).GetType()==GeomAbs_Cylinder for f in self.c.faces(r)),12)
    def test_tube(self):
        s=BRepAlgoAPI_Cut(BRepPrimAPI_MakeCylinder(10,30).Shape(),BRepPrimAPI_MakeCylinder(6,30).Shape()).Shape();self.check(s,self.curved(s),4,3,26)
    def test_tube_caps(self):
        s=BRepAlgoAPI_Cut(BRepPrimAPI_MakeCylinder(10,30).Shape(),BRepPrimAPI_MakeCylinder(6,30).Shape()).Shape();self.check(s,[i for i in range(4) if i not in self.curved(s)],3,3,18)
    def test_sphere(self):
        s=BRepPrimAPI_MakeSphere(10).Shape();self.check(s,[0],4,3,12)
    def test_cone(self):
        s=BRepPrimAPI_MakeCone(10,5,30).Shape();self.check(s,self.curved(s),4,3,14)
    def test_loft(self):
        from test_cap_edit import grip,CapCAD
        s=grip(CapCAD());self.check(s,self.curved(s),3,4)
    def test_pipe(self):
        from OCP.BRepOffsetAPI import BRepOffsetAPI_MakePipeShell
        from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge,BRepBuilderAPI_MakeWire,BRepBuilderAPI_MakeVertex
        from OCP.gp import gp_Pnt,gp_Dir,gp_Ax2,gp_Circ
        path=BRepBuilderAPI_MakeWire(BRepBuilderAPI_MakeEdge(gp_Circ(gp_Ax2(gp_Pnt(0,0,0),gp_Dir(0,0,1)),50),0,math.pi/2).Edge()).Wire()
        profile=BRepBuilderAPI_MakeWire(BRepBuilderAPI_MakeEdge(gp_Circ(gp_Ax2(gp_Pnt(50,0,0),gp_Dir(0,1,0)),3)).Edge()).Wire()
        pipe=BRepOffsetAPI_MakePipeShell(path);pipe.SetMode(False);pipe.Add(profile,BRepBuilderAPI_MakeVertex(gp_Pnt(50,0,0)).Vertex(),False,False);pipe.Build();self.assertTrue(pipe.MakeSolid());s=pipe.Shape()
        self.check(s,self.curved(s),4,3)
    def test_limit(self):
        s=BRepPrimAPI_MakeBox(10,20,30).Shape()
        with self.assertRaisesRegex(ValueError,'500'):partition(self.c,s,range(6),16,16)
    def organic(self):
        path=os.environ.get('FFT3D_ORGANIC_FIXTURE')
        if not path:self.skipTest('User fixture not distributed')
        from freeform_tools_prepare_core import normalize
        with tempfile.TemporaryDirectory() as td:
            with zipfile.ZipFile(path) as z:p=z.extract('CurvedArray.Shape.brp',td)
            s=TopoDS_Shape();self.assertTrue(BRepTools.Read_s(s,p,BRep_Builder()))
            with self.assertRaisesRegex(ValueError,'J, N'):partition(self.c,s,[0],2,2)
            return normalize(Adapter(),s)[0]
    def test_exact_organic(self):
        s=self.organic();self.check(s,self.curved(s),2,2,38)
    def test_single_organic(self):
        s=self.organic();self.check(s,self.curved(s)[:1],3,2,16)
    def test_all_organic(self):
        s=self.organic();self.check(s,range(11),2,2)
