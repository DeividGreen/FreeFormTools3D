"""Native accelerator resources and dispatch of the existing editing panels."""
import ast
import os
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock, patch

BASE=Path(__file__).resolve().parents[1]

def load(file,name,env):
    p=BASE/file
    tree=ast.parse(p.read_text(encoding='utf-8'))
    cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name==name)
    helpers=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='choose_solid_panel'] if name=='SolidCommand' else []
    exec(compile(ast.Module(body=ast.parse("from freeform_tools_i18n import text as _fftr, texts as _fflist, add_choices as _ffchoices, choice as _ffchoice").body+helpers+[cls],type_ignores=[]),str(p),'exec'),env)
    return env[name]

class ShortcutTests(unittest.TestCase):
    def setUp(self):
        self.gui=Mock(); self.gui.Control.activeDialog.return_value=False
        self.panel=Mock(); self.msg=Mock(); self.report=Mock()
        self.common=NS(ICONS=str(BASE/'Resources/icons'),SESSION=None)
        self.env=dict(os=os,ICONS=self.common.ICONS,common=self.common,Gui=self.gui,
                      App=NS(ActiveDocument=object()),SESSION=None,MovePanel=Mock(return_value=self.panel),
                      selected_move_nodes=Mock(return_value=('wire',(1,2))),message=self.msg,report=self.report)
        self.move=load('freeform_tools_commands.py','MoveCommand',self.env)

    def test_native_accelerators_unique(self):
        keys=[self.move(i).GetResources()['Accel'] for i in range(3)]
        self.assertEqual(keys,['J, G','J, R','J, S'])
        for file,name,key in [('freeform_tools_solid.py','SolidCommand','M'),('freeform_tools_paint.py','PaintCommand','B'),('freeform_tools_solid_extrude.py','ExtrudeCommand','E'),('freeform_tools_subdivide.py','SubdivideCommand','L'),('freeform_tools_local_twist.py','LocalCommand','T'),('freeform_tools_solid_twist.py','TwistCommand','P'),('freeform_tools_tangent_gizmo.py','TangentGizmoCommand','C'),('freeform_tools_fillet.py','FilletCommand','F'),('freeform_tools_length.py','LengthCommand','A')]:
            resources=load(file,name,self.env.copy())().GetResources()
            self.assertEqual(resources['Accel'],'J, '+key)
            self.assertTrue(Path(resources['Pixmap']).is_file())
            keys.append(resources['Accel'])
        self.assertEqual(len(keys),len(set(keys)))

    def test_trajectory_dispatch(self):
        self.gui.Selection.getSelectionEx.return_value=[NS(Object=NS(Shape=NS(ShapeType='Wire')))]
        for mode in range(3):
            self.move(mode).Activated()
            self.env['MovePanel'].assert_called_with('wire',(1,2),mode)
        self.msg.assert_not_called()

    def test_solid_dispatch(self):
        self.gui.Selection.getSelectionEx.return_value=[NS(Object=NS(Shape=NS(ShapeType='Solid')))]
        factory=Mock()
        with patch.dict(sys.modules,{'freeform_tools_solid':NS(SolidCommand=factory)}):
            for mode in range(3):
                self.move(mode).Activated()
                factory.assert_called_with(mode)
                factory.return_value.Activated.assert_called()
        self.env['MovePanel'].assert_not_called()
        self.msg.assert_not_called()

    def test_active_dialog_guard(self):
        self.gui.Control.activeDialog.return_value=True
        self.move(1).Activated()
        self.env['MovePanel'].assert_not_called()
        self.gui.Selection.getSelectionEx.assert_not_called()
        self.msg.assert_called_once()

    def test_solid_panel_tab(self):
        env=self.env.copy(); env.update(selected=Mock(return_value=('solid',(1,2),[],[],[],[])),SolidPanel=Mock(return_value=self.panel))
        C=load('freeform_tools_solid.py','SolidCommand',env)
        self.gui.Selection.getSelectionEx.return_value=[NS(Object=object(),SubElementNames=['Face1'])]
        with patch.dict(sys.modules,{'freeform_tools_curved_object':NS(is_curved_family=lambda o:False)}):
            for mode in range(3):
                C(mode).Activated()
                self.panel.tabs.setCurrentIndex.assert_called_with(mode)
                self.gui.Control.showDialog.assert_called_with(self.panel)
        self.msg.assert_not_called()

    def test_curved_panel_tab(self):
        env=self.env.copy(); C=load('freeform_tools_solid.py','SolidCommand',env)
        obj=object(); self.gui.Selection.getSelectionEx.return_value=[NS(Object=obj,SubElementNames=['Face1'])]
        factory=Mock(return_value=self.panel)
        with patch.dict(sys.modules,{'freeform_tools_curved_object':NS(is_curved_family=lambda o:True),'freeform_tools_curved_edit':NS(CurvedPanel=factory)}):
            C(2).Activated()
        factory.assert_called_once_with(obj,['Face1'])
        self.panel.tabs.setCurrentIndex.assert_called_once_with(2)
        self.msg.assert_not_called()
