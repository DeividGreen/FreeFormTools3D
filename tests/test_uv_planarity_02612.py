import unittest
import numpy as np
from freeform_tools_uv_planarity import rings_for,solve,build
from freeform_tools_general_edit_core import Model
from freeform_tools_smooth_field import compare_continuity
from test_general_edit import Adapter,HAS

class Math(unittest.TestCase):
    def test_partial_continuity(self):
        a={(0,1):(0.,0.),(1,2):None};b={(0,1):(.5,0.),(1,2):None}
        self.assertEqual(compare_continuity(a,b)['unverified_edges'],1)
        b[(0,1)]=(5.,0.)
        with self.assertRaises(ValueError):compare_continuity(a,b)

@unittest.skipUnless(HAS,'OCP unavailable')
class Kernel(unittest.TestCase):
    def test_concave_L_exact_planar(self):
        from OCP.BRepBuilderAPI import BRepBuilderAPI_MakePolygon,BRepBuilderAPI_MakeFace,BRepBuilderAPI_MakeEdge
        from OCP.BRepPrimAPI import BRepPrimAPI_MakePrism
        from OCP.gp import gp_Pnt,gp_Vec
        from OCP.BRepAdaptor import BRepAdaptor_Curve
        from OCP.GeomAbs import GeomAbs_Line
        class CAD(Adapter):
            def straight(self,e):return BRepAdaptor_Curve(e).GetType()==GeomAbs_Line
            def make_line(self,a,b):return BRepBuilderAPI_MakeEdge(gp_Pnt(*a),gp_Pnt(*b)).Edge()
        poly=BRepBuilderAPI_MakePolygon()
        for x,z in [(0,0),(30,0),(30,7),(15,7),(15,26),(0,26)]:poly.Add(gp_Pnt(x,0,z))
        poly.Close();shape=BRepPrimAPI_MakePrism(BRepBuilderAPI_MakeFace(poly.Wire()).Face(),gp_Vec(0,20,0)).Shape()
        cad=CAD();m=Model(cad,shape);rings=rings_for(m);self.assertIsNotNone(rings);self.assertTrue(any(len(r)==6 for r in rings))
        i=int(np.argmin(np.linalg.norm(m.points-[15,20,26],axis=1)));d=np.array([5.,0,0]);p=solve(m.points,rings,[i],d)
        np.testing.assert_allclose(p[i],m.points[i]+d);self.assertGreater(np.count_nonzero(np.linalg.norm(p-m.points,axis=1)>1e-8),1)
        r,info=build(m,p);self.assertTrue(info['planarity']);self.assertFalse(cad.bop_error(r));self.assertEqual(len(cad.faces(r)),len(m.faces));self.assertTrue(all(cad.planar(f) for f in cad.faces(r)));self.assertTrue(all(cad.straight(e) for e in cad.edges(r)))

class OffsetRouting(unittest.TestCase):
    def test_native_command_without_workbench_switch(self):
        import ast,sys
        from pathlib import Path
        from unittest.mock import Mock,patch
        from types import SimpleNamespace
        p=Path(__file__).resolve().parents[1]/'freeform_tools_offset.py';node=next(n for n in ast.parse(p.read_text()).body if isinstance(n,ast.ClassDef))
        gui=Mock();gui.Control.activeDialog.return_value=False;gui.listCommands.return_value=['Part_Offset'];common=SimpleNamespace(SESSION=None,message=Mock(),report=Mock())
        env={'Gui':gui,'common':common}
        with patch.dict(sys.modules,{'PartGui':Mock()}):
            exec(compile(ast.Module(body=ast.parse("from freeform_tools_i18n import text as _fftr, texts as _fflist, add_choices as _ffchoices, choice as _ffchoice").body+[node],type_ignores=[]),str(p),'exec'),env);env['OffsetCommand']().Activated()
        gui.runCommand.assert_called_once_with('Part_Offset',0);gui.activateWorkbench.assert_not_called();common.message.assert_not_called()
