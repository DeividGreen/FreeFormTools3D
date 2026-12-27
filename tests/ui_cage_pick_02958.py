"""Qt viewport input routing (mock viewport; no native navigation)."""
import sys,os,types
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from PySide2 import QtWidgets,QtCore,QtGui
sys.modules['PySide']=sys.modules['PySide2']
app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
common=types.ModuleType('freeform_tools_commands');common.QtWidgets=QtWidgets;common.report=lambda x:None
sys.modules['freeform_tools_commands']=common
paint=types.ModuleType('freeform_tools_paint_input');paint.is_viewport=lambda w:True;paint.physical_left=lambda:True
sys.modules['freeform_tools_paint_input']=paint
from freeform_tools_cage_input import BoxInput
calls=[]
pick=QtWidgets.QCheckBox();pick.setChecked(True);box=QtWidgets.QCheckBox()
p=types.SimpleNamespace(closed=False,box_select=box,restrictions=types.SimpleNamespace(pick=pick,hit=lambda pos,remove:calls.append((pos,remove))),view=types.SimpleNamespace(getCursorPos=lambda:(12,34)))
f=BoxInput(p);f.inside=lambda *a:True
for b in (QtCore.Qt.LeftButton,QtCore.Qt.RightButton):
    for k in (QtCore.QEvent.MouseButtonPress,QtCore.QEvent.MouseButtonRelease):
        ev=QtGui.QMouseEvent(k,QtCore.QPointF(12,34),b,b,QtCore.Qt.NoModifier);assert f.eventFilter(None,ev)
assert calls==[((12,34),False),((12,34),True)],calls
pick.setChecked(False)
assert not f.eventFilter(None,QtGui.QMouseEvent(QtCore.QEvent.MouseButtonPress,QtCore.QPointF(12,34),QtCore.Qt.LeftButton,QtCore.Qt.LeftButton,QtCore.Qt.NoModifier))
f.detach()
print('PASS left/right press and release consumed only in protection selection mode')
