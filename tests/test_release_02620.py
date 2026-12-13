"""Axial fallback and actual-geometry regression (external fixtures optional)."""
import math,os,tempfile,unittest,zipfile
import numpy as np
from freeform_tools_modifier_field import AxialModifier
from freeform_tools_twist_prepare import clean_planar,ColumnStack
from freeform_tools_general_edit_core import Model
from test_general_edit import Adapter,HAS,shapes

class Math(unittest.TestCase):
    def test_linear_twist(self):
        f=AxialModifier([0,0,20],[0,0,1],90,20,linear=True)
        q=np.array([[4,0,0],[4,0,10],[4,0,20]])
        np.testing.assert_allclose(f(q),[[4,0,0],[math.sqrt(8),math.sqrt(8),10],[0,4,20]],atol=1e-12)
    def test_original_smooth_weight(self):
        f=AxialModifier([0,0,20],[0,0,1],90,20)
        self.assertAlmostEqual(float(f.weight([0,0,5])),.103515625)
    def test_total_fallback_dispatch(self):
        import sys
        from types import SimpleNamespace as NS
        from unittest.mock import Mock,patch
        from test_shortcuts import load
        obj=NS();gui=Mock();gui.Control.activeDialog.return_value=False;gui.Selection.getSelectionEx.return_value=[NS(Object=obj,SubElementNames=['Face1'])]
        panel=Mock();factory=Mock(return_value=panel);common=NS(SESSION=None,ICONS='');msg=Mock()
        env=dict(os=os,Gui=gui,App=NS(ActiveDocument=object()),common=common,message=msg,report=Mock(),TwistPanel=Mock(),selection=Mock(side_effect=ValueError('collinear')))
        cmd=load('freeform_tools_solid_twist.py','TwistCommand',env)()
        with patch.dict(sys.modules,{'freeform_tools_local_twist':NS(general_modifier_panel=lambda:factory)}):cmd.Activated()
        factory.assert_called_once_with(obj,['Face1'],full=True);self.assertIs(common.SESSION,panel);msg.assert_not_called()

if HAS:
    from OCP.BRepTools import BRepTools
    from OCP.BRep import BRep_Builder
    from OCP.TopoDS import TopoDS_Shape
    from OCP.BRepAdaptor import BRepAdaptor_Surface
    from OCP.GeomAbs import GeomAbs_Cylinder
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder,BRepPrimAPI_MakeBox
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeWire,BRepBuilderAPI_MakeEdge,BRepBuilderAPI_MakeVertex
    from OCP.BRepOffsetAPI import BRepOffsetAPI_ThruSections
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Fuse,BRepAlgoAPI_Common
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape
    from OCP.ShapeUpgrade import ShapeUpgrade_UnifySameDomain
    from OCP.gp import gp_Ax2,gp_Circ,gp_Dir,gp_Pnt
    from OCP.TopAbs import TopAbs_SHELL

class TwistAdapter(Adapter):
    def planar_polygonal(self,s):return all(self.planar(f) for f in self.faces(s))
    def refine(self,s):
        u=ShapeUpgrade_UnifySameDomain(s,True,True,True);u.Build();return u.Shape()
    def same_planar_region(self,f,g):
        return math.isclose(self.area(f),self.area(g),rel_tol=1e-8,abs_tol=1e-7) and math.isclose(self.area(BRepAlgoAPI_Common(f,g).Shape()),self.area(f),rel_tol=1e-8,abs_tol=1e-7)
    def cylinder(self,f):return BRepAdaptor_Surface(f).GetType()==GeomAbs_Cylinder
    def make_cylinder(self,c,a,r,h):return BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(*c),gp_Dir(*a)),r,h).Shape()
    def circle_loft(self,centers,axis,r,refs):
        loft=BRepOffsetAPI_ThruSections(True,False,1e-7);loft.CheckCompatibility(True);loft.SetMaxDegree(3)
        for p,x in zip(centers,refs):loft.AddWire(BRepBuilderAPI_MakeWire(BRepBuilderAPI_MakeEdge(gp_Circ(gp_Ax2(gp_Pnt(*p),gp_Dir(*axis),gp_Dir(*x)),r)).Edge()).Wire())
        loft.Build();self_check=loft.IsDone()
        if not self_check:raise ValueError('loft')
        return loft.Shape()
    def sample_distance(self,s,points):
        shell=shapes(s,TopAbs_SHELL)[0]
        return max(BRepExtrema_DistShapeShape(BRepBuilderAPI_MakeVertex(gp_Pnt(*p)).Vertex(),shell).Value() for p in points)
    def fuse_parts(self,parts):
        s=parts[0]
        for p in parts[1:]:s=BRepAlgoAPI_Fuse(s,p).Shape()
        return self.refine(s)

@unittest.skipUnless(HAS,'OCP unavailable')
class Kernel(unittest.TestCase):
    def setUp(self):self.c=TwistAdapter()
    def fixture(self,env,brep):
        path=os.environ.get(env)
        if not path:self.skipTest('External user fixture not distributed')
        with zipfile.ZipFile(path) as z,tempfile.TemporaryDirectory() as td:
            s=TopoDS_Shape();self.assertTrue(BRepTools.Read_s(s,z.extract(brep,td),BRep_Builder()));return s
    def check_stack(self,s,center):
        c=self.c;stack=ColumnStack(c,s,center,[0,0,1]);self.assertEqual(len(stack.columns),4)
        for linear in (False,True):
            f=stack.field(55,100,linear);r,info=stack.build(f)
            self.assertFalse(c.bop_error(r));self.assertLessEqual(info['error'],.005);self.assertAlmostEqual(c.adaptive_volume(r),c.adaptive_volume(s),delta=.001*c.volume(s));self.assertEqual(sum(c.planar(x) for x in c.faces(r)),4)
            print('columns',linear,len(c.faces(r)),info,flush=True)
    def test_four_columns(self):
        c=self.c;axis=[0,0,1];parts=[c.make_cylinder([0,0,0],axis,15,5)]
        for x in (-8,8):
            for y in (-8,8):parts.append(c.make_cylinder([x,y,5],axis,2,25))
        parts.append(c.make_cylinder([0,0,30],axis,15,5));self.check_stack(c.fuse_parts(parts),[0,0,35])
    def test_user_columns(self):self.check_stack(self.fixture('FFT3D_COLUMNS_FIXTURE','Pad002.Shape.brp'),[0,0,35])
    def test_user_block(self):
        c=self.c;s=self.fixture('FFT3D_BLOCK_FIXTURE','FFT3DLocalFace014.Shape.brp');q=clean_planar(c,s);self.assertEqual((len(c.nodes(s)),len(c.nodes(q))),(12,8));m=Model(c,q);center=np.array([12.41154957,0.,3.5]);axis=np.array([0.,-1.,0.]);sel=m.points[np.abs(m.points[:,1])<1e-6]
        for linear in (False,True):
            f=AxialModifier(center,axis,55,36.67452621*(1 if linear else .75),linear=linear);r,info=m.build_modifier(f if linear else m.protect_axial_caps(f,sel),'axial');self.assertFalse(c.bop_error(r));self.assertEqual(len(c.faces(r)),6);self.assertLessEqual(info['error'],m.tol);print('block',linear,info,flush=True)
    def test_reverse_stack(self):
        c=self.c;axis=[0,0,1];parts=[c.make_cylinder([0,0,0],axis,10,2),c.make_cylinder([5,0,2],axis,2,10),c.make_cylinder([0,0,12],axis,10,2)];s=c.fuse_parts(parts);st=ColumnStack(c,s,[0,0,0],[0,0,1]);self.assertAlmostEqual(st.depth,10);np.testing.assert_allclose(st.axis,[0,0,-1]);r,_=st.build(st.field(30,100,True));self.assertFalse(c.bop_error(r))
