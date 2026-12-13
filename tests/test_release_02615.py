import ast, unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock
from freeform_tools_snap import pick_screen,coincident_pair,coincidence_message,align_axis

ROOT=Path(__file__).resolve().parents[1]

class SnapMath(unittest.TestCase):
    def test_click_picks_nearest_not_lowest_number(self):
        refs=[(0,(10,10,0)),(5,(15,10,2))]
        self.assertEqual(pick_screen((15,10),refs,lambda q:q[:2])[1],5)
        self.assertIsNone(pick_screen((80,80),refs,lambda q:q[:2]))
    def test_click_ambiguity(self):
        with self.assertRaisesRegex(ValueError,'varios nodos'):
            pick_screen((10,10),[(0,(10,10,0)),(1,(10,10,30))],lambda q:q[:2])
    def test_collision_distinguished_from_axis_alignment(self):
        p=align_axis((0,0,0),(0,0,0),(0,2,3),1)
        self.assertEqual(p,(0,2,0));self.assertIsNone(coincident_pair([p,(0,2,3)]))
        self.assertEqual(coincident_pair([p,(0,2,0)]),(0,1));self.assertIn('1 y 2',coincidence_message((0,1)))
    def test_click_wires_reference_and_alignment(self):
        t=ast.parse((ROOT/'freeform_tools_commands.py').read_text());c=next(n for n in t.body if isinstance(n,ast.ClassDef) and n.name=='MovePanel');m=next(n for n in c.body if isinstance(n,ast.FunctionDef) and n.name=='choose_snap_reference');env={'vec':lambda q:q};exec(compile(ast.Module(body=ast.parse("from freeform_tools_i18n import text as _fftr, texts as _fflist, add_choices as _ffchoices, choice as _ffchoice").body+[m],type_ignores=[]),'pick','exec'),env)
        p=NS(snap_references=lambda:[(3,(10,15,0))],view=NS(getPointOnScreen=lambda q:q[:2]),snap_reference=Mock(),snap_pick=Mock(),align_vertex=Mock(),status=Mock());p.snap_reference.findData.return_value=2
        self.assertTrue(env['choose_snap_reference'](p,(10,15)));p.snap_reference.findData.assert_called_once_with(3);p.snap_reference.setCurrentIndex.assert_called_once_with(2);p.snap_pick.setChecked.assert_called_once_with(False);p.align_vertex.assert_called_once()
        p.align_vertex.reset_mock();self.assertFalse(env['choose_snap_reference'](p,(90,90)));p.align_vertex.assert_not_called()

E=NS(ApplicationDeactivate=0,MouseButtonRelease=1,MouseButtonPress=2,MouseButtonDblClick=3,MouseMove=4,KeyPress=5)
Q=NS(QObject=object,QEvent=E,Qt=NS(LeftButton=1,Key_Escape=27))
class QtCapture(unittest.TestCase):
    def setUp(self):
        self.app=Mock();self.doc=object();self.p=NS(doc=self.doc,closed=False,snap_pick=Mock(),view=NS(getCursorPos=lambda:(12,14)),choose_snap_reference=Mock())
        self.p.snap_pick.isChecked.return_value=True
        tree=ast.parse((ROOT/'freeform_tools_snap_input.py').read_text());env={'App':NS(ActiveDocument=self.doc),'QtCore':Q,'QtGui':NS(QCursor=NS(pos=lambda:None)),'is_viewport':lambda w:w=='view','report':Mock()};exec(compile(ast.Module(body=ast.parse("from freeform_tools_i18n import text as _fftr, texts as _fflist, add_choices as _ffchoices, choice as _ffchoice").body+[n for n in tree.body if isinstance(n,ast.ClassDef)],type_ignores=[]),'snap_input','exec'),env);self.guard=env['SnapInput'](self.p,self.app);self.app.widgetAt.return_value='view'
    def event(self,kind,button=1,key=0):
        return self.guard.eventFilter('view',NS(type=lambda:kind,button=lambda:button,key=lambda:key,buttons=lambda:1))
    def test_consumes_click_and_release(self):
        self.assertTrue(self.event(E.MouseButtonPress));self.p.choose_snap_reference.assert_called_once_with((12,14));self.p.snap_pick.isChecked.return_value=False;self.assertTrue(self.event(E.MouseButtonRelease));self.assertFalse(self.event(E.MouseButtonPress))
    def test_ignores_panel_click(self):
        self.app.widgetAt.return_value='panel';self.assertFalse(self.event(E.MouseButtonPress));self.p.choose_snap_reference.assert_not_called()
    def test_escape_and_cleanup(self):
        self.assertTrue(self.event(E.KeyPress,key=27));self.p.snap_pick.setChecked.assert_called_once_with(False);self.guard.detach();self.app.removeEventFilter.assert_called_once_with(self.guard);self.assertFalse(self.event(E.MouseButtonPress))
    def test_other_button_not_consumed(self):
        self.assertFalse(self.event(E.MouseButtonPress,button=2));self.p.choose_snap_reference.assert_not_called()
