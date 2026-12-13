import math
import unittest
import ast
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
from freeform_tools_math import resize_edge
from test_align import load_class

P=[(-20,5,0),(0,0,0),(10,20,20),(40,20,20)]
BASE=Path(__file__).resolve().parents[1]

def load_function(name,env):
    tree=ast.parse((BASE/'freeform_tools_length.py').read_text(encoding='utf-8'))
    fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name==name)
    exec(compile(ast.Module(body=ast.parse("from freeform_tools_i18n import text as _fftr, texts as _fflist, add_choices as _ffchoices, choice as _ffchoice").body+[fn],type_ignores=[]),'freeform_tools_length.py','exec'),env)
    return env[name]

class LengthMath(unittest.TestCase):
    def test_middle(self):
        self.assertEqual(resize_edge(P,1,60),[P[0],(-5,-10,-10),(15,30,30),P[3]])
    def test_first(self):
        self.assertEqual(resize_edge(P,1,45,'first'),[P[0],P[1],(15,30,30),P[3]])
    def test_last(self):
        self.assertEqual(resize_edge(P,1,15,'last'),[P[0],(5,10,10),P[2],P[3]])
    def test_shrink_middle(self):
        self.assertEqual(resize_edge(P,1,15),[P[0],(2.5,5,5),(7.5,15,15),P[3]])
    def test_noop(self): self.assertEqual(resize_edge(P,1,30),P)
    def test_no_mutation(self):
        original=P[:]; resize_edge(P,1,90); self.assertEqual(P,original)
    def test_direction(self):
        points=[(5,-9,4),(-4,7,-8),(9,14,-3)]
        for anchor in ('first','middle','last'):
            for index in (0,1):
                for length in (0.25,4,50):
                    q=resize_edge(points,index,length,anchor)
                    before=tuple(b-a for a,b in zip(points[index],points[index+1])); after=tuple(b-a for a,b in zip(q[index],q[index+1]))
                    self.assertAlmostEqual(math.hypot(*after),length)
                    for v,w in zip(before,after): self.assertAlmostEqual(v/math.hypot(*before),w/length)
                    self.assertEqual(q[2 if index==0 else 0],points[2 if index==0 else 0])
    def test_invalid_length(self):
        for l in (0,-1,float('inf'),float('nan'),1e-8):
            with self.assertRaises(ValueError): resize_edge(P,1,l)
    def test_invalid_index(self):
        for i in (-1,3,1.5):
            with self.assertRaises(ValueError): resize_edge(P,i,15)
    def test_invalid_anchor(self):
        with self.assertRaises(ValueError): resize_edge(P,1,15,'wrong')
    def test_collision(self):
        with self.assertRaises(ValueError): resize_edge([(0,0,0),(10,0,0),(20,0,0)],0,20,'first')
    def test_coordinates_outside_range(self):
        with self.assertRaises(ValueError): resize_edge(P,1,1e10,'first')
    def test_degenerate_original(self):
        with self.assertRaises(ValueError): resize_edge([(0,0,0),(0,0,0)],0,10)
    def test_two_nodes(self): self.assertEqual(resize_edge([(0,0,0),(0,0,10)],0,20),[(0,0,-5),(0,0,15)])
    def test_delta(self):
        fn=load_function('requested_length',{})
        self.assertEqual(fn(30,15,True),45); self.assertEqual(fn(30,-15,True),15); self.assertEqual(fn(30,15,False),15)

class LengthCommandTest(unittest.TestCase):
    def setUp(self):
        self.edit=Mock(world=P,obj=SimpleNamespace(InList=[])); self.edit.node.side_effect=P.index
        self.shape=SimpleNamespace(Curve=type('Line',(),{})(),Vertexes=[SimpleNamespace(Point=P[2]),SimpleNamespace(Point=P[1])])
        self.selection=Mock(return_value=(self.edit,'Edge2',self.shape)); self.dialog=Mock(); self.gui=Mock(); self.msg=Mock(); self.qt=Mock()
        self.cls=load_class('freeform_tools_length.py','LengthCommand',dict(selection=self.selection,edge_nodes=load_function('edge_nodes',{}),tup=tuple,LengthDialog=self.dialog,Gui=self.gui,App=Mock(),message=self.msg,report=Mock(),QtWidgets=self.qt,math=math))
        self.dialog.return_value.run.return_value=resize_edge(P,1,45,'first')
    def test_reversed_edge_order(self):
        self.cls().Activated(); self.dialog.assert_called_once_with(P,1); self.edit.commit.assert_called_once_with(resize_edge(P,1,45,'first'),'FreeForm Tools 3D: modificar longitud de arista'); self.msg.assert_not_called()
    def test_cancel(self):
        self.dialog.return_value.run.return_value=None; self.cls().Activated(); self.edit.commit.assert_not_called(); self.msg.assert_not_called()
    def test_noop(self):
        self.dialog.return_value.run.return_value=P; self.cls().Activated(); self.edit.commit.assert_not_called()
    def test_reject_vertex(self):
        self.selection.return_value=(self.edit,'Vertex2',self.shape); self.cls().Activated(); self.edit.commit.assert_not_called(); self.msg.assert_called_once()
    def test_reject_curve(self):
        self.shape.Curve=type('Circle',(),{})(); self.cls().Activated(); self.edit.commit.assert_not_called(); self.msg.assert_called_once()
    def test_reject_nonconsecutive(self):
        self.shape.Vertexes[0].Point=P[3]; self.cls().Activated(); self.edit.commit.assert_not_called(); self.msg.assert_called_once()
    def test_dependent_declined(self):
        self.edit.obj.InList=[object()]; self.qt.QMessageBox.Yes=1; self.qt.QMessageBox.No=2; self.qt.QMessageBox.question.return_value=2
        self.cls().Activated(); self.edit.commit.assert_not_called()
    def test_dependent_accepted(self):
        self.edit.obj.InList=[object()]; self.qt.QMessageBox.Yes=1; self.qt.QMessageBox.No=2; self.qt.QMessageBox.question.return_value=1
        self.cls().Activated(); self.edit.commit.assert_called_once(); self.msg.assert_not_called()
