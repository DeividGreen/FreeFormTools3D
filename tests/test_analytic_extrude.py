import math, unittest
from freeform_tools_analytic_extrude_core import extend,plane_member
from test_solid import HAS,shapes
from test_region import KernelCAD,plate
from freeform_tools_region_core import region_build

class Math(unittest.TestCase):
    def test_plane(self):
        self.assertTrue(plane_member([(0,2,3),(1,1,3)],(0,0,3),(0,0,1)))
        self.assertFalse(plane_member([(0,2,3),(1,1,4)],(0,0,3),(0,0,1)))
        self.assertFalse(plane_member([],(0,0,3),(0,0,1)))
    def test_invalid_distance(self):
        for d in (0,-1,float('nan'),float('inf')):
            with self.assertRaises(ValueError): extend(None,None,0,d)

if HAS:
    from OCP.gp import gp_Pnt,gp_Vec,gp_Dir,gp_Ax2
    from OCP.BRepPrimAPI import BRepPrimAPI_MakePrism,BRepPrimAPI_MakeBox,BRepPrimAPI_MakeCylinder
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Common,BRepAlgoAPI_Cut,BRepAlgoAPI_Fuse
    from OCP.BRepAdaptor import BRepAdaptor_Surface
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps
    from OCP.BRep import BRep_Tool
    from OCP.BRepCheck import BRepCheck_Analyzer
    from OCP.TopAbs import TopAbs_VERTEX,TopAbs_WIRE,TopAbs_SOLID,TopAbs_REVERSED
    from OCP.GeomAbs import GeomAbs_Plane,GeomAbs_Cylinder
    from OCP.TopoDS import TopoDS
    from OCP.ShapeUpgrade import ShapeUpgrade_UnifySameDomain

class Adapter(KernelCAD):
    def is_plane(self,f): return BRepAdaptor_Surface(f).GetType()==GeomAbs_Plane
    def points(self,f): return [BRep_Tool.Pnt_s(TopoDS.Vertex_s(v)).Coord() for v in shapes(f,TopAbs_VERTEX)]
    def cap_data(self,f):
        if not self.is_plane(f): raise ValueError('not planar')
        p=GProp_GProps(); BRepGProp.SurfaceProperties_s(f,p)
        n=BRepAdaptor_Surface(f).Plane().Axis().Direction().Coord()
        if f.Orientation()==TopAbs_REVERSED: n=tuple(-x for x in n)
        return p.CentreOfMass().Coord(),n,p.Mass()
    def prism(self,f,d): return self.single(BRepPrimAPI_MakePrism(f,gp_Vec(*d),True,True).Shape())
    def no_overlap(self,s,e):
        c=BRepAlgoAPI_Common(s,e).Shape()
        if c.IsNull() or not BRepCheck_Analyzer(c).IsValid() or shapes(c,TopAbs_SOLID): raise ValueError('overlap')

@unittest.skipUnless(HAS,'OCP not installed')
class Kernel(unittest.TestCase):
    def setUp(self): self.c=Adapter()
    def select(self,s,z): return next(i for i,f in enumerate(self.c.faces(s)) if self.c.is_plane(f) and all(abs(p[2]-z)<1e-6 for p in self.c.points(f)))
    def run_case(self,s,z,d,holes):
        i=self.select(s,z); area=self.c.cap_data(self.c.faces(s)[i])[2]; r=extend(self.c,s,i,d)
        self.assertAlmostEqual(self.c.volume(r)-self.c.volume(s),area*d,delta=1e-4)
        end=z+(d if self.c.cap_data(self.c.faces(s)[i])[1][2]>0 else -d)
        cap=self.c.faces(r)[self.select(r,end)]
        self.assertEqual(len(shapes(cap,TopAbs_WIRE)),holes+1)
        return r
    def test_plate(self):
        s=plate(); r=self.run_case(s,5,10,2)
        rs=[BRepAdaptor_Surface(f).Cylinder().Radius() for f in self.c.faces(r) if BRepAdaptor_Surface(f).GetType()==GeomAbs_Cylinder]
        self.assertEqual(sum(abs(v-3)<1e-7 for v in rs),4)
        self.assertEqual(sum(abs(v-10)<1e-7 for v in rs),4)
    def test_bottom(self): self.run_case(plate(),0,7,2)
    def test_repeat(self): self.run_case(self.run_case(plate(),5,10,2),15,4,2)
    def test_annulus(self):
        s=BRepAlgoAPI_Cut(BRepPrimAPI_MakeCylinder(10,20).Shape(),BRepPrimAPI_MakeCylinder(6,20).Shape()).Shape()
        self.run_case(self.c.single(s),20,10,1)
    def test_cylinder(self): self.run_case(BRepPrimAPI_MakeCylinder(10,20).Shape(),20,10,0)
    def test_concave(self):
        s=BRepAlgoAPI_Fuse(BRepPrimAPI_MakeBox(20,10,5).Shape(),BRepPrimAPI_MakeBox(gp_Pnt(0,10,0),10,10,5).Shape()).Shape()
        u=ShapeUpgrade_UnifySameDomain(s,True,True,False); u.Build(); self.run_case(self.c.single(u.Shape()),5,6,0)
    def test_protected_twist(self):
        s=region_build(self.c,plate(),0,30,70,90,False)
        i=next(i for i,f in enumerate(self.c.faces(s)) if self.c.is_plane(f) and len(shapes(f,TopAbs_WIRE))==2 and abs(self.c.cap_data(f)[1][2])>.99)
        f=self.c.faces(s)[i]; area=self.c.cap_data(f)[2]; r=extend(self.c,s,i,3)
        self.assertAlmostEqual(self.c.volume(r)-self.c.volume(s),area*3,delta=self.c.volume(s)*.002)
        rs=[BRepAdaptor_Surface(f).Cylinder().Radius() for f in self.c.faces(r) if BRepAdaptor_Surface(f).GetType()==GeomAbs_Cylinder]
        self.assertEqual(sum(abs(v-3)<1e-7 for v in rs),3)
    def test_overlap(self):
        class Inward(Adapter):
            def cap_data(self,f):
                p,n,a=super().cap_data(f); return p,tuple(-v for v in n),a
        s=plate()
        with self.assertRaisesRegex(ValueError,'overlap'): extend(Inward(),s,self.select(s,5),2)
    def test_curved_rejected(self):
        s=BRepPrimAPI_MakeCylinder(10,20).Shape(); i=next(i for i,f in enumerate(self.c.faces(s)) if not self.c.is_plane(f))
        with self.assertRaises(ValueError): extend(self.c,s,i,3)

class Dispatch(unittest.TestCase):
    def run_route(self,curved=False,fallback=False,tube=False):
        import sys,os
        from types import SimpleNamespace as NS
        from unittest.mock import Mock,patch
        from test_shortcuts import load
        obj=object(); gui=Mock(); gui.Control.activeDialog.return_value=False
        gui.Selection.getSelectionEx.return_value=[NS(Object=obj,SubElementNames=['Face1'])]
        panel=Mock(); old=Mock(return_value=panel); curve=Mock(return_value=panel); new=Mock(return_value=panel)
        selection=Mock(return_value=(obj,(0,1,2),[],[],[],[('Face','Face1',())]))
        if fallback: (curve if curved else selection).side_effect=ValueError('unsupported')
        common=NS(SESSION=None,ICONS=''); msg=Mock()
        env=dict(os=os,Gui=gui,App=NS(ActiveDocument=object()),common=common,message=msg,report=Mock(),selected=selection,ExtrudePanel=old)
        with patch.dict(sys.modules,{'freeform_tools_curved_object':NS(is_curved_family=lambda o:curved),'freeform_tools_tube_dispatch':NS(dispatch=lambda s,m:tube),'freeform_tools_curved_extrude':NS(CurvedExtrudePanel=curve,AnalyticExtrudePanel=new)}):
            load('freeform_tools_solid_extrude.py','ExtrudeCommand',env)().Activated()
        msg.assert_not_called()
        if tube:
            old.assert_not_called(); curve.assert_not_called(); new.assert_not_called(); gui.Control.showDialog.assert_not_called()
        else:
            gui.Control.showDialog.assert_called_once_with(panel)
            if fallback: new.assert_called_once_with(obj,'Face1')
            elif curved: curve.assert_called_once_with(obj,'Face1'); new.assert_not_called()
            else: old.assert_called_once(); new.assert_not_called()
    def test_existing_polygon(self): self.run_route()
    def test_existing_curved(self): self.run_route(curved=True)
    def test_generic_fallback(self): self.run_route(fallback=True)
    def test_curved_fallback(self): self.run_route(curved=True,fallback=True)
    def test_existing_tube(self): self.run_route(tube=True)
