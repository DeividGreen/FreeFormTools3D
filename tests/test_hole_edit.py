import math,unittest
from freeform_tools_hole_core import inspect,edit,tangent_basis,dot,check_values,Hole
from test_solid import HAS,shapes
from test_region import plate
from test_analytic_extrude import Adapter
if HAS:
    from OCP.gp import gp_Pnt,gp_Dir,gp_Ax2,gp_Circ
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder,BRepPrimAPI_MakeBox
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge,BRepBuilderAPI_MakeWire,BRepBuilderAPI_MakeFace
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Common,BRepAlgoAPI_Cut
    from OCP.BRepAdaptor import BRepAdaptor_Surface,BRepAdaptor_Curve
    from OCP.GeomAbs import GeomAbs_Circle,GeomAbs_Cylinder
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps
    from OCP.BRepTools import BRepTools
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape
    from OCP.BRepCheck import BRepCheck_Analyzer
    from OCP.TopoDS import TopoDS
    from OCP.TopAbs import TopAbs_EDGE,TopAbs_WIRE,TopAbs_FACE,TopAbs_REVERSED
    from OCP.BRepLProp import BRepLProp_SLProps
    from freeform_tools_hole_core import sub,mul

class CAD(Adapter):
    def edges(self,s): return [TopoDS.Edge_s(e) for e in shapes(s,TopAbs_EDGE)]
    def wires(self,f): return [TopoDS.Wire_s(w) for w in shapes(f,TopAbs_WIRE)]
    def outer(self,f): return BRepTools.OuterWire_s(f)
    def area(self,f):
        g=GProp_GProps(); BRepGProp.SurfaceProperties_s(f,g); return g.Mass()
    def circle(self,e):
        a=BRepAdaptor_Curve(e)
        if a.GetType()!=GeomAbs_Circle or abs(a.LastParameter()-a.FirstParameter()-2*math.pi)>1e-7:return None
        c=a.Circle(); return c.Location().Coord(),c.Radius()
    def cylinder(self,f):
        a=BRepAdaptor_Surface(f)
        if a.GetType()!=GeomAbs_Cylinder:return None
        c=a.Cylinder(); return c.Location().Coord(),c.Axis().Direction().Coord(),c.Radius()
    def plane_normal(self,f): return self.cap_data(f)[1] if self.is_plane(f) else None
    def inward(self,f,o,a):
        s=BRepAdaptor_Surface(f); u=(s.FirstUParameter()+s.LastUParameter())/2; v=(s.FirstVParameter()+s.LastVParameter())/2
        n=BRepLProp_SLProps(s,u,v,1,1e-9).Normal().Coord()
        if f.Orientation()==TopAbs_REVERSED:n=mul(n,-1)
        p=sub(s.Value(u,v).Coord(),o); return dot(sub(p,mul(a,dot(p,a))),n)<0
    def ring(self,c,a,r):return BRepBuilderAPI_MakeWire(BRepBuilderAPI_MakeEdge(gp_Circ(gp_Ax2(gp_Pnt(*c),gp_Dir(*a)),r)).Edge()).Wire()
    def make_cap(self,original,wires):
        disks=[BRepBuilderAPI_MakeFace(w,True).Face() for w in wires]; disks.sort(key=self.area,reverse=True)
        f=disks[0]
        for d in disks[1:]:
            r=BRepAlgoAPI_Cut(f,d).Shape(); fs=self.faces(r)
            if len(fs)!=1:raise ValueError('invalid cap')
            f=fs[0]
        if len(self.wires(f))!=len(wires) or not BRepCheck_Analyzer(f).IsValid():raise ValueError('invalid cap')
        if dot(self.plane_normal(original),self.plane_normal(f))<0:f.Reverse()
        return f
    def contains_disk(self,cap,disk,ring):
        if any(BRepExtrema_DistShapeShape(ring,w).Value()<=1e-6 for w in self.wires(cap)):return False
        c=BRepAlgoAPI_Common(cap,disk).Shape(); return math.isclose(self.area(c),self.area(disk),rel_tol=1e-7,abs_tol=1e-7)
    def make_cylinder(self,c,a,r,h):return BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(*c),gp_Dir(*a)),r,h).Shape()
    def contains_cylinder(self,s,c,expected):return math.isclose(self.volume(BRepAlgoAPI_Common(s,c).Shape()),expected,rel_tol=1e-7,abs_tol=1e-6)
    def inner_side(self,s):
        f=next(f for f in self.faces(s) if self.cylinder(f)); f.Reverse(); return f

@unittest.skipUnless(HAS,'OCP not installed')
class Kernel(unittest.TestCase):
    def setUp(self):self.c=CAD();self.s=plate(); self.h=self.hole(self.s)
    def hole(self,s,r=3):
        i=next(i for i,f in enumerate(self.c.faces(s)) if self.c.cylinder(f) and abs(self.c.cylinder(f)[2]-r)<1e-7)
        return inspect(self.c,s,'face',i)
    def test_move(self):
        h=self.h; d=(2,0,0) if h.centers[0][0]<50 else (-2,0,0); r=edit(self.c,self.s,h,d,3)
        self.assertAlmostEqual(self.c.volume(r),self.c.volume(self.s),places=5)
        self.assertEqual(len(self.c.faces(r)),len(self.c.faces(self.s)))
        centers=[self.c.cylinder(f)[0] for f in self.c.faces(r) if self.c.cylinder(f) and abs(self.c.cylinder(f)[2]-3)<1e-7]
        self.assertTrue(any(abs(p[0]-h.centers[0][0]-d[0])<1e-6 for p in centers))
    def test_resize(self):
        r=edit(self.c,self.s,self.h,(0,0,0),4)
        self.assertAlmostEqual(self.c.volume(r),self.c.volume(self.s)-math.pi*7*5,places=5); self.hole(r,4)
    def test_shrink(self):self.hole(edit(self.c,self.s,self.h,(0,0,0),2),2)
    def test_edge(self):
        f=self.c.faces(self.s)[self.h.side]; e=next(e for e in self.c.edges(f) if self.c.circle(e)); i=next(i for i,q in enumerate(self.c.edges(self.s)) if self.c.same(e,q)); self.assertEqual(inspect(self.c,self.s,'edge',i),self.h)
    def test_outside(self):
        with self.assertRaises(ValueError):edit(self.c,self.s,self.h,(0,20,0),3)
    def test_touch(self):
        with self.assertRaises(ValueError):edit(self.c,self.s,self.h,(0,7,0),3)
    def test_overlap(self):
        d=(100,0,0) if self.h.centers[0][0]<50 else (-100,0,0)
        with self.assertRaises(ValueError):edit(self.c,self.s,self.h,d,3)
    def test_blind(self):
        s=self.c.single(BRepAlgoAPI_Cut(BRepPrimAPI_MakeBox(20,20,10).Shape(),self.c.make_cylinder((10,10,5),(0,0,1),3,6)).Shape())
        with self.assertRaises(ValueError):self.hole(s)
    def test_external(self):
        i=next(i for i,f in enumerate(self.c.faces(self.s)) if self.c.cylinder(f) and abs(self.c.cylinder(f)[2]-10)<1e-7)
        with self.assertRaises(ValueError):inspect(self.c,self.s,'face',i)
    def test_repeat(self):
        r=edit(self.c,self.s,self.h,(0,1,0),4); h=self.hole(r,4); r=edit(self.c,r,h,(0,-1,0),2); self.hole(r,2)
    def test_torsioned(self):
        from freeform_tools_region_core import region_build
        s=region_build(self.c,self.s,0,30,70,90,False); h=self.hole(s); u,_=tangent_basis(h.axis);r=edit(self.c,s,h,u,3.5);self.hole(r,3.5)
    def test_internal_collision(self):
        c=self.c; s=BRepPrimAPI_MakeBox(30,30,10).Shape()
        s=c.single(BRepAlgoAPI_Cut(s,c.make_cylinder((8,5,-1),(0,0,1),2,12)).Shape())
        s=c.single(BRepAlgoAPI_Cut(s,c.make_cylinder((-1,20,5),(1,0,0),2,32)).Shape())
        i=next(i for i,f in enumerate(c.faces(s)) if c.cylinder(f) and abs(c.cylinder(f)[1][2])>.99)
        h=inspect(c,s,'face',i)
        with self.assertRaisesRegex(ValueError,'cavidad|pared lateral'): edit(c,s,h,(0,15,0),2)
    def test_move_resize(self):
        r=edit(self.c,self.s,self.h,(0,1,0),4)
        h=self.hole(r,4)
        self.assertAlmostEqual(h.centers[0][1],self.h.centers[0][1]+1,places=6)
        self.assertAlmostEqual(h.height,self.h.height,places=6)
    def test_noop(self): self.assertIs(edit(self.c,self.s,self.h,(0,0,0),3),self.s)
class Math(unittest.TestCase):
    def test_basis(self):
        for a in ((0,0,1),(1,0,0),(1,2,3)):
            u,v=tangent_basis(a); self.assertAlmostEqual(dot(u,a),0); self.assertAlmostEqual(dot(v,a),0); self.assertAlmostEqual(dot(u,v),0)
    def test_axial_rejected(self):
        h=Hole(0,(),(),(),(0,0,1),3,5)
        with self.assertRaises(ValueError):check_values(h,(0,0,1),3)

class Dispatch(unittest.TestCase):
    def test_resources(self):
        import os
        from pathlib import Path
        from types import SimpleNamespace as NS
        from test_shortcuts import load,BASE
        cls=load('freeform_tools_hole.py','HoleCommand',dict(os=os,common=NS(ICONS=str(BASE/'Resources/icons'))))
        self.assertEqual(cls().GetResources()['Accel'],'J, D')
        self.assertTrue(Path(cls().GetResources()['Pixmap']).is_file())
    def test_select_edge(self):
        from types import SimpleNamespace as NS
        from unittest.mock import Mock
        from test_shortcuts import load
        obj=object(); gui=Mock(); gui.Control.activeDialog.return_value=False
        gui.Selection.getSelectionEx.return_value=[NS(Object=obj,SubElementNames=['Edge3'])]
        panel=Mock(); factory=Mock(return_value=panel); common=NS(SESSION=None); msg=Mock()
        cls=load('freeform_tools_hole.py','HoleCommand',dict(common=common,Gui=gui,HolePanel=factory,message=msg,report=Mock()))
        cls().Activated(); factory.assert_called_once_with(obj,'Edge3'); gui.Control.showDialog.assert_called_once_with(panel); panel.activate.assert_called_once(); msg.assert_not_called()
