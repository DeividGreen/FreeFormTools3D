import unittest
import numpy as np
from freeform_tools_constraints import Region,ConstraintMask,parse_names
from freeform_tools_cage_general import CageField
from freeform_tools_cage_math import lattice
from freeform_tools_general_edit_core import Model
from test_general_edit import Adapter,HAS

class Math(unittest.TestCase):
    def test_names(self):
        self.assertEqual(parse_names('Face1, Edge2; Vertex3 Face1'),('Face1','Edge2','Vertex3'))
        for s in ('Face0','garbage','Edge-1'):
            with self.assertRaises(ValueError):parse_names(s)
    def test_face(self):
        mask=ConstraintMask([Region([0,0,0],[10,10,0])],5)
        q=np.array([[2,3,0],[0,10,0],[3,4,5.1]])
        np.testing.assert_allclose(mask.apply(q,q+[1,2,3]),q+[[0,0,0],[0,0,0],[1,2,3]])
    def test_combined(self):
        mask=ConstraintMask([Region([0,0,0],[0,0,0]),Region([0,10,0],[10,10,0],line=([0,10,0],[10,10,0]))],2)
        q=np.array([[0,0,0],[3,10,0],[5,5,5]])
        np.testing.assert_allclose(mask.apply(q,q+1),q+[[0]*3,[0]*3,[1]*3])
    def test_plane_diagonal(self):
        r=Region([0,0,0],[10,10,10],plane=(np.zeros(3),[1,-1,0]))
        np.testing.assert_allclose(r.distance(np.array([[2,2,3],[2,4,3]])),[0,2**.5])

@unittest.skipUnless(HAS,'OCP unavailable')
class Kernel(unittest.TestCase):
    def setUp(self):
        from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
        self.c=Adapter();self.m=Model(self.c,BRepPrimAPI_MakeBox(10,10,10).Shape())
    def validate(self,field,region):
        from OCP.BRepExtrema import BRepExtrema_DistShapeShape
        from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeVertex
        from OCP.gp import gp_Pnt
        from OCP.TopoDS import TopoDS_Compound
        from OCP.BRep import BRep_Builder
        m=self.m;out,info=m.build_modifier(field,'restricted');self.assertFalse(self.c.bop_error(out));self.assertLessEqual(info['error'],m.tol)
        compound=TopoDS_Compound();b=BRep_Builder();b.MakeCompound(compound)
        for f in (self.c.edges(out) if region=='edge' else self.c.faces(out)):b.Add(compound,f)
        q=np.array([[x,y,0.] for x in np.linspace(0,10,5) for y in np.linspace(0,10,5)]) if region=='face' else np.array([[x,0.,0.] for x in np.linspace(0,10,11)])
        if region=='vertex':
            q=q[:1];self.assertLess(min(np.linalg.norm(np.asarray(x)-q[0]) for x in self.c.nodes(out)),1e-7)
        dev=max(BRepExtrema_DistShapeShape(BRepBuilderAPI_MakeVertex(gp_Pnt(*p)).Vertex(),compound).Value() for p in q)
        self.assertLessEqual(dev,m.tol);self.assertGreater(abs(self.c.volume(out)-self.c.volume(m.source)),.001)
        print(region, 'fixed error',dev,'fit',info['error'],flush=True)
    def test_uv_fixed_face(self):
        m=self.m;delta=np.zeros_like(m.points);delta[m.points[:,2]>9.9,2]=.5
        field,_=m.smooth_field(delta);mask=ConstraintMask([Region([0,0,0],[10,10,0])],7)
        self.validate(mask.wrap(field),'face')
    def test_cage_fixed_edge(self):
        b=((0,10),)*3;d=(3,3,3);q=[(x,y,z+.5) for x,y,z in lattice(b,d)]
        field=CageField(b,d,q);mask=ConstraintMask([Region([0,0,0],[10,0,0])],7)
        self.validate(mask.wrap(field),'edge')
    def test_cage_fixed_vertex(self):
        b=((0,10),)*3;d=(3,3,3);q=[(x,y,z+.5) for x,y,z in lattice(b,d)]
        field=CageField(b,d,q);mask=ConstraintMask([Region([0,0,0],[0,0,0])],7)
        self.validate(mask.wrap(field),'vertex')

    def test_cage_circular_cap(self):
        from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder
        from test_cylinder_smooth import CylinderAdapter
        from freeform_tools_cage_general import prepare_model
        c=CylinderAdapter();m=prepare_model(c,BRepPrimAPI_MakeCylinder(2,10).Shape())
        b=((-2,2),(-2,2),(0,10));d=(3,3,3);q=[(x+.5,y,z) for x,y,z in lattice(b,d)]
        field=ConstraintMask([Region([-2,-2,0],[2,2,0])],7).wrap(CageField(b,d,q))
        out,info=m.build_modifier(field,'restricted');self.assertFalse(c.bop_error(out));self.assertLessEqual(info['error'],m.tol)
        from OCP.BRepExtrema import BRepExtrema_DistShapeShape
        from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeVertex
        from OCP.gp import gp_Pnt
        from OCP.TopoDS import TopoDS_Compound
        from OCP.BRep import BRep_Builder
        compound=TopoDS_Compound();builder=BRep_Builder();builder.MakeCompound(compound)
        for f in c.faces(out):builder.Add(compound,f)
        probes=[(r*np.cos(a),r*np.sin(a),0.) for r in (0.,1.,2.) for a in np.linspace(0,2*np.pi,13)]
        dev=max(BRepExtrema_DistShapeShape(BRepBuilderAPI_MakeVertex(gp_Pnt(*p)).Vertex(),compound).Value() for p in probes)
        self.assertLessEqual(dev,m.tol);print('cap',dev,info['error'],flush=True)
