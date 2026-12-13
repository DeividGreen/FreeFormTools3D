import unittest
import numpy as np
from freeform_tools_cage_math import lattice,offsets,check_field
from freeform_tools_cage_general import CageField,build_sphere
from freeform_tools_cage_direct import DirectModel,should_try
from test_cage_direct import DirectCAD,HAS

class Math(unittest.TestCase):
    def test_compression_screen_can_be_advisory(self):
        b=((0.,10.),)*3;d=(2,2,2);base=lattice(b,d)
        q=[(x,y,z*.01) for x,y,z in base];delta=offsets(base,q)
        with self.assertRaises(ValueError):check_field(b,d,delta)
        self.assertAlmostEqual(check_field(b,d,delta,strict=False),.01)

@unittest.skipUnless(HAS,'OCP unavailable')
class Kernel(unittest.TestCase):
    def test_trimmed_planar_cap_can_bend(self):
        from OCP.BRepBuilderAPI import BRepBuilderAPI_MakePolygon,BRepBuilderAPI_MakeFace
        from OCP.BRepPrimAPI import BRepPrimAPI_MakePrism
        from OCP.gp import gp_Pnt,gp_Vec
        poly=BRepBuilderAPI_MakePolygon()
        for x,y in ((0,0),(8,0),(10,4),(7,10),(0,7)):poly.Add(gp_Pnt(x,y,0))
        poly.Close();s=BRepPrimAPI_MakePrism(BRepBuilderAPI_MakeFace(poly.Wire()).Face(),gp_Vec(0,0,10)).Shape()
        c=DirectCAD();raw=c.bounds(s);b=tuple(zip(raw[:3],raw[3:]));d=(2,2,2);q=np.array(lattice(b,d));q[-1,2]+=1.
        self.assertTrue(should_try(c,s));r,info=DirectModel(c,s).build(CageField(b,d,q))
        self.assertEqual(len(c.faces(r)),len(c.faces(s)));self.assertFalse(c.bop_error(r));self.assertTrue(any(not c.planar(f) for f in c.faces(r)))
    def test_compressed_sphere_can_be_valid(self):
        from OCP.BRepPrimAPI import BRepPrimAPI_MakeSphere
        c=DirectCAD();s=BRepPrimAPI_MakeSphere(5).Shape();b=((-5.,5.),)*3;d=(2,2,2);q=[(x,y,z*.015) for x,y,z in lattice(b,d)]
        self.assertLess(check_field(b,d,offsets(lattice(b,d),q),strict=False),.02)
        r,info=build_sphere(c,s,(0,0,0),5,CageField(b,d,q),.001)
        self.assertFalse(c.bop_error(r));self.assertEqual(len(c.faces(r)),6)
