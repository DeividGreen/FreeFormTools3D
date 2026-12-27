"""Offscreen Qt selection, switching and persistence key (updated for .58)."""
import os,sys,types
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
if os.path.isdir('/usr/lib/freecad-python3/lib'):sys.path.insert(0,'/usr/lib/freecad-python3/lib')
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
import FreeCAD as App,Part
from PySide2 import QtWidgets,QtCore
app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
gui=types.ModuleType('FreeCADGui');selected=[];errors=[]
gui.Selection=types.SimpleNamespace(clearSelection=selected.clear)
sys.modules['FreeCADGui']=gui
common=types.ModuleType('freeform_tools_commands');common.QtWidgets=QtWidgets;common.QtCore=QtCore;common.message=lambda e:errors.append(str(e));common.vec=lambda p:App.Vector(*p)
sys.modules['freeform_tools_commands']=common
from freeform_tools_cage_rigid_ui import ProtectionPanel
shape=Part.makeBox(8,10,30)
class Owner:
    obj=types.SimpleNamespace(Name='Solid');doc=types.SimpleNamespace(Name='Doc');drag=None
    box_select=QtWidgets.QCheckBox()
    changes=0;component='Face5'
    def restrictions_changed(self):self.changes+=1
o=Owner();o.view=types.SimpleNamespace(getObjectInfo=lambda p:dict(Document='Doc',Object='Solid',Component=o.component))
w=QtWidgets.QWidget();l=QtWidgets.QVBoxLayout(w)
p=ProtectionPanel(o,shape,l,(),None,False,())
assert p.moving
p.pick.setChecked(True);p.hit((1,1))
o.component='Face6';p.hit((1,1));assert p.pick.isChecked()
assert len(p.key()[2])==2,p.key()
o.component='Face1';p.hit((1,1));assert len(p.key()[2])==1,p.key()
p.hit((1,1),True);assert len(p.key()[2])==2
p.mode.setCurrentIndex(1);assert not p.moving
o.component='Face5';p.pick.setChecked(True);p.hit((1,1));assert p.key()[0]==('Face5',)
p.hit((1,1),True);assert not p.key()[0]
p.mode.setCurrentIndex(0);assert len(p.key()[2])==2
assert abs(p.width.maximum()-2*shape.BoundBox.DiagonalLength)<.00001
p.rigid.clear();assert not p.names
print('PASS automatic connectivity, direct picks/remove, mode switch, width, clear')
