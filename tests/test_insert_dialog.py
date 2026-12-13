"""Exercise the actual insertion command with a mocked FreeCAD/Qt boundary."""
import ast
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
from freeform_tools_math import insert_node

class InsertDialogTests(unittest.TestCase):
    def run_insert(self, percent, ok):
        tree = ast.parse((Path(__file__).resolve().parents[1] / 'freeform_tools_edit.py').read_text(encoding='utf-8'))
        cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'AddCommand')
        method = next(n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name == 'Activated')
        points = [(0,0,0), (10,0,0), (10,20,10)]
        edit = Mock(world=points)
        edit.node.side_effect = points.index
        # No topological vertices required for this test: test dialog and commit.
        edit.commit.return_value = SimpleNamespace(Shape=SimpleNamespace(Vertexes=[]))
        dialog = Mock(return_value=(percent,ok))
        gui = Mock()
        message, report = Mock(), Mock()
        ns = dict(selection=lambda: (edit,'Edge2',SimpleNamespace(Vertexes=[SimpleNamespace(Point=points[2]),SimpleNamespace(Point=points[1])])),
                  QtWidgets=SimpleNamespace(QInputDialog=SimpleNamespace(getDouble=dialog)), Gui=gui, App=Mock(),
                  tup=tuple, insert_node=insert_node, confirm=lambda *args: True, message=message, report=report)
        exec(compile(ast.Module(body=ast.parse("from freeform_tools_i18n import text as _fftr, texts as _fflist, add_choices as _ffchoices, choice as _ffchoice").body+[method], type_ignores=[]),'insert_command','exec'),ns)
        ns['Activated'](None)
        message.assert_not_called(); report.assert_not_called()
        self.assertEqual(dialog.call_args.args[2], 'Posición (%) desde el nodo 2 hacia el 3:')
        self.assertEqual(dialog.call_args.args[3:],(50.,.01,99.99,2))
        return edit
    def test_midpoint(self):
        self.run_insert(50.,True).commit.assert_called_once_with([(0,0,0),(10,0,0),(10,10,5),(10,20,10)],'FreeForm Tools 3D: insertar vértice')
    def test_quarter(self):
        self.run_insert(25.,True).commit.assert_called_once_with([(0,0,0),(10,0,0),(10,5,2.5),(10,20,10)],'FreeForm Tools 3D: insertar vértice')
    def test_cancel(self):
        self.run_insert(50.,False).commit.assert_not_called()
