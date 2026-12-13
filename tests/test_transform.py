import math
import unittest
from types import SimpleNamespace
from unittest.mock import Mock
from freeform_tools_math import transform_nodes, influence_weights, group_center, check_new_point
from test_multiselect import actual_function, vec, tup

P=[(-20.,0.,0.),(-10.,0.,0.),(0.,0.,0.),(10.,0.,0.),(20.,0.,0.)]
class TransformTests(unittest.TestCase):
    def assertPoints(self,a,b):
        self.assertEqual(len(a),len(b))
        for p,q in zip(a,b):
            for x,y in zip(p,q): self.assertAlmostEqual(x,y,places=8)
    def test_identity(self): self.assertEqual(transform_nodes(P,[1,3]),P)
    def test_translation(self): self.assertPoints(transform_nodes(P,[1,3],(2,3,4)),[P[0],(-8,3,4),P[2],(12,3,4),P[4]])
    def test_rotate_z(self): self.assertPoints(transform_nodes(P,[1,3],angles=(0,0,90)),[P[0],(0,-10,0),P[2],(0,10,0),P[4]])
    def test_rotate_y(self): self.assertPoints(transform_nodes(P,[1,3],angles=(0,90,0)),[P[0],(0,0,10),P[2],(0,0,-10),P[4]])
    def test_rotate_x(self): self.assertPoints(transform_nodes([(0,-1,0),(0,1,0)],[0,1],angles=(90,0,0)),[(0,0,-1),(0,0,1)])
    def test_rotation_distance(self):
        points=[(1,2,3),(7,-5,9),(20,30,40)]; result=transform_nodes(points,[0,1],angles=(25,37,-50)); self.assertAlmostEqual(math.dist(*result[:2]),math.dist(*points[:2])); self.assertEqual(result[2],points[2])
    def test_order(self): self.assertPoints(transform_nodes([(-1,0,0),(1,0,0)],[0,1],(0,0,1),(0,0,90),(2,1,1)),[(0,-2,1),(0,2,1)])
    def test_scale_uniform(self): self.assertPoints(transform_nodes([(1,2,3),(3,4,5)],[0,1],factors=(2,2,2)),[(0,1,2),(4,5,6)])
    def test_scale_independent(self): self.assertPoints(transform_nodes([(1,2,3),(3,4,5)],[0,1],factors=(2,1,.5)),[(0,2,3.5),(4,4,4.5)])
    def test_pivot_translates(self):
        result=transform_nodes(P,[1,3],(5,6,7),(30,40,50),(.7,1.3,1)); self.assertPoints([group_center(result,[1,3])],[(5,6,7)])
    def test_linear_weights(self): self.assertEqual(influence_weights(P,[2],20,'linear'),[0,.5,1,.5,0])
    def test_smooth_weights(self): self.assertAlmostEqual(influence_weights([(0,0,0),(5,0,0)],[0],20,'smooth')[1],.84375)
    def test_distance_3d(self): self.assertEqual(influence_weights([(0,0,0),(0,0,10)],[0],20,'linear'),[1,.5])
    def test_nearest_not_sum(self): self.assertEqual(influence_weights(P,[1,3],20,'linear'),[.5,1,.5,1,.5])
    def test_proportional_move(self): self.assertPoints(transform_nodes(P,[2],(0,0,10),radius=20),[P[0],(-10,0,5),(0,0,10),(10,0,5),P[4]])
    def test_proportional_rotation(self): self.assertPoints(transform_nodes(P,[2],angles=(0,0,180),radius=20),[P[0],(0,-10,0),P[2],(0,10,0),P[4]])
    def test_proportional_scale(self): self.assertPoints(transform_nodes(P,[2],factors=(2,1,1),radius=20),[P[0],(-15,0,0),P[2],(15,0,0),P[4]])
    def test_single_no_rotation(self): self.assertPoints(transform_nodes(P,[2],angles=(30,30,30)),P)
    def test_invalid_factors(self):
        for f in [(0,1,1),(-1,1,1),(float('nan'),1,1)]:
            with self.assertRaises(ValueError): transform_nodes(P,[1,3],factors=f)
    def test_invalid_radius(self):
        with self.assertRaises(ValueError): transform_nodes(P,[2],radius=-1)
    def test_invalid_falloff(self):
        with self.assertRaises(ValueError): transform_nodes(P,[2],falloff='other')
    def test_outside_range(self):
        with self.assertRaises(ValueError): transform_nodes(P,[2],delta=(1e9,0,0))
    def test_collision_at_commit(self):
        p=transform_nodes(P,[2],(10,0,0)); checked=[]
        with self.assertRaises(ValueError):
            for q in p: check_new_point(checked,q); checked.append(q)
    def test_relative_field_preserves_other_axes(self):
        fn=actual_function('coordinate_changed',dict(vec=vec,tup=tup),'MovePanel')
        panel=SimpleNamespace(closed=False,origin=vec((10,20,30)),target=vec((10.123456,25.987654,35)),set_target=Mock())
        fn(panel,2,-7,True); self.assertEqual(tup(panel.set_target.call_args.args[0]),(10.123456,25.987654,23))
    def test_absolute_field(self):
        fn=actual_function('coordinate_changed',dict(vec=vec,tup=tup),'MovePanel')
        panel=SimpleNamespace(closed=False,origin=vec((10,20,30)),target=vec((10,25,35)),set_target=Mock())
        fn(panel,1,3,False); self.assertEqual(tup(panel.set_target.call_args.args[0]),(10,3,35))
    def test_commit_rotation_and_neighbors(self):
        for angles,delta,radius,ids in [((0,0,90),(0,0,0),0,(1,3)),((0,0,0),(0,0,5),20,(2,)),((0,0,0),(0,0,0),0,(2,))]:
            with self.subTest(angles=angles,delta=delta,radius=radius):
                original=list(map(vec,P)); expected=list(map(vec,transform_nodes(P,ids,delta,angles,radius=radius)))
                doc=Mock(); placement=Mock(); placement.multVec.side_effect=lambda p:p; placement.inverse.return_value=placement
                obj=SimpleNamespace(Name='Wire',Points=original,Placement=placement)
                obj.Shape=Mock(); obj.Shape.isNull.return_value=False; obj.Shape.isValid.return_value=True; obj.Shape.Edges=[None]*4; obj.Shape.Vertexes=[SimpleNamespace(Point=p) for p in expected]
                doc.getObject.return_value=obj
                panel=SimpleNamespace(doc=doc,obj=obj,local=original,world=original,placement=placement,fields=[],relative_fields=[],angle_fields=[],scale_fields=[],radius_field=Mock(),preview_points=lambda:expected,cleanup=Mock())
                fn=actual_function('accept',dict(App=SimpleNamespace(ActiveDocument=doc),Gui=Mock(),supported_wire=Mock(),message=Mock(),check_new_point=check_new_point,tup=tup),'MovePanel')
                self.assertTrue(fn(panel)); self.assertPoints(list(map(tup,obj.Points)),list(map(tup,expected)))
                if angles!=(0,0,0) or delta!=(0,0,0): doc.commitTransaction.assert_called_once()
                else: doc.openTransaction.assert_not_called()
