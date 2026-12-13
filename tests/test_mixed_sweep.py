"""Exercise the actual production section/build functions with API doubles."""
import ast
import unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock
from freeform_tools_sweep_math import mixed_topology, ordered_sections, ORIENTATIONS, TRANSITIONS

class MixedSweepTests(unittest.TestCase):
    def setUp(self):
        tree=ast.parse((Path(__file__).resolve().parents[1]/'freeform_tools_sweep_object.py').read_text())
        nodes=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ('sections','build')]
        self.path=NS(Document=object())
        self.p1=NS(Path=self.path,Document=self.path.Document,Reverse=False,d=0,count=1)
        self.p2=NS(Path=self.path,Document=self.path.Document,Reverse=False,d=100,count=4)
        self.shapes={0:NS(Edges=[object()]),100:NS(Edges=[object() for _ in range(4)])}
        self.result=NS(isNull=lambda:False,isValid=lambda:True,Faces=[object()],Solids=[object()],Volume=100.)
        self.pipe=Mock(return_value=self.result)
        self.env=dict(is_profile=lambda p:True, root_coordinates=lambda p:None, settings=lambda p:(p.Path,None,None,'Percent',p.d,p.Reverse), calculate=lambda *v:(self.shapes[v[4]],'placement',v[4],100,None,None), sample_path=lambda path,mode,d,rev:((d,0,0),None,d,100), ordered_path=lambda p:[(NS(Length=100),False)],ordered_sections=ordered_sections,mixed_topology=mixed_topology, make_spine=lambda path,reverse:'spine',Part=NS(Vertex=lambda x:x),vec=lambda x:x,build_pipe=self.pipe,ORIENTATIONS=ORIENTATIONS,TRANSITIONS=TRANSITIONS)
        exec(compile(ast.Module(body=nodes,type_ignores=[]),'sweep','exec'),self.env)
    def build(self):
        return self.env['build'](self.path,[self.p2,self.p1],True,ORIENTATIONS[0],TRANSITIONS[1])
    def test_mixed_profiles_pass_unchanged_to_kernel(self):
        result,records,total=self.build()
        self.assertIs(result,self.result); self.assertEqual(total,100)
        self.assertEqual([d for d,_ in records],[0,100]); self.assertIs(records[0][1][1],self.shapes[0]); self.assertIs(records[1][1][1],self.shapes[100]); self.assertIs(self.pipe.call_args.args[2],records)
    def test_mixed_invalid_shape_rejected(self):
        self.result.isValid=lambda:False
        with self.assertRaisesRegex(ValueError,'distinta topología'):self.build()
    def test_kernel_failure_diagnostic(self):
        self.pipe.side_effect=RuntimeError('test error')
        with self.assertRaisesRegex(ValueError,'Detalle del núcleo: test error'):self.build()
    def test_empty_section_rejected_before_kernel(self):
        self.shapes[0].Edges=[]
        with self.assertRaisesRegex(ValueError,'Contorno vacío'):self.build()
        self.pipe.assert_not_called()
    def test_single_section_not_mixed(self):
        self.assertFalse(mixed_topology([1]))
    def test_empty_counts(self):
        with self.assertRaises(ValueError):mixed_topology([])
