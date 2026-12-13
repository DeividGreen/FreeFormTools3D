import unittest
import numpy as np
from freeform_tools_merge import collapse,build
from freeform_tools_general_edit_core import Model
from freeform_tools_uv_planarity import rings_for,solve
from test_general_edit import Adapter,HAS
from test_multiselect import actual_function,vec,tup
from types import SimpleNamespace as NS
from unittest.mock import Mock

class UI(unittest.TestCase):
    def test_numeric_snap_reports_noop(self):
        fn=actual_function('align_vertex',dict(vec=vec,tup=tup,message=Mock()),'MovePanel')
        p=NS(drag=None,snap_anchor=NS(currentData=lambda:0),snap_reference=NS(currentData=lambda:1),snap_axis=NS(currentIndex=lambda:0),radius=0,world_coords=[(1,2,3),(1,9,3)],target=vec((1,2,3)),preview_points=lambda:[vec((1,2,3)),vec((1,9,3))],set_target=Mock(return_value=True),snap_feedback=Mock(),snap_note=Mock(),status=Mock())
        fn(p);p.snap_note.setText.assert_called_with('Los nodos ya coinciden en X; sin desplazamiento.')
    def test_numeric_snap_moves_only_requested_axis(self):
        fn=actual_function('align_vertex',dict(vec=vec,tup=tup,message=Mock()),'MovePanel')
        p=NS(drag=None,snap_anchor=NS(currentData=lambda:0),snap_reference=NS(currentData=lambda:1),snap_axis=NS(currentIndex=lambda:1),radius=0,world_coords=[(1,2,3),(5,9,3)],target=vec((1,2,3)),preview_points=lambda:[vec((1,2,3)),vec((5,9,3))],set_target=Mock(return_value=True),snap_feedback=Mock(),snap_note=Mock(),status=Mock())
        fn(p);self.assertEqual(tup(p.set_target.call_args.args[0]),(1,9,3));p.snap_note.setText.assert_called_with('Alineado en Y: +7.000000 mm.')

@unittest.skipUnless(HAS,'OCP unavailable')
class Kernel(unittest.TestCase):
    def fixture(self):
        from OCP.BRepBuilderAPI import BRepBuilderAPI_MakePolygon,BRepBuilderAPI_MakeFace,BRepBuilderAPI_MakeEdge
        from OCP.gp import gp_Pnt
        from OCP.BRepAdaptor import BRepAdaptor_Curve
        from OCP.GeomAbs import GeomAbs_Line
        class CAD(Adapter):
            def straight(self,e):return BRepAdaptor_Curve(e).GetType()==GeomAbs_Line
            def make_line(self,a,b):return BRepBuilderAPI_MakeEdge(gp_Pnt(*a),gp_Pnt(*b)).Edge()
        c=CAD()
        # Box with an extra collinear node along a shared edge, as after subdivision.
        pts=[(0,0,0),(10,0,0),(10,10,0),(0,10,0),(0,0,10),(10,0,10),(10,10,10),(0,10,10),(5,0,10)]
        rings=[(0,3,2,1),(4,8,5,6,7),(0,1,5,8,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
        faces=[]
        for r in rings:
            poly=BRepBuilderAPI_MakePolygon()
            for i in r:poly.Add(gp_Pnt(*pts[i]))
            poly.Close();faces.append(BRepBuilderAPI_MakeFace(poly.Wire()).Face())
        shape=c.sew(faces);self.assertFalse(c.bop_error(shape));m=Model(c,shape)
        self.assertIsNotNone(rings_for(m));i=int(np.argmin(np.linalg.norm(m.points-[5,0,10],axis=1)));j=int(np.argmin(np.linalg.norm(m.points-[0,0,10],axis=1)))
        return c,m,i,j
    def test_collapse_shared_edge_and_bop(self):
        c,m,i,j=self.fixture();p=m.points.copy();p[i]=p[j];r,info=build(m,p,i,j)
        self.assertTrue(info['merged']);self.assertEqual(len(c.nodes(r)),len(m.points)-1);self.assertEqual(len(c.faces(r)),6);self.assertFalse(c.bop_error(r));self.assertAlmostEqual(c.volume(r),1000.)
    def test_planarity_opt_in(self):
        c,m,i,j=self.fixture();rings=rings_for(m);delta=m.points[j]-m.points[i]
        with self.assertRaises(ValueError):solve(m.points,rings,[i],delta,locked=[j])
        p=solve(m.points,rings,[i],delta,locked=[j],merge_pair=(i,j));r,info=build(m,p,i,j);self.assertFalse(c.bop_error(r));self.assertTrue(info['merged'])
    def test_move_subdivision_edge_to_corner(self):
        from OCP.BRepBuilderAPI import BRepBuilderAPI_MakePolygon,BRepBuilderAPI_MakeFace
        from OCP.gp import gp_Pnt
        c,_,_,_=self.fixture()
        pts=[(0,0,0),(10,0,0),(10,10,0),(0,10,0),(0,0,10),(10,0,10),(10,10,10),(0,10,10),(2,0,10),(6,10,10)]
        rings=[(0,3,2,1),(4,8,9,7),(8,5,6,9),(0,1,5,8,4),(1,2,6,5),(2,3,7,9,6),(3,0,4,7)]
        faces=[]
        for r in rings:
            poly=BRepBuilderAPI_MakePolygon()
            for i in r:poly.Add(gp_Pnt(*pts[i]))
            poly.Close();faces.append(BRepBuilderAPI_MakeFace(poly.Wire()).Face())
        m=Model(c,c.sew(faces));self.assertFalse(c.bop_error(m.source))
        def index(p):return int(np.argmin(np.linalg.norm(m.points-p,axis=1)))
        i,j,k=index([2,0,10]),index([0,0,10]),index([6,10,10])
        for mode in ('direct','planar'):
            p=m.points.copy();p[[i,k]]+=[-2,0,0]
            if mode=='planar':p=solve(m.points,rings_for(m),[i,k],[-2,0,0],locked=[j],merge_pair=(i,j))
            r,info=build(m,p,i,j);self.assertFalse(c.bop_error(r));self.assertEqual(len(c.faces(r)),7);self.assertEqual(len(c.nodes(r)),9);self.assertTrue(info['merged']);self.assertAlmostEqual(c.volume(r),1000.)
    def test_nonadjacent_and_other_collision_rejected(self):
        c,m,i,j=self.fixture();p=m.points.copy();k=int(np.argmin(np.linalg.norm(m.points-[10,10,0],axis=1)));p[i]=p[k]
        with self.assertRaisesRegex(ValueError,'unidos por una arista'):collapse(p,rings_for(m),i,k)
        p[i]=p[j];p[k]=p[j]
        with self.assertRaisesRegex(ValueError,'otras coincidencias'):collapse(p,rings_for(m),i,j)
