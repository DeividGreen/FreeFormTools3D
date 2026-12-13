import ast
import math
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
from freeform_tools_math import group_center, translate_nodes, check_new_point, transform_nodes

POINTS=[(0,0,0),(35,0,0),(65,30,0),(100,30,0)]
class Vector:
    def __init__(self,*p): self.x,self.y,self.z=p
    def __sub__(self,o): return Vector(*(a-b for a,b in zip(tup(self),tup(o))))
    @property
    def Length(self): return math.sqrt(sum(x*x for x in tup(self)))
def tup(v): return (v.x,v.y,v.z)
def vec(p): return Vector(*p)

def actual_function(name, namespace, cls=None):
    tree=ast.parse((Path(__file__).resolve().parents[1]/'freeform_tools_commands.py').read_text(encoding='utf-8'))
    body=tree.body if cls is None else next(n.body for n in tree.body if isinstance(n,ast.ClassDef) and n.name==cls)
    node=next(n for n in body if isinstance(n,ast.FunctionDef) and n.name==name)
    exec(compile(ast.Module(body=ast.parse("from freeform_tools_i18n import text as _fftr, texts as _fflist, add_choices as _ffchoices, choice as _ffchoice").body+[node],type_ignores=[]),'actual_command','exec'),namespace)
    return namespace[name]

class GroupMath(unittest.TestCase):
    def test_center(self): self.assertEqual(group_center(POINTS,[1,2]),(50,15,0))
    def test_center_single(self): self.assertEqual(group_center(POINTS,[1]),POINTS[1])
    def test_center_duplicate(self): self.assertEqual(group_center(POINTS,[2,1,1]),(50,15,0))
    def test_invalid_center(self):
        for ids in ([],[-1],[4]):
            with self.assertRaises(ValueError): group_center(POINTS,ids)
    def test_translate_two(self): self.assertEqual(translate_nodes(POINTS,[1,2],(0,0,25)),[(0,0,0),(35,0,25),(65,30,25),(100,30,0)])
    def test_nonadjacent(self): self.assertEqual(translate_nodes(POINTS,[0,3],(-5,7,9)),[(-5,7,9),POINTS[1],POINTS[2],(95,37,9)])
    def test_all(self): self.assertEqual(translate_nodes(POINTS,range(4),(0,0,10)),[(x,y,z+10) for x,y,z in POINTS])
    def test_single(self): self.assertEqual(translate_nodes(POINTS,[1],(1,2,3)),[POINTS[0],(36,2,3),*POINTS[2:]])
    def test_relative_distance(self):
        moved=translate_nodes(POINTS,[1,2],(7,-8,25))
        self.assertAlmostEqual(math.dist(moved[1],moved[2]),math.dist(POINTS[1],POINTS[2]))
    def test_no_mutation(self):
        p=list(POINTS); translate_nodes(p,[0,1],(1,2,3)); self.assertEqual(p,POINTS)
    def test_range(self):
        for delta in [(1e9,0,0),(float('nan'),0,0)]:
            with self.assertRaises(ValueError): translate_nodes(POINTS,[1],delta)
    def test_invalid_indices(self):
        for ids in ([],[-1],[4]):
            with self.assertRaises(ValueError): translate_nodes(POINTS,ids,(0,0,0))

class SelectionTests(unittest.TestCase):
    def setUp(self):
        # Topological names deliberately differ from the index in Points.
        lookup={'Vertex1':POINTS[2],'Vertex2':POINTS[0],'Vertex3':POINTS[3],'Vertex4':POINTS[1]}
        self.obj=SimpleNamespace(Points=list(map(vec,POINTS)),Placement=SimpleNamespace(multVec=lambda p:p),Shape=SimpleNamespace(getElement=lambda n:SimpleNamespace(Point=vec(lookup[n]))))
        self.gui=Mock(); self.select=actual_function('selected_move_nodes',dict(Gui=self.gui,supported_wire=Mock()))
    def sel(self,*names,obj=None): return SimpleNamespace(Object=self.obj if obj is None else obj,SubElementNames=names)
    def run_sel(self,*sels): self.gui.Selection.getSelectionEx.return_value=sels; return self.select()
    def test_two(self): self.assertEqual(self.run_sel(self.sel('Vertex1','Vertex4'))[1],(1,2))
    def test_split_records(self): self.assertEqual(self.run_sel(self.sel('Vertex1'),self.sel('Vertex4'))[1],(1,2))
    def test_duplicate(self): self.assertEqual(self.run_sel(self.sel('Vertex4','Vertex4','Vertex1'))[1],(1,2))
    def test_single(self): self.assertEqual(self.run_sel(self.sel('Vertex3'))[1],(3,))
    def test_mixed_selection(self):
        with self.assertRaises(ValueError): self.run_sel(self.sel('Vertex1','Edge1'))
    def test_whole_object(self):
        with self.assertRaises(ValueError): self.run_sel(self.sel())
    def test_multiple_objects(self):
        with self.assertRaises(ValueError): self.run_sel(self.sel('Vertex1'),self.sel('Vertex4',obj=object()))
    def test_empty(self):
        with self.assertRaises(ValueError): self.run_sel()
    def test_ambiguous(self):
        self.obj.Points.append(vec(POINTS[2]))
        with self.assertRaises(ValueError): self.run_sel(self.sel('Vertex1'))

class PanelTests(unittest.TestCase):
    def setUp(self):
        self.preview=actual_function('preview_points',dict(vec=vec,tup=tup,transform_nodes=transform_nodes),'MovePanel')
        self.panel=SimpleNamespace(world_coords=POINTS,indices=(1,2),origin=vec((50,15,0)),target=vec((50,15,25)),angles=(0.,0.,0.),factors=(1.,1.,1.),radius=0.,falloff="smooth")
    def test_preview_actual(self): self.assertEqual(list(map(tup,self.preview(self.panel))),[(0,0,0),(35,0,25),(65,30,25),(100,30,0)])
    def test_reset_preview(self): self.assertEqual(list(map(tup,self.preview(self.panel,self.panel.origin))),POINTS)
    def test_collision(self):
        p=translate_nodes(POINTS,[1],(-35,0,0)); checked=[]
        with self.assertRaises(ValueError):
            for point in p: check_new_point(checked,point); checked.append(point)
    def test_accept_and_rollback(self):
        # Actual accept method, with mock document, shape and placement boundaries.
        for valid in (True,False):
            with self.subTest(valid=valid):
                original=list(map(vec,POINTS)); doc=Mock(); placement=Mock()
                placement.multVec.side_effect=lambda p:p; placement.inverse.return_value=placement
                obj=SimpleNamespace(Name='Wire',Points=original,Placement=placement)
                obj.Shape=Mock(); obj.Shape.isNull.return_value=False; obj.Shape.isValid.return_value=valid
                obj.Shape.Edges=[None]*3; obj.Shape.Vertexes=[SimpleNamespace(Point=p) for p in self.preview(self.panel)]
                doc.getObject.return_value=obj; doc.abortTransaction.side_effect=lambda:setattr(obj,'Points',original)
                p=SimpleNamespace(**vars(self.panel),doc=doc,obj=obj,local=original,world=original,placement=placement,fields=[],relative_fields=[],angle_fields=[],scale_fields=[],radius_field=Mock(),cleanup=Mock())
                p.preview_points=lambda:self.preview(p)
                msg=Mock(); gui=Mock(); fn=actual_function('accept',dict(App=SimpleNamespace(ActiveDocument=doc),Gui=gui,supported_wire=Mock(),message=msg,check_new_point=check_new_point,tup=tup),'MovePanel')
                self.assertEqual(fn(p),valid)
                if valid:
                    doc.commitTransaction.assert_called_once(); self.assertEqual(list(map(tup,obj.Points)),list(map(tup,p.preview_points()))); p.cleanup.assert_called_once()
                else:
                    doc.abortTransaction.assert_called_once(); doc.commitTransaction.assert_not_called(); self.assertEqual(obj.Points,original); msg.assert_called_once()
