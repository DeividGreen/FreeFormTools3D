import math,unittest,os
import numpy as np
from freeform_tools_general_edit_core import Model,interp,fit_curve,fit_surface,coons_uv,linear_parts,edge_deform
from test_uv_general import HAS,UVAdapter,partition,shapes
if HAS:
    from OCP.BRep import BRep_Tool,BRep_Builder
    from OCP.BRepTools import BRepTools,BRepTools_WireExplorer
    from OCP.BRepAdaptor import BRepAdaptor_Surface,BRepAdaptor_Curve
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace,BRepBuilderAPI_MakeWire,BRepBuilderAPI_MakeEdge
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder,BRepPrimAPI_MakeBox
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut
    from OCP.TopAbs import TopAbs_EDGE,TopAbs_VERTEX,TopAbs_WIRE,TopAbs_REVERSED
    from OCP.TopoDS import TopoDS,TopoDS_Shape
    from OCP.GeomAbs import GeomAbs_Plane
    from OCP.Geom import Geom_BSplineCurve,Geom_BSplineSurface
    from OCP.TColgp import TColgp_Array1OfPnt,TColgp_Array2OfPnt
    from OCP.TColStd import TColStd_Array1OfReal,TColStd_Array1OfInteger
    from OCP.gp import gp_Pnt
    from OCP.BRepCheck import BRepCheck_Analyzer

class Math(unittest.TestCase):
    def test_interp(self):
        for n in (9,17,33):
            t=np.linspace(0,1,2*n-1);q=np.stack((t,t*t,t**3),1);p,e=fit_curve(q,n);self.assertLess(e,1e-12)
            g=q[:,None,:]+q[None,:,:];p,e=fit_surface(g,n);self.assertLess(e,1e-12)
    def test_affine_edge(self):
        from freeform_tools_math import transform_nodes
        p=np.array([[1.,0,0],[0,1,0],[0,0,2]])
        t=np.linspace(0,1,17);q=np.stack((np.cos(t*np.pi/2),np.sin(t*np.pi/2),0*t),1)
        # Both ends selected: entire curved edge follows the same affine transform.
        ids=(0,1);a=(0.,0.,30.);f=(1.2,1.2,1.2);delta=np.array(transform_nodes(p,ids,angles=a,factors=f))-p
        linear=linear_parts(p,ids,a,f);out=edge_deform(q,t,p,delta,linear,ids)
        c=p[list(ids)].mean(0);np.testing.assert_allclose(out,(q-c)@(linear[0]+np.eye(3)).T+c,atol=1e-12)
    def test_coons(self):
        t=np.linspace(0,1,17);z=np.zeros_like(t);o=np.ones_like(t);s=[np.stack(x,1) for x in ((t,z),(o,t),(t,o),(z,t))];uv=coons_uv(s,t);np.testing.assert_allclose(uv[:,:,0],np.broadcast_to(t[:,None],(17,17)),atol=1e-12)

class Adapter(UVAdapter):
    def degenerate_node(self,e):
        if BRep_Tool.Degenerated_s(e):return BRep_Tool.Pnt_s(TopoDS.Vertex_s(shapes(e,TopAbs_VERTEX)[0])).Coord()
        return None
    def nodes(self,s):return [BRep_Tool.Pnt_s(TopoDS.Vertex_s(v)).Coord() for v in shapes(s,TopAbs_VERTEX)]
    def edges(self,s):return [TopoDS.Edge_s(e) for e in shapes(s,TopAbs_EDGE)]
    def face_edges(self,f):return self.edges(f)
    def same(self,a,b):return a.IsSame(b)
    def planar(self,f):return BRepAdaptor_Surface(f).GetType()==GeomAbs_Plane
    def reversed(self,e):return e.Orientation()==TopAbs_REVERSED
    def wires(self,f):
        outer=BRepTools.OuterWire_s(f);ws=[outer]+[TopoDS.Wire_s(w) for w in shapes(f,TopAbs_WIRE) if not w.IsSame(outer)];out=[]
        for w in ws:
            we=BRepTools_WireExplorer(w,f);es=[]
            while we.More():es.append(we.Current());we.Next()
            out.append(es)
        return out
    def edge_samples(self,e,t):
        c=BRepAdaptor_Curve(e);a,b=c.FirstParameter(),c.LastParameter();return np.array([c.Value(float(a+(b-a)*x)).Coord() for x in t])
    def point(self,f,u,v):return BRepAdaptor_Surface(f).Value(float(u),float(v)).Coord()
    def normal(self,f,u,v):
        from OCP.gp import gp_Vec
        p=gp_Pnt();a=gp_Vec();b=gp_Vec();BRepAdaptor_Surface(f).D1(float(u),float(v),p,a,b)
        return a.Crossed(b).Coord()
    def edge_uv(self,f,e,t):
        c=BRep_Tool.CurveOnSurface_s(e,f,0.,0.);a,b=BRep_Tool.Range_s(e,f);return [c.Value(float(a+(b-a)*x)).Coord() for x in t]
    def arrays(self,k,m):
        ka=TColStd_Array1OfReal(1,len(k));ma=TColStd_Array1OfInteger(1,len(k))
        for i,(a,b) in enumerate(zip(k,m),1):ka.SetValue(i,a);ma.SetValue(i,b)
        return ka,ma
    def make_edge(self,p,k,m):
        a=TColgp_Array1OfPnt(1,len(p));ka,ma=self.arrays(k,m)
        for i,x in enumerate(p,1):a.SetValue(i,gp_Pnt(*x))
        return BRepBuilderAPI_MakeEdge(Geom_BSplineCurve(a,ka,ma,3,False)).Edge()
    def make_patch(self,f,p,k,m,kv=None,mv=None):
        a=TColgp_Array2OfPnt(1,len(p),1,len(p[0]));ka,ma=self.arrays(k,m);kb,mb=self.arrays(k if kv is None else kv,m if mv is None else mv)
        for i,row in enumerate(p,1):
            for j,x in enumerate(row,1):a.SetValue(i,j,gp_Pnt(*x))
        s=Geom_BSplineSurface(a,ka,kb,ma,mb,3,3,False,False);g=BRepBuilderAPI_MakeFace(s,1e-7).Face();g.Orientation(f.Orientation());return g
    def make_planar(self,f,rings):
        ws=[]
        for r in rings:
            w=BRepBuilderAPI_MakeWire()
            for e,rev in r:w.Add(TopoDS.Edge_s(e.Reversed()) if rev else e)
            if not w.IsDone():raise ValueError('wire')
            ws.append(w.Wire())
        maker=BRepBuilderAPI_MakeFace(ws[0],True)
        if not maker.IsDone():raise ValueError('plane')
        for w in ws[1:]:maker.Add(w)
        q=maker.Face()
        if not BRepCheck_Analyzer(q).IsValid():raise ValueError('planar face invalid')
        return q

@unittest.skipUnless(HAS,'OCP unavailable')
class Kernel(unittest.TestCase):
    def setUp(self):self.c=Adapter()
    def split(self,s):return partition(self.c,s,[i for i,f in enumerate(self.c.faces(s)) if not self.c.planar(f)],4,3)[0]
    def edit(self,s,select,delta):
        m=Model(self.c,s);p=m.points.copy();ids=select(p);self.assertTrue(np.any(ids));p[ids]+=delta;out,info=m.build(p);self.assertFalse(self.c.bop_error(out));self.assertLessEqual(info['error'],info['tolerance']);print('general edit:',len(m.faces),info);return out
    def test_cylinder_node(self):
        s=self.split(BRepPrimAPI_MakeCylinder(10,30).Shape());self.edit(s,lambda p:(abs(p[:,2]-10)<1e-5)&(p[:,0]>9),[2,0,0])
    def test_cylinder_ring_scale(self):
        s=self.split(BRepPrimAPI_MakeCylinder(10,30).Shape());m=Model(self.c,s);p=m.points.copy();ids=tuple(np.where(abs(p[:,2]-10)<1e-5)[0]);p[list(ids),:2]*=1.2;out,info=m.build(p,linear_parts(m.points,ids,(0.,0.,0.),(1.2,1.2,1.)));self.assertFalse(self.c.bop_error(out));print('ring',info)
    def test_cylinder_cap(self):
        s=self.split(BRepPrimAPI_MakeCylinder(10,30).Shape());self.edit(s,lambda p:p[:,2]>29.9,[0,0,2])
    def test_tube(self):
        s=self.split(BRepAlgoAPI_Cut(BRepPrimAPI_MakeCylinder(10,30).Shape(),BRepPrimAPI_MakeCylinder(6,30).Shape()).Shape());self.edit(s,lambda p:(abs(p[:,2]-10)<1e-5)&(p[:,0]>9),[1,0,0])
    def test_organic(self):
        path=os.environ.get('FFT3D_ORGANIC_BREP');
        if not path:self.skipTest('External user fixture')
        s=TopoDS_Shape();self.assertTrue(BRepTools.Read_s(s,path,BRep_Builder()));s=partition(self.c,s,[i for i,f in enumerate(self.c.faces(s)) if not self.c.planar(f)],2,2)[0];m=Model(self.c,s);p=m.points.copy();mid=(p[:,2]>p[:,2].min()+1)&(p[:,2]<p[:,2].max()-1);i=np.where(mid)[0][0];p[i,0]+=.15;out,info=m.build(p);self.assertFalse(self.c.bop_error(out));print('organic',info)
    def test_proportional_rotate(self):
        from freeform_tools_math import transform_nodes
        s=self.split(BRepPrimAPI_MakeCylinder(10,30).Shape());m=Model(self.c,s);ids=tuple(np.where((abs(m.points[:,2]-10)<1e-5)|(abs(m.points[:,2]-20)<1e-5))[0]);a=(0.,0.,12.);f=(1.05,1.05,1.);rad=14.
        p=transform_nodes(m.points,ids,angles=a,factors=f,radius=rad);out,info=m.build(p,linear_parts(m.points,ids,a,f,rad));self.assertFalse(self.c.bop_error(out))
    def test_face_rotate_reedit(self):
        from freeform_tools_math import transform_nodes
        s=self.split(BRepPrimAPI_MakeCylinder(10,30).Shape());m=Model(self.c,s);ids=tuple(np.where((m.points[:,2]>9.9)&(m.points[:,2]<20.1)&(m.points[:,0]>=-1e-6)&(m.points[:,1]>=-1e-6))[0]);self.assertEqual(len(ids),4)
        a=(0.,12.,0.);f=(1.,1.,1.);p=transform_nodes(m.points,ids,angles=a,factors=f);r,info=m.build(p,linear_parts(m.points,ids,a,f));self.assertFalse(self.c.bop_error(r))
        m2=Model(self.c,r);p2=m2.points.copy();p2[np.argmin(np.linalg.norm(p2-p[ids[0]],axis=1)),0]+=.15;r2,_=m2.build(p2);self.assertFalse(self.c.bop_error(r2))
    def test_identity(self):
        s=self.split(BRepPrimAPI_MakeCylinder(10,30).Shape());m=Model(self.c,s);r,info=m.build(m.points);self.assertIs(r,s);self.assertEqual(info['samples'],0)
    def test_loft(self):
        from test_cap_edit import grip,CapCAD
        s=self.split(grip(CapCAD()));self.edit(s,lambda p:(p[:,2]>35)&(p[:,2]<70)&(p[:,0]>5),[1,0,0])
    def test_bent_pipe(self):
        from OCP.BRepOffsetAPI import BRepOffsetAPI_MakePipeShell
        from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeVertex
        from OCP.gp import gp_Dir,gp_Ax2,gp_Circ
        path=BRepBuilderAPI_MakeWire(BRepBuilderAPI_MakeEdge(gp_Circ(gp_Ax2(gp_Pnt(0,0,0),gp_Dir(0,0,1)),50),0,math.pi/2).Edge()).Wire()
        profile=BRepBuilderAPI_MakeWire(BRepBuilderAPI_MakeEdge(gp_Circ(gp_Ax2(gp_Pnt(50,0,0),gp_Dir(0,1,0)),3)).Edge()).Wire()
        pipe=BRepOffsetAPI_MakePipeShell(path);pipe.SetMode(False);pipe.Add(profile,BRepBuilderAPI_MakeVertex(gp_Pnt(50,0,0)).Vertex(),False,False);pipe.Build();self.assertTrue(pipe.MakeSolid());s=self.split(pipe.Shape());self.edit(s,lambda p:(p[:,0]>10)&(p[:,1]>10)&(p[:,2]>2.5),[0,0,.4])
    def test_nonplanar_four_edge_cap(self):
        s=self.split(BRepPrimAPI_MakeCylinder(10,30).Shape());m=Model(self.c,s);p=m.points.copy();i=np.argmax(p[:,2]+.01*p[:,0]);p[i,2]+=1
        out,info=m.build(p);self.assertFalse(self.c.bop_error(out));self.assertLessEqual(info['error'],info['tolerance'])
        self.assertEqual(len(self.c.faces(out)),len(m.faces))
    def test_reject_unsplit(self):
        with self.assertRaises(ValueError):Model(self.c,BRepPrimAPI_MakeCylinder(10,30).Shape())

class Dispatch(unittest.TestCase):
    def test_general_fallback_multiple(self):
        from test_shortcuts import load
        from types import SimpleNamespace as NS
        from unittest.mock import Mock,patch
        import sys
        gui=Mock();gui.Control.activeDialog.return_value=False;obj=object();gui.Selection.getSelectionEx.return_value=[NS(Object=obj,SubElementNames=['Face2','Edge3'])];p=Mock();factory=Mock(return_value=p);common=NS(SESSION=None);msg=Mock()
        cls=load('freeform_tools_solid.py','SolidCommand',dict(Gui=gui,common=common,selected=Mock(side_effect=ValueError('unsupported')),SolidPanel=Mock(),message=msg,report=Mock()))
        with patch.dict(sys.modules,{'freeform_tools_curved_object':NS(is_curved_family=lambda o:False),'freeform_tools_general_edit':NS(GeneralPanel=factory)}):cls(2).Activated()
        factory.assert_called_once_with(obj,['Face2','Edge3'],2);gui.Control.showDialog.assert_called_once_with(p);msg.assert_not_called()
    def test_tube_dispatch_uv_marker(self):
        from types import SimpleNamespace as NS
        from freeform_tools_tube_dispatch import candidate
        o=NS(FFT3DUVEditable=True,Shape=NS(Faces=[NS(Surface=type('Cylinder',(),{})())]));self.assertFalse(candidate([NS(Object=o)]))
