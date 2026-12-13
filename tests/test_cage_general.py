"""General FFD field and OCP regressions for CAD reconstruction."""
import unittest,math
import numpy as np
from freeform_tools_cage_general import CageField,sphere_patches,build_sphere,prepare_model,build_model
from freeform_tools_cage_math import lattice,offsets,deform,check_field
from freeform_tools_general_edit_core import Model
from test_cylinder_smooth import CylinderAdapter,HAS

class Field(unittest.TestCase):
    def test_vector_field_matches_legacy(self):
        b=((-5,5),(2,9),(-10,10));d=(4,3,2);base=lattice(b,d);q=[(x+.2*z,y+.1*x,z+.2*y) for x,y,z in base];f=CageField(b,d,q)
        pts=np.array(base).reshape(4,3,2,3)
        np.testing.assert_allclose(f(pts).reshape(-1,3),[deform(p,b,d,offsets(base,q)) for p in base])
    def test_sphere_atlas(self):
        g=sphere_patches((3,-2,7),5,np.linspace(0,1,13));self.assertEqual(len(g),6)
        for p in g:np.testing.assert_allclose(np.linalg.norm(p-[3,-2,7],axis=-1),5)
        vertices={tuple(np.round(p[i,j],10)) for p in g for i in (0,-1) for j in (0,-1)};self.assertEqual(len(vertices),8)
    def test_fold_rejected(self):
        b=((-5,5),)*3;d=(3,3,3);q=[(x,y,-z) for x,y,z in lattice(b,d)]
        with self.assertRaises(ValueError):check_field(b,d,offsets(lattice(b,d),q))

@unittest.skipUnless(HAS,'OCP unavailable')
class Kernel(unittest.TestCase):
    def setUp(self):self.c=CylinderAdapter()
    def run_model(self,s):
        c=self.c;m=prepare_model(c,s);raw=c.bounds(s);b=tuple(zip(raw[:3],raw[3:]));d=(3,3,3);base=lattice(b,d)
        q=[(x+.1*(b[0][1]-b[0][0]) if z==b[2][1] else x,y,z) for x,y,z in base];check_field(b,d,offsets(base,q));r,i=build_model(m,CageField(b,d,q));self.assertFalse(c.bop_error(r));self.assertLessEqual(i['error'],m.tol);self.assertLess(i['max_angle'],2.);print('FFD model',len(m.faces),i,flush=True);return r
    def test_cylinder(self):
        from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder
        self.run_model(BRepPrimAPI_MakeCylinder(2,10).Shape())
    def test_rounded_cylinder(self):
        from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder
        from freeform_tools_cylinder_smooth import smooth_cylinder
        s,_=smooth_cylinder(self.c,BRepPrimAPI_MakeCylinder(2,10).Shape(),range(3),2,2,.5,False,());self.run_model(s)
    def test_sphere_and_reedit(self):
        from OCP.BRepPrimAPI import BRepPrimAPI_MakeSphere
        from OCP.gp import gp_Pnt
        from freeform_tools_uv_core import partition
        c=self.c;center=(3,-2,7);r=5;s=BRepPrimAPI_MakeSphere(gp_Pnt(*center),r).Shape();s=partition(c,s,[0],4,3)[0];b=tuple((a-r,a+r) for a in center);d=(3,3,3);base=lattice(b,d);q=[(x+2 if z==12 else x,y,z) for x,y,z in base];f=CageField(b,d,q);out,i=build_sphere(c,s,center,r,f,.001732);self.assertFalse(c.bop_error(out));self.assertEqual(len(c.faces(out)),6);self.assertLess(i['error'],.001732);print('sphere',i,flush=True)
        m=Model(c,out);p=m.points.copy();p[0,0]+=.05;out,i=m.build(p,smooth=True);self.assertFalse(c.bop_error(out));print('sphere UV reedit',i,flush=True)
    def test_L(self):
        from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
        from OCP.BRepAlgoAPI import BRepAlgoAPI_Fuse
        from OCP.gp import gp_Pnt
        a=BRepPrimAPI_MakeBox(2,4,8).Shape();b=BRepPrimAPI_MakeBox(gp_Pnt(2,0,0),6,4,2).Shape();s=BRepAlgoAPI_Fuse(a,b).Shape();self.run_model(s)
