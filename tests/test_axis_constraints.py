import unittest
import numpy as np
from freeform_tools_constraints import Region,ConstraintMask,parse_names,split_name,axis_name
from freeform_tools_cage_general import CageField
from freeform_tools_cage_math import lattice
from freeform_tools_general_edit_core import Model
from test_general_edit import Adapter,HAS

class Math(unittest.TestCase):
    def test_tokens(self):
        self.assertEqual(parse_names('Face1:z, Edge2:yx Vertex3 Face1:X'),('Face1:XZ','Edge2:XY','Vertex3'))
        self.assertEqual(parse_names('Face1:X Face1:YZ'),('Face1',))
        self.assertEqual(split_name('Vertex1'),('Vertex1','XYZ'))
        for bad in ('Face1:','Face1:W','Face0:Z','Edge1:XZQ'):
            with self.assertRaises(ValueError):parse_names(bad)
        with self.assertRaises(ValueError):axis_name('Edge1','')
    def test_all_combinations(self):
        from itertools import combinations
        q=np.array([[0.,0.,0.],[8.,8.,8.]])
        for n in (1,2,3):
            for axes in combinations('XYZ',n):
                mask=ConstraintMask([Region([0,0,0],[0,0,0])],2,axes=[''.join(axes)])
                expected=np.array([[0 if a in axes else i+1 for i,a in enumerate('XYZ')],[9,10,11]])
                np.testing.assert_allclose(mask.apply(q,q+[1,2,3]),expected)
                np.testing.assert_allclose(mask.apply(q[0],q[0]+[1,2,3]),expected[0])
    def test_mixed_and_overlap(self):
        regions=[Region([0,0,0],[10,10,0]),Region([0,0,0],[10,0,0]),Region([0,0,0],[0,0,0])]
        mask=ConstraintMask(regions,1,axes=['Z','XY','XYZ'])
        q=np.array([[0.,0.,0.],[5,0,0],[5,5,0],[5,5,3]])
        np.testing.assert_allclose(mask.apply(q,q+[.1,.2,.3])-q,[[0,0,0],[0,0,0],[.1,.2,0],[.1,.2,.3]],atol=1e-12)
    def test_transition_component(self):
        mask=ConstraintMask([Region([0,0,0],[10,10,0])],4,axes=['Z'])
        q=np.array([[4.,4.,0.],[4,4,2],[4,4,5]])
        d=mask.apply(q,q+[.1,.2,1])-q
        np.testing.assert_allclose(d[:,:2],[[.1,.2]]*3,atol=1e-12)
        self.assertEqual(d[0,2],0);self.assertAlmostEqual(d[1,2],.5,places=6);self.assertEqual(d[2,2],1)
    def test_old_compatibility(self):
        q=np.array([[0.,0.,0.],[1,1,1],[9,9,9]])
        r=Region([0,0,0],[0,0,0]);a=ConstraintMask([r],3);b=ConstraintMask([r],3,axes=['XYZ'])
        np.testing.assert_array_equal(a.apply(q,q+1),b.apply(q,q+1))

@unittest.skipUnless(HAS,'OCP unavailable')
class Kernel(unittest.TestCase):
    def setUp(self):
        from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
        self.c=Adapter();self.m=Model(self.c,BRepPrimAPI_MakeBox(10,10,10).Shape())
    def check_field(self,field,points,axes,kind):
        from OCP.BRepExtrema import BRepExtrema_DistShapeShape
        from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeVertex
        from OCP.gp import gp_Pnt
        from OCP.TopoDS import TopoDS_Compound
        from OCP.BRep import BRep_Builder
        m=self.m;out,info=m.build_modifier(field,'restricted-axis');self.assertFalse(self.c.bop_error(out));self.assertLessEqual(info['error'],m.tol)
        targets=field(points);locked=['XYZ'.index(a) for a in axes];free=[i for i in range(3) if i not in locked]
        np.testing.assert_allclose(targets[:,locked],points[:,locked],atol=1e-10)
        self.assertGreater(np.max(np.abs(targets[:,free]-points[:,free])),.05)
        compound=TopoDS_Compound();b=BRep_Builder();b.MakeCompound(compound)
        for f in (self.c.edges(out) if kind=='edge' else self.c.faces(out)):b.Add(compound,f)
        if kind=='vertex':dev=max(min(np.linalg.norm(np.asarray(x)-p) for x in self.c.nodes(out)) for p in targets)
        else:dev=max(BRepExtrema_DistShapeShape(BRepBuilderAPI_MakeVertex(gp_Pnt(*p)).Vertex(),compound).Value() for p in targets)
        self.assertLessEqual(dev,m.tol);print(kind,axes,'error',dev,'fit',info['error'],flush=True)
    def test_uv_face_z(self):
        m=self.m;delta=np.broadcast_to([.2,.1,.3],m.points.shape).copy();field,_=m.smooth_field(delta)
        mask=ConstraintMask([Region([0,0,0],[10,10,0])],7,axes=['Z'])
        points=np.array([[x,y,0.] for x in np.linspace(0,10,5) for y in np.linspace(0,10,5)])
        self.check_field(mask.wrap(field),points,'Z','face')
    def test_ffd_edge_xy(self):
        b=((0,10),)*3;d=(3,3,3);q=[(x+.2,y+.15,z+.3) for x,y,z in lattice(b,d)]
        field=CageField(b,d,q);mask=ConstraintMask([Region([0,0,0],[10,0,0])],7,axes=['XY'])
        self.check_field(mask.wrap(field),np.array([[x,0.,0.] for x in np.linspace(0,10,11)]),'XY','edge')
    def test_ffd_vertex_x(self):
        b=((0,10),)*3;d=(3,3,3);q=[(x+.3,y+.1,z+.2) for x,y,z in lattice(b,d)]
        field=CageField(b,d,q);mask=ConstraintMask([Region([0,0,0],[0,0,0])],7,axes=['X'])
        self.check_field(mask.wrap(field),np.array([[0.,0.,0.]]),'X','vertex')

class AdapterCheck(unittest.TestCase):
    def test_partial_vertex_verification(self):
        import importlib.util,sys
        from unittest.mock import patch
        from types import SimpleNamespace as NS
        from pathlib import Path
        class Vector:
            def __init__(self,x,y,z):self.x=x;self.y=y;self.z=z
            def __sub__(self,o):return Vector(self.x-o.x,self.y-o.y,self.z-o.z)
            @property
            def Length(self):return float(np.linalg.norm([self.x,self.y,self.z]))
        spec=importlib.util.spec_from_file_location('axis_adapter_test',Path(__file__).resolve().parents[1]/'freeform_tools_constraints_object.py')
        mod=importlib.util.module_from_spec(spec)
        with patch.dict(sys.modules,{'Part':NS(),'FreeCAD':NS(Vector=Vector)}):spec.loader.exec_module(mod)
        shape=NS(Vertexes=[NS(Point=Vector(0,0,0))]);out=NS(Vertexes=[NS(Point=Vector(0,2,3))])
        field=mod.make_mask(shape,('Vertex1:X',),1).wrap(lambda p:p+[1,2,3])
        self.assertEqual(mod.verify(shape,out,('Vertex1:X',),.001,field),0)
        with self.assertRaises(ValueError):mod.verify(shape,out,('Vertex1:X',),.001,lambda p:p+[1,2,3])
        with self.assertRaises(ValueError):mod.verify(shape,NS(Vertexes=[NS(Point=Vector(.1,2,3))]),('Vertex1:X',),.001,field)
        with self.assertRaises(ValueError):mod.verify(shape,out,('Vertex1:X',),.001)
