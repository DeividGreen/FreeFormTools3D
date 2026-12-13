"""Pure tests of transform composition; FreeCAD GUI integration is separate."""
import ast,unittest
from pathlib import Path
from types import SimpleNamespace as NS
import numpy as np

class Placement:
    def __init__(self,m):self.m=np.asarray(m,float)
    def multiply(self,p):return Placement(self.m@p.m)
    def inverse(self):return Placement(np.linalg.inv(self.m))

class Shape:
    def __init__(self,p):self.Placement=p;self.Solids=[self];self.ShapeType='Solid'
    def copy(self):
        s=Shape(self.Placement);s.ShapeType=self.ShapeType;return s
    def isNull(self):return False
    def isValid(self):return True

p=Path(__file__).resolve().parents[1]/'freeform_tools_standalone.py'
tree=ast.parse(p.read_text());node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='world_shape');env={};exec(compile(ast.Module(body=[node],type_ignores=[]),str(p),'exec'),env);world_shape=env['world_shape']

class Standalone(unittest.TestCase):
    def test_nested_rotation_translation(self):
        a=np.array([[0,-1,0,10],[1,0,0,20],[0,0,1,30],[0,0,0,1]])
        b=np.array([[1,0,0,5],[0,0,-1,6],[0,1,0,7],[0,0,0,1]])
        c=np.array([[1,0,0,2],[0,1,0,3],[0,0,1,4],[0,0,0,1]])
        s=Shape(Placement(b@c));o=NS(Shape=s,Placement=Placement(b),getGlobalPlacement=lambda:Placement(a@b),isDerivedFrom=lambda _:False)
        r=world_shape(o);np.testing.assert_allclose(r.Placement.m,a@b@c);np.testing.assert_allclose(s.Placement.m,b@c);self.assertIsNot(r,s)
    def test_root_copy(self):
        p=Placement(np.eye(4));o=NS(Shape=Shape(p),Placement=p,getGlobalPlacement=lambda:p,isDerivedFrom=lambda _:False)
        np.testing.assert_allclose(world_shape(o).Placement.m,p.m)
    def test_reject_link(self):
        p=Placement(np.eye(4));o=NS(Shape=Shape(p),Placement=p,getGlobalPlacement=lambda:p,isDerivedFrom=lambda _:True)
        with self.assertRaisesRegex(ValueError,'enlace'):world_shape(o)
    def test_reject_compound(self):
        p=Placement(np.eye(4));s=Shape(p);s.ShapeType='Compound';o=NS(Shape=s,Placement=p,getGlobalPlacement=lambda:p,isDerivedFrom=lambda _:False)
        with self.assertRaisesRegex(ValueError,'único sólido'):world_shape(o)
