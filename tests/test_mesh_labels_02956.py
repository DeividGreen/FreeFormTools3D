"""Common label reader and coverage of all mesh label reads."""
import ast
import unittest
from pathlib import Path
from types import SimpleNamespace
from freeform_tools_object_label import source_label
from freeform_tools_mesh_bend_label import source_label as bend_label

ROOT=Path(__file__).resolve().parents[1]

class BrokenLabel:
    Name='ImportedMesh'
    @property
    def Label(self):
        raise RuntimeError('UTF8 conversion failure at PropertyString::getPyObject()')

class LabelTests(unittest.TestCase):
    def test_bad_import(self):
        messages=[]
        self.assertEqual(source_label(BrokenLabel(),messages.append),'ImportedMesh')
        self.assertEqual(len(messages),1)

    def test_good_unicode(self):
        label='Empuñadura — torsión 日本語'
        self.assertEqual(source_label(SimpleNamespace(Label=label,Name='Mesh')),label)

    def test_malformed_and_empty(self):
        for label in ('bad\udcff','',None,42):
            self.assertEqual(source_label(SimpleNamespace(Label=label,Name='Mesh')),'Mesh')
        self.assertEqual(source_label(SimpleNamespace(Label='bad\udcff',Name='bad\udcff')),'Mesh')
        self.assertEqual(source_label(SimpleNamespace()),'Mesh')

    def test_unrelated_error(self):
        class Obj:
            @property
            def Label(self):raise RuntimeError('unrelated document error')
        with self.assertRaises(RuntimeError):source_label(Obj())

    def test_bend_compatibility(self):
        self.assertIs(bend_label,source_label)

    def test_no_direct_mesh_label_reads(self):
        paths=list(ROOT.glob('freeform_tools_mesh_*.py'))+[ROOT/'freeform_tools_brep_panel.py']
        for path in paths:
            tree=ast.parse(path.read_text())
            self.assertFalse([n.lineno for n in ast.walk(tree) if isinstance(n,ast.Attribute) and n.attr=='Label' and isinstance(n.ctx,ast.Load)],path.name)
        tree=ast.parse((ROOT/'freeform_tools_cage.py').read_text())
        method=next(n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name=='accept_mesh')
        self.assertFalse([n.lineno for n in ast.walk(method) if isinstance(n,ast.Attribute) and n.attr=='Label' and isinstance(n.ctx,ast.Load)])

if __name__=='__main__':unittest.main()
