"""Independent analytic CSG regression: transverse, oblique and blind bores."""
import unittest
from dataclasses import replace
from unittest.mock import patch
import numpy as np
from freeform_tools_brep_regions import analyze,Settings
from freeform_tools_brep_intersect import plan
from freeform_tools_brep_cad import reconstruct,Result

try:
    from OCP.gp import gp_Pnt,gp_Dir,gp_Ax2,gp_Pln
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder,BRepPrimAPI_MakeHalfSpace
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut,BRepAlgoAPI_Common
    from OCP.ShapeUpgrade import ShapeUpgrade_UnifySameDomain
    from OCP.BRepCheck import BRepCheck_Analyzer
    from OCP.BOPAlgo import BOPAlgo_ArgumentAnalyzer
    from OCP.TopAbs import TopAbs_FACE,TopAbs_EDGE,TopAbs_SOLID,TopAbs_SHELL,TopAbs_REVERSED
    from OCP.TopTools import TopTools_IndexedMapOfShape
    from OCP.TopExp import TopExp,TopExp_Explorer
    from OCP.BRep import BRep_Tool
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps
    from OCP.BRepMesh import BRepMesh_IncrementalMesh
    from OCP.TopoDS import TopoDS
    from OCP.TopLoc import TopLoc_Location
    HAVE_OCP=True
except ImportError:
    HAVE_OCP=False


def cylinder(base,axis,r,h):
    return BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(*base),gp_Dir(*axis)),r,h).Shape()


def triangulate(shape):
    BRepMesh_IncrementalMesh(shape,.008,False,.075,False).Perform()
    pts=[];f=[];e=TopExp_Explorer(shape,TopAbs_FACE)
    while e.More():
        face=TopoDS.Face_s(e.Current());loc=TopLoc_Location()
        tri=BRep_Tool.Triangulation_s(face,loc);trans=loc.Transformation();start=len(pts)
        for i in range(1,tri.NbNodes()+1):
            v=tri.Node(i).Transformed(trans);pts.append((v.X(),v.Y(),v.Z()))
        for j in range(1,tri.NbTriangles()+1):
            a,b,c=tri.Triangle(j).Get();row=[start+a-1,start+b-1,start+c-1]
            f.append(row if face.Orientation()!=TopAbs_REVERSED else row[::-1])
        e.Next()
    p=np.array(pts);_,ix,inv=np.unique(np.round(p,8),axis=0,return_index=True,return_inverse=True)
    return p[ix],inv[np.array(f)]


def make_mesh(base,axis,r,h):
    shape=cylinder((0,0,0),(0,0,1),6,10)
    shape=BRepAlgoAPI_Cut(shape,cylinder((0,0,-1),(0,0,1),2,12)).Shape()
    shape=BRepAlgoAPI_Cut(shape,cylinder(base,axis,r,h)).Shape()
    return triangulate(shape)


def build_ocp(m,spec):
    solids={k:cylinder(base,axis,r,h) for k,base,axis,r,h in spec.cylinders}
    shape=solids[spec.outer]
    for k in spec.holes:
        op=BRepAlgoAPI_Cut(shape,solids[k]);assert op.IsDone();shape=op.Shape()
    for k in spec.planes:
        p=m.regions[k].surface;w=8*spec.extent
        face=BRepBuilderAPI_MakeFace(gp_Pln(gp_Pnt(*p.origin),gp_Dir(*p.normal)),-w,w,-w,w).Face()
        half=BRepPrimAPI_MakeHalfSpace(face,gp_Pnt(*(p.origin-spec.extent*p.normal))).Solid()
        op=BRepAlgoAPI_Common(shape,half);assert op.IsDone();shape=op.Shape()
    op=ShapeUpgrade_UnifySameDomain(shape,True,True,False);op.Build();return op.Shape()


@unittest.skipUnless(HAVE_OCP,'Independent OCCT test requires OCP')
class Intersections(unittest.TestCase):
    def test_synthetic_bores_and_rigid_transforms(self):
        cases=[((0,-8,4),(0,1,0),1.2,16),((0,-8,3),(0,1,0),1.1,4.7),((0,-8,4),(0,1,.2),1.2,16)]
        rng=np.random.default_rng(763);rot,_=np.linalg.qr(rng.normal(size=(3,3)));rot[:,0]*=np.linalg.det(rot)
        for k,args in enumerate(cases):
            p,f=make_mesh(*args)
            if k==2:p=p@rot+[17.,-9.,12.];f=f[rng.permutation(len(f))]
            with self.subTest(case=k):
                m=analyze(p,f,Settings(.12,balance_radius=True));self.assertEqual(len(m.pending),0)
                spec=plan(m);self.assertIsNotNone(spec)
                shape=build_ocp(m,spec);self.assertTrue(BRepCheck_Analyzer(shape).IsValid())
                for kind,n in ((TopAbs_FACE,len(m.regions)),(TopAbs_SOLID,1),(TopAbs_SHELL,1)):
                    idx=TopTools_IndexedMapOfShape();TopExp.MapShapes_s(shape,kind,idx);self.assertEqual(idx.Extent(),n)
                g=GProp_GProps();BRepGProp.VolumeProperties_s(shape,g,1e-8,True)
                self.assertLess(abs(g.Mass()-m.volume),m.area*m.settings.tolerance)
                self.assertLessEqual(BRep_Tool.MaxTolerance_s(shape,TopAbs_EDGE),2.01e-7)
                bop=BOPAlgo_ArgumentAnalyzer();bop.SetShape1(shape);bop.SelfInterMode=True;bop.Perform();self.assertFalse(bop.HasFaulty())
    def test_reject_pending_and_penetrating_vertex(self):
        p,f=make_mesh((0,-8,4),(0,1,0),1.2,16);m=analyze(p,f,Settings(.12,balance_radius=True))
        self.assertIsNotNone(plan(m));labels=m.labels.copy();labels[0]=-1
        self.assertIsNone(plan(replace(m,labels=labels)))
        self.assertIsNone(plan(replace(m,points=np.vstack((m.points,[0,0,5])))))
    def test_existing_success_takes_precedence(self):
        p,f=make_mesh((0,-8,4),(0,1,0),1.2,16);m=analyze(p,f,Settings(.12,balance_radius=True))
        r=Result('complete',object(),m.labels.copy())
        with patch('freeform_tools_brep_cad._check_mesh',return_value=''),patch('freeform_tools_brep_cad._reconstruct',return_value=r),patch('freeform_tools_brep_intersect.reconstruct') as alternative:
            self.assertIs(reconstruct(m),r);alternative.assert_not_called()

if __name__=='__main__':unittest.main()
