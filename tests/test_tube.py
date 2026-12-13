import unittest, math
from freeform_tools_tube_math import *
from test_region import KernelCAD,HAS
straight=[((0,0,0),(0,0,1),10,6),((0,0,30),(0,0,1),10,6),((0,0,60),(0,0,1),10,6)]
class TubeMath(unittest.TestCase):
    def test_extract(self):self.assertEqual(extract_circles([(c,n,r) for c,n,R,H in straight for r in (R,H)]),straight)
    def test_extend(self):self.assertEqual(extend(straight,10)[-1][0],(0,0,70))
    def test_rotate(self):self.assertAlmostEqual(rotate((0,0,1),1,90)[0],1)
    def test_insert(self):self.assertEqual(section(*straight[:2],.5)[0],(0,0,15))
    def test_invalid(self):
        with self.assertRaises(ValueError):validate([straight[0],((0,0,5),(0,0,1),6,10)])
if HAS:
    from OCP.gp import gp_Circ,gp_Ax2,gp_Pnt,gp_Dir
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge,BRepBuilderAPI_MakeWire,BRepBuilderAPI_MakeFace
    from OCP.BRepOffsetAPI import BRepOffsetAPI_ThruSections
    from OCP.TopoDS import TopoDS
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut
    class CAD(KernelCAD):
        def circle(self,c,n,r):return BRepBuilderAPI_MakeWire(BRepBuilderAPI_MakeEdge(gp_Circ(gp_Ax2(gp_Pnt(*c),gp_Dir(*n)),r)).Edge()).Wire()
        def loft(self,wires):
            l=BRepOffsetAPI_ThruSections(False,False,1e-7);l.SetMaxDegree(3)
            for w in wires:l.AddWire(w)
            l.Build();assert l.IsDone();return self.faces(l.Shape())
        def cap(self,outer,inner):
            f=BRepBuilderAPI_MakeFace(outer).Face()
            return f if inner is None else self.faces(BRepAlgoAPI_Cut(f,BRepBuilderAPI_MakeFace(inner).Face()).Shape())[0]
@unittest.skipUnless(HAS,'OCP unavailable')
class TubeKernel(unittest.TestCase):
    def test_straight(self):
        c=CAD();s=build_tube(c,straight);self.assertAlmostEqual(c.volume(s),math.pi*64*60,places=5);self.assertEqual(len(c.faces(s)),6)
    def test_scale(self):
        c=CAD();s=build_tube(c,[straight[0],((0,0,30),(0,0,1),12,8),straight[2]]);self.assertEqual(len(c.faces(s)),6)
    def test_bend90(self):
        c=CAD();rows=[((0,0,0),(0,0,1),4,2),((25,0,25),(1,0,0),4,2),((55,0,25),(1,0,0),4,2)];s=build_tube(c,rows);self.assertGreaterEqual(len(c.faces(s)),6)
    def test_append(self):
        c=CAD();s=build_tube(c,extend(straight,15));self.assertEqual(len(c.faces(s)),8)
    def test_solid(self):
        c=CAD();s=build_tube(c,[(a,b,r,0) for a,b,r,h in straight]);self.assertEqual(len(c.faces(s)),4)
