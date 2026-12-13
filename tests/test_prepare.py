import math,os,tempfile,unittest,zipfile
from freeform_tools_prepare_core import intervals,normalize
from test_solid import HAS,shapes

class Math(unittest.TestCase):
    def test_intervals(self): self.assertEqual(intervals(0,1,[0,.2,.4,.6,1],[4,1,3,2,4],3),[(0,.4),(.4,1)])
    def test_trimmed(self): self.assertEqual(intervals(.3,.7,[0,.2,.4,.6,1],[4,3,3,3,4],3),[(.3,.4),(.4,.6),(.6,.7)])
    def test_endpoints(self): self.assertEqual(intervals(0,1,[0,1e-13,1],[4,3,4],3),[(0,1)])
    def test_bad(self):
        for a,b,k,m,d in [(1,0,[],[],3),(0,1,[.5],[],3),(0,1,[],[],0),(float('nan'),1,[],[],2)]:
            with self.assertRaises(ValueError): intervals(a,b,k,m,d)

if HAS:
    from OCP.BRep import BRep_Builder
    from OCP.BRepTools import BRepTools,BRepTools_WireExplorer
    from OCP.TopoDS import TopoDS,TopoDS_Shape
    from OCP.TopAbs import TopAbs_FACE,TopAbs_EDGE,TopAbs_WIRE,TopAbs_SHELL,TopAbs_SOLID,TopAbs_REVERSED
    from OCP.BRepAdaptor import BRepAdaptor_Surface,BRepAdaptor_Curve
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace,BRepBuilderAPI_MakeWire,BRepBuilderAPI_MakeEdge,BRepBuilderAPI_Sewing,BRepBuilderAPI_MakeSolid
    from OCP.BRepCheck import BRepCheck_Analyzer
    from OCP.BOPAlgo import BOPAlgo_ArgumentAnalyzer
    from OCP.BRepLib import BRepLib
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps
    from OCP.Bnd import Bnd_Box
    from OCP.BRepBndLib import BRepBndLib
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox,BRepPrimAPI_MakeCylinder
    from OCP.GeomAbs import GeomAbs_BSplineCurve,GeomAbs_BSplineSurface,GeomAbs_Plane
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeVertex

class Adapter:
    def faces(self,s):return [TopoDS.Face_s(f) for f in shapes(s,TopAbs_FACE)]
    def basic(self,s):
        if not BRepCheck_Analyzer(s).IsValid() or len(shapes(s,TopAbs_SOLID))!=1 or len(shapes(s,TopAbs_SHELL))!=1: raise ValueError('invalid')
    def bop_error(self,s):
        a=BOPAlgo_ArgumentAnalyzer();a.SetShape1(s);a.SelfInterMode=True;a.ContinuityMode=True;a.CurveOnSurfaceMode=True;a.Perform()
        return 'BOP' if a.HasFaulty() or a.HasErrors() else ''
    def volume(self,s):
        p=GProp_GProps();BRepGProp.VolumeProperties_s(s,p);return p.Mass()
    def adaptive_volume(self,s):
        p=GProp_GProps();BRepGProp.VolumeProperties_s(s,p,1e-8);return p.Mass()
    def edge_intervals(self,e):
        a=BRepAdaptor_Curve(e);p,q=a.FirstParameter(),a.LastParameter()
        if a.GetType()!=GeomAbs_BSplineCurve:return [(p,q)]
        c=a.BSpline();return intervals(p,q,[c.Knot(i) for i in range(1,c.NbKnots()+1)],[c.Multiplicity(i) for i in range(1,c.NbKnots()+1)],c.Degree())
    def has_c0_edges(self,s):return any(len(self.edge_intervals(TopoDS.Edge_s(e)))>1 for e in shapes(s,TopAbs_EDGE))
    def area(self,f):
        p=GProp_GProps();BRepGProp.SurfaceProperties_s(f,p);return p.Mass()
    def split_face(self,f):
        a=BRepAdaptor_Surface(f)
        if a.GetType()==GeomAbs_Plane:
            if not self.has_c0_edges(f):return [f]
            wires=[]
            for w in shapes(f,TopAbs_WIRE):
                mw=BRepBuilderAPI_MakeWire();we=BRepTools_WireExplorer(TopoDS.Wire_s(w),f)
                while we.More():
                    e=we.Current();ec=BRepAdaptor_Curve(e);ee=[]
                    if ec.GetType()==GeomAbs_BSplineCurve:
                        for k,l in self.edge_intervals(e):
                            c=ec.BSpline().Copy();c.Segment(k,l);ee.append(BRepBuilderAPI_MakeEdge(c,k,l).Edge())
                    else:ee.append(e)
                    if ec.GetType()==GeomAbs_BSplineCurve and e.Orientation()==TopAbs_REVERSED:ee=[TopoDS.Edge_s(x.Reversed()) for x in ee[::-1]]
                    for x in ee:mw.Add(x)
                    we.Next()
                wires.append(mw.Wire())
            if len(wires)!=1:raise ValueError('test adapter single wire only')
            ff=BRepBuilderAPI_MakeFace(a.Plane(),wires[0],True).Face();ff.Orientation(f.Orientation())
            if not math.isclose(self.area(ff),self.area(f),rel_tol=.001,abs_tol=1e-7):raise ValueError("cap area")
            return [ff]
        if a.GetType()!=GeomAbs_BSplineSurface:return [f]
        b=a.BSpline();u0,u1,v0,v1=BRepTools.UVBounds_s(f)
        us=intervals(u0,u1,[b.UKnot(j) for j in range(1,b.NbUKnots()+1)],[b.UMultiplicity(j) for j in range(1,b.NbUKnots()+1)],b.UDegree())
        vs=intervals(v0,v1,[b.VKnot(j) for j in range(1,b.NbVKnots()+1)],[b.VMultiplicity(j) for j in range(1,b.NbVKnots()+1)],b.VDegree())
        if len(us)*len(vs)==1:return [f]
        if b.IsUPeriodic() or b.IsVPeriodic() or len(shapes(f,TopAbs_WIRE))!=1:raise ValueError('unsupported')
        full=b.Copy();full.Segment(u0,u1,v0,v1);full=BRepBuilderAPI_MakeFace(full,u0,u1,v0,v1,1e-7).Face()
        if not math.isclose(self.area(full),self.area(f),rel_tol=.001,abs_tol=1e-7):raise ValueError('area')
        from OCP.BRep import BRep_Tool
        for ed in shapes(f,TopAbs_EDGE):
            e=TopoDS.Edge_s(ed);pc=BRep_Tool.CurveOnSurface_s(e,f,0.,0.);lo,hi=BRep_Tool.Range_s(e,f)
            uv=[pc.Value(lo+(hi-lo)*i/16).Coord() for i in range(17)]
            eps=max(u1-u0,v1-v0)*1e-7
            if not any(all(abs(p[k]-v)<=eps for p in uv) for k,v in ((0,u0),(0,u1),(1,v0),(1,v1))):raise ValueError('trim')
        out=[]
        for i,j in us:
            for k,l in vs:
                c=b.Copy();c.Segment(i,j,k,l);ff=BRepBuilderAPI_MakeFace(c,i,j,k,l,1e-7).Face();ff.Orientation(f.Orientation());out.append(ff)
        return out
    def sew(self,faces):
        sew=BRepBuilderAPI_Sewing(1e-7)
        for f in faces:sew.Add(f)
        sew.Perform();sh=sew.SewedShape()
        if sew.NbFreeEdges() or len(shapes(sh,TopAbs_SHELL))!=1:raise ValueError('open')
        sol=BRepBuilderAPI_MakeSolid(TopoDS.Shell_s(shapes(sh,TopAbs_SHELL)[0])).Solid();BRepLib.OrientClosedSolid_s(sol);return sol
    def bounds(self,s):
        b=Bnd_Box();BRepBndLib.AddOptimal_s(s,b,False,False);return b.Get()
    def check_bounds(self,a,b):
        if max(abs(x-y) for x,y in zip(self.bounds(a),self.bounds(b)))>1e-5:raise ValueError('bounds')

@unittest.skipUnless(HAS,'OCP unavailable')
class Kernel(unittest.TestCase):
    def test_box_unchanged(self):
        s=BRepPrimAPI_MakeBox(10,20,30).Shape();r,info=normalize(Adapter(),s);self.assertIs(r,s);self.assertIsNone(info)
    def test_cylinder_unchanged(self):
        s=BRepPrimAPI_MakeCylinder(10,30).Shape();r,info=normalize(Adapter(),s);self.assertIs(r,s);self.assertIsNone(info)
    def test_exact_user_shape(self):
        path=os.environ.get('FFT3D_ORGANIC_FIXTURE')
        if not path:self.skipTest('External user fixture not distributed')
        with tempfile.TemporaryDirectory() as td:
            with zipfile.ZipFile(path) as z:p=z.extract('CurvedArray.Shape.brp',td)
            s=TopoDS_Shape();self.assertTrue(BRepTools.Read_s(s,p,BRep_Builder()));c=Adapter();self.assertTrue(c.bop_error(s));r,info=normalize(c,s)
            self.assertEqual((info['before'],info['after']),(5,11));self.assertEqual(len(shapes(r,TopAbs_EDGE)),21);self.assertFalse(c.bop_error(r));self.assertAlmostEqual(c.adaptive_volume(s),c.adaptive_volume(r),delta=1e-4)
            self.assertTrue(c.bop_error(s));self.assertIsNone(normalize(c,r)[1])
