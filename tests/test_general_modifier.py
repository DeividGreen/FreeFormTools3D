import unittest
import numpy as np
from freeform_tools_modifier_field import AxialModifier,section_frame
from freeform_tools_general_edit_core import Model
from test_general_edit import Adapter,HAS

class Math(unittest.TestCase):
    def test_ring_plane(self):
        c,a=section_frame([[1,0,3],[0,1,3],[-1,0,3],[0,-1,3]])
        np.testing.assert_allclose(c,[0,0,3]);np.testing.assert_allclose(a,[0,0,1])
        for p in ([[0,0,0],[1,1,1],[2,2,2]],[[0,0,0],[1,0,0],[0,1,0],[0,0,1]]):
            with self.assertRaises(ValueError):section_frame(p)
    def test_twist_and_scale(self):
        field=AxialModifier([0,0,0],[0,0,1],90,10,1.5,True)
        q=np.array([[2,0,0],[2,0,10],[2,0,-10],[2,0,5],[2,0,-5]])
        r=field(q);np.testing.assert_allclose(r[0],[0,3,0],atol=1e-12);np.testing.assert_allclose(r[1:3],q[1:3]);np.testing.assert_allclose(r[3,:2],r[4,:2]);np.testing.assert_allclose(r[:,2],q[:,2])
        np.testing.assert_allclose(field(q.reshape(1,5,3)),r.reshape(1,5,3))
    def test_one_side(self):
        f=AxialModifier([0,0,10],[0,0,1],90,5)
        np.testing.assert_allclose(f([[1,0,10],[1,0,12],[1,0,5],[1,0,0]]),[[0,1,10],[0,1,12],[1,0,5],[1,0,0]],atol=1e-12)
    def test_inverse(self):
        f=AxialModifier([1,2,3],[1,1,1],70,4,1.3,True)
        q=np.random.default_rng(42).normal(size=(30,3));r=f(q);z=(q-f.center)@f.axis;w=np.clip(1-abs(z)/4,0,1);w=w**3*(10+w*(-15+6*w));scale=1+.3*w
        rot=AxialModifier(f.center,f.axis,-70,4,1,True)(r)-f.center
        recovered=f.center+z[:,None]*f.axis+(rot-z[:,None]*f.axis)/scale[:,None]
        np.testing.assert_allclose(recovered,q,atol=1e-12)

@unittest.skipUnless(HAS,'OCP unavailable')
class Kernel(unittest.TestCase):
    def run_case(self,s,field,label):
        c=Adapter();m=Model(c,s);r,info=m.build_modifier(field,'axial');self.assertFalse(c.bop_error(r));self.assertEqual(len(c.faces(r)),len(m.faces));self.assertLessEqual(info['error'],m.tol);self.assertLessEqual(info['max_angle'],2);print(label,info,flush=True)
    def test_cylinder_twist_taper(self):
        from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder
        from test_uv_general import partition
        c=Adapter();s=BRepPrimAPI_MakeCylinder(5,20).Shape();s=partition(c,s,[i for i,f in enumerate(c.faces(s)) if not c.planar(f)],4,2)[0]
        self.run_case(s,AxialModifier([0,0,20],[0,0,1],35,15,1.2),'cylinder cap')
    def test_cylinder_ring(self):
        from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder
        from test_uv_general import partition
        c=Adapter();s=BRepPrimAPI_MakeCylinder(5,20).Shape();s=partition(c,s,[i for i,f in enumerate(c.faces(s)) if not c.planar(f)],4,2)[0]
        self.run_case(s,AxialModifier([0,0,10],[0,0,1],25,9,.8,True),'cylinder ring')
    def test_box_twist(self):
        from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
        self.run_case(BRepPrimAPI_MakeBox(10,8,25).Shape(),AxialModifier([5,4,25],[0,0,1],25,20,1.),'box')

    def test_user_sweep_modifier(self):
        import os,zipfile,tempfile
        path=os.environ.get('FFT3D_SMOOTH_FIXTURE')
        if not path:self.skipTest('External user fixture not distributed')
        from OCP.BRepTools import BRepTools
        from OCP.BRep import BRep_Builder
        from OCP.TopoDS import TopoDS_Shape
        from OCP.BRepGProp import BRepGProp
        from OCP.GProp import GProp_GProps
        c=Adapter()
        with zipfile.ZipFile(path) as z,tempfile.TemporaryDirectory() as td:
            s=TopoDS_Shape();self.assertTrue(BRepTools.Read_s(s,z.extract('FFT3DLocalFace001.Shape.brp',td),BRep_Builder()))
            m=Model(c,s);f=m.faces[17];p=GProp_GProps();BRepGProp.SurfaceProperties_s(f,p)
            center=np.array(p.CentreOfMass().Coord());a,b,d,e=c.bounds_uv(f);n=np.array(c.normal(f,(a+b)/2,(d+e)/2));n/=np.linalg.norm(n)
            if np.max(-(m.points-center)@n)<1e-7:n=-n
            self.run_case(s,AxialModifier(center,n,15,35,1.10),'user sweep')

class Dispatch(unittest.TestCase):
    def test_uv_and_legacy_routes(self):
        import os,sys
        from types import SimpleNamespace as NS
        from unittest.mock import Mock,patch
        from test_shortcuts import load
        gui=Mock();gui.Control.activeDialog.return_value=False
        factory=Mock();legacy=Mock();msg=Mock();common=NS(SESSION=None,ICONS='')
        env=dict(os=os,Gui=gui,App=NS(ActiveDocument=object()),common=common,message=msg,report=Mock(),LocalPanel=legacy,selection=lambda:('legacy',),is_local=lambda o:False,general_modifier_panel=lambda:factory)
        cmd=load('freeform_tools_local_twist.py','LocalCommand',env)()
        modules={'freeform_tools_curved_object':NS(is_curved_family=lambda o:False),'freeform_tools_curved_twist_object':NS(is_curved_twist=lambda o:False),'freeform_tools_general_modifier':NS(GeneralModifierPanel=factory)}
        with patch.dict(sys.modules,modules):
            uv=NS(FFT3DUVEditable=True);gui.Selection.getSelectionEx.return_value=[NS(Object=uv,SubElementNames=['Face1'])];cmd.Activated();factory.assert_called_with(uv,['Face1'])
            obj=NS();gui.Selection.getSelectionEx.return_value=[NS(Object=obj,SubElementNames=['Vertex1','Vertex2','Vertex3'])];cmd.Activated();factory.assert_called_with(obj,['Vertex1','Vertex2','Vertex3'])
            gui.Selection.getSelectionEx.return_value=[NS(Object=obj,SubElementNames=['Face1'])];cmd.Activated();legacy.assert_called_once_with('legacy')
            msg.assert_not_called()
