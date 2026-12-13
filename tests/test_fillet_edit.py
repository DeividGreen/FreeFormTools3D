"""Direct arc editing: geometry, real OCC sampling and simulated GUI adapters."""
import ast
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
from freeform_tools_fillet_math import arc_node, corner, plan, radius_entries, TYPE

P=[(0,0,0),(30,0,0),(30,40,0),(30,40,50)]
R=[0,5,8,0]

class MatchTests(unittest.TestCase):
    def test_first_and_second(self):
        for i in (1,2):
            self.assertEqual(arc_node(P,R,corner(*P[i-1:i+2],R[i])[:3]),i)
    def test_reversed_edge(self):
        self.assertEqual(arc_node(P,R,corner(*P[:3],5)[:3][::-1]),1)
    def test_wrong_midpoint(self):
        a,m,b=corner(*P[:3],5)[:3]
        with self.assertRaises(ValueError): arc_node(P,R,(a,P[1],b))
    def test_stale_arc(self):
        with self.assertRaises(ValueError): arc_node(P,[0,6,8,0],corner(*P[:3],5)[:3])
    def test_removed_arc(self):
        with self.assertRaises(ValueError): arc_node(P,[0,0,8,0],corner(*P[:3],5)[:3])
    def test_new_radius_preserves_other_corner(self):
        rs=R.copy(); rs[arc_node(P,R,corner(*P[:3],5)[:3])]=12
        self.assertEqual(rs,[0,12,8,0]); self.assertEqual(plan(P,rs)[3],plan(P,R)[3]); self.assertEqual(R,[0,5,8,0])
    def test_list_includes_unrounded_nodes(self):
        self.assertEqual(radius_entries([0,5,0,0]),['Nodo 2 — R 5.000000 mm','Nodo 3 — sin redondeo'])
    def test_real_occ_arc(self):
        try:
            from OCP.GC import GC_MakeArcOfCircle
            from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge
            from OCP.BRepAdaptor import BRepAdaptor_Curve
            from OCP.gp import gp_Pnt
        except ImportError: self.skipTest('OCP not installed')
        for i in (1,2):
            a,m,b=corner(*P[i-1:i+2],R[i])[:3]
            e=BRepBuilderAPI_MakeEdge(GC_MakeArcOfCircle(*[gp_Pnt(*v) for v in (a,m,b)]).Value()).Edge()
            c=BRepAdaptor_Curve(e); u,v=c.FirstParameter(),c.LastParameter()
            samples=[c.Value(t).Coord() for t in (u,(u+v)/2,v)]
            self.assertEqual(arc_node(P,R,samples),i)

class GuiAdapterTests(unittest.TestCase):
    def setUp(self):
        path=Path(__file__).resolve().parents[1]/'freeform_tools_fillet.py'
        tree=ast.parse(path.read_text()); names={'choose_radius','choose_node','selected_arc_node','FilletCommand'}
        self.dialog=Mock(); self.gui=Mock(); self.qt=SimpleNamespace(QInputDialog=self.dialog,QMessageBox=Mock())
        self.ns={'QtWidgets':self.qt,'Gui':self.gui,'plan':plan,'arc_node':arc_node,'radius_entries':radius_entries,'tup':lambda p:p,'radius_limit':__import__('freeform_tools_fillet_math').radius_limit}
        exec(compile(ast.Module(body=ast.parse("from freeform_tools_i18n import text as _fftr, texts as _fflist, add_choices as _ffchoices, choice as _ffchoice").body+[n for n in tree.body if getattr(n,'name',None) in names],type_ignores=[]),str(path),'exec'),self.ns)
    def test_current_radius_and_new_radius(self):
        self.dialog.getDouble.return_value=(12,True)
        self.assertEqual(self.ns['choose_radius'](P,R,1),[0,12,8,0]); self.assertEqual(self.dialog.getDouble.call_args.args[3],5)
    def test_cancel_radius(self):
        self.dialog.getDouble.return_value=(12,False)
        self.assertIsNone(self.ns['choose_radius'](P,R,1)); self.assertEqual(R,[0,5,8,0])
    def test_zero_removes_only_selected(self):
        self.dialog.getDouble.return_value=(0,True)
        self.assertEqual(self.ns['choose_radius'](P,R,2),[0,5,0,0])
    def test_select_node(self):
        self.dialog.getItem.return_value=(radius_entries(R)[1],True)
        self.assertEqual(self.ns['choose_node'](R),2)
    def test_cancel_node(self):
        self.dialog.getItem.return_value=('',False)
        self.assertIsNone(self.ns['choose_node'](R))
    def test_selected_edge_by_geometry_not_number(self):
        class Placement:
            def inverse(self): return self
            def multVec(self,p): return p
        class Circle: pass
        a,m,b=corner(*P[1:4],8)[:3]
        edge=SimpleNamespace(ShapeType='Edge',Curve=Circle(),FirstParameter=2.,LastParameter=4.,valueAt=lambda t:{2.:b,3.:m,4.:a}[t])
        shape=SimpleNamespace(getElement=Mock(return_value=edge))
        o=SimpleNamespace(Shape=shape,Placement=Placement())
        self.assertEqual(self.ns['selected_arc_node'](o,'Edge99',P,R),2)
        shape.getElement.assert_called_once_with('Edge99')
    def test_direct_command_updates_existing_object(self):
        doc=Mock(); shape=Mock(); shape.isNull.return_value=False; shape.isValid.return_value=True
        source=SimpleNamespace(ViewObject=SimpleNamespace(Visibility=False))
        obj=SimpleNamespace(ControlPolygon=source,Radii=R.copy(),InList=[],Shape=shape,ViewObject=SimpleNamespace(Visibility=True))
        edit=SimpleNamespace(world=P,doc=doc,obj=source)
        common=SimpleNamespace(selected_one=lambda:SimpleNamespace(Object=obj,SubElementNames=[]))
        self.ns.update(ready=lambda:None,common=common,is_rounded=lambda x:x is obj,WireEdit=lambda x:edit,choose_node=lambda r:1,choose_radius=lambda p,r,i:[0,12,8,0],message=Mock(),report=Mock())
        self.ns['FilletCommand']().Activated()
        self.assertEqual(obj.Radii,[0,12,8,0]); doc.addObject.assert_not_called(); doc.commitTransaction.assert_called_once(); self.ns['message'].assert_not_called()
        self.assertFalse(source.ViewObject.Visibility); self.assertTrue(obj.ViewObject.Visibility)
    def test_direct_command_cancel_no_transaction(self):
        doc=Mock(); source=SimpleNamespace(); obj=SimpleNamespace(ControlPolygon=source,Radii=R.copy())
        edit=SimpleNamespace(world=P,doc=doc,obj=source)
        self.ns.update(ready=lambda:None,common=SimpleNamespace(selected_one=lambda:SimpleNamespace(Object=obj,SubElementNames=[])),is_rounded=lambda x:True,WireEdit=lambda x:edit,choose_node=lambda r:1,choose_radius=lambda *args:None,message=Mock(),report=Mock())
        self.ns['FilletCommand']().Activated()
        doc.openTransaction.assert_not_called(); self.assertEqual(obj.Radii,R); self.ns['message'].assert_not_called()
