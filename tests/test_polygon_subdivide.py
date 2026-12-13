import math, unittest
from freeform_tools_subdivide_math import mixed_plan,layout,advanced_plan
from freeform_tools_solid_math import bilinear_poles,bilinear_value,volume,validate_base,reconstruction,MODES,planar_convex
from test_solid import HAS,P,L
from test_curved_extrusion import poly,solid_check,surface


def prism(n):
    p=[(10*math.cos(2*math.pi*i/n),10*math.sin(2*math.pi*i/n),z) for z in (0.,20.) for i in range(n)]
    loops=[tuple(reversed(range(n))),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    return p,validate_base(p,loops)

def divide(p,loops,faces=(),ee=(),ts=(.5,)):
    plan,radial=mixed_plan(loops,faces,ee,ts)
    q,c,k=layout(p,loops,plan,lambda i,u,v:bilinear_value(bilinear_poles(p,loops[i]),u,v),radial)
    return q,c,k,radial

class RadialMath(unittest.TestCase):
    def test_hex_cap(self):
        p,l=prism(6);q,c,k,r=divide(p,l,[1]); self.assertEqual((len(q),len(c),len(k)),(26,24,48));self.assertEqual(set(r),{0,1});self.assertTrue(all(len(f)==4 for _,_,f in c));self.assertAlmostEqual(volume(q,validate_base(q,[f for _,_,f in c])),volume(p,l))
    def test_pentagon(self):
        p,l=prism(5);q,c,k,r=divide(p,l,[1]);self.assertEqual((len(q),len(c),len(k)),(22,20,40));self.assertTrue(all(len(f)==4 for _,_,f in c))
    def test_triangle(self):
        p,l=prism(3);q,c,k,r=divide(p,l,[1]);self.assertEqual((len(q),len(c),len(k)),(14,12,24));self.assertTrue(all(len(f)==4 for _,_,f in c))
    def test_single_horizontal_edge(self):
        p,l=prism(6);q,c,k,r=divide(p,l,ee=[(6,7)]);self.assertEqual(set(r),{0,1});self.assertTrue(any(len(f)==3 for _,_,f in c));self.assertAlmostEqual(volume(q,validate_base(q,[f for _,_,f in c])),volume(p,l));self.assertEqual(len(q)-len(k)+len(c),2)
    def test_vertical_ring(self):
        p,l=prism(6);q,c,k,r=divide(p,l,ee=[(0,6)]);self.assertFalse(r);self.assertEqual((len(q),len(c),len(k)),(18,14,30))
    def test_multiple(self):
        p,l=prism(6);q,c,k,r=divide(p,l,[1],ts=(.25,.5,.75));self.assertEqual(len(q)-len(k)+len(c),2);self.assertTrue(all(planar_convex(q,f) for _,_,f in c));self.assertAlmostEqual(volume(q,validate_base(q,[f for _,_,f in c])),volume(p,l))
    def test_asymmetric_edge(self):
        p,l=prism(5);q,c,k,r=divide(p,l,ee=[(5,6)],ts=(.3,));self.assertEqual(len(q)-len(k)+len(c),2);self.assertAlmostEqual(volume(q,validate_base(q,[f for _,_,f in c])),volume(p,l))
    def test_unchanged_quad_plan(self):
        for ts in ((.5,),(.2,.8),(.3,)):
            a,r=mixed_plan(L,edge_ids=[(0,4)],fractions=ts);self.assertEqual(a,advanced_plan(L,edge_ids=[(0,4)],fractions=ts));self.assertFalse(r)
    def test_repeat(self):
        p,l=prism(6);q,c,k,r=divide(p,l,[1]);ll=validate_base(q,[f for _,_,f in c]);qq,cc,kk,rr=divide(q,ll,[0]);self.assertEqual(len(qq)-len(kk)+len(cc),2);self.assertAlmostEqual(volume(qq,validate_base(qq,[f for _,_,f in cc])),volume(p,l))

@unittest.skipUnless(HAS,'OCP unavailable')
class RadialKernel(unittest.TestCase):
    def run_case(self,n,faces=(),ee=(),ts=(.5,),move=False):
        p,l=prism(n);q,c,k,r=divide(p,l,faces,ee,ts);loops=validate_base(q,[f for _,_,f in c]);self.assertAlmostEqual(solid_check(self,[poly([q[i] for i in f]) for f in loops],len(q),len(k)),volume(p,l),places=6)
        if move:
            ix=next(i for i,v in enumerate(q) if math.hypot(v[0],v[1])<1e-8 and abs(v[2]-20)<1e-8)
            q[ix]=(q[ix][0],q[ix][1],q[ix][2]+3)
            from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace
            result=[]
            for f,curved in reconstruction(q,loops,MODES[1]):
                if curved: result.append(BRepBuilderAPI_MakeFace(surface(bilinear_poles(q,f),[0.,1.],[0.,1.],[2,2],[2,2],1,1),1e-7).Face())
                else: result.append(poly([q[i] for i in f]))
            self.assertGreater(solid_check(self,result,len(q),len(k)),volume(p,l))
    def test_hex(self): self.run_case(6,[1],move=True)
    def test_pent(self): self.run_case(5,[1])
    def test_triangle(self): self.run_case(3,[1])
    def test_partial(self): self.run_case(6,ee=[(6,7)],ts=(.3,.7))
    def test_vertical(self): self.run_case(6,ee=[(0,6)],ts=(.2,.5,.8))
