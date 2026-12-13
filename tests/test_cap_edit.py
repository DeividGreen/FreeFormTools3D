import math,unittest
from freeform_tools_cap_core import cap_axis,edit_cap,inset_scaled
from freeform_tools_analytic_extrude_core import extend
from freeform_tools_region_core import region_build
from test_solid import HAS,shapes
from test_analytic_extrude import Adapter
if HAS:
    from OCP.gp import gp_Pnt,gp_Dir,gp_Ax1,gp_Ax2,gp_Trsf,gp_Vec,gp_Elips
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge,BRepBuilderAPI_MakeWire,BRepBuilderAPI_MakeFace,BRepBuilderAPI_Transform
    from OCP.BRepOffsetAPI import BRepOffsetAPI_ThruSections
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Common,BRepAlgoAPI_Cut
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape
    from OCP.BRepCheck import BRepCheck_Analyzer
    from OCP.TopAbs import TopAbs_WIRE,TopAbs_SOLID
    from OCP.TopoDS import TopoDS
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps

class CapCAD(Adapter):
    def copy(self,s): return s
    def simple_cap(self,f):
        if not self.is_plane(f) or len(shapes(f,TopAbs_WIRE))!=1: raise ValueError('not simple')
    def transform_wire(self,f,center,shift,rotation,scale):
        w=TopoDS.Wire_s(shapes(f,TopAbs_WIRE)[0]); c=gp_Pnt(*center)
        transforms=[]
        if scale!=1:
            tr=gp_Trsf();tr.SetScale(c,scale);transforms.append(tr)
        for i,a in enumerate(rotation):
            if a:
                tr=gp_Trsf();tr.SetRotation(gp_Ax1(c,gp_Dir(*(float(j==i) for j in range(3)))),math.radians(a));transforms.append(tr)
        if any(shift):
            tr=gp_Trsf();tr.SetTranslation(gp_Vec(*shift));transforms.append(tr)
        for tr in transforms: w=TopoDS.Wire_s(BRepBuilderAPI_Transform(w,tr,True).Shape())
        return w
    def loft_solid(self,wires):
        b=BRepOffsetAPI_ThruSections(True,False,1e-7);b.SetMaxDegree(3)
        for w in wires:b.AddWire(w)
        b.Build();return self.single(b.Shape())
    def no_volume_overlap(self,a,b): self.no_overlap(a,b)
    def equivalent(self,a,b):
        for x,y in ((a,b),(b,a)):
            r=BRepAlgoAPI_Cut(x,y).Shape()
            if r.IsNull() or not BRepCheck_Analyzer(r).IsValid() or shapes(r,TopAbs_SOLID):raise ValueError('different geometry')
    def inset_faces(self,f,w):
        cap=BRepBuilderAPI_MakeFace(w,True).Face(); c=BRepAlgoAPI_Common(f,cap).Shape()
        p=GProp_GProps();BRepGProp.SurfaceProperties_s(c,p);area=p.Mass();p=GProp_GProps();BRepGProp.SurfaceProperties_s(cap,p)
        if not math.isclose(area,p.Mass(),rel_tol=1e-7,abs_tol=1e-8):raise ValueError('outside')
        d=BRepExtrema_DistShapeShape(TopoDS.Wire_s(shapes(f,TopAbs_WIRE)[0]),w);d.Perform()
        if d.Value()<=1e-6:raise ValueError('touch')
        ring=self.faces(BRepAlgoAPI_Cut(f,cap).Shape())
        if len(ring)!=1 or len(shapes(ring[0],TopAbs_WIRE))!=2:raise ValueError('ring')
        return ring[0],cap

def grip(c):
    wires=[]
    for z,x,a,b in [(0,0,16,11),(20,1,18,11),(40,3,14,11),(60,0,19,12),(80,2,15,11),(100,0,17,11)]:
        ell=gp_Elips(gp_Ax2(gp_Pnt(x,0,z),gp_Dir(0,0,1),gp_Dir(1,0,0)),a,b)
        wires.append(BRepBuilderAPI_MakeWire(BRepBuilderAPI_MakeEdge(ell).Edge()).Wire())
    return c.loft_solid(wires)

@unittest.skipUnless(HAS,'OCP unavailable')
class Kernel(unittest.TestCase):
    def setUp(self):self.c=CapCAD();self.s=grip(self.c);self.i=next(i for i,f in enumerate(self.c.faces(self.s)) if self.c.is_plane(f) and abs(self.c.cap_data(f)[0][2]-100)<1e-6)
    def check_cap(self,s,center,normal,area):
        for f in self.c.faces(s):
            if self.c.is_plane(f):
                p,n,a=self.c.cap_data(f)
                if math.dist(p,center)<1e-5 and abs(a-area)<area*1e-6:
                    self.assertAlmostEqual(abs(sum(x*y for x,y in zip(n,normal))),1,places=6);return
        self.fail('transformed cap not found')
    def test_scale(self):
        r=edit_cap(self.c,self.s,self.i,35,scale=1.2);p,n,a=self.c.cap_data(self.c.faces(self.s)[self.i]);self.check_cap(r,p,n,a*1.44)
    def test_rotate(self):
        r=edit_cap(self.c,self.s,self.i,40,rotation=(0,20,0));p,n,a=self.c.cap_data(self.c.faces(self.s)[self.i]);self.check_cap(r,p,(math.sin(math.radians(20)),0,math.cos(math.radians(20))),a)
    def test_translate(self):
        r=edit_cap(self.c,self.s,self.i,40,shift=(5,0,3));p,n,a=self.c.cap_data(self.c.faces(self.s)[self.i]);self.check_cap(r,(p[0]+5,p[1],p[2]+3),n,a)
    def test_bottom(self):
        i=next(i for i,f in enumerate(self.c.faces(self.s)) if self.c.is_plane(f) and abs(self.c.cap_data(f)[0][2])<1e-6);r=edit_cap(self.c,self.s,i,35,scale=.8);p,n,a=self.c.cap_data(self.c.faces(self.s)[i]);self.check_cap(r,p,n,a*.64)
    def test_identity(self):self.assertTrue(edit_cap(self.c,self.s,self.i,35).IsSame(self.s))
    def test_inset(self):
        r=inset_scaled(self.c,self.s,self.i,.75);p,n,a=self.c.cap_data(self.c.faces(self.s)[self.i]);self.check_cap(r,p,n,a*.75**2);self.assertAlmostEqual(self.c.volume(r),self.c.volume(self.s),delta=self.c.volume(self.s)*.002)
        i=next(i for i,f in enumerate(self.c.faces(r)) if self.c.is_plane(f) and abs(self.c.cap_data(f)[0][2]-100)<1e-6 and len(shapes(f,TopAbs_WIRE))==1);extend(self.c,r,i,5)
    def test_extrude(self):extend(self.c,self.s,self.i,5)
    def test_inset_recess(self):
        from test_inset import InsetCAD
        from freeform_tools_inset_core import recess
        r=inset_scaled(self.c,self.s,self.i,.65)
        i=next(i for i,f in enumerate(self.c.faces(r)) if self.c.is_plane(f) and abs(self.c.cap_data(f)[0][2]-100)<1e-6 and len(shapes(f,TopAbs_WIRE))==1)
        c=InsetCAD();a=c.cap_data(c.faces(r)[i])[2];result=recess(c,r,i,3)
        self.assertAlmostEqual(c.volume(r)-c.volume(result),3*a,delta=c.volume(r)*.002)
    def test_edit_after_subdivision(self):
        r=region_build(self.c,self.s,2,25,75,0)
        i=next(i for i,f in enumerate(self.c.faces(r)) if self.c.is_plane(f) and abs(self.c.cap_data(f)[0][2]-100)<1e-6)
        p,n,a=self.c.cap_data(self.c.faces(r)[i]);out=edit_cap(self.c,r,i,20,scale=1.1);self.check_cap(out,p,n,a*1.21)
    def test_subdivision(self):
        r=region_build(self.c,self.s,2,25,75,0);self.assertGreater(len(self.c.faces(r)),len(self.c.faces(self.s)))
    def test_bad_face(self):
        with self.assertRaises(ValueError):cap_axis(self.c,self.s,next(i for i,f in enumerate(self.c.faces(self.s)) if not self.c.is_plane(f)))
    def test_bad_scale(self):
        with self.assertRaises(ValueError):edit_cap(self.c,self.s,self.i,30,scale=0)

class Dispatch(unittest.TestCase):
    def test_solid_fallback(self):
        from test_shortcuts import load
        from types import SimpleNamespace as NS
        from unittest.mock import Mock,patch
        import sys
        gui=Mock();gui.Control.activeDialog.return_value=False;obj=object();gui.Selection.getSelectionEx.return_value=[NS(Object=obj,SubElementNames=['Face2'])]
        panel=Mock();factory=Mock(return_value=panel);common=NS(SESSION=None);msg=Mock()
        cls=load('freeform_tools_solid.py','SolidCommand',dict(Gui=gui,common=common,selected=Mock(side_effect=ValueError('unsupported')),SolidPanel=Mock(),message=msg,report=Mock()))
        with patch.dict(sys.modules,{'freeform_tools_curved_object':NS(is_curved_family=lambda o:False),'freeform_tools_cap_panel':NS(CapPanel=factory),'freeform_tools_general_edit':NS(GeneralPanel=Mock(side_effect=ValueError('unsupported')))}): cls(2).Activated()
        factory.assert_called_once_with(obj,'Face2',2);gui.Control.showDialog.assert_called_once_with(panel);msg.assert_not_called()
    def test_inset_fallback(self):
        from test_shortcuts import load
        from types import SimpleNamespace as NS
        from unittest.mock import Mock,patch
        import sys
        gui=Mock();gui.Control.activeDialog.return_value=False;obj=object();gui.Selection.getSelectionEx.return_value=[NS(Object=obj,SubElementNames=['Face2'])]
        panel=Mock();factory=Mock(return_value=panel);common=NS(SESSION=None);msg=Mock()
        cls=load('freeform_tools_inset.py','InsetCommand',dict(Gui=gui,common=common,InsetPanel=Mock(side_effect=ValueError('unsupported')),message=msg,report=Mock()))
        with patch.dict(sys.modules,{'freeform_tools_cap_panel':NS(ScaledInsetPanel=factory)}): cls().Activated()
        factory.assert_called_once_with(obj,'Face2');gui.Control.showDialog.assert_called_once_with(panel);msg.assert_not_called()
    def test_compound_guard(self):
        import ast
        from pathlib import Path
        from types import SimpleNamespace as NS
        node=next(n for n in ast.parse((Path(__file__).resolve().parents[1]/'freeform_tools_curved_object.py').read_text()).body if isinstance(n,ast.FunctionDef) and n.name=='checked_shape');env={'root_coordinates':lambda o:None};exec(compile(ast.Module(body=[node],type_ignores=[]),'test','exec'),env)
        face=NS(isSame=lambda x:x is face);solid=NS(ShapeType='Solid',isNull=lambda:False,isValid=lambda:True,Shells=[1],Volume=1,Faces=[face],Edges=[face],Vertexes=[face]);solid.Solids=[solid]
        compound=NS(ShapeType='Compound',isNull=lambda:False,isValid=lambda:True,Solids=[solid],Faces=[face],Edges=[face],Vertexes=[face]);o=NS(Shape=compound)
        self.assertIs(env['checked_shape'](o),solid);compound.Edges.append(object())
        with self.assertRaises(ValueError):env['checked_shape'](o)
