"""Axial snap reference need not be a weld target; collapsed subdivided wall."""
import unittest
import numpy as np
from freeform_tools_merge import build,collision_map
from freeform_tools_uv_planarity import rings_for,solve
from freeform_tools_general_edit_core import Model
from test_release_02616 import Kernel
from test_general_edit import HAS

@unittest.skipUnless(HAS,'OCP unavailable')
class AxialReference(unittest.TestCase):
    def fixture(self):
        from OCP.BRepBuilderAPI import BRepBuilderAPI_MakePolygon,BRepBuilderAPI_MakeFace
        from OCP.gp import gp_Pnt
        c,*_=Kernel().fixture()
        # Simplified coordinates, same subdivision arrangement as the reported L.
        pts=[(12,26,7),(12,36,7),(0,36,7),(0,26,7),(16,26,7),(24,26,7),(24,36,7),(24,0,7),(24,0,0),(24,36,0),(0,0,0),(0,36,0),(16,0,7),(16,26,26),(16,0,26),(0,26,26),(0,0,26)]
        rings=[[1,2,3,4],[1,2,7,6,5],[6,7,10,9,8],[9,10,12,11],[5,6,8,13],[2,3,12,10,7],[5,13,15,14],[14,15,17,16],[1,4,16,14,5],[8,9,11,17,15,13],[3,4,16,17,11,12]]
        fs=[]
        for r in rings:
            poly=BRepBuilderAPI_MakePolygon()
            for i in r:poly.Add(gp_Pnt(*pts[i-1]))
            poly.Close();fs.append(BRepBuilderAPI_MakeFace(poly.Wire()).Face())
        m=Model(c,c.sew(fs));self.assertFalse(c.bop_error(m.source))
        def index(i):return int(np.argmin(np.linalg.norm(m.points-pts[i-1],axis=1)))
        return c,m,[index(i) for i in (14,15,16,17)],index(4),index(1),index(5)
    def test_reference_not_a_weld_target_and_subdivided_wall(self):
        c,m,ids,ref,middle,actual=self.fixture();d=np.array([0.,0.,-19.]);rings=rings_for(m)
        for planar in (False,True):
            with self.subTest(planar=planar):
                p=m.points.copy();p[ids]+=d
                if planar:p=solve(m.points,rings,ids,d,locked=[ref],merge_pair=(ids[0],ref))
                self.assertGreater(np.linalg.norm(p[ids[0]]-p[ref]),1.)
                mapping=collision_map(p,rings,ids[0],ref,selected=ids)
                self.assertEqual(len(mapping),3);self.assertEqual(mapping[ids[0]],actual)
                out,info=build(m,p,ids[0],ref,selected=ids)
                self.assertEqual(info['merged_count'],3);self.assertEqual(info['removed_faces'],2)
                self.assertEqual(len(c.faces(out)),9);self.assertEqual(len(c.nodes(out)),14)
                self.assertFalse(c.bop_error(out));self.assertAlmostEqual(c.volume(out),24*36*7)
                self.assertTrue(any(np.linalg.norm(np.array(x)-p[middle])<1e-7 for x in c.nodes(out)))
    def test_unrelated_reference_without_collision_not_a_merge(self):
        c,m,ids,ref,_,_=self.fixture();p=m.points.copy();p[ids]+=[0,0,-18.]
        with self.assertRaisesRegex(ValueError,'No hay nodos'):collision_map(p,rings_for(m),ids[0],ref,selected=ids)
