import unittest
import numpy as np
from test_reconstruct import CAD,HAS,RefinedCAD
from freeform_tools_reconstruct_core import reconstruct
from freeform_tools_uv_core import partition
if HAS:
    from OCP.BRep import BRep_Tool
    from OCP.BRepBuilderAPI import BRepBuilderAPI_Sewing,BRepBuilderAPI_MakeSolid
    from OCP.BRepLib import BRepLib
    from OCP.TopoDS import TopoDS
    from OCP.TopAbs import TopAbs_EDGE,TopAbs_VERTEX,TopAbs_FACE,TopAbs_SHELL
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
    from test_solid import shapes
class OrganicCAD(RefinedCAD):
    def spline_support_signature(self,f):
        from OCP.BRepAdaptor import BRepAdaptor_Surface
        from OCP.GeomAbs import GeomAbs_BSplineSurface
        a=BRepAdaptor_Surface(f)
        if a.GetType()!=GeomAbs_BSplineSurface:return None
        s=a.BSpline()
        if s.IsUPeriodic() or s.IsVPeriodic():return None
        return (s.UDegree(),s.VDegree(),tuple(s.UKnot(i) for i in range(1,s.NbUKnots()+1)),tuple(s.VKnot(i) for i in range(1,s.NbVKnots()+1)),tuple(s.UMultiplicity(i) for i in range(1,s.NbUKnots()+1)),tuple(s.VMultiplicity(i) for i in range(1,s.NbVKnots()+1)),tuple(tuple(s.Pole(i,j).Coord() for j in range(1,s.NbVPoles()+1)) for i in range(1,s.NbUPoles()+1)),tuple(tuple(s.Weight(i,j) for j in range(1,s.NbVPoles()+1)) for i in range(1,s.NbUPoles()+1)))
    def max_tolerance(self,s):
        return max(BRep_Tool.Tolerance_s(convert(x)) for t,convert in ((TopAbs_EDGE,TopoDS.Edge_s),(TopAbs_VERTEX,TopoDS.Vertex_s),(TopAbs_FACE,TopoDS.Face_s)) for x in shapes(s,t))
    def boundary_matches(self,a,b,tol):
        from OCP.BRepExtrema import BRepExtrema_DistShapeShape
        from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeVertex
        from OCP.BRep import BRep_Builder
        from OCP.TopoDS import TopoDS_Compound
        from OCP.gp import gp_Pnt
        for f,g in ((a,b),(b,a)):
            w=TopoDS_Compound();builder=BRep_Builder();builder.MakeCompound(w)
            for e in self.face_edges(g):builder.Add(w,e)
            for e in self.face_edges(f):
                for pt in self.edge_samples(e,np.linspace(0,1,17)):
                    d=BRepExtrema_DistShapeShape(BRepBuilderAPI_MakeVertex(gp_Pnt(*map(float,pt))).Vertex(),w)
                    if not d.IsDone() or d.Value()>tol:return False
        return True
    def sew_organic(self,faces,tol):
        from OCP.BRepBuilderAPI import BRepBuilderAPI_Copy
        from OCP.BRep import BRep_Builder
        from OCP.TopoDS import TopoDS_Compound
        comp=TopoDS_Compound();builder=BRep_Builder();builder.MakeCompound(comp)
        for f in faces:builder.Add(comp,f)
        sew=BRepBuilderAPI_Sewing(tol);sew.Add(BRepBuilderAPI_Copy(comp).Shape())
        sew.Perform();sh=sew.SewedShape();shells=shapes(sh,TopAbs_SHELL)
        if sew.NbFreeEdges() or len(shells)!=1:raise ValueError('open organic shell')
        shell=TopoDS.Shell_s(shells[0]);sol=BRepBuilderAPI_MakeSolid(shell).Solid();BRepLib.OrientClosedSolid_s(sol);return sol

@unittest.skipUnless(HAS,'OCP unavailable')
class Organic(unittest.TestCase):
    def test_compact_plane(self):
        c=OrganicCAD();s,_=partition(c,BRepPrimAPI_MakeBox(10,10,10).Shape(),[0],3,3)
        ids=[i for i,f in enumerate(c.faces(s)) if max(abs(c.bounds(f)[j]) for j in (0,3))<1e-8]
        out,info=reconstruct(c,s,['Face%d'%(i+1) for i in ids],'organic',.02,3.,.5,1e-6)
        self.assertEqual(info['after'],6);self.assertIn('compacto',info['method']);self.assertFalse(c.bop_error(out));self.assertLessEqual(info['rim'],1e-6)
        print('organic plane',info,flush=True)
    def test_pair_deformed(self):
        from test_reconstruct_crease import Kernel
        _,s,names=Kernel().fixture();c=OrganicCAD()
        out,info=reconstruct(c,s,names,'organic',.02,5.,.5,1e-6)
        self.assertEqual(info['after'],6);self.assertFalse(c.bop_error(out));self.assertLessEqual(info['error'],.02)
        print('organic crease',info,flush=True)
    def test_invalid_budget(self):
        c=OrganicCAD();s,_=partition(c,BRepPrimAPI_MakeBox(10,10,10).Shape(),[0],2,2)
        for vol,rim in [(0,1e-6),(.5,.001),(6,1e-6)]:
            with self.assertRaises(ValueError):reconstruct(c,s,['Face1','Face2'],'organic',.02,3.,vol,rim)
    def test_excess_tolerance_rejected(self):
        c=OrganicCAD();s,_=partition(c,BRepPrimAPI_MakeBox(10,10,10).Shape(),[0],2,2)
        from unittest.mock import patch
        ids=[i for i,f in enumerate(c.faces(s)) if max(abs(c.bounds(f)[j]) for j in (0,3))<1e-8]
        names=['Face%d'%(i+1) for i in ids]
        with patch.object(c,'max_tolerance',side_effect=lambda shape:1e-7 if shape.IsSame(s) else .01):
            with self.assertRaisesRegex(ValueError,'tolerancia topológica'):reconstruct(c,s,names,'organic',.02,3.,.5,1e-6)
