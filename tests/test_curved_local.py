import unittest, math
import numpy as np
from freeform_tools_curved_local_core import inset,extrude,cells
from freeform_tools_conform import open_periodic_cylinders,conform
from freeform_tools_general_edit_core import Model
from freeform_tools_uv_core import partition
from test_general_edit import Adapter,HAS
if HAS:
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder,BRepPrimAPI_MakePrism,BRepPrimAPI_MakeBox
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Fuse,BRepAlgoAPI_Cut,BRepAlgoAPI_Common
    from OCP.BRepCheck import BRepCheck_Analyzer
    from OCP.BRep import BRep_Tool,BRep_Builder
    from OCP.BRepTools import BRepTools
    from OCP.TopoDS import TopoDS_Shape,TopoDS
    from OCP.TopAbs import TopAbs_REVERSED,TopAbs_EDGE,TopAbs_VERTEX
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeVertex
    from OCP.gp import gp_Vec,gp_Pnt
    from test_solid import shapes
class CAD(Adapter):
    def polynomial_spline(self,f):
        from OCP.BRepAdaptor import BRepAdaptor_Surface
        from OCP.GeomAbs import GeomAbs_BSplineSurface
        a=BRepAdaptor_Surface(f)
        if a.GetType()!=GeomAbs_BSplineSurface:return None
        s=a.BSpline()
        if s.IsURational() or s.IsVRational() or s.IsUPeriodic() or s.IsVPeriodic():return None
        return (([s.UKnot(i) for i in range(1,s.NbUKnots()+1)],[s.UMultiplicity(i) for i in range(1,s.NbUKnots()+1)],s.UDegree()),([s.VKnot(i) for i in range(1,s.NbVKnots()+1)],[s.VMultiplicity(i) for i in range(1,s.NbVKnots()+1)],s.VDegree()))
    def native_relief_data(self,f,bounds):
        from OCP.BRepAdaptor import BRepAdaptor_Surface
        from OCP.GeomAbs import GeomAbs_BSplineSurface
        a=BRepAdaptor_Surface(f)
        if a.GetType()!=GeomAbs_BSplineSurface:return None
        s=a.BSpline().Copy()
        if s.IsUPeriodic() or s.IsVPeriodic():return None
        s.Segment(*bounds)
        u=([s.UKnot(i) for i in range(1,s.NbUKnots()+1)],[s.UMultiplicity(i) for i in range(1,s.NbUKnots()+1)],s.UDegree())
        v=([s.VKnot(i) for i in range(1,s.NbVKnots()+1)],[s.VMultiplicity(i) for i in range(1,s.NbVKnots()+1)],s.VDegree())
        w=np.array([[s.Weight(i,j) for j in range(1,s.NbVPoles()+1)] for i in range(1,s.NbUPoles()+1)]) if s.IsURational() or s.IsVRational() else None
        return u,v,w
    def make_relief_patch(self,f,p,ku,mu,kv,mv,du,dv,weights):
        from OCP.Geom import Geom_BSplineSurface
        from OCP.TColgp import TColgp_Array2OfPnt
        from OCP.TColStd import TColStd_Array2OfReal
        from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace
        a=TColgp_Array2OfPnt(1,len(p),1,len(p[0]));ka,ma=self.arrays(ku,mu);kb,mb=self.arrays(kv,mv)
        for i,row in enumerate(p,1):
            for j,x in enumerate(row,1):a.SetValue(i,j,gp_Pnt(*x))
        if weights is None:s=Geom_BSplineSurface(a,ka,kb,ma,mb,du,dv,False,False)
        else:
            w=TColStd_Array2OfReal(1,len(p),1,len(p[0]))
            for i,row in enumerate(weights,1):
                for j,x in enumerate(row,1):w.SetValue(i,j,float(x))
            s=Geom_BSplineSurface(a,w,ka,kb,ma,mb,du,dv,False,False)
        g=BRepBuilderAPI_MakeFace(s,1e-7).Face();g.Orientation(f.Orientation());return g
    def oriented_normal(self,f,u,v):return np.array(self.normal(f,u,v))*(-1 if f.Orientation()==TopAbs_REVERSED else 1)
    def prism(self,f,d):return BRepPrimAPI_MakePrism(f,gp_Vec(*d)).Shape()
    def intersection(self,a,b):return BRepAlgoAPI_Common(a,b).Shape()
    def union(self,a,b):return BRepAlgoAPI_Fuse(a,b).Shape()
    def subtract(self,a,b):return BRepAlgoAPI_Cut(a,b).Shape()
    def check_blind(self,s,index,tool):
        rim=BRepTools.OuterWire_s(self.faces(s)[index])
        for i,f in enumerate(self.faces(s)):
            if i==index:continue
            hit=self.intersection(f,tool)
            if hit.IsNull():continue
            if self.faces(hit):raise ValueError('contact')
            ps=[BRep_Tool.Pnt_s(TopoDS.Vertex_s(v)).Coord() for v in shapes(hit,TopAbs_VERTEX)]
            for e in shapes(hit,TopAbs_EDGE):ps.extend(self.edge_samples(TopoDS.Edge_s(e),np.linspace(0,1,17)))
            for p in ps:
                dist=BRepExtrema_DistShapeShape(BRepBuilderAPI_MakeVertex(gp_Pnt(*p)).Vertex(),rim)
                if dist.Value()>1e-6:raise ValueError('contact')
@unittest.skipUnless(HAS,'OCP unavailable')
class Kernel(unittest.TestCase):
    def setUp(self):
        self.c=CAD();self.s=partition(self.c,BRepPrimAPI_MakeCylinder(4,10).Shape(),[0],4,2)[0]
    def check(self,s):self.assertTrue(BRepCheck_Analyzer(s).IsValid());self.assertFalse(self.c.bop_error(s))
    def test_inset(self):
        r=inset(self.c,self.s,0,.7);self.check(r);self.assertEqual(len(self.c.faces(r)),len(self.c.faces(self.s))+8);self.assertAlmostEqual(self.c.volume(r),self.c.volume(self.s),places=5)
        center=self.c.full_patch(self.c.faces(self.s)[0],cells(self.c,self.c.faces(self.s)[0],.7)[4]);b=self.c.bounds(center)
        i=next(i for i,f in enumerate(self.c.faces(r)) if max(abs(x-y) for x,y in zip(self.c.bounds(f),b))<1e-6)
        for dist in (0.5,-0.5):
            out=extrude(self.c,r,i,dist);self.check(out)
            self.assertGreater((self.c.volume(out)-self.c.volume(r))*dist,0)
            Model(self.c,conform(self.c,out)).samples(5)
    def test_segmented_neighbour(self):
        r=inset(self.c,self.s,0,.7);self.check(r)
        i=next(i for i,f in enumerate(self.c.faces(r)) if not self.c.planar(f) and self.c.rectangular(f) and len(self.c.face_edges(f))>4)
        self.assertEqual(len(self.c.face_edges(self.c.faces(r)[i])),6)
        q=inset(self.c,r,i,.6);self.check(q);self.assertEqual(len(self.c.faces(q)),len(self.c.faces(r))+8)
        self.assertAlmostEqual(self.c.volume(q),self.c.volume(r),places=5)
        self.check(extrude(self.c,r,i,.15))
    def test_inset_area_disagreement(self):
        # Simulate inconsistent numerical area integration between full and
        # smaller domains, while retaining real kernel geometry and BOP.
        from unittest.mock import patch
        a=self.c.area(self.c.faces(self.s)[0]);native=self.c.area
        with patch.object(self.c,'area',side_effect=lambda f:native(f)*(1.001 if native(f)<.9*a else 1.)), patch.object(self.c,'equivalent',wraps=self.c.equivalent) as verify:
            r=inset(self.c,self.s,0,.7);self.check(r);verify.assert_called_once()
            self.assertAlmostEqual(self.c.volume(r),self.c.volume(self.s),places=5)
        with patch.object(self.c,'area',side_effect=lambda f:native(f)*(1.001 if native(f)<.9*a else 1.)), patch.object(self.c,'equivalent',side_effect=ValueError('not equivalent')):
            with self.assertRaisesRegex(ValueError,'equivalencia del Inset'):inset(self.c,self.s,0,.7)
    def test_inset_bounds_disagreement(self):
        from unittest.mock import patch
        with patch.object(self.c,'check_bounds',side_effect=ValueError('numerical bounds')), patch.object(self.c,'equivalent',wraps=self.c.equivalent) as verify:
            r=inset(self.c,self.s,0,.7);self.check(r);verify.assert_called_once()
        with patch.object(self.c,'check_bounds',side_effect=ValueError('numerical bounds')), patch.object(self.c,'equivalent',side_effect=ValueError('not equivalent')):
            with self.assertRaisesRegex(ValueError,'equivalencia del Inset'):inset(self.c,self.s,0,.7)
    def test_extrude(self):
        r=extrude(self.c,self.s,0,1.);self.check(r);self.assertGreater(self.c.volume(r),self.c.volume(self.s))
        with self.assertRaises(ValueError):extrude(self.c,self.s,0,-1.)
    def test_reject_large_patch(self):
        s=partition(self.c,BRepPrimAPI_MakeCylinder(4,10).Shape(),[0],2,2)[0]
        with self.assertRaises(ValueError):extrude(self.c,s,0,1.)
    def test_reject_breakthrough(self):
        with self.assertRaises(ValueError):extrude(self.c,self.s,0,-20.)
    def test_hole_prepare(self):
        s=self.c.subtract(BRepPrimAPI_MakeBox(10,10,5).Shape(),BRepPrimAPI_MakeCylinder(__import__('OCP.gp',fromlist=['gp_Ax2']).gp_Ax2(gp_Pnt(5,5,-1),__import__('OCP.gp',fromlist=['gp_Dir']).gp_Dir(0,0,1)),2,7).Shape())
        r=open_periodic_cylinders(self.c,s);self.check(r);self.assertEqual(len(self.c.faces(r)),len(self.c.faces(s))+3);m=Model(self.c,conform(self.c,r));m.samples(5)
    def test_bspline(self):
        m=Model(self.c,self.s);r,_=m.build_modifier(lambda p:p+np.array([.02,0,0])*p[...,2,None],'test');self.check(r)
        i=next(i for i,f in enumerate(self.c.faces(r)) if not self.c.planar(f) and self.c.rectangular(f))
        q=inset(self.c,r,i,.6);self.check(q);self.check(extrude(self.c,r,i,.15))
