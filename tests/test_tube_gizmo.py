import math,sys,unittest
from types import SimpleNamespace as NS
from unittest.mock import Mock,patch
from freeform_tools_tube_math import orient_centers,axis_samples,transform_row,sampled_section_index,section,validate,dot
from freeform_tools_gizmo_math import ring_points
from freeform_tools_tube_dispatch import candidate,dispatch,TYPE
from test_tube import HAS,straight,build_tube
if HAS:
    from test_tube import CAD

class TubeControls(unittest.TestCase):
    def test_move(self):self.assertEqual(transform_row(straight[1],0,0,3)[0],(3,0,30))
    def test_rotate(self):self.assertAlmostEqual(transform_row(straight[1],1,1,90)[1][0],1)
    def test_rotate_around_normal(self):self.assertEqual(transform_row(straight[1],1,2,90),straight[1])
    def test_scale_uniform(self):self.assertEqual(transform_row(straight[1],2,0,1.5)[2:],(15,9))
    def test_scale_solid(self):self.assertEqual(transform_row(((0,0,0),(0,0,1),4,0),2,1,2)[2:],(8,0))
    def test_scale_invalid(self):
        with self.assertRaises(ValueError):transform_row(straight[1],2,0,0)
    def test_auto(self):
        rows=[straight[0],transform_row(straight[1],0,0,10),straight[2]]; out=orient_centers(rows)
        self.assertAlmostEqual(out[1][1][2],1);self.assertGreater(out[0][1][0],0);self.assertLess(out[2][1][0],0)
        self.assertEqual([q[0] for q in rows],[q[0] for q in out])
        self.assertEqual([q[2:] for q in rows],[q[2:] for q in out])
    def test_axis(self):
        rows=orient_centers([straight[0],transform_row(straight[1],0,0,10),straight[2]])
        pts=axis_samples(rows);self.assertEqual(len(pts),49);self.assertEqual(pts[24],rows[1][0]);self.assertEqual(pts[12],section(*rows[:2],.5)[0])
    def test_sample_ring(self):
        for r in (6,10):self.assertEqual(sampled_section_index(straight,[ring_points(straight[1][0],straight[1][1],r)[:20]]),1)
    def test_sample_seam_rejected(self):
        with self.assertRaises(ValueError):sampled_section_index(straight,[[(10,0,i*5) for i in range(7)]])
    def test_two_rings_rejected(self):
        with self.assertRaises(ValueError):sampled_section_index(straight,[ring_points(q[0],q[1],q[2]) for q in straight[:2]])
    def test_dispatch_native(self):
        obj=NS(Proxy=NS(Type=TYPE)); sels=[NS(Object=obj)];factory=Mock();extract=Mock()
        with patch.dict(sys.modules,{'freeform_tools_tube':NS(TubeCommand=factory,source_object=lambda o:o),'freeform_tools_tube_object':NS(extract=extract)}):
            for i in range(5):self.assertTrue(dispatch(sels,i));factory.assert_called_with(i)
        extract.assert_not_called();self.assertEqual(factory.return_value.Activated.call_count,5)
    def test_dispatch_generic_holes_fallback(self):
        plane=type('Plane',(),{})();cyl=type('Cylinder',(),{})();o=NS(Shape=NS(Faces=[NS(Surface=plane),NS(Surface=cyl)]));sels=[NS(Object=o)]
        factory=Mock();extract=Mock(side_effect=ValueError('not coaxial'))
        with patch.dict(sys.modules,{'freeform_tools_tube':NS(TubeCommand=factory,source_object=lambda o:o),'freeform_tools_tube_object':NS(extract=extract)}):self.assertFalse(dispatch(sels,0))
        factory.assert_not_called()
    def test_dispatch_polygon(self):self.assertFalse(candidate([NS(Object=NS(Shape=NS(Faces=[NS(Surface=type('Plane',(),{})())])))]))

@unittest.skipUnless(HAS,'OCP unavailable')
class TubeGizmoKernel(unittest.TestCase):
    def test_auto_and_scale(self):
        rows=orient_centers([((0,0,0),(0,0,1),4,2),((4,0,25),(0,0,1),4,2),((0,0,50),(0,0,1),4,2)])
        rows[1]=transform_row(rows[1],2,0,1.2);s=build_tube(CAD(),rows);self.assertGreater(CAD().volume(s),0)
    def test_loft_ring_arcs(self):
        from OCP.BRepAdaptor import BRepAdaptor_Curve
        from OCP.TopExp import TopExp_Explorer
        from OCP.TopAbs import TopAbs_EDGE
        from OCP.TopoDS import TopoDS
        rows=[((0,0,0),(0,0,1),4,2),((25,0,25),(1,0,0),4,2),((55,0,25),(1,0,0),4,2)]
        s=build_tube(CAD(),rows);it=TopExp_Explorer(s,TopAbs_EDGE);found=set();splines=0
        while it.More():
            a=BRepAdaptor_Curve(TopoDS.Edge_s(it.Current()));pts=[tuple(a.Value(a.FirstParameter()+(a.LastParameter()-a.FirstParameter())*i/16).Coord()) for i in range(17)]
            try:
                k=sampled_section_index(rows,[pts]);found.add(k);splines+=int('BSplineCurve' in str(a.GetType()))
            except ValueError:pass
            it.Next()
        self.assertEqual(found,{0,1,2});self.assertGreater(splines,0)

class TubeEvents(unittest.TestCase):
    def load_gizmo(self):
        import ast
        from pathlib import Path
        from freeform_tools_gizmo_math import AXES,radial,signed_increment,scale_factor
        from freeform_tools_math import axis_parameter
        p=Path(__file__).resolve().parents[1]/'freeform_tools_tube_gizmo.py'
        cls=next(n for n in ast.parse(p.read_text()).body if isinstance(n,ast.ClassDef))
        env=dict(math=math,MovePanel=Mock(),AXES=AXES,radial=radial,signed_increment=signed_increment,scale_factor=scale_factor,axis_parameter=axis_parameter,transform_row=transform_row,report=Mock())
        exec(compile(ast.Module(body=ast.parse("from freeform_tools_i18n import text as _fftr, texts as _fflist, add_choices as _ffchoices, choice as _ffchoice").body+[cls],type_ignores=[]),str(p),'exec'),env)
        return env['TubeGizmo']
    def test_motion_moves_from_start_not_incremental(self):
        C=self.load_gizmo();p=C();p.closed=False;p.drag=dict(mode=0,axis=0,origin=(0,0,30),row=straight[1],start=0.,size=10.);p.ray=Mock(side_effect=[((3,0,0),(3,0,60)),((4,0,0),(4,0,60))]);p.current=Mock(return_value=straight[1]);p.write_row=Mock();p.snapshot=Mock(return_value=straight);p.redraw=Mock();cb=Mock()
        p.motion(cb);p.motion(cb);self.assertEqual(p.write_row.call_args.args[0][0],(4.,0.,30));self.assertEqual(cb.setHandled.call_count,2)
    def test_invalid_motion_restores_last_fields(self):
        C=self.load_gizmo();p=C();p.closed=False;p.drag=dict(mode=0,axis=0,origin=(0,0,30),row=straight[1],start=0.,size=10.);p.ray=Mock(return_value=((3,0,0),(3,0,60)));p.current=Mock(return_value=straight[1]);p.write_row=Mock();p.snapshot=Mock(side_effect=ValueError('bad'));p.status=Mock();p.redraw=Mock();cb=Mock()
        p.motion(cb);self.assertEqual(p.write_row.call_args.args[0],straight[1]);p.redraw.assert_not_called();cb.setHandled.assert_called_once()
