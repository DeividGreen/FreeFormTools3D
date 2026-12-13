import math, unittest
from freeform_tools_curved_math import greville,offset_net,blend_delta,extrusion_ring
from freeform_tools_solid_math import bilinear_poles,planar_convex
from freeform_tools_solid_twist_math import cad_knots
from freeform_tools_math import transform_nodes
from test_solid import P,L,HAS
from test_curved_extrusion import twisted_faces,poly,surface,solid_check
from test_local_twist import CAP

class MathTests(unittest.TestCase):
    def test_linear(self): self.assertEqual(greville([0,1],[2,2],1),[0,1])
    def test_cubic(self): self.assertEqual(greville([2,5],[4,4],3),[0,1/3,2/3,1])
    def test_knots(self):
        k,m=cad_knots(8); g=greville(k,m,3); self.assertEqual((g[0],g[-1]),(0,1)); self.assertTrue(all(b>a for a,b in zip(g,g[1:])))
    def test_bilinear(self): self.assertEqual(blend_delta((0,0,0),(0,0,0),(4,8,12),(0,0,0),.5,.5),(1,2,3))
    def test_zero(self):
        net=bilinear_poles(P,CAP); self.assertEqual(offset_net(net,[0,1],[0,1],[2,2],[2,2],1,1,[(0,0,0)]*4),[list(r) for r in net])
    def test_corner(self):
        net=bilinear_poles(P,CAP); q=offset_net(net,[0,1],[0,1],[2,2],[2,2],1,1,[(0,0,0),(0,0,0),(0,0,5),(0,0,0)])
        self.assertEqual(q[-1][-1],(20,20,25))
    def test_bad_basis(self):
        with self.assertRaises(ValueError): greville([0,1],[3,4],3)
    def test_bad_net(self):
        with self.assertRaises(ValueError): offset_net([[(0,0,0)]],[0,1],[0,1],[2,2],[2,2],1,1,[(0,0,0)]*4)

if HAS:
    from test_curved_extrusion import BRepBuilderAPI_MakeFace

@unittest.skipUnless(HAS,'OCP not installed')
class EditKernel(unittest.TestCase):
    def apply(self,final,patches,faces,target):
        ds=[tuple(b-a for a,b in zip(p,q)) for p,q in zip(final,target)]; result=[]
        for (f,net,n),old in zip(patches,faces):
            if not any(math.hypot(*ds[i])>1e-10 for i in f): result.append(old); continue
            if net is None:
                if planar_convex(target,f): result.append(poly([target[i] for i in f])); continue
                net=bilinear_poles(final,f); n=1
            k,m=cad_knots(n) if n>1 else ([0.,1.],[2,2]); d=3 if n>1 else 1
            new=offset_net(net,k,k,m,m,d,d,[ds[i] for i in f]); orig=surface(net,k,k,m,m,d,d); updated=surface(new,k,k,m,m,d,d)
            for u,v in [(0,0),(1,1),(.37,.83),(.2,.6),(1,.4)]:
                x=orig.Value(u,v); y=updated.Value(u,v); desired=blend_delta(*(ds[i] for i in f),u,v)
                self.assertLess(math.dist((y.X()-x.X(),y.Y()-x.Y(),y.Z()-x.Z()),desired),1e-8)
            result.append(BRepBuilderAPI_MakeFace(updated,1e-7).Face())
        return result
    def run_case(self,ids,delta=(0,0,0),angle=(0,0,0),factors=(1,1,1),radius=0,extrude=False):
        final,patch,faces=twisted_faces(P,L,CAP,75,15)
        if extrude:
            index=next(i for i,(f,_,_) in enumerate(patch) if set(f)==set(CAP)); loop=patch[index][0]; new=extrusion_ring(final,loop,(0,0,1),10,.7); nn=tuple(range(len(final),len(final)+4))
            faces=faces[:index]+faces[index+1:]; patch=patch[:index]+patch[index+1:]; final=final+new
            for i,j in enumerate(loop):
                k=(i+1)%4; f=(j,loop[k],nn[k],nn[i]); patch.append((f,None,0)); faces.append(poly([final[q] for q in f]))
            patch.append((nn,None,0)); faces.append(poly(new))
        target=transform_nodes(final,ids,delta=delta,angles=angle,factors=factors,radius=radius)
        result=self.apply(final,patch,faces,target); vol=solid_check(self,result,len(final),len(final)+len(faces)-2)
        # Every unaffected face was retained, not rebuilt.
        for (f,_,_),a,b in zip(patch,faces,result):
            if all(math.dist(final[i],target[i])<1e-10 for i in f): self.assertTrue(a.IsSame(b))
        return vol
    def test_vertex(self): self.run_case([6],delta=(1,0,2))
    def test_edge(self): self.run_case([5,6],delta=(0,1,2))
    def test_face_rotate(self): self.run_case(CAP,angle=(0,0,12))
    def test_scale(self): self.run_case(CAP,factors=(.8,.8,1))
    def test_proportional(self): self.run_case([6],delta=(1,0,1),radius=25)
    def test_after_extrusion(self): self.run_case([9],delta=(1,0,2),extrude=True)
    def test_rigid_translation(self):
        original=solid_check(self,twisted_faces(P,L,CAP,75,15)[2],8,12); new=self.run_case(range(8),delta=(5,2,-1)); self.assertAlmostEqual(original,new,delta=.001)
