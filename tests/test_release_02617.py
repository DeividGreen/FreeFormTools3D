"""Multi-edge snap collapse: planar raised face and subdivided faces."""
import unittest
import numpy as np
from freeform_tools_merge import build,collapse,collision_map
from freeform_tools_uv_planarity import rings_for,solve
from freeform_tools_general_edit_core import Model
import test_release_02616 as previous
from test_general_edit import HAS

@unittest.skipUnless(HAS,'OCP unavailable')
class MultiCollapse(unittest.TestCase):
    def fixture(self):
        from OCP.BRepBuilderAPI import BRepBuilderAPI_MakePolygon,BRepBuilderAPI_MakeFace
        from OCP.gp import gp_Pnt
        c,_,_,_=previous.Kernel().fixture()
        # Stepped prism. All four lower corners of the raised face exist as
        # explicit vertices; the base walls are split where necessary.
        pts=[(0,0,0),(20,0,0),(20,10,0),(0,10,0),
             (0,0,7),(10,0,7),(20,0,7),(20,10,7),(10,10,7),(0,10,7),
             (0,0,26),(10,0,26),(10,10,26),(0,10,26)]
        rings=[(0,3,2,1),(0,1,6,5,4),(1,2,7,6),(2,3,9,8,7),(3,0,4,9),
               (5,6,7,8),(4,5,11,10),(5,8,12,11),(8,9,13,12),(9,4,10,13),(10,11,12,13)]
        faces=[]
        for r in rings:
            poly=BRepBuilderAPI_MakePolygon()
            for i in r:poly.Add(gp_Pnt(*pts[i]))
            poly.Close();faces.append(BRepBuilderAPI_MakeFace(poly.Wire()).Face())
        m=Model(c,c.sew(faces));self.assertFalse(c.bop_error(m.source))
        def index(p):return int(np.argmin(np.linalg.norm(m.points-p,axis=1)))
        return c,m,[index(p) for p in pts[10:]],index(pts[4])
    def test_face_snap_direct_and_planarity(self):
        c,m,ids,ref=self.fixture();rings=rings_for(m);self.assertIsNotNone(rings)
        for planar in (False,True):
            with self.subTest(planar=planar):
                delta=np.array([0.,0.,-19.]);p=m.points.copy();p[ids]+=delta
                if planar:p=solve(m.points,rings,ids,delta,locked=[ref],merge_pair=(ids[0],ref))
                np.testing.assert_allclose(p[ids],m.points[ids]+delta,atol=1e-8)
                r,info=build(m,p,ids[0],ref,selected=ids)
                self.assertEqual(info['merged_count'],4);self.assertEqual(info['removed_faces'],4)
                self.assertEqual(len(c.faces(r)),7);self.assertEqual(len(c.nodes(r)),10)
                self.assertFalse(c.bop_error(r));self.assertAlmostEqual(c.volume(r),1400.)
    def test_unrelated_collision_rejected(self):
        c,m,ids,ref=self.fixture();rings=rings_for(m);p=m.points.copy();p[ids]+=[0,0,-19.]
        # Excluding one mobile node must not silently weld it.
        with self.assertRaisesRegex(ValueError,'ajena'):collapse(p,rings,ids[0],ref,selected=ids[:-1])
    def test_nonconnected_secondary_rejected(self):
        c,m,ids,ref=self.fixture();p=m.points.copy();p[ids[0]]=p[ref]
        other=int(np.argmin(np.linalg.norm(m.points-[20,10,0],axis=1)));p[ids[1]]=p[other]
        with self.assertRaisesRegex(ValueError,'no están unidos'):collapse(p,rings_for(m),ids[0],ref,selected=ids)
    def test_three_node_cluster_rejected(self):
        c,m,ids,ref=self.fixture();p=m.points.copy();p[ids[0]]=p[ref];p[ids[1]]=p[ref]
        with self.assertRaises(ValueError):collision_map(p,rings_for(m),ids[0],ref,selected=ids)

    def test_face_snap_feedback(self):
        from test_multiselect import actual_function,vec,tup
        from types import SimpleNamespace as NS
        from unittest.mock import Mock
        _,m,ids,ref=self.fixture();p=m.points.copy();p[ids]+=[0,0,-19.]
        panel=NS(snap_lock=ref,preview_points=lambda:[vec(x) for x in p],merge_check=NS(isChecked=lambda:True),merge_pair=lambda:(ids[0],ref),planar_rings=rings_for(m),indices=ids,world_coords=m.points,status=Mock(),snap_note=Mock())
        actual_function('snap_feedback',dict(tup=tup),'MovePanel')(panel)
        panel.snap_note.setText.assert_called_with('Fusión prevista: 4 vértices y 4 caras menos (BOP pendiente).')
    def test_entire_box_collapse_rejected(self):
        pts=np.array([(0,0,0),(10,0,0),(10,10,0),(0,10,0),(0,0,5),(10,0,5),(10,10,5),(0,10,5)],float)
        rings=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
        pts[4:]=pts[:4]
        with self.assertRaises(ValueError):collapse(pts,rings,4,0,selected=range(4,8))
