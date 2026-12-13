import unittest,math
from freeform_tools_subdivide_math import advanced_plan,cut_positions,layout
from freeform_tools_solid_math import bilinear_poles,bilinear_value,volume,validate_base
from test_solid import P,L,HAS
import test_subdivide as sub

class Cuts(unittest.TestCase):
    def calc(self,n,bias=0,edge=(0,4),faces=()):
        plan=advanced_plan(L,faces,[] if faces else [edge],cut_positions(n,bias));return layout(P,L,plan,lambda i,u,v:bilinear_value(bilinear_poles(P,L[i]),u,v))
    def test_three(self):
        p,c,e=self.calc(3); self.assertEqual((len(p),len(c),len(e)),(20,18,36));self.assertEqual({q[2] for q in p},{0,5,10,15,20});self.assertAlmostEqual(volume(p,validate_base(p,[f for _,_,f in c])),8000)
    def test_offset(self):
        p,c,e=self.calc(1,.8);self.assertEqual({round(q[2],6) for q in p},{0,14,20})
    def test_reverse(self):
        p,c,e=self.calc(1,.8,(4,0));self.assertEqual({round(q[2],6) for q in p},{0,6,20})
    def test_face_multiple(self):
        p,c,e=self.calc(2,faces=[1]);self.assertEqual((len(p),len(c),len(e)),(32,30,60));self.assertAlmostEqual(volume(p,validate_base(p,[f for _,_,f in c])),8000)
    def test_uniform_12(self):
        self.assertEqual(len(cut_positions(12)),12);self.assertTrue(all(0<t<1 for t in cut_positions(12,.9)))
    def test_conflict(self):
        with self.assertRaisesRegex(ValueError,'incompatibles'):advanced_plan(L,edge_ids=[(0,4),(4,0)],fractions=(.7,))
    def test_limits(self):
        with self.assertRaises(ValueError):cut_positions(0)
        with self.assertRaises(ValueError):cut_positions(13)
        with self.assertRaises(ValueError):cut_positions(1,1.)
    def test_500_limit(self):
        plan=advanced_plan(L,range(6),fractions=cut_positions(12));
        with self.assertRaisesRegex(ValueError,'500'):layout(P,L,plan,lambda i,u,v:bilinear_value(bilinear_poles(P,L[i]),u,v))

@unittest.skipUnless(HAS,'OCP unavailable')
class AdvancedKernel(unittest.TestCase):
    split=sub.Kernel.split
    def test_planar_offset(self):
        self.split(P,[(f,None) for f in L],[sub.poly([P[j] for j in f]) for f in L],ee=[(0,4)],fractions=cut_positions(3,.6))
    def test_curved_offset(self):
        p,patch,faces=sub.twisted_faces(P,L,sub.CAP,75,15);sp=sub.specs_of(patch);i=next(i for i,(f,s) in enumerate(sp) if s);self.split(p,sp,faces,ee=[tuple(sp[i][0][:2])],fractions=cut_positions(2,.5))
