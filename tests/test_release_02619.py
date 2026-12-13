"""Compact task-panel help without changes to geometry or validation."""
import ast
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
ROOT=Path(__file__).resolve().parents[1]

class CompactHelp(unittest.TestCase):
    def test_shared_local_setup_uses_tooltip_not_layout_label(self):
        tree=ast.parse((ROOT/'freeform_tools_cap_panel.py').read_text())
        cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='LocalPanel')
        setup=next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=='setup')
        widgets=Mock();gui=Mock();env=dict(QtWidgets=widgets,Gui=gui,checked_shape=lambda o:o.Shape)
        exec(compile(ast.Module(body=ast.parse("from freeform_tools_i18n import text as _fftr, texts as _fflist, add_choices as _ffchoices, choice as _ffchoice").body+[setup],type_ignores=[]),'setup','exec'),env)
        p=SimpleNamespace();o=SimpleNamespace(Document=object(),Shape=object());note='Long help text. '*100
        result=env['setup'](p,o,'Face1','Example',note)
        p.form.setToolTip.assert_called_once_with(note);widgets.QLabel.assert_not_called();result.addWidget.assert_not_called()
        self.assertIs(p.source,o.Shape)
    def test_reconstruct_description_moved_to_guide(self):
        text=(ROOT/'GUIA_RAPIDA.md').read_text();self.assertIn('Reconstrucción y unificación de caras',text);self.assertIn('hasta 36 caras',text);self.assertIn('Simplificación matemática: selecciona de 1 a 12',text)
        tree=ast.parse((ROOT/'freeform_tools_reconstruct.py').read_text())
        call=next(n for n in ast.walk(tree) if isinstance(n,ast.Call) and getattr(n.func,'attr','')=='setup')
        self.assertLess(len(ast.literal_eval(call.args[3])),200)
    def test_active_version(self):
        self.assertIn('0.26.24',(ROOT/'freeform_tools_workbench.py').read_text());self.assertIn('0.26.24',(ROOT/'GUIA_RAPIDA.md').read_text().splitlines()[0])
