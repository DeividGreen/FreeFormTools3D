import ast
import math
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
from freeform_tools_math import align_nodes, dot
from test_multiselect import vec,tup

P=[(0,0,0),(35,0,5),(65,30,10),(100,30,0)]
BASE=Path(__file__).resolve().parents[1]

def load_class(file,name,env):
    tree=ast.parse((BASE/file).read_text(encoding='utf-8'))
    cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name==name)
    exec(compile(ast.Module(body=ast.parse("from freeform_tools_i18n import text as _fftr, texts as _fflist, add_choices as _ffchoices, choice as _ffchoice").body+[cls],type_ignores=[]),file,'exec'),env)
    return env[name]

class AlignMath(unittest.TestCase):
    def test_horizontal_top(self):
        self.assertEqual(align_nodes(P,[1,2],(0,1,0)),[P[0],(35,15,5),(65,15,10),P[3]])
    def test_vertical_top(self):
        self.assertEqual(align_nodes(P,[1,2],(1,0,0)),[P[0],(50,0,5),(50,30,10),P[3]])
    def test_horizontal_front(self):
        self.assertEqual(align_nodes(P,[1,2],(0,0,1)),[P[0],(35,0,7.5),(65,30,7.5),P[3]])
    def test_vertical_right(self):
        self.assertEqual(align_nodes(P,[1,2],(0,1,0)),[P[0],(35,15,5),(65,15,10),P[3]])
    def test_first_fixed(self):
        self.assertEqual(align_nodes(P,[2,1],(0,1,0),'first'),[P[0],P[1],(65,0,10),P[3]])
    def test_last_fixed(self):
        self.assertEqual(align_nodes(P,[1,2],(0,1,0),'last'),[P[0],(35,30,5),P[2],P[3]])
    def test_sign_and_norm(self):
        self.assertEqual(align_nodes(P,[1,2],(0,-10,0)),align_nodes(P,[1,2],(0,1,0)))
    def test_oblique(self):
        n=(1/math.sqrt(2),0,1/math.sqrt(2)); depth=(-n[0],0,n[2]); r=align_nodes(P,[1,2],n)
        self.assertAlmostEqual(dot(r[1],n),dot(r[2],n))
        for i in [1,2]:
            self.assertAlmostEqual(dot(r[i],depth),dot(P[i],depth)); self.assertEqual(r[i][1],P[i][1])
    def test_no_mutation(self):
        before=P[:]; align_nodes(P,[1,2],(0,1,0)); self.assertEqual(P,before)
    def test_already_aligned(self): self.assertEqual(align_nodes(P,[0,3],(0,0,1)),P)
    def test_collision(self):
        with self.assertRaises(ValueError): align_nodes([(0,0,0),(0,5,0)], [0,1], (0,1,0))
    def test_collision_other_node(self):
        with self.assertRaises(ValueError): align_nodes([(0,0,0),(2,0,0),(2,5,0)], [0,2],(0,1,0),'first')
    def test_bad_ids(self):
        for ids in [[],[1],[1,1],[0,1,2],[-1,1],[1,4]]:
            with self.assertRaises(ValueError): align_nodes(P,ids,(0,1,0))
    def test_bad_normal(self):
        for n in [(0,0,0),(float('nan'),0,0),(1,0)]:
            with self.assertRaises(ValueError): align_nodes(P,[1,2],n)
    def test_bad_anchor(self):
        with self.assertRaises(ValueError): align_nodes(P,[1,2],(0,1,0),'bad')

class AlignIntegration(unittest.TestCase):
    def setUp(self):
        self.gui=Mock(); self.gui.Control.activeDialog.return_value=False
        self.view=self.gui.activeDocument.return_value.activeView.return_value
        self.view.getCameraType.return_value='Orthographic'
        self.view.getCameraOrientation.return_value.multVec.side_effect=lambda v:v
        self.o=SimpleNamespace(InList=[]); self.edit=Mock(world=list(map(vec,P)))
        self.common=Mock(); self.common.selected_move_nodes.return_value=(self.o,(1,2))
        self.qt=Mock(); self.msg=Mock(); self.report=Mock()
        self.cls=load_class('freeform_tools_align.py','AlignCommand',dict(Gui=self.gui,App=SimpleNamespace(Vector=lambda *p:vec(p),Console=Mock()),common=self.common,WireEdit=Mock(return_value=self.edit),QtWidgets=self.qt,vec=vec,tup=tup,align_nodes=align_nodes,message=self.msg,report=self.report))
        self.qt.QInputDialog.getItem.side_effect=lambda *args: (args[3][0],True)
    def test_horizontal(self):
        self.cls(True).Activated(); self.edit.commit.assert_called_once_with(align_nodes(P,[1,2],(0,1,0)),'FreeForm Tools 3D: alinear horizontal'); self.msg.assert_not_called()
    def test_vertical(self):
        self.cls(False).Activated(); self.edit.commit.assert_called_once_with(align_nodes(P,[1,2],(1,0,0)),'FreeForm Tools 3D: alinear vertical'); self.msg.assert_not_called()
    def test_cancel(self):
        self.qt.QInputDialog.getItem.side_effect=None; self.qt.QInputDialog.getItem.return_value=('',False)
        self.cls(True).Activated(); self.edit.commit.assert_not_called(); self.msg.assert_not_called()
    def test_perspective(self):
        self.view.getCameraType.return_value='Perspective'; self.cls(True).Activated(); self.edit.commit.assert_not_called(); self.msg.assert_called_once()
    def test_invalid_selection(self):
        self.common.selected_move_nodes.return_value=(self.o,(1,)); self.cls(True).Activated(); self.edit.commit.assert_not_called(); self.msg.assert_called_once()
    def test_fixed_node(self):
        self.qt.QInputDialog.getItem.side_effect=lambda *args:(args[3][2],True)
        self.cls(True).Activated(); self.edit.commit.assert_called_once_with(align_nodes(P,[1,2],(0,1,0),'last'),'FreeForm Tools 3D: alinear horizontal')

class TransformAccess(unittest.TestCase):
    def test_three_modes(self):
        import os
        gui=Mock(); gui.Control.activeDialog.return_value=False; gui.Selection.getSelectionEx.return_value=[]; panel=Mock(); obj=object()
        cls=load_class('freeform_tools_commands.py','MoveCommand',dict(os=os,ICONS=str(BASE/'Resources/icons'),Gui=gui,MovePanel=panel,selected_move_nodes=lambda:(obj,(1,2)),message=Mock(),report=Mock()))
        for mode,word in enumerate(('Mover','Girar','Escalar')):
            command=cls(mode); self.assertTrue(command.GetResources()['MenuText'].startswith(word)); self.assertTrue(Path(command.GetResources()['Pixmap']).is_file()); command.Activated(); panel.assert_called_with(obj,(1,2),mode)
