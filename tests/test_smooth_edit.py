import os,unittest,zipfile,tempfile
import numpy as np
from freeform_tools_smooth_field import SmoothField,LocalSmoothField,ProtectedField,continuity,compare_continuity
from freeform_tools_general_edit_core import Model,nearest
from test_general_edit import Adapter,HAS

class FieldTests(unittest.TestCase):
    def test_nodes_and_affine(self):
        p=np.array([[0,0,0],[1,0,0],[0,2,0],[0,0,3],[2,1,3]],float)
        q=np.array([[.2,.3,.4],[1.2,.8,2.]])
        A=np.array([[1,.3,0],[0,1,.4],[.2,0,1.]])
        d=p@A.T+2-p
        f=SmoothField(p,d)
        np.testing.assert_allclose(f(p),p+d,atol=1e-9)
        np.testing.assert_allclose(f(q),q@A.T+2,atol=1e-9)
    def test_non_affine_nodes(self):
        p=np.array([[0,0,0],[1,0,0],[0,2,0],[0,0,3],[2,1,3]],float)
        d=np.zeros_like(p);d[2,2]=.2
        f=SmoothField(p,d);np.testing.assert_allclose(f(p),p+d,atol=1e-9)
    def test_local_near_duplicate_nodes(self):
        p=np.array([[0,0,0],[.31,0,0],[0,3,0],[0,0,5],[0,3,5],[15,0,0],[15,3,0],[15,0,5],[15,3,5]],float)
        d=np.zeros_like(p);d[0]=[0,1,0]
        f=LocalSmoothField(p,d)
        np.testing.assert_allclose(f(p),p+d,atol=1e-8)
        q=np.random.default_rng(42).uniform([-5,-5,-5],[25,10,10],(2000,3))
        self.assertLessEqual(np.linalg.norm(f(q)-q,axis=1).max(),2.+1e-9)
    def test_fixed_plane_mask(self):
        p=np.array([[0,0,0],[2,0,0],[2,2,0],[0,2,0],[1,1,3],[1,2,4]],float)
        d=np.zeros_like(p);d[4]=[0,0,.4]
        f=ProtectedField(SmoothField(p,d),p,d,[(p[:4],np.array([0,0,1.]))])
        q=np.array([[.4,.8,0],[1.5,1.9,0],[1,1,0]])
        np.testing.assert_allclose(f(q),q,atol=1e-12)
        np.testing.assert_allclose(f(p),p+d,atol=1e-9)
    def test_local_affine(self):
        p=np.array([[0,0,0],[1,0,0],[0,2,0],[0,0,3],[2,1,3]],float)
        A=np.array([[1,.3,0],[0,1,.4],[.2,0,1.]])
        f=LocalSmoothField(p,p@A.T+2-p);q=np.array([[.2,.3,.4],[1.2,.8,2.]])
        np.testing.assert_allclose(f(q),q@A.T+2,atol=1e-9)
    def test_angle_guard(self):
        b={(0,1):(0.,0.),(1,2):(90.,90.)}
        self.assertEqual(compare_continuity(b,{(0,1):(.2,.1),(1,2):(85.,80.)})['smooth_edges'],1)
        with self.assertRaises(ValueError):compare_continuity(b,{(0,1):(3.,.1),(1,2):(85.,80.)})
        with self.assertRaises(ValueError):compare_continuity(b,{(0,1):(.2,.1),(1,2):(5.,4.)})

@unittest.skipUnless(HAS,'OCP unavailable')
class Kernel(unittest.TestCase):
    def test_cylinder(self):
        from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder
        from test_uv_general import partition
        c=Adapter();s=BRepPrimAPI_MakeCylinder(10,30).Shape();s=partition(c,s,[i for i,f in enumerate(c.faces(s)) if not c.planar(f)],4,3)[0]
        m=Model(c,s);p=m.points.copy();i=np.argmin(abs(p[:,2]-10)+abs(p[:,0]-10));p[i]+=[.3,0,0]
        out,info=m.build(p,smooth=True);self.assertFalse(c.bop_error(out));self.assertGreater(info['smooth_edges'],0);self.assertLess(info['max_angle'],2.)
    def test_trimmed_caps_stay_fixed(self):
        from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder
        from test_uv_general import partition
        c=Adapter();s=BRepPrimAPI_MakeCylinder(10,30).Shape()
        s=partition(c,s,[i for i,f in enumerate(c.faces(s)) if not c.planar(f)],6,3)[0]
        m=Model(c,s);p=m.points.copy();i=np.argmin(abs(p[:,2]-10)+abs(p[:,0]-10));p[i]+=[.3,0,0]
        f,_=m.smooth_field(p-m.points)
        caps=[spec for spec in m.specs if spec[0]=='plane' and spec[2] is None];self.assertEqual(len(caps),2)
        for spec in caps:
            for w in spec[1]:
                for j,_ in w:
                    q=c.edge_samples(m.edges[j],np.linspace(0,1,71));np.testing.assert_allclose(f(q),q,atol=1e-8)
        out,info=m.build(p,smooth=True);self.assertFalse(c.bop_error(out));self.assertLess(info['max_angle'],2.)
    def test_dense_sweep_field(self):
        path=os.environ.get('FFT3D_DENSE_REFINED_BREP')
        if not path:self.skipTest('External user fixture not distributed')
        from OCP.BRepTools import BRepTools
        from OCP.BRep import BRep_Builder
        from OCP.TopoDS import TopoDS_Shape
        from freeform_tools_math import transform_nodes
        from freeform_tools_general_edit_core import fit_curve,fit_surface
        c=Adapter();s=TopoDS_Shape();self.assertTrue(BRepTools.Read_s(s,path,BRep_Builder()))
        m=Model(c,s);p=m.points;ids=tuple(np.where((p[:,0]<-82)&(p[:,1]>-32)&(p[:,1]<-12))[0]);self.assertEqual(len(ids),12)
        for move,factors in [((.3,0.,0.),(1.,1.,1.)),((0.,0.,0.),(1.02,1.02,1.02))]:
            target=np.asarray(transform_nodes(p,ids,move,factors=factors));d=target-p
            field,mode=m.smooth_field(d);self.assertEqual(mode,'local');np.testing.assert_allclose(field(p),target,atol=1e-8)
            q=m._field_probe;self.assertLessEqual(np.max(np.linalg.norm(field(q)-q,axis=1)),2*np.max(np.linalg.norm(d,axis=1))+1e-8)
            _,E,F=m.samples(65);err=max([fit_curve(field(q),65)[1] for q in E]+[fit_surface(field(q),65)[1] for q in F if q is not None]);self.assertLessEqual(err,m.tol)
    def test_user_sweep(self):
        path=os.environ.get('FFT3D_SMOOTH_FIXTURE')
        if not path:self.skipTest('External user fixture not distributed')
        from OCP.BRepTools import BRepTools
        from OCP.BRep import BRep_Builder
        from OCP.TopoDS import TopoDS_Shape
        c=Adapter()
        with zipfile.ZipFile(path) as z,tempfile.TemporaryDirectory() as td:
            s=TopoDS_Shape();self.assertTrue(BRepTools.Read_s(s,z.extract('FFT3DLocalFace001.Shape.brp',td),BRep_Builder()))
            m=Model(c,s);p=m.points.copy();i=np.argmin(np.linalg.norm(p-p.mean(0),axis=1));p[i]+=[1,0,0]
            old,_=m.build(p);out,info=m.build(p,smooth=True)
            b=continuity(c,s,m.points,nearest);a=continuity(c,old,p,nearest)
            self.assertLess(info['max_angle'],max(a[k][0] for k in b if b[k][0]<=1.)*.2)
            self.assertEqual(info['smooth_edges'],28);self.assertEqual(info['sharp_edges'],8);self.assertFalse(c.bop_error(out))

    def test_user_saved_ring_scale(self):
        path=os.environ.get('FFT3D_SMOOTH_FIXTURE')
        if not path:self.skipTest('External user fixture not distributed')
        from OCP.BRepTools import BRepTools
        from OCP.BRep import BRep_Builder
        from OCP.TopoDS import TopoDS_Shape
        c=Adapter()
        with zipfile.ZipFile(path) as z,tempfile.TemporaryDirectory() as td:
            def read(name):
                s=TopoDS_Shape();self.assertTrue(BRepTools.Read_s(s,z.extract(name,td),BRep_Builder()));return s
            original=read('FFT3DLocalFace001.Shape.brp');edited=read('FFT3DLocalFace002.Shape.brp')
            m=Model(c,original);p=np.array(c.nodes(edited))
            self.assertEqual(len(p),len(m.points))
            self.assertEqual(np.count_nonzero(np.linalg.norm(p-m.points,axis=1)>1e-5),4)
            b=continuity(c,original,m.points,nearest);old=continuity(c,edited,p,nearest)
            oldmax=max(old[k][0] for k in b if b[k][0]<=1.)
            out,info=m.build(p,smooth=True)
            self.assertGreater(oldmax,45.);self.assertLess(info['max_angle'],.5)
            self.assertFalse(c.bop_error(out))
