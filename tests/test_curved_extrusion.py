import math, unittest
from freeform_tools_curved_math import extrusion_ring
from freeform_tools_local_twist_math import deformation
from freeform_tools_solid_twist_math import cad_knots
from freeform_tools_solid_extrude_math import extrude_face
from test_solid import P,L,HAS,shapes
from test_local_twist import CAP

class RingTests(unittest.TestCase):
    def test_ring(self): self.assertEqual(extrusion_ring(P,CAP,(0,0,1),10,1),[(x,y,30) for x,y,z in P[4:]])
    def test_scale(self): self.assertEqual(extrusion_ring(P,CAP,(0,0,1),10,.5),[(5,5,30),(15,5,30),(15,15,30),(5,15,30)])
    def test_negative(self):
        with self.assertRaises(ValueError): extrusion_ring(P,CAP,(0,0,1),-1,1)
    def test_bad_normal(self):
        with self.assertRaises(ValueError): extrusion_ring(P,CAP,(1,0,0),1,1)
    def test_nonplanar(self):
        with self.assertRaises(ValueError): extrusion_ring(P[:6]+[(20,20,25)]+P[7:],CAP,(0,0,1),1,1)

if HAS:
    from test_local_twist import (arr,gp_Pnt,TColgp_Array2OfPnt,TColStd_Array1OfReal,TColStd_Array1OfInteger,Geom_BSplineSurface,BRepBuilderAPI_MakePolygon,BRepBuilderAPI_MakeFace,BRepBuilderAPI_Sewing,BRepBuilderAPI_MakeSolid,BRepCheck_Analyzer,BRep_Tool,BRepGProp,GProp_GProps,TopAbs_SHELL,TopAbs_VERTEX,TopAbs_EDGE,TopAbs_FACE,TopoDS,BOPAlgo_ArgumentAnalyzer)

def poly(points):
    w=BRepBuilderAPI_MakePolygon()
    for p in points: w.Add(gp_Pnt(*p))
    w.Close(); return BRepBuilderAPI_MakeFace(w.Wire()).Face()

def surface(net,ku,kv,mu,mv,du,dv):
    poles=TColgp_Array2OfPnt(1,len(net),1,len(net[0]))
    for i,row in enumerate(net,1):
        for j,p in enumerate(row,1): poles.SetValue(i,j,gp_Pnt(*p))
    return Geom_BSplineSurface(poles,arr(TColStd_Array1OfReal,ku),arr(TColStd_Array1OfReal,kv),arr(TColStd_Array1OfInteger,mu),arr(TColStd_Array1OfInteger,mv),du,dv,False,False)

def patch_face(net,n):
    k,m=cad_knots(n) if n>1 else ([0.,1.],[2,2]); d=3 if n>1 else 1
    return BRepBuilderAPI_MakeFace(surface(net,k,k,m,m,d,d),1e-7).Face()

def twisted_faces(p,l,cap,angle,reach):
    final,patch=deformation(p,l,cap,angle,reach)
    return final,patch,[poly([final[i] for i in f]) if net is None else patch_face(net,n) for f,net,n in patch]

def solid_check(test,faces,nv,ne):
    sew=BRepBuilderAPI_Sewing(1e-7)
    for face in faces: sew.Add(face)
    sew.Perform(); shells=shapes(sew.SewedShape(),TopAbs_SHELL); test.assertEqual(len(shells),1)
    shell=TopoDS.Shell_s(shells[0]); test.assertTrue(BRep_Tool.IsClosed_s(shell)); s=BRepBuilderAPI_MakeSolid(shell).Solid(); test.assertTrue(BRepCheck_Analyzer(s).IsValid())
    test.assertEqual((len(shapes(s,TopAbs_FACE)),len(shapes(s,TopAbs_VERTEX)),len(shapes(s,TopAbs_EDGE))),(len(faces),nv,ne))
    check=BOPAlgo_ArgumentAnalyzer(); check.SetShape1(s); check.SelfInterMode=True; check.ContinuityMode=True; check.Perform(); test.assertFalse(check.HasFaulty())
    props=GProp_GProps(); BRepGProp.VolumeProperties_s(s,props); test.assertGreater(props.Mass(),0); return props.Mass()

@unittest.skipUnless(HAS,'OCP not installed')
class ExtrusionKernel(unittest.TestCase):
    def run_case(self,p,l,cap,angle,reach,factor,repeat=False):
        final,patch,faces=twisted_faces(p,l,cap,angle,reach); index=next(i for i,(f,_,_) in enumerate(patch) if set(f)==set(cap)); loop=patch[index][0]
        v0=solid_check(self,faces,len(p),len(p)+len(l)-2); old=faces[:index]+faces[index+1:]
        new=extrusion_ring(final,loop,(0,0,1),10,factor); base=[final[i] for i in loop]
        sides=[poly([base[j],base[(j+1)%len(loop)],new[(j+1)%len(loop)],new[j]]) for j in range(len(loop))]
        result=old+sides+[poly(new)]; v1=solid_check(self,result,len(p)+len(loop),len(p)+len(l)-2+2*len(loop))
        area=GProp_GProps(); BRepGProp.SurfaceProperties_s(faces[index],area)
        self.assertAlmostEqual(v1-v0,area.Mass()*10*(1+factor+factor**2)/3,delta=.1)
        if repeat:
            new2=[(x,y,z+5) for x,y,z in new]; result=result[:-1]+[poly([new[j],new[(j+1)%len(loop)],new2[(j+1)%len(loop)],new2[j]]) for j in range(len(loop))]+[poly(new2)]
            v2=solid_check(self,result,len(p)+2*len(loop),len(p)+len(l)-2+4*len(loop)); self.assertAlmostEqual(v2-v1,area.Mass()*factor**2*5,delta=.1)
    def test_cube(self): self.run_case(P,L,CAP,75,15,1)
    def test_taper(self):
        p,l,c=extrude_face(P,L,CAP,10,.6); self.run_case(p,l,c,75,18,.5)
    def test_repeated(self): self.run_case(P,L,CAP,90,20,1.3,True)
