import math, unittest
from freeform_tools_curved_twist_math import basis,evaluate,plan,hermite_net,axial_frame,limit
from freeform_tools_local_twist_math import mapping
from freeform_tools_solid_math import bilinear_poles,edges
from freeform_tools_solid_twist_math import cad_knots
from freeform_tools_curved_math import extrusion_ring,offset_net
from test_solid import P,L,HAS
from test_local_twist import CAP
from test_curved_extrusion import twisted_faces,poly,surface,solid_check


def specs_of(patches):
    out=[]
    for f,net,n in patches:
        k,m=cad_knots(n) if n>1 else ([0.,1.],[2,2]); d=3 if n>1 else 1
        out.append((f,(net,k,k,m,m,d,d) if net is not None else None))
    return out

class Math(unittest.TestCase):
    def test_basis_endpoints(self):
        for d in (1,2,3):
            for t in (0.,.1,.5,.9,1.):
                b=basis([0,1],[d+1,d+1],d,t)
                self.assertAlmostEqual(sum(w for _,w,_ in b),1); self.assertAlmostEqual(sum(w for _,_,w in b),0)
    def test_derivative_linear(self):
        net=bilinear_poles(P,CAP); a=basis([0,1],[2,2],1,.2); b=basis([0,1],[2,2],1,.7)
        q,du,dv,duv=evaluate(net,a,b); self.assertLess(math.dist(q,(4,14,20)),1e-10); self.assertEqual(du,(20,0,0)); self.assertEqual(dv,(0,20,0)); self.assertEqual(duv,(0,0,0))
    def test_lock(self):
        sp=[(f,None) for f in L]; c,axis,d=axial_frame(P,sp,CAP,(0,0,1)); self.assertEqual(limit(P,c,axis,d,[0]),20)
        with self.assertRaises(ValueError): limit(P,c,axis,d,[4])
    def test_zero(self):
        p,m,*_=plan(P,[(f,None) for f in L],CAP,(0,0,1),0,10); self.assertEqual(p,P); self.assertTrue(all(k=='keep' for k,_ in m))
    @unittest.skipUnless(HAS,"OCP unavailable")
    def test_knot_grid(self):
        p,patch,_=twisted_faces(P,L,CAP,75,15); sp=specs_of(patch); _,_,g,*_=plan(p,sp,CAP,(0,0,1),35,18)
        self.assertTrue(all(abs(a+b-1)<1e-10 for a,b in zip(g,reversed(g))))
        for _,s in sp:
            if s: self.assertTrue(all(min(abs(x-y) for y in g)<1e-10 for x in s[1]))
    def test_nonuniform_hermite_exact_identity(self):
        net=bilinear_poles(P,CAP); s=(net,[0,1],[0,1],[2,2],[2,2],1,1); g=[0,.2,.6,1]
        new=hermite_net(s,g,(10,10,20),(0,0,1),20,0); m=[4,2,2,4]
        for t in (0,.1,.2,.45,.6,.87,1):
            q=evaluate(new,basis(g,m,3,t),basis(g,m,3,.37))[0]; self.assertLess(math.dist(q,(20*t,7.4,20)),1e-9)

if HAS:
    from test_curved_extrusion import BRepBuilderAPI_MakeFace
    from OCP.gp import gp_Trsf,gp_Ax1,gp_Pnt,gp_Dir
    from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
    from OCP.TopoDS import TopoDS

@unittest.skipUnless(HAS,'OCP unavailable')
class Kernel(unittest.TestCase):
    def apply(self,p,sp,faces,cap,angle,reach):
        final,modes,g,c,axis,a=plan(p,sp,cap,(0,0,1),angle,reach); result=[]; specs=[]
        for (f,s),(mode,data),old in zip(sp,modes,faces):
            if mode=='keep': result.append(old); specs.append((f,s)); continue
            if mode=='rigid':
                tr=gp_Trsf(); tr.SetRotation(gp_Ax1(gp_Pnt(*c),gp_Dir(*axis)),data); result.append(TopoDS.Face_s(BRepBuilderAPI_Transform(old,tr,True).Shape()))
                if s is None: specs.append((f,None))
                else:
                    from freeform_tools_solid_twist_math import rotate,add
                    from freeform_tools_solid_math import sub
                    specs.append((f,([[add(c,rotate(sub(q,c),axis,data)) for q in row] for row in s[0]],*s[1:])))
                continue
            net=hermite_net(data,g,c,axis,reach,a); m=[4]+[2]*(len(g)-2)+[4]; updated=surface(net,g,g,m,m,3,3); result.append(BRepBuilderAPI_MakeFace(updated,1e-7).Face()); specs.append((f,(net,g,g,m,m,3,3)))
            for u,v in ((.13,.37),(.5,.5),(.93,.88)):
                src=evaluate(data[0],basis(data[1],data[3],data[5],u),basis(data[2],data[4],data[6],v))[0]; q=updated.Value(u,v); self.assertLess(math.dist((q.X(),q.Y(),q.Z()),mapping(src,c,axis,reach,a)[0]),.015)
        ne=len({tuple(sorted(e)) for f,_ in sp for e in edges(f)}); v0=solid_check(self,faces,len(p),ne); v1=solid_check(self,result,len(p),ne); self.assertAlmostEqual(v0,v1,delta=.002*v0)
        print('chained',angle,reach,len(g),len(p),v0,v1,flush=True)
        return final,specs,result
    def test_second_twist(self):
        p,patch,faces=twisted_faces(P,L,CAP,75,15); self.apply(p,specs_of(patch),faces,CAP,45,20)
    def test_partial(self):
        p,patch,faces=twisted_faces(P,L,CAP,75,15); self.apply(p,specs_of(patch),faces,CAP,-35,12)
    def test_extrusion_and_edit(self):
        p,patch,faces=twisted_faces(P,L,CAP,75,15); sp=specs_of(patch); ix=next(i for i,(f,_) in enumerate(sp) if set(f)==set(CAP)); loop=sp[ix][0]; new=extrusion_ring(p,loop,(0,0,1),10,.7); nn=tuple(range(len(p),len(p)+4)); p+=new; sp.pop(ix); faces.pop(ix)
        for j,i in enumerate(loop):
            k=(j+1)%4; f=(i,loop[k],nn[k],nn[j]); sp.append((f,None)); faces.append(poly([p[q] for q in f]))
        sp.append((nn,None)); faces.append(poly(new))
        # translate the new cap in X; planar side patches stay planar for this case
        target=[(x+2,y,z) if i in nn else (x,y,z) for i,(x,y,z) in enumerate(p)]
        for i,(f,s) in enumerate(sp):
            if set(f)&set(nn): faces[i]=poly([target[q] for q in f])
        self.apply(target,sp,faces,nn,60,25)
    def test_deformed_curved_face(self):
        p,patch,faces=twisted_faces(P,L,CAP,75,15); sp=specs_of(patch)
        target=[(x+2,y-1,z) if i in CAP else (x,y,z) for i,(x,y,z) in enumerate(p)]
        delta=[tuple(b-a for a,b in zip(q,t)) for q,t in zip(p,target)]
        for i,(f,s) in enumerate(sp):
            if not set(f)&set(CAP): continue
            if s is None: faces[i]=poly([target[q] for q in f]); continue
            net,ku,kv,mu,mv,du,dv=s; new=offset_net(net,ku,kv,mu,mv,du,dv,[delta[j] for j in f]); sp[i]=(f,(new,ku,kv,mu,mv,du,dv)); faces[i]=BRepBuilderAPI_MakeFace(surface(new,ku,kv,mu,mv,du,dv),1e-7).Face()
        self.apply(target,sp,faces,CAP,75,20)
    def test_fixed_faces_and_third_twist(self):
        p,patch,faces=twisted_faces(P,L,CAP,75,15); sp=specs_of(patch)
        p2,sp2,faces2=self.apply(p,sp,faces,CAP,45,20)
        p3,sp3,faces3=self.apply(p2,sp2,faces2,CAP,-20,20)
        base=next(i for i,(f,_) in enumerate(sp) if set(f)=={0,1,2,3})
        self.assertTrue(faces[base].IsSame(faces3[base])); self.assertEqual(p3[:4],p[:4])
    def test_followup_edit_and_extrude(self):
        p,patch,faces=twisted_faces(P,L,CAP,75,15); p,sp,faces=self.apply(p,specs_of(patch),faces,CAP,30,20)
        target=[(x+1,y,z+1) if i in CAP else (x,y,z) for i,(x,y,z) in enumerate(p)]
        ds=[tuple(b-a for a,b in zip(q,t)) for q,t in zip(p,target)]
        for i,(f,s) in enumerate(sp):
            if not set(f)&set(CAP): continue
            if s is None: faces[i]=poly([target[q] for q in f]); continue
            net,ku,kv,mu,mv,du,dv=s; new=offset_net(net,ku,kv,mu,mv,du,dv,[ds[j] for j in f]); faces[i]=BRepBuilderAPI_MakeFace(surface(new,ku,kv,mu,mv,du,dv),1e-7).Face()
        v0=solid_check(self,faces,8,12); ix=next(i for i,(f,_) in enumerate(sp) if set(f)==set(CAP)); loop=sp[ix][0]; new=extrusion_ring(target,loop,(0,0,1),10,.7); faces.pop(ix)
        for j,i in enumerate(loop):
            k=(j+1)%4; faces.append(poly([target[i],target[loop[k]],new[k],new[j]]))
        faces.append(poly(new)); v1=solid_check(self,faces,12,20); self.assertGreater(v1,v0)
