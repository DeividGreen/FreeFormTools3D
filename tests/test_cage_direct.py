"""Real kernel regressions for original-topology FFD."""
import unittest,time,os
import numpy as np
from freeform_tools_cage_direct import DirectModel,DirectUnavailable,should_try
from freeform_tools_cage_general import CageField,prepare_model,build_model
from freeform_tools_cage_math import lattice,offsets,check_field
from freeform_tools_uv_boundary import rectangular_boundary
from test_curved_local import CAD,HAS
from test_cylinder_smooth import CylinderAdapter
if HAS:
    from OCP.BRepAdaptor import BRepAdaptor_Surface
    from OCP.GeomAbs import GeomAbs_BSplineSurface,GeomAbs_Plane
    from OCP.BRep import BRep_Tool,BRep_Builder
    from OCP.BRepTools import BRepTools
    from OCP.TopoDS import TopoDS,TopoDS_Shape
    from OCP.TopAbs import TopAbs_FORWARD,TopAbs_REVERSED,TopAbs_EDGE,TopAbs_VERTEX
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge,BRepBuilderAPI_MakeWire,BRepBuilderAPI_MakeFace,BRepBuilderAPI_Sewing,BRepBuilderAPI_MakeSolid
    from OCP.BRepLib import BRepLib
    from OCP.BRepCheck import BRepCheck_Analyzer
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
    from OCP.BRepGProp import BRepGProp
    from test_solid import shapes

class DirectCAD(CAD):
    cylinder_rims=CylinderAdapter.cylinder_rims
    def direct_margin(self,s):
        from OCP.TopAbs import TopAbs_FACE
        tol=max(BRep_Tool.Tolerance_s(convert(e)) for kind,convert in ((TopAbs_EDGE,TopoDS.Edge_s),(TopAbs_VERTEX,TopoDS.Vertex_s),(TopAbs_FACE,TopoDS.Face_s)) for e in shapes(s,kind))
        return max(1e-7,min(2e-6,tol)) if tol<=4e-6 else tol
    def direct_rectangular(self,f):return rectangular_boundary(self,f)
    def direct_data(self,f,bounds):
        a=BRepAdaptor_Surface(f);u0,u1,v0,v1=bounds
        if a.GetType()==GeomAbs_Plane:
            p=np.array([[self.point(f,u,v) for v in (v0,v1)] for u in (u0,u1)])
            return ([u0,u1],[2,2],1),([v0,v1],[2,2],1),p,None
        if a.GetType()!=GeomAbs_BSplineSurface:return None
        s=a.BSpline().Copy()
        if s.IsUPeriodic() or s.IsVPeriodic():return None
        s.Segment(*bounds)
        u=([s.UKnot(i) for i in range(1,s.NbUKnots()+1)],[s.UMultiplicity(i) for i in range(1,s.NbUKnots()+1)],s.UDegree())
        v=([s.VKnot(i) for i in range(1,s.NbVKnots()+1)],[s.VMultiplicity(i) for i in range(1,s.NbVKnots()+1)],s.VDegree())
        p=np.array([[s.Pole(i,j).Coord() for j in range(1,s.NbVPoles()+1)] for i in range(1,s.NbUPoles()+1)])
        w=np.array([[s.Weight(i,j) for j in range(1,s.NbVPoles()+1)] for i in range(1,s.NbUPoles()+1)]) if s.IsURational() or s.IsVRational() else None
        return u,v,p,w
    def direct_patch(self,f,p,ku,mu,kv,mv,du,dv,w,trim):
        base=self.make_relief_patch(f,p,ku,mu,kv,mv,du,dv,w)
        if not trim:return base
        surf=BRep_Tool.Surface_s(base);ff=TopoDS.Face_s(f.Oriented(TopAbs_FORWARD));wire=BRepBuilderAPI_MakeWire()
        for e in self.wires(ff)[0]:
            pc=BRep_Tool.CurveOnSurface_s(e,ff,0.,0.);a,b=BRep_Tool.Range_s(e,ff)
            q=BRepBuilderAPI_MakeEdge(pc,surf,a,b).Edge()
            if not BRepLib.BuildCurve3d_s(q,1e-7):raise ValueError('3d curve')
            q.Orientation(e.Orientation());wire.Add(q)
        if not wire.IsDone():raise ValueError('wire')
        q=BRepBuilderAPI_MakeFace(surf,wire.Wire(),True).Face();q.Orientation(f.Orientation());BRepLib.SameParameter_s(q,1e-7,True)
        if not BRepCheck_Analyzer(q).IsValid() or len(self.face_edges(q))!=len(self.face_edges(f)):raise ValueError('trim invalid')
        return q
    def direct_plane(self,f):
        maker=BRepBuilderAPI_MakeFace(BRepTools.OuterWire_s(f),True)
        if not maker.IsDone():return None
        q=maker.Face()
        if not self.planar(q) or not BRepCheck_Analyzer(q).IsValid() or len(self.face_edges(q))!=len(self.face_edges(f)):return None
        return q
    def direct_sew(self,faces,margin):
        from OCP.TopAbs import TopAbs_SHELL
        sew=BRepBuilderAPI_Sewing(margin)
        for f in faces:sew.Add(f)
        sew.Perform();out=sew.SewedShape();shells=shapes(out,TopAbs_SHELL)
        if len(shells)!=1:raise ValueError('shell')
        shell=TopoDS.Shell_s(shells[0])
        if not BRep_Tool.IsClosed_s(shell):raise ValueError('shell open')
        s=BRepBuilderAPI_MakeSolid(shell).Solid()
        if self.volume(s)<0:s.Reverse()
        if not BRepCheck_Analyzer(s).IsValid():raise ValueError('sew invalid')
        return s

@unittest.skipUnless(HAS,'OCP unavailable')
class Kernel(unittest.TestCase):
    def setUp(self):self.c=DirectCAD()
    def field(self,s,amount=.05,d=(2,2,2)):
        raw=self.c.bounds(s);b=tuple(zip(raw[:3],raw[3:]));base=lattice(b,d);q=np.array(base);q[-1,0]+=amount;check_field(b,d,offsets(base,q));return CageField(b,d,q)
    def test_box_nonlinear(self):
        s=BRepPrimAPI_MakeBox(10,10,10).Shape();m=DirectModel(self.c,s);f=self.field(s);r,i=m.build(f);self.assertEqual(i['before'],i['after']);self.assertLessEqual(i['error'],m.fit_limit);self.assertFalse(self.c.bop_error(r));print(i,flush=True)
    def test_segmented_rect(self):
        from freeform_tools_uv_core import partition
        s=BRepPrimAPI_MakeBox(10,10,10).Shape();s=partition(self.c,s,[0],2,2)[0];m=DirectModel(self.c,s);r,i=m.build(self.field(s));self.assertEqual(i['before'],i['after']);self.assertFalse(self.c.bop_error(r));print(i,flush=True)
    def test_segmented_curved(self):
        from freeform_tools_uv_core import partition
        c=self.c;s=BRepPrimAPI_MakeBox(10,10,10).Shape();fs=c.faces(s);f=fs[0];a,b,d,e=c.bounds_uv(f)
        p=np.array([[c.point(f,a+(b-a)*u,d+(e-d)*v) for v in np.linspace(0,1,4)] for u in np.linspace(0,1,4)]);p[1:3,1:3,0]-=.3
        q=c.make_relief_patch(f,p,[a,b],[4,4],[d,e],[4,4],3,3,None);s=c.sew([q]+fs[1:])
        self.assertFalse(should_try(c,s))
        i=next(i for i,f in enumerate(c.faces(s)) if c.planar(f) and c.bounds(f)[0]<1e-6 and c.bounds(f)[3]>9.9)
        s=partition(c,s,[i],3,3)[0];self.assertTrue(should_try(c,s));m=DirectModel(c,s);r,info=m.build(self.field(s,.1,(3,3,3)))
        self.assertEqual(len(c.faces(r)),14);self.assertEqual(len(c.edges(r)),len(c.edges(s)));self.assertFalse(c.bop_error(r));self.assertLess(info['poles_after'],200)
    def test_reject_unsupported_periodic(self):
        from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder
        s=BRepPrimAPI_MakeCylinder(2,5).Shape()
        with self.assertRaises(DirectUnavailable):DirectModel(self.c,s)
    def test_reject_wrong_topology(self):
        from unittest.mock import patch
        s=BRepPrimAPI_MakeBox(10,10,10).Shape();m=DirectModel(self.c,s)
        with patch.object(self.c,'direct_sew',return_value=s):
            with self.assertRaises(DirectUnavailable):m.build(self.field(s,.1))
    def test_affine_native_poles(self):
        s=BRepPrimAPI_MakeBox(10,10,10).Shape();m=DirectModel(self.c,s);raw=self.c.bounds(s);b=tuple(zip(raw[:3],raw[3:]));d=(3,3,3);q=np.array(lattice(b,d));q[:,0]+=.15*q[:,2]
        r,i=m.build(CageField(b,d,q));self.assertEqual(i['poles_before'],i['poles_after']);self.assertEqual(i['before'],i['after'])
    def test_real(self):
        path=os.environ.get('FFT3D_FFD_FIXTURE')
        if not path:self.skipTest('External user fixture')
        s=TopoDS_Shape();assert BRepTools.Read_s(s,path,BRep_Builder());t=time.monotonic();m=DirectModel(self.c,s);print('prep',time.monotonic()-t,m.poles,m.margin,flush=True);f=self.field(s,.025,(3,3,3));r,i=m.build(f);print('direct',i,time.monotonic()-t,flush=True);self.assertEqual(i['before'],i['after'])
