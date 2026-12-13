import math,unittest
from freeform_tools_subdivide_math import split_plan,layout,bounds
from freeform_tools_solid_math import bilinear_poles,bilinear_value,volume,validate_base,edges
from test_solid import P,L,HAS
from test_curved_extrusion import twisted_faces,poly,surface,solid_check
from test_curved_twist import specs_of
from test_local_twist import CAP
from freeform_tools_curved_math import offset_net
from freeform_tools_solid_twist_math import cad_knots


def planar_layout(faces=(),aristas=()):
    p=split_plan(L,faces,aristas)
    return layout(P,L,p,lambda i,u,v:bilinear_value(bilinear_poles(P,L[i]),u,v))

class Topology(unittest.TestCase):
    def test_face(self):
        p,c,e=planar_layout([1]); self.assertEqual((len(p),len(c),len(e)),(18,16,32)); self.assertEqual(p[:8],P)
        self.assertAlmostEqual(volume(p,validate_base(p,[f for _,_,f in c])),8000)
    def test_edge(self):
        p,c,e=planar_layout(aristas=[(0,4)]); self.assertEqual((len(p),len(c),len(e)),(12,10,20))
    def test_all(self):
        p,c,e=planar_layout(range(6)); self.assertEqual((len(p),len(c),len(e)),(26,24,48))
    def test_duplicate_selection(self):
        self.assertEqual(planar_layout([1,1]),planar_layout([1]))
    def test_reversed_edge(self):
        self.assertEqual(planar_layout(aristas=[(4,0)]),planar_layout(aristas=[(0,4)]))
    def test_propagation(self):
        p=split_plan(L,[1]); self.assertEqual(sum(u and v for u,v in p.values()),2); self.assertEqual(len(p),6)
    def test_reject_triangle(self):
        with self.assertRaisesRegex(ValueError,'no cuadrangular'): split_plan([(0,2,1),(0,1,3),(1,2,3),(2,0,3)],edge_ids=[(0,1)])
    def test_no_selection(self):
        with self.assertRaises(ValueError): split_plan(L)
    def test_invalid_edge(self):
        with self.assertRaises(ValueError): split_plan(L,edge_ids=[(0,6)])
    def test_disagree(self):
        p=split_plan(L,[1]);
        def val(i,u,v):
            q=bilinear_value(bilinear_poles(P,L[i]),u,v); return (q[0]+.01*i,q[1],q[2])
        with self.assertRaisesRegex(ValueError,'parámetros'): layout(P,L,p,val)
    def test_repeat(self):
        p,c,e=planar_layout([1]); loops=[f for _,_,f in c]; plan=split_plan(loops,[0]); q,d,k=layout(p,loops,plan,lambda i,u,v:bilinear_value(bilinear_poles(p,loops[i]),u,v)); self.assertGreater(len(q),len(p)); self.assertEqual(len(q)-len(k)+len(d),2)

if HAS:
    from test_curved_extrusion import BRepBuilderAPI_MakeFace
    from OCP.Geom import Geom_BSplineSurface

@unittest.skipUnless(HAS,'OCP unavailable')
class Kernel(unittest.TestCase):
    def split(self,p,sp,faces,fi=(),ee=(),fractions=None):
        loops=[f for f,s in sp]; ss=[surface(*s) if s else None for f,s in sp]; plan=split_plan(loops,fi,ee) if fractions is None else __import__('freeform_tools_subdivide_math').advanced_plan(loops,fi,ee,fractions)
        def value(i,u,v):
            s=ss[i]
            if s is None:return bilinear_value(bilinear_poles(p,loops[i]),u,v)
            a,b,c,d=s.Bounds(); q=s.Value(a+(b-a)*u,c+(d-c)*v); return q.X(),q.Y(),q.Z()
        pp,cells,keys=layout(p,loops,plan,value); new=[]; specs=[]
        for i,rect,loop in cells:
            if rect is None: new.append(faces[i]); specs.append(sp[i][1]); continue
            if ss[i] is None: new.append(poly([pp[j] for j in loop])); specs.append(None); continue
            s=ss[i].Copy(); a,b,c,d=rect; x,y,z,w=ss[i].Bounds(); a,b,c,d=x+(y-x)*a,x+(y-x)*b,z+(w-z)*c,z+(w-z)*d
            s.Segment(a,b,c,d)
            for u,v in [(a,c),(b,d),((a+b)/2,(c+d)/2),(a+.27*(b-a),c+.73*(d-c))]:self.assertLess(s.Value(u,v).Distance(ss[i].Value(u,v)),1e-8)
            new.append(BRepBuilderAPI_MakeFace(s,1e-7).Face())
            net=[[tuple(s.Pole(k,l).Coord()) for l in range(1,s.NbVPoles()+1)] for k in range(1,s.NbUPoles()+1)]
            ku=[s.UKnot(k) for k in range(1,s.NbUKnots()+1)];kv=[s.VKnot(k) for k in range(1,s.NbVKnots()+1)];mu=[s.UMultiplicity(k) for k in range(1,s.NbUKnots()+1)];mv=[s.VMultiplicity(k) for k in range(1,s.NbVKnots()+1)]
            specs.append((net,ku,kv,mu,mv,s.UDegree(),s.VDegree()))
        vol=solid_check(self,new,len(pp),len(keys)); original=solid_check(self,faces,len(p),len(p)+len(faces)-2); self.assertAlmostEqual(vol,original,delta=.002*original)
        return pp,[(f,s) for (_,_,f),s in zip(cells,specs)],new,vol
    def test_planar_face(self): self.split(P,[(f,None) for f in L],[poly([P[j] for j in f]) for f in L],[1])
    def test_planar_edge(self): self.split(P,[(f,None) for f in L],[poly([P[j] for j in f]) for f in L],ee=[(0,4)])
    def test_twisted_cap(self):
        p,patch,faces=twisted_faces(P,L,CAP,75,15); sp=specs_of(patch); ix=next(i for i,(f,s) in enumerate(sp) if set(f)==set(CAP)); self.split(p,sp,faces,[ix])
    def test_twisted_side(self):
        p,patch,faces=twisted_faces(P,L,CAP,75,15); sp=specs_of(patch); ix=next(i for i,(f,s) in enumerate(sp) if s); self.split(p,sp,faces,[ix])
    def test_after_curved_edit(self):
        p,patch,faces=twisted_faces(P,L,CAP,75,15); sp=specs_of(patch); pp,sp,faces,_=self.split(p,sp,faces,[next(i for i,(f,s) in enumerate(sp) if s)])
        # Move a newly inserted curved interior node using the same Greville field.
        ids=[j for j in range(len(p),len(pp)) if sum(j in f for f,s in sp)==4 and all(s for f,s in sp if j in f)]; self.assertTrue(ids)
        idx=ids[0]; target=[(x+.5,y+.2,z+.3) if j==idx else (x,y,z) for j,(x,y,z) in enumerate(pp)]; result=[]
        for (f,s),old in zip(sp,faces):
            if idx not in f:result.append(old);continue
            net,ku,kv,mu,mv,du,dv=s; ds=[tuple(b-a for a,b in zip(pp[j],target[j])) for j in f]; result.append(BRepBuilderAPI_MakeFace(surface(offset_net(net,ku,kv,mu,mv,du,dv,ds),ku,kv,mu,mv,du,dv),1e-7).Face())
        solid_check(self,result,len(pp),len(pp)+len(result)-2)
    def test_repeat_curved(self):
        p,patch,faces=twisted_faces(P,L,CAP,45,20); sp=specs_of(patch); pp,sp,faces,_=self.split(p,sp,faces,[next(i for i,(f,s) in enumerate(sp) if s)]); self.split(pp,sp,faces,[next(i for i,(f,s) in enumerate(sp) if s)])
    def test_ruled(self):
        from freeform_tools_solid_math import planar_convex,check_patch,reconstruction,reconstruction_volume,MODES
        p=P[:];p[6]=(20,20,25); sp=[]; faces=[]
        for f in L:
            if planar_convex(p,f): sp.append((f,None)); faces.append(poly([p[j] for j in f])); continue
            net=bilinear_poles(p,f); spec=(net,[0.,1.],[0.,1.],[2,2],[2,2],1,1); sp.append((f,spec)); faces.append(BRepBuilderAPI_MakeFace(surface(*spec),1e-7).Face())
        pp,sp,faces,v=self.split(p,sp,faces,[1]); loops=validate_base(pp,[f for f,s in sp],allow_ruled=True);self.assertAlmostEqual(reconstruction_volume(pp,reconstruction(pp,loops,MODES[1])),v,delta=1e-5)
    def test_extrude_subdivided_face(self):
        from freeform_tools_curved_math import extrusion_ring
        from freeform_tools_solid_math import normal
        p,patch,faces=twisted_faces(P,L,CAP,75,15); sp=specs_of(patch); ix=next(i for i,(f,s) in enumerate(sp) if set(f)==set(CAP)); pp,sp,faces,v=self.split(p,sp,faces,[ix]); idx=next(i for i,(f,s) in enumerate(sp) if s is None and all(abs(pp[j][2]-20)<1e-7 for j in f)); f=sp[idx][0]; n=normal(pp,f); self.assertGreater(n[2],.99); new=extrusion_ring(pp,f,n,5,.8); nn=tuple(range(len(pp),len(pp)+4)); faces.pop(idx)
        for j,i in enumerate(f):
            k=(j+1)%4; faces.append(poly([pp[i],pp[f[k]],new[k],new[j]]))
        faces.append(poly(new)); self.assertGreater(solid_check(self,faces,len(pp)+4,len(pp)+4+len(faces)-2),v)
