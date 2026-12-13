import math, unittest
from freeform_tools_local_twist_math import frame, law, mapping, deformation, setup, edge_samples, surface_poles, patch_derivatives
from freeform_tools_solid_math import edges, reconstruction, reconstruction_volume, MODES
from freeform_tools_solid_twist_math import cad_knots
from freeform_tools_solid_extrude_math import extrude_face
from freeform_tools_math import transform_nodes
from test_solid import P,L,HAS,shapes
CAP=(4,5,6,7)

class LocalMath(unittest.TestCase):
    def test_depth(self): self.assertEqual(frame(P,L,CAP)[-1],20)
    def test_law(self):
        self.assertEqual(law(0,10,1),(1,0,0)); self.assertEqual(law(10,10,1),(0,0,0)); self.assertAlmostEqual(law(5,10,1)[0],.5)
    def test_fixed(self):
        final,_=deformation(P,L,CAP,90,10); self.assertEqual(final[:4],P[:4]); self.assertLess(math.dist(final[4],(20,0,20)),1e-10)
    def test_zero(self): self.assertEqual(deformation(P,L,CAP,0,10)[0],P)
    def test_invalid_cap(self):
        with self.assertRaises(ValueError): frame(P,L,(4,5,6))
    def test_invalid_reach(self):
        with self.assertRaises(ValueError): setup(P,L,CAP,30,30)
    def test_derivatives(self):
        c=(10,10,20); axis=(0,0,1); p=(3,5,14); du=(1,3,2); dv=(3,1,-1); h=1e-4
        q,qu,qv,quv=mapping(p,c,axis,15,1.3,du,dv)
        def f(u,v): return mapping(tuple(x+u*y+v*z for x,y,z in zip(p,du,dv)),c,axis,15,1.3)[0]
        numeric=tuple((a-b-d+e)/(4*h*h) for a,b,d,e in zip(f(h,h),f(h,-h),f(-h,h),f(-h,-h)))
        self.assertLess(math.dist(numeric,quv),1e-5)
    def test_region(self):
        p,l,new=extrude_face(P,L,CAP,10,0.6); final,patch=deformation(p,l,new,45,9)
        self.assertEqual(final[:8],p[:8]); self.assertEqual(sum(n>1 for f,net,n in patch),4)
    def test_net_shared(self):
        final,patch=deformation(P,L,CAP,70,20); boundaries={}
        for f,net,n in patch:
            if n<=1: continue
            for (i,j),row in zip(edges(f),[ [r[0] for r in net],net[-1],[r[-1] for r in reversed(net)],list(reversed(net[0])) ]):
                k=tuple(sorted((i,j))); row=row if i<j else row[::-1]
                if k in boundaries: self.assertLess(max(math.dist(a,b) for a,b in zip(row,boundaries[k])),1e-9)
                boundaries[k]=row

if HAS:
    from test_solid_twist import (arr,gp_Pnt,TColgp_Array2OfPnt,TColStd_Array1OfReal,TColStd_Array1OfInteger,Geom_BSplineSurface,BRepBuilderAPI_MakePolygon,BRepBuilderAPI_MakeFace,BRepBuilderAPI_Sewing,BRepBuilderAPI_MakeSolid,BRepCheck_Analyzer,BRep_Tool,BRepGProp,GProp_GProps,TopAbs_SHELL,TopAbs_VERTEX,TopAbs_EDGE,TopAbs_FACE,TopoDS,BOPAlgo_ArgumentAnalyzer)

@unittest.skipUnless(HAS,'OCP not installed')
class LocalKernel(unittest.TestCase):
    def check_shape(self,p,l,cap,angle,reach):
        final,patches=deformation(p,l,cap,angle,reach); sew=BRepBuilderAPI_Sewing(1e-7)
        for f,net,n in patches:
            if net is None:
                poly=BRepBuilderAPI_MakePolygon()
                for i in f: poly.Add(gp_Pnt(*final[i]))
                poly.Close(); face=BRepBuilderAPI_MakeFace(poly.Wire()).Face()
            else:
                k,m=cad_knots(n) if n>1 else ([0.,1.],[2,2]); degree=3 if n>1 else 1
                poles=TColgp_Array2OfPnt(1,len(net),1,len(net[0]))
                for i,row in enumerate(net,1):
                    for j,q in enumerate(row,1): poles.SetValue(i,j,gp_Pnt(*q))
                surf=Geom_BSplineSurface(poles,arr(TColStd_Array1OfReal,k),arr(TColStd_Array1OfReal,k),arr(TColStd_Array1OfInteger,m),arr(TColStd_Array1OfInteger,m),degree,degree,False,False)
                face=BRepBuilderAPI_MakeFace(surf,1e-7).Face()
            self.assertTrue(BRepCheck_Analyzer(face).IsValid()); sew.Add(face)
        sew.Perform(); shells=shapes(sew.SewedShape(),TopAbs_SHELL); self.assertEqual(len(shells),1)
        shell=TopoDS.Shell_s(shells[0]); self.assertTrue(BRep_Tool.IsClosed_s(shell)); s=BRepBuilderAPI_MakeSolid(shell).Solid(); self.assertTrue(BRepCheck_Analyzer(s).IsValid())
        props=GProp_GProps(); BRepGProp.VolumeProperties_s(s,props); v=props.Mass(); expected=reconstruction_volume(p,reconstruction(p,l,MODES[1])); self.assertLess(abs(v-expected),expected*.002)
        self.assertEqual(len(shapes(s,TopAbs_FACE)),len(l)); self.assertEqual(len(shapes(s,TopAbs_VERTEX)),len(p)); self.assertEqual(len(shapes(s,TopAbs_EDGE)),len({tuple(sorted(e)) for f in l for e in edges(f)}))
        check=BOPAlgo_ArgumentAnalyzer(); check.SetShape1(s); check.SelfInterMode=True; check.ContinuityMode=True; check.Perform(); self.assertFalse(check.HasFaulty(),str([r.GetCheckStatus() for r in check.GetCheckResult()]))
        print('local',angle,reach,len(p),len(l),v,expected,flush=True)
    def test_cube(self): self.check_shape(P,L,CAP,90,20)
    def test_local(self): self.check_shape(P,L,CAP,-45,10)
    def test_taper(self):
        p,l,new=extrude_face(P,L,CAP,10,.6); self.check_shape(p,l,new,60,10)
    def test_deformed(self):
        q=transform_nodes(P,[4,5,6,7],angles=(0,0,20)); self.check_shape(q,L,CAP,45,20)

class LocalLocks(unittest.TestCase):
    def test_limit(self):
        from freeform_tools_local_twist_math import reach_limit
        p,l,new=extrude_face(P,L,CAP,10,.6)
        self.assertAlmostEqual(reach_limit(p,l,new,[4]),10)
        with self.assertRaises(ValueError): reach_limit(p,l,new,[new[0]])
    def test_affected_triangles_rejected(self):
        p=[(0,0,0),(20,0,0),(0,20,0),(0,0,20)]
        l=[(0,2,1),(0,1,3),(1,2,3),(2,0,3)]
        with self.assertRaisesRegex(ValueError,'cuadrangulares'): setup(p,l,(1,2,3),45,5)

@unittest.skipUnless(HAS,'OCP not installed')
class ExtraLocalKernel(unittest.TestCase):
    check_shape=LocalKernel.check_shape
    def test_multi_ring(self):
        p,l,new=extrude_face(P,L,CAP,10,.6)
        p,l,new=extrude_face(p,l,new,12,1.3)
        p=transform_nodes(p,new,delta=(3,-2,0)); self.check_shape(p,l,new,95,31.5)
    def test_oblique_cap(self):
        q=transform_nodes(P,[5,6],delta=(0,0,4)); self.check_shape(q,L,CAP,35,18)
    def test_180(self): self.check_shape(P,L,CAP,180,20)
