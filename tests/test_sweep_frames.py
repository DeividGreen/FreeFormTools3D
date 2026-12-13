import math,unittest
from freeform_tools_sweep_frames import station_frames, count_sections, law, LAWS
from freeform_tools_profile_math import dot,cross,norm,sub,add,mul
import test_hollow as h

class Frames(unittest.TestCase):
    def samples(self,n=41): return [(i/(n-1),(0,0,100*i/(n-1)),(0,0,1)) for i in range(n)]
    def test_linear(self):
        f=station_frames(self.samples(),(1,0,0),angle=90)
        self.assertAlmostEqual(f[20][1][0],math.sqrt(.5)); self.assertAlmostEqual(f[-1][1][1],1)
    def test_negative(self): self.assertAlmostEqual(station_frames(self.samples(),(1,0,0),angle=-90)[-1][1][1],-1)
    def test_laws(self):
        self.assertAlmostEqual(law(.25,LAWS[1]),.15625); self.assertAlmostEqual(law(.5,LAWS[2]),.25)
    def test_guide(self):
        s=self.samples(); g=[(20*(1-t),20*t,p[2]) for t,p,_ in s]; f=station_frames(s,(0,1,0),g)
        self.assertAlmostEqual(f[0][1][1],1); self.assertAlmostEqual(f[-1][1][0],-1)
    def test_guide_singular(self):
        with self.assertRaises(ValueError):station_frames(self.samples(),(1,0,0),[(0,0,0)]*41)
    def test_transport(self):
        s=[(i/40,(50*math.sin(i*math.pi/80),0,50*(1-math.cos(i*math.pi/80))),(math.cos(i*math.pi/80),0,math.sin(i*math.pi/80))) for i in range(41)]
        f=station_frames(s,(0,1,0),angle=0)
        for p,x,y,z in f:
            self.assertAlmostEqual(dot(x,z),0); self.assertAlmostEqual(norm(x),1); self.assertAlmostEqual(x[1],1); self.assertLess(norm(sub(cross(x,y),z)),1e-10)
    def test_count(self): self.assertEqual(count_sections(9,720,LAWS[2]),241)
    def test_bad_count(self):
        with self.assertRaises(ValueError): count_sections(8)
    def test_rapid_rotation(self):
        with self.assertRaises(ValueError): station_frames(self.samples(3),(1,0,0),angle=180)

@unittest.skipUnless(h.HAS_OCC,'OCP not installed')
class LoftOCC(unittest.TestCase):
    def loft(self,frames,a=5,b=3):
        from OCP.BRepOffsetAPI import BRepOffsetAPI_ThruSections
        builder=BRepOffsetAPI_ThruSections(True,False,1e-7); builder.SetMaxDegree(3)
        for p,x,y,z in frames:
            poly=h.BRepBuilderAPI_MakePolygon()
            for i,j in [(-a,-b),(a,-b),(a,b),(-a,b)]: poly.Add(h.gp_Pnt(*add(p,add(mul(x,i),mul(y,j)))))
            poly.Close(); builder.AddWire(poly.Wire())
        builder.Build(); self.assertTrue(builder.IsDone()); s=h.HollowOCC.Shape(builder.Shape()); self.assertTrue(s.isValid()); self.assertEqual(len(s.Solids),1); return s
    def check_shape(self,s):
        from OCP.BRepAdaptor import BRepAdaptor_Curve
        from OCP.TopAbs import TopAbs_EDGE
        it=h.TopExp_Explorer(s.s,TopAbs_EDGE); radii=[]
        while it.More():
            e=BRepAdaptor_Curve(h.TopoDS.Edge_s(it.Current())); a,b=e.FirstParameter(),e.LastParameter()
            if abs(e.Value(a).Z()-e.Value(b).Z())>90:
                for i in range(101):
                    p=e.Value(a+(b-a)*i/100); radii.append(math.hypot(p.X(),p.Y()))
            it.Next()
        self.assertGreater(len(radii),100); self.assertLess(max(abs(r-math.sqrt(34)) for r in radii),.025)
        self.assertAlmostEqual(s.Volume,6000,delta=6)
    def test_90(self): self.check_shape(self.loft(station_frames(Frames().samples(),(1,0,0),angle=90)))
    def test_180(self): self.check_shape(self.loft(station_frames(Frames().samples(),(1,0,0),angle=180)))
    def test_guide_line(self):
        ss=Frames().samples(); g=[(20*(1-t),20*t,p[2]) for t,p,_ in ss]; self.check_shape(self.loft(station_frames(ss,(1,0,0),g)))
    def test_guide_half_turn(self):
        ss=Frames().samples(); g=[(20*math.cos(math.pi*t),20*math.sin(math.pi*t),p[2]) for t,p,_ in ss]; self.check_shape(self.loft(station_frames(ss,(1,0,0),g)))
    def test_suggested_bspline_guide(self):
        from OCP.TColgp import TColgp_HArray1OfPnt
        from OCP.GeomAPI import GeomAPI_Interpolate
        from OCP.GeomAdaptor import GeomAdaptor_Curve
        from OCP.GCPnts import GCPnts_AbscissaPoint
        pts=TColgp_HArray1OfPnt(1,5)
        for i,p in enumerate([(20,0,0),(14.142,14.142,25),(0,20,50),(-14.142,14.142,75),(-20,0,100)],1): pts.SetValue(i,h.gp_Pnt(*p))
        interp=GeomAPI_Interpolate(pts,False,1e-8); interp.Perform(); curve=interp.Curve(); adapt=GeomAdaptor_Curve(curve)
        a,b=curve.FirstParameter(),curve.LastParameter(); length=GCPnts_AbscissaPoint.Length_s(adapt,a,b)
        ss=Frames().samples(); g=[]
        for t,_,_ in ss:
            u=a if t==0 else b if t==1 else GCPnts_AbscissaPoint(adapt,t*length,a).Parameter()
            p=curve.Value(u); g.append((p.X(),p.Y(),p.Z()))
        self.check_shape(self.loft(station_frames(ss,(1,0,0),g)))
    def test_720(self):
        self.check_shape(self.loft(station_frames(Frames().samples(count_sections(41,720)),(1,0,0),angle=720)))
