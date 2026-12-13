"""Exercise optional label drawing against strict simulated Pivy bindings."""
import importlib.util
import math
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch
from test_gizmo import function

BASE = Path(__file__).resolve().parents[1]


class Field:
    def __init__(self): self.value = None
    def setValue(self, *args): self.value = args[0] if len(args) == 1 else args


class Node:
    def __init__(self, kind='separator'):
        self.kind = kind
        self.children = []
        for name in ('style','model','size','translation','rgb','string','test','write'):
            setattr(self, name, Field())
    def addChild(self, node): self.children.append(node)
    def removeAllChildren(self): self.children.clear()


def factory(kind, **enums):
    def make(): return Node(kind)
    for key, value in enums.items(): setattr(make, key, value)
    return make


def binding():
    return SimpleNamespace(SoSeparator=factory('separator'), SoAnnotation=factory('annotation'),
        SoPickStyle=factory('pick',UNPICKABLE=1),SoLightModel=factory('light',BASE_COLOR=2),
        SoDrawStyle=factory('drawstyle',FILLED=3),SoFont=factory('font'),SoTranslation=factory('translation'),
        SoBaseColor=factory('color'),SoText2=factory('text'),SoDepthBuffer=factory('depth'))


def module(c):
    spec=importlib.util.spec_from_file_location('freeform_tools_vertex_labels',BASE/'freeform_tools_vertex_labels.py')
    m=importlib.util.module_from_spec(spec)
    with patch.dict(sys.modules, {'pivy':SimpleNamespace(coin=c)}): spec.loader.exec_module(m)
    return m


def point(x,y,z): return SimpleNamespace(x=x,y=y,z=z)


class LabelsTests(unittest.TestCase):
    def setUp(self):
        self.coin=binding(); self.m=module(self.coin); self.parent=Node()
        self.points=[point(1,2,3),point(4,5,6),point(7,8,9)]
    def test_labels_coordinates_numbers_colors(self):
        self.assertTrue(self.m.draw_labels(self.parent,self.points,[1]))
        group,=self.parent.children
        self.assertEqual(group.kind,'annotation')
        self.assertEqual([x.kind for x in group.children[:4]],['pick','light','drawstyle','font'])
        for i,sep in enumerate(group.children[4:]):
            tr,col,txt=sep.children
            self.assertEqual(txt.string.value,'  '+str(i+1))
            self.assertEqual(tr.translation.value,(self.points[i].x,self.points[i].y,self.points[i].z))
            self.assertEqual(col.rgb.value,(1.,.8,.2) if i==1 else (.3,1.,1.))
    def test_does_not_use_set1value(self):
        # Field has only setValue; old implementation cannot draw anything.
        self.assertTrue(self.m.draw_labels(self.parent,self.points))
    def test_annotation_fallback(self):
        del self.coin.SoAnnotation
        self.assertTrue(self.m.draw_labels(self.parent,self.points))
        group,=self.parent.children
        self.assertEqual(group.kind,'separator'); self.assertEqual(group.children[0].kind,'depth')
        self.assertFalse(group.children[0].test.value)
    def test_annotation_and_depth_unavailable(self):
        del self.coin.SoAnnotation; del self.coin.SoDepthBuffer
        self.assertTrue(self.m.draw_labels(self.parent,self.points))
        self.assertEqual(self.parent.children[0].children[-1].children[-1].string.value,'  3')
    def test_depth_write_binding_failure(self):
        del self.coin.SoAnnotation
        def depth():
            n=Node('depth'); n.write=None; return n
        self.coin.SoDepthBuffer=depth
        self.assertTrue(self.m.draw_labels(self.parent,self.points))
        self.assertNotIn('depth',[n.kind for n in self.parent.children[0].children])
    def test_partial_failure_does_not_touch_parent(self):
        original=Node('gizmo'); self.parent.addChild(original)
        self.points.append(SimpleNamespace(x=1,y=2))
        warning=Mock()
        with patch.dict(sys.modules,{'FreeCAD':SimpleNamespace(Console=SimpleNamespace(PrintWarning=warning))}):
            self.assertFalse(self.m.draw_labels(self.parent,self.points))
            self.assertFalse(self.m.draw_labels(self.parent,self.points))
        self.assertEqual(self.parent.children,[original]); warning.assert_called_once()
        self.assertTrue(self.m.draw_labels(self.parent,self.points[:3]))
    def test_bytes_fallback(self):
        class ByteField(Field):
            def setValue(self, value):
                if not isinstance(value,bytes): raise TypeError('bytes only')
                super().setValue(value)
        class Text:
            def __init__(self): self._string=ByteField()
            @property
            def string(self): return self._string
            @string.setter
            def string(self,value): self._string.setValue(value)
        self.coin.SoText2=Text
        self.assertTrue(self.m.draw_labels(self.parent,self.points))
        self.assertEqual(self.parent.children[0].children[-1].children[-1].string.value,b'  3')
    def test_label_count_over_nine(self):
        self.assertTrue(self.m.draw_labels(self.parent,[point(i,0,0) for i in range(12)]))
        self.assertEqual(self.parent.children[0].children[-1].children[-1].string.value,'  12')


class RedrawTests(unittest.TestCase):
    def move_panel(self,checked,fail):
        c=binding(); m=module(c); overlay=Node(); events=[]
        if fail: c.SoText2=Mock(side_effect=TypeError('unsupported text binding'))
        def gizmo(): events.append('gizmo'); overlay.addChild(Node('gizmo'))
        def labels(*args): events.append('labels'); return m.draw_labels(*args)
        panel=SimpleNamespace(closed=False,overlay=overlay,preview_points=lambda:[point(1,2,3)],draw_geometry=Mock(),
            number_check=SimpleNamespace(isChecked=lambda:checked),indices=[0],sphere=Mock(),scale=1,radius=0,
            tabs=SimpleNamespace(currentIndex=lambda:0),draw_move_gizmo=gizmo,update_delta=Mock(),snap_pick=SimpleNamespace(isChecked=lambda:False))
        redraw=function('freeform_tools_commands.py','redraw',{'coin':c},'MovePanel')
        with patch.dict(sys.modules,{'freeform_tools_vertex_labels':SimpleNamespace(draw_labels=labels)}): redraw(panel)
        panel.update_delta.assert_called_once()
        return overlay,events
    def test_move_redraw_labels_off(self):
        overlay,events=self.move_panel(False,False)
        self.assertEqual(events,['gizmo']); self.assertEqual(overlay.children[-1].kind,'gizmo')
    def test_move_redraw_labels_on(self):
        overlay,events=self.move_panel(True,False)
        self.assertEqual(events,['gizmo','labels']); self.assertEqual(overlay.children[-2].kind,'gizmo')
        self.assertEqual(overlay.children[-1].kind,'annotation')
    def test_move_redraw_label_failure_keeps_gizmo(self):
        overlay,events=self.move_panel(True,True)
        self.assertEqual(events,['gizmo','labels']); self.assertEqual(overlay.children[-1].kind,'gizmo')
    def test_tangent_redraw_hidden_handles_still_labels(self):
        c=binding(); m=module(c); overlay=Node()
        p=SimpleNamespace(closed=False,overlay=overlay,edge=SimpleNamespace(discretize=Mock(return_value=[])),line=Mock(),
                          interpolated=True,number_check=SimpleNamespace(isChecked=lambda:True),visible=SimpleNamespace(isChecked=lambda:False),points=[(1,2,3)],handles=Mock())
        redraw=function('freeform_tools_tangent_gizmo.py','redraw',{'coin':c,'vec':lambda v:point(*v)},'TangentPanel')
        with patch.dict(sys.modules,{'freeform_tools_vertex_labels':m}): redraw(p)
        p.handles.assert_not_called(); self.assertEqual(overlay.children[-1].kind,'annotation')
