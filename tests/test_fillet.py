import math
import unittest
from types import SimpleNamespace
from freeform_tools_fillet_math import corner, plan, radius_limit, dot, sub, norm, linked_rounds, validate_rounds, TYPE

P=[(0,0,0),(30,0,0),(30,40,0),(30,40,50)]

class FilletTests(unittest.TestCase):
    def test_right_angle(self):
        a,m,b,c,t=corner(*P[:3],10)
        for p,q in zip((a,b,c),((20,0,0),(30,10,0),(20,10,0))): self.assertLess(math.dist(p,q),1e-10)
        self.assertAlmostEqual(t,10); self.assertAlmostEqual(math.dist(m,c),10)
    def test_oblique_tangency(self):
        p=[(2,-4,7),(30,10,11),(50,-20,42)]
        for r in (.1,2,5,20):
            a,m,b,c,t=corner(*p,r)
            for v in (a,m,b): self.assertAlmostEqual(math.dist(v,c),r,places=9)
            self.assertAlmostEqual(dot(sub(a,c),sub(p[0],p[1])),0,places=8)
            self.assertAlmostEqual(dot(sub(b,c),sub(p[2],p[1])),0,places=8)
            self.assertAlmostEqual(math.dist(a,p[1]),t)
            self.assertAlmostEqual(math.dist(b,p[1]),t)
    def test_connected_mixed(self):
        segs=plan(P,[0,5,8,0]); self.assertEqual([x[0] for x in segs],['line','arc','line','arc','line'])
        self.assertEqual(segs[0][1],P[0]); self.assertEqual(segs[-1][-1],P[-1])
        for a,b in zip(segs,segs[1:]): self.assertEqual(a[-1],b[1])
    def test_zero(self): self.assertEqual(plan(P,[0]*4),[('line',a,b) for a,b in zip(P,P[1:])])
    def test_overlapping(self):
        with self.assertRaises(ValueError): plan(P,[0,25,20,0])
    def test_too_large(self):
        with self.assertRaises(ValueError): plan(P,[0,35,0,0])
    def test_touching(self):
        with self.assertRaises(ValueError): plan(P,[0,20,20,0])
    def test_limit_with_neighbor(self):
        r=radius_limit(P,[0,0,15,0],1); self.assertAlmostEqual(r,25,places=4); plan(P,[0,r,15,0])
    def test_limit_no_neighbor(self): self.assertAlmostEqual(radius_limit(P,[0]*4,1),30,places=4)
    def test_straight(self):
        with self.assertRaises(ValueError): corner((0,0,0),(1,0,0),(2,0,0),1)
    def test_reversal(self):
        with self.assertRaises(ValueError): corner((0,0,0),(1,0,0),(0,0,0),1)
    def test_invalid_radii(self):
        for rs in ([1,0,0,0],[0,-1,0,0],[0,0,0,1],[0,math.nan,0,0],[0,0,0]):
            with self.subTest(rs=rs),self.assertRaises(ValueError): plan(P,rs)
    def test_duplicate(self):
        with self.assertRaises(ValueError): plan([P[0],P[0],P[2]],[0,0,0])
    def test_endpoints(self):
        with self.assertRaises(ValueError): radius_limit(P,[0]*4,0)
    def test_translation(self):
        shift=(100,200,-50); p=[tuple(x+y for x,y in zip(v,shift)) for v in P]
        for a,b in zip(plan(P,[0,5,8,0]),plan(p,[0,5,8,0])):
            self.assertEqual(a[0],b[0]); self.assertTrue(all(math.dist(tuple(x+y for x,y in zip(v,shift)),w)<1e-9 for v,w in zip(a[1:],b[1:])))
    def test_link_validation(self):
        wire=SimpleNamespace(InList=[]); other=SimpleNamespace(Proxy=SimpleNamespace(Type='Other'))
        obj=SimpleNamespace(Proxy=SimpleNamespace(Type=TYPE),PropertiesList=['ControlPolygon'],ControlPolygon=wire,Radii=[0,5,8,0]); wire.InList=[other,obj]
        self.assertEqual(linked_rounds(wire),[obj]); validate_rounds(wire,P)
        with self.assertRaises(ValueError): validate_rounds(wire,P[:3])
        with self.assertRaises(ValueError): validate_rounds(wire,[(0,0,0),(2,0,0),P[2],P[3]])
