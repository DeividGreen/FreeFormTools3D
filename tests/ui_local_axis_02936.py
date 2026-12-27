"""Offscreen panel test with real FreeCAD shape/Qt/Coin and stub GUI document."""
import os,sys,types
from pathlib import Path
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
if os.path.isdir('/usr/lib/freecad-python3/lib'):sys.path.insert(0,'/usr/lib/freecad-python3/lib')
import FreeCAD as App,Part
from PySide2 import QtWidgets
from pivy import coin
from unittest.mock import patch,Mock
from types import SimpleNamespace as NS
app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
root=coin.SoSeparator();gui=types.ModuleType('FreeCADGui');gui.activeDocument=lambda:NS(activeView=lambda:NS(getSceneGraph=lambda:root));gui.addCommand=lambda *a:None;gui.Control=NS(closeDialog=Mock());sys.modules['FreeCADGui']=gui
common=types.ModuleType('freeform_tools_commands')
class MovePanel:
    color=line=sphere=lambda *a:None
    @staticmethod
    def spin(a,b,v,s,d,step):
        w=QtWidgets.QDoubleSpinBox();w.setRange(a,b);w.setDecimals(d);w.setValue(v);return w
common.MovePanel=MovePanel;common.QtWidgets=QtWidgets;common.vec=lambda p:App.Vector(*p);common.tup=lambda v:(v.x,v.y,v.z);common.message=Mock();common.report=Mock();common.SESSION=None
sys.modules['freeform_tools_commands']=common
from freeform_tools_local_axis import LocalAxisPanel
s=Part.makeBox(10,8,25);obj=NS(Shape=s,Document=NS())
p=LocalAxisPanel(obj);common.SESSION=p;p.activate();assert root.getNumChildren()==1
assert p.axis.currentIndex()==2 and p.field().length==25
assert p.field().start==.2 and p.field().end==.8
p.mode.setCurrentIndex(1);assert p.field().peak
p.start.setValue(30);p.end.setValue(70);p.angle.setValue(50)
assert p.field().start==.3 and p.field().end==.7
assert 'pendiente' in p.status.text().lower(),p.status.text()
for i,L in enumerate((10,8,25)):
    p.axis.setCurrentIndex(i);assert abs(p.field().length-L)<1e-6
p.reverse.setChecked(True);assert p.field().axis[2]==-1
with patch('freeform_tools_local_axis.build_local_axis',return_value=(s.copy(),{'error':0.,'volume_error_percent':0.})) as calc:
    p.calculate();p.calculate();assert calc.call_count==1
    p.end.setValue(80);p.calculate();assert calc.call_count==2
    p.mode.setCurrentIndex(0);p.calculate();assert calc.call_count==3
    p.start.setValue(90)
    try:p.calculate()
    except ValueError:pass
    else:raise AssertionError('invalid range accepted')
p.reject();assert root.getNumChildren()==0 and common.SESSION is None
print('PASS local panel modes, range, axis, reverse, cache and cancellation')
