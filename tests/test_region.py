import math, unittest
from freeform_tools_region_math import stations,slab_box,on_station,check_volume
from freeform_tools_region_core import region_build
from test_solid import HAS,shapes
from freeform_tools_solid_math import loop_from_edges,validate_base
from freeform_tools_solid_twist_math import prism
from test_curved_extrusion import twisted_faces

class Math(unittest.TestCase):
    def test_stations(self): self.assertEqual(stations(((0,100),(-10,10),(0,5)),0,25,75),(25,75))
    def test_order(self):
        with self.assertRaises(ValueError): stations(((0,100),(-10,10),(0,5)),0,75,25)
    def test_slabs(self):
        p,d=slab_box(((0,100),(-10,10),(0,5)),0,25,75); self.assertEqual((p[0],d[0]),(25,50))
    def test_volume(self):
        with self.assertRaises(ValueError): check_volume(100,101)

if HAS:
    from OCP.gp import gp_Pnt,gp_Dir,gp_Ax1,gp_Ax2,gp_Trsf
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox,BRepPrimAPI_MakeCylinder
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Common,BRepAlgoAPI_Fuse,BRepAlgoAPI_Cut
    from OCP.ShapeUpgrade import ShapeUpgrade_UnifySameDomain
    from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform,BRepBuilderAPI_Sewing,BRepBuilderAPI_MakeSolid
    from OCP.BRepCheck import BRepCheck_Analyzer
    from OCP.BRep import BRep_Tool
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps
    from OCP.BRepLib import BRepLib
    from OCP.BRepBndLib import BRepBndLib
    from OCP.Bnd import Bnd_Box
    from OCP.BRepAdaptor import BRepAdaptor_Surface,BRepAdaptor_Curve
    from OCP.GeomAbs import GeomAbs_Plane,GeomAbs_Line,GeomAbs_Cylinder
    from OCP.TopAbs import TopAbs_SOLID,TopAbs_SHELL,TopAbs_FACE,TopAbs_WIRE,TopAbs_EDGE,TopAbs_VERTEX
    from OCP.TopoDS import TopoDS
    from OCP.BOPAlgo import BOPAlgo_ArgumentAnalyzer

class KernelCAD:
    def bounds(self,s):
        b=Bnd_Box(); BRepBndLib.AddOptimal_s(s,b,False,False); x,y,z,X,Y,Z=b.Get(); return ((x,X),(y,Y),(z,Z))
    def box(self,p,size): return BRepPrimAPI_MakeBox(gp_Pnt(*p),*size).Shape()
    def common(self,a,b): return BRepAlgoAPI_Common(a,b).Shape()
    def single(self,s):
        sol=shapes(s,TopAbs_SOLID)
        if len(sol)!=1 or not BRepCheck_Analyzer(s).IsValid(): raise ValueError('not single')
        return TopoDS.Solid_s(sol[0])
    def volume(self,s):
        p=GProp_GProps(); BRepGProp.VolumeProperties_s(s,p); return p.Mass()
    def faces(self,s): return [TopoDS.Face_s(f) for f in shapes(s,TopAbs_FACE)]
    def same(self,a,b): return a.IsSame(b)
    def check_cap(self,f,allow_holes=False):
        if BRepAdaptor_Surface(f).GetType()!=GeomAbs_Plane or (not allow_holes and len(shapes(f,TopAbs_WIRE))!=1): raise ValueError('cap')
    def close(self,faces):
        sew=BRepBuilderAPI_Sewing(1e-7)
        for f in faces: sew.Add(f)
        sew.Perform(); shells=shapes(sew.SewedShape(),TopAbs_SHELL)
        if len(shells)!=1: raise ValueError('shells')
        shell=TopoDS.Shell_s(shells[0]); assert BRep_Tool.IsClosed_s(shell)
        s=BRepBuilderAPI_MakeSolid(shell).Solid(); assert BRepLib.OrientClosedSolid_s(s); assert BRepCheck_Analyzer(s).IsValid()
        assert len(self.faces(s))==len(faces)
        check=BOPAlgo_ArgumentAnalyzer(); check.SetShape1(s); check.SelfInterMode=True; check.ContinuityMode=True; check.Perform(); assert not check.HasFaulty(),[x.GetCheckStatus() for x in check.GetCheckResult()]
        return s
    def twist(self,s,axis,at,angle):
        vertices=shapes(s,TopAbs_VERTEX); p=[BRep_Tool.Pnt_s(TopoDS.Vertex_s(v)).Coord() for v in vertices]
        def vid(v): return next(i for i,q in enumerate(vertices) if q.IsSame(v))
        faces=self.faces(s); l=[]; cap=None
        for f in faces:
            self.check_cap(f); pairs=[]
            for e in shapes(f,TopAbs_EDGE):
                if BRepAdaptor_Curve(TopoDS.Edge_s(e)).GetType()!=GeomAbs_Line: raise ValueError('curved middle')
                pairs.append(tuple(vid(v) for v in shapes(e,TopAbs_VERTEX)))
            loop=loop_from_edges(pairs); l.append(loop)
            if on_station(self.bounds(f),axis,at): cap=loop
        l=validate_base(p,l); _,_,_,_,c,n,h=prism(p,l,cap)
        return self.close(twisted_faces(p,l,cap,angle,h)[2]),c,n
    def rotate(self,s,c,n,a):
        t=gp_Trsf(); t.SetRotation(gp_Ax1(gp_Pnt(*c),gp_Dir(*n)),math.radians(a)); return TopoDS.Face_s(BRepBuilderAPI_Transform(s,t,True).Shape())

def plate():
    # 100 mm centre distance, width 20, thickness 5, through holes radius 3.
    s=BRepPrimAPI_MakeBox(gp_Pnt(0,-10,0),100,20,5).Shape()
    for x in (0,100):
        s=BRepAlgoAPI_Fuse(s,BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(x,0,0),gp_Dir(0,0,1)),10,5).Shape()).Shape()
        s=BRepAlgoAPI_Cut(s,BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(x,0,-1),gp_Dir(0,0,1)),3,7).Shape()).Shape()
    u=ShapeUpgrade_UnifySameDomain(s,True,True,False); u.Build(); return KernelCAD().single(u.Shape())

@unittest.skipUnless(HAS,'OCP not installed')
class RegionKernel(unittest.TestCase):
    def run_case(self,angle,reverse=False):
        c=KernelCAD(); s=plate(); r=region_build(c,s,0,30,70,angle,reverse)
        self.assertAlmostEqual(c.volume(s),c.volume(r),delta=c.volume(s)*.002)
        holes=[]
        for f in c.faces(r):
            a=BRepAdaptor_Surface(f)
            if a.GetType()==GeomAbs_Cylinder and abs(a.Cylinder().Radius()-3)<1e-7:
                holes.append(a.Cylinder().Axis().Direction().Coord())
        self.assertEqual(len(holes),2)
        if abs(angle)==90:
            self.assertAlmostEqual(abs(sum(a*b for a,b in zip(*holes))),0,places=7)
        print('region plate',angle,reverse,len(c.faces(r)),c.volume(s),c.volume(r),holes,flush=True)
        return r
    def test_cuts(self): self.run_case(0)
    def test_twist90(self): self.run_case(90)
    def test_reverse(self): self.run_case(-90,True)
    def test_cut_through_hole(self):
        with self.assertRaises((ValueError,AssertionError)): region_build(KernelCAD(),plate(),0,8,70,90)
    def test_rect_box(self):
        c=KernelCAD(); s=c.box((0,0,0),(20,20,20)); r=region_build(c,s,2,25,75,45); self.assertAlmostEqual(c.volume(r),8000,delta=2)

@unittest.skipUnless(HAS,'OCP not installed')
class RegionAnalyticSplit(unittest.TestCase):
    def shape(self,hollow):
        c=KernelCAD(); s=BRepPrimAPI_MakeCylinder(10,60).Shape()
        if hollow: s=BRepAlgoAPI_Cut(s,BRepPrimAPI_MakeCylinder(6,60).Shape()).Shape()
        return c.single(s)
    def run_split(self,hollow):
        c=KernelCAD();s=self.shape(hollow);r=region_build(c,s,2,25,75,0)
        self.assertAlmostEqual(c.volume(s),c.volume(r),places=6)
        cylinders=[BRepAdaptor_Surface(f).Cylinder().Radius() for f in c.faces(r) if BRepAdaptor_Surface(f).GetType()==GeomAbs_Cylinder]
        self.assertEqual(len(c.faces(r)),8 if hollow else 5)
        self.assertEqual(sorted(round(x,6) for x in cylinders),[6.]*3+[10.]*3 if hollow else [10.]*3)
    def test_solid_cylinder(self):self.run_split(False)
    def test_tube(self):self.run_split(True)
    def test_tube_nonzero_rejected(self):
        with self.assertRaises((ValueError,AssertionError)):region_build(KernelCAD(),self.shape(True),2,25,75,45)
