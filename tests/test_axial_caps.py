import math,unittest
import numpy as np
from freeform_tools_modifier_field import AxialModifier,PlanarAxialModifier
from freeform_tools_general_edit_core import Model,remains_planar
from test_general_edit import Adapter,HAS

class Math(unittest.TestCase):
    def test_tilted_cap_and_selected_ring(self):
        t=np.linspace(0,2*np.pi,129)
        cap=np.stack((15+3*np.cos(t),3*np.sin(t),10+3*np.cos(t)),1)
        selected=np.stack((3*np.cos(t),3*np.sin(t),0*t),1)
        f=AxialModifier([0,0,0],[0,0,1],30,25,1.15,True)
        p=PlanarAxialModifier(f,[cap],selected);self.assertEqual(len(p.masks),1)
        q=p(cap);self.assertGreater(np.ptp(f.weight(cap)),.1)
        _,sv,_=np.linalg.svd(q-q.mean(0),full_matrices=False);self.assertLess(sv[-1],1e-10)
        np.testing.assert_allclose(p(selected),f(selected),atol=1e-12)
        np.testing.assert_allclose(p(q[:1]*0+100),f(q[:1]*0+100),atol=1e-12)
    def test_parallel_cap_unchanged(self):
        t=np.linspace(0,2*np.pi,129);cap=np.stack((3*np.cos(t),3*np.sin(t),10+0*t),1)
        f=AxialModifier([0,0,0],[0,0,1],30,25,1.15,True)
        p=PlanarAxialModifier(f,[cap],cap);self.assertEqual(len(p.masks),0)
        np.testing.assert_allclose(p(cap),f(cap),atol=1e-12)
    def test_conflicting_selection_rejected(self):
        t=np.linspace(0,2*np.pi,129);cap=np.stack((3*np.cos(t),3*np.sin(t),10+3*np.cos(t)),1)
        f=AxialModifier([0,0,0],[0,0,1],30,25,1.15,True)
        with self.assertRaisesRegex(ValueError,'incompatible'):PlanarAxialModifier(f,[cap],cap[:2])

@unittest.skipUnless(HAS,'OCP unavailable')
class Kernel(unittest.TestCase):
    def test_bent_pipe_trimmed_caps(self):
        from test_uv_general import partition
        from OCP.BRepOffsetAPI import BRepOffsetAPI_MakePipeShell
        from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeVertex,BRepBuilderAPI_MakeWire,BRepBuilderAPI_MakeEdge
        from OCP.gp import gp_Dir,gp_Ax2,gp_Circ,gp_Pnt
        c=Adapter();path=BRepBuilderAPI_MakeWire(BRepBuilderAPI_MakeEdge(gp_Circ(gp_Ax2(gp_Pnt(0,0,0),gp_Dir(0,0,1)),50),0,math.pi/2).Edge()).Wire()
        profile=BRepBuilderAPI_MakeWire(BRepBuilderAPI_MakeEdge(gp_Circ(gp_Ax2(gp_Pnt(50,0,0),gp_Dir(0,1,0)),3)).Edge()).Wire()
        pipe=BRepOffsetAPI_MakePipeShell(path);pipe.SetMode(False);pipe.Add(profile,BRepBuilderAPI_MakeVertex(gp_Pnt(50,0,0)).Vertex(),False,False);pipe.Build();self.assertTrue(pipe.MakeSolid());s=pipe.Shape()
        s=partition(c,s,[i for i,f in enumerate(c.faces(s)) if not c.planar(f)],2,6)[0];m=Model(c,s)
        center=np.array([50/math.sqrt(2),50/math.sqrt(2),0]);axis=np.array([-1,1,0])/math.sqrt(2);q=m.points[abs((m.points-center)@axis)<1e-6];self.assertEqual(len(q),6)
        f=AxialModifier(center,axis,10,50,1.05,True)
        with self.assertRaisesRegex(ValueError,'cara plana recortada'):m._adaptive_fit(f)
        p=m.protect_axial_caps(f,q);self.assertEqual(len(p.masks),2);np.testing.assert_allclose(p(q),f(q),atol=1e-12)
        r,info=m.build_modifier(p,'axial');self.assertFalse(c.bop_error(r));self.assertEqual(len(c.faces(r)),14);self.assertEqual(sum(c.planar(face) for face in c.faces(r)),2);self.assertLessEqual(info['error'],m.tol);self.assertLessEqual(info['max_angle'],2.);print('Protected bent pipe:',info,flush=True)
