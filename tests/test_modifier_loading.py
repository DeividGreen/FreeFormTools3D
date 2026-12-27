"""Exercise actual packaged module discovery with FreeCAD GUI dependencies stubbed."""
import ast, importlib, os, sys, tempfile, unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch

BASE=Path(__file__).resolve().parents[1]
NAME='freeform_tools_general_modifier'
FIELD='freeform_tools_modifier_field'

def loader(folder):
    p=BASE/'freeform_tools_local_twist.py'
    node=next(n for n in ast.parse(p.read_text(encoding='utf-8')).body if isinstance(n,ast.FunctionDef) and n.name=='general_modifier_panel')
    env=dict(os=os,sys=sys,importlib=importlib,__file__=str(folder/p.name))
    exec(compile(ast.Module(body=[node],type_ignores=[]),str(p),'exec'),env)
    return env['general_modifier_panel']

class Loading(unittest.TestCase):
    def test_real_panel_when_workbench_not_on_path(self):
        stubs={'FreeCAD':NS(), 'FreeCADGui':NS(), 'pivy':NS(coin=NS()),
               'freeform_tools_commands':NS(MovePanel=NS(color=None,line=None,sphere=None),QtWidgets=None,vec=None,tup=None,message=None,report=None),
               'freeform_tools_curved_object':NS(checked_shape=None),
               'freeform_tools_general_edit_object':NS(model=None,selection_on_refinement=None),
               'freeform_tools_inset_object':NS(save_result=None)}
        with patch.dict(sys.modules,stubs), patch.object(sys,'path',[p for p in sys.path if Path(p or '.').resolve()!=BASE]):
            sys.modules.pop(NAME,None);sys.modules.pop(FIELD,None)
            panel=loader(BASE)()
            self.assertEqual(panel.__name__,'GeneralModifierPanel')
            self.assertEqual(Path(sys.modules[NAME].__file__).resolve(),BASE/(NAME+'.py'))
            self.assertEqual(Path(sys.modules[FIELD].__file__).resolve(),BASE/(FIELD+'.py'))
            self.assertIs(loader(BASE)(),panel)
    def test_missing_file_reports_location(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(ImportError,'Instalación incompleta') as cm:loader(Path(d))()
            self.assertIn(str(Path(d).resolve()/(NAME+'.py')),str(cm.exception))
    def test_duplicate_module_reports_origin(self):
        with patch.dict(sys.modules,{NAME:NS(__file__='/old/freeform_tools_general_modifier.py')}):
            with self.assertRaisesRegex(ImportError,'otra versión') as cm:loader(BASE)()
            self.assertIn('/old/',str(cm.exception))
    def test_nested_import_error_preserved(self):
        with patch.dict(sys.modules),patch.object(sys,'path',list(sys.path)),patch.object(importlib,'import_module',side_effect=ModuleNotFoundError('dependency missing')):
            sys.modules.pop(NAME,None);sys.modules.pop(FIELD,None)
            with self.assertRaisesRegex(ImportError,'dependency missing') as cm:loader(BASE)()
            self.assertIsInstance(cm.exception.__cause__,ModuleNotFoundError)
