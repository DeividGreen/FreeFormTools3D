import ast, unittest
from pathlib import Path
from types import SimpleNamespace
class Field:
    def setValue(self,n): self.value=n
    def setValues(self,start,count,points): self.value=list(points[:count])

class PreviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tree=ast.parse((Path(__file__).resolve().parents[1]/'freeform_tools_create.py').read_text())
        method=next(n for c in tree.body if isinstance(c,ast.ClassDef) and c.name=='CreatePanel' for n in c.body if isinstance(n,ast.FunctionDef) and n.name=='draw')
        ns={}; exec(compile(ast.Module(body=ast.parse("from freeform_tools_i18n import text as _fftr, texts as _fflist, add_choices as _ffchoices, choice as _ffchoice").body+[method],type_ignores=[]),'draw','exec'),ns); cls.draw=ns['draw']
    def test_points_use_numPoints(self):
        sw=SimpleNamespace(whichChild=Field()); coord=SimpleNamespace(point=Field()); shape=SimpleNamespace(numPoints=Field())
        self.draw((sw,coord,shape,'points'),[(0,0,0)])
        self.assertEqual(shape.numPoints.value,1); self.assertEqual(sw.whichChild.value,0)
    def test_lines_use_numVertices(self):
        sw=SimpleNamespace(whichChild=Field()); coord=SimpleNamespace(point=Field()); shape=SimpleNamespace(numVertices=Field())
        self.draw((sw,coord,shape,'line'),[(0,0,0),(1,0,0)])
        self.assertEqual(shape.numVertices.value,2)
    def test_empty_hides(self):
        sw=SimpleNamespace(whichChild=Field()); self.draw((sw,None,None,'points'),[]); self.assertEqual(sw.whichChild.value,-1)
