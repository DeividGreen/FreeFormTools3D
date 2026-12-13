import math, unittest
from freeform_tools_solid_twist_math import prism, twist_data, bezier_value, norm, sub, cad_curve_poles, cad_knots
from freeform_tools_solid_math import validate_base, volume
from test_solid import P,L,HAS,shapes
CAP=(4,5,6,7)
class TwistMathTests(unittest.TestCase):
    def test_prism(self): self.assertEqual(prism(P,L,CAP)[-1],20)
    def test_reverse(self): self.assertEqual(prism(P,L,(0,1,2,3))[-2],(0,0,-1))
    def test_partial(self):
        with self.assertRaises(ValueError): prism(P,L,(4,5,6))
    def test_taper(self):
        q=[(x*.5+5,y*.5+5,z) if z else (x,y,z) for x,y,z in P]
        with self.assertRaises(ValueError): prism(q,L,CAP)
    def test_endpoints(self):
        _,_,_,_,final,_=twist_data(P,L,CAP,90)
        self.assertLess(math.dist(final[4],(20,0,20)),1e-10); self.assertEqual(final[:4],P[:4])
    def test_section(self):
        for angle in (-720,-90,0,45,90,360,720):
            bottom,_,_,curves,_,_=twist_data(P,L,CAP,angle)
            for k in range(101):
                ps=[bezier_value(curves[i],k/100) for i in bottom]
                self.assertAlmostEqual(ps[0][2],20*k/100,places=9)
                self.assertLess(abs(math.dist(ps[0],ps[1])-20),.00006)
    def test_tangent(self):
        _,_,_,curves,_,n=twist_data(P,L,CAP,180)
        for poles in curves.values():
            for k in range(1,n): self.assertLess(norm(sub(sub(poles[3*k],poles[3*k-1]),sub(poles[3*k+1],poles[3*k]))),1e-10)
    def test_bad_angle(self):
        for a in (721,float('nan')):
            with self.assertRaises(ValueError): twist_data(P,L,CAP,a)
if HAS:
    from OCP.gp import gp_Pnt
    from OCP.TColgp import TColgp_Array2OfPnt
    from OCP.TColStd import TColStd_Array1OfReal,TColStd_Array1OfInteger
    from OCP.Geom import Geom_BSplineSurface
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakePolygon,BRepBuilderAPI_MakeFace,BRepBuilderAPI_Sewing,BRepBuilderAPI_MakeSolid
    from OCP.BRepCheck import BRepCheck_Analyzer
    from OCP.BRep import BRep_Tool
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps
    from OCP.TopAbs import TopAbs_SHELL,TopAbs_VERTEX,TopAbs_EDGE,TopAbs_FACE
    from OCP.TopoDS import TopoDS
    from OCP.BOPAlgo import BOPAlgo_ArgumentAnalyzer

def arr(cls,values):
    a=cls(1,len(values))
    for i,v in enumerate(values,1): a.SetValue(i,v)
    return a
@unittest.skipUnless(HAS,'OCP not installed')
class TwistKernelTests(unittest.TestCase):
    def check_shape(self,angle,points=P,loops=L,cap=CAP,legacy=False):
        bottom,top,sides,curves,final,n=twist_data(points,loops,cap,angle); sew=BRepBuilderAPI_Sewing(1e-7)
        for f in (bottom,top):
            poly=BRepBuilderAPI_MakePolygon()
            for i in f: poly.Add(gp_Pnt(*final[i]))
            poly.Close(); sew.Add(BRepBuilderAPI_MakeFace(poly.Wire()).Face())
        knots,mults=cad_knots(n)
        if legacy: mults=[4]+[3]*(n-1)+[4]
        for i,j in sides:
            poles=TColgp_Array2OfPnt(1,2,1,3*n+1 if legacy else 2*n+2)
            for row,k in enumerate((i,j),1):
                for col,p in enumerate(curves[k] if legacy else cad_curve_poles(curves[k]),1): poles.SetValue(row,col,gp_Pnt(*p))
            surf=Geom_BSplineSurface(poles,arr(TColStd_Array1OfReal,[0.,1.]),arr(TColStd_Array1OfReal,knots),arr(TColStd_Array1OfInteger,[2,2]),arr(TColStd_Array1OfInteger,mults),1,3,False,False)
            if not legacy:
                from OCP.GeomAbs import GeomAbs_C0
                self.assertNotEqual(surf.Continuity(),GeomAbs_C0)
                for t in (0.,.013,.11,.5,.75,.91,1.):
                    for u,k in ((0.,i),(1.,j)):
                        q=surf.Value(u,t)
                        self.assertLess(math.dist((q.X(),q.Y(),q.Z()),bezier_value(curves[k],t)),1e-9)
            face=BRepBuilderAPI_MakeFace(surf,1e-7).Face(); self.assertTrue(BRepCheck_Analyzer(face).IsValid()); sew.Add(face)
        sew.Perform(); shells=shapes(sew.SewedShape(),TopAbs_SHELL); self.assertEqual(len(shells),1)
        shell=TopoDS.Shell_s(shells[0]); self.assertTrue(BRep_Tool.IsClosed_s(shell)); s=BRepBuilderAPI_MakeSolid(shell).Solid(); self.assertTrue(BRepCheck_Analyzer(s).IsValid())
        props=GProp_GProps(); BRepGProp.VolumeProperties_s(s,props); v=props.Mass(); self.assertLess(abs(v-volume(points,loops)),volume(points,loops)*2e-5)
        self.assertEqual(len(shapes(s,TopAbs_FACE)),len(loops)); self.assertEqual(len(shapes(s,TopAbs_EDGE)),3*len(bottom)); self.assertEqual(len(shapes(s,TopAbs_VERTEX)),len(points))
        check=BOPAlgo_ArgumentAnalyzer(); check.SetShape1(s); check.SelfInterMode=True; check.ContinuityMode=True; check.Perform()
        if legacy:
            from OCP.BOPAlgo import BOPAlgo_GeomAbs_C0
            errors=[r.GetCheckStatus() for r in check.GetCheckResult()]
            self.assertEqual(errors,[BOPAlgo_GeomAbs_C0]*8)
        else: self.assertFalse(check.HasFaulty(),str([r.GetCheckStatus() for r in check.GetCheckResult()]))
        return v
    def test_90(self): self.check_shape(90)
    def test_180(self): self.check_shape(180)
    def test_360(self): self.check_shape(360)
    def test_720(self): self.check_shape(720)
    def test_negative(self): self.check_shape(-90)
    def test_reverse(self): self.check_shape(90,cap=(0,1,2,3))
    def test_pentagon(self):
        p=[(10*math.cos(i*math.tau/5),10*math.sin(i*math.tau/5),z) for z in (0,20) for i in range(5)]
        loops=validate_base(p,[(0,1,2,3,4),(5,6,7,8,9)]+[(i,(i+1)%5,(i+1)%5+5,i+5) for i in range(5)])
        self.check_shape(90,p,loops,tuple(range(5,10)))

    def test_legacy_reproduces_eight_c0_errors(self): self.check_shape(15,legacy=True)
    def test_corrected_15(self): self.check_shape(15)
    def test_corrected_small_angle(self): self.check_shape(5)
    def test_corrected_non_integer_angle(self): self.check_shape(37.125)
    def test_corrected_zero(self): self.check_shape(0)
