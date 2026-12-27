"""Real Qt/Coin in a simulated task host; actual native BRep calculations."""
import os,sys,types,math
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
if os.path.isdir('/usr/lib/freecad-python3/lib'):sys.path.insert(0,'/usr/lib/freecad-python3/lib')
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
import FreeCAD as A,Part,numpy as np
try:import PySide
except ImportError:
    import PySide2
    sys.modules['PySide']=PySide2
from PySide import QtWidgets
from pivy import coin
app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
NS=types.SimpleNamespace
class View:
    def __init__(self):self.root=coin.SoSeparator();self.callbacks={};self.token=0;self.xy=False
    def getSceneGraph(self):return self.root
    def getPointOnScreen(self,p):return (round(400+10*p.x),round(300+10*(p.y if self.xy else p.z)))
    def projectPointToLine(self,x,y):
        u=(x-400)/10;v=(y-300)/10
        return (A.Vector(u,v,-100),A.Vector(u,v,100)) if self.xy else (A.Vector(u,-100,v),A.Vector(u,100,v))
    def addEventCallbackPivy(self,k,cb):self.token+=1;self.callbacks[self.token]=cb;return self.token
    def removeEventCallbackPivy(self,k,t):del self.callbacks[t]
view=View();active=[];selection=[]
gui=types.ModuleType('FreeCADGui');gui.addCommand=lambda *a:None;gui.activeDocument=lambda:NS(activeView=lambda:view)
gui.Control=NS(activeDialog=lambda:bool(active),showDialog=lambda p:active.append(p),closeDialog=lambda:active.clear())
gui.Selection=NS(getSelectionEx=lambda:selection[:],clearSelection=lambda:selection.clear(),addSelection=lambda o:selection.append(o))
sys.modules['FreeCADGui']=gui
from freeform_tools_bend import BendPanel,BendCommand
import freeform_tools_commands as common
class Event:
    def __init__(self,pos,up=False):self.pos=pos;self.up=up;self.handled=False
    def getEvent(self):return self
    def getPosition(self):return NS(getValue=lambda:self.pos)
    def getButton(self):return coin.SoMouseButtonEvent.BUTTON1
    def getState(self):return coin.SoButtonEvent.UP if self.up else coin.SoButtonEvent.DOWN
    def setHandled(self):self.handled=True
obj=NS(Name='Solid',Label='Solid',Shape=Part.makeBox(10,8,50),ViewObject=NS(Visibility=True,ShapeColor=(.7,.7,.7)))
class Doc:
    def __init__(self):self.events=[];self.out=None
    def getObject(self,name):return obj if name==obj.Name else None
    def openTransaction(self,*a):self.events.append('open')
    def commitTransaction(self):self.events.append('commit')
    def abortTransaction(self):self.events.append('abort')
    def recompute(self):pass
    def addObject(self,typ,name):
        self.out=NS(ViewObject=NS(Visibility=False),setEditorMode=lambda *a:None);self.out.addProperty=lambda *a:self.out
        return self.out
doc=Doc();obj.Document=doc;before=obj.Shape.exportBrepToString();errors=[]
with patch.object(A,'ActiveDocument',doc),patch('freeform_tools_bend.message',side_effect=lambda e:errors.append(str(e))):
    selection.append(NS(Object=obj,SubElementNames=[]));BendCommand().Activated();p=common.SESSION
    assert isinstance(p,BendPanel) and len(view.callbacks)==2
    p.mode.setCurrentIndex(1);assert len(view.callbacks)==4 and p.sections.layer is not None
    p.angle.setValue(60);assert p.hidden and p.region_preview is not None,p.status.text()
    assert abs(p.field().length-30)<1e-8
    assert abs(p.radius.value()-30/math.radians(60))<1e-5
    p.sections.units.setCurrentIndex(1)
    assert abs(p.sections.fields[0].value()-10)<1e-5
    p.sections.fields[0].setValue(12.5);assert abs(p.sections.values()[0]-25)<1e-5
    # Drag the actual start-plane handle projected into the simulated view.
    j,start,end,direction,L=p.sections.handles[0]
    pixel=view.getPointOnScreen(A.Vector(*end));e=Event(pixel);p.sections.mouse(e)
    assert e.handled and p.sections.drag,(p.sections.handles,p.status.text())
    moved=(pixel[0],pixel[1]+25);e=Event(moved);p.sections.motion(e)
    assert abs(p.sections.values()[0]-30)<.2,p.sections.values()
    p.sections.mouse(Event(moved,up=True));assert p.sections.drag is None
    p.sections.units.setCurrentIndex(0)
    p.reverse.setChecked(True);assert p.field().axis[2]==-1
    assert abs(p.field().base[2]-40)<.2
    assert np.allclose(p.field().levels()[1],[15.,40.],atol=.2)
    p.reverse.setChecked(False)
    p.mode.setCurrentIndex(0);assert len(view.callbacks)==2 and p.sections.layer is None
    assert abs(p.field().length-50)<1e-8
    p.mode.setCurrentIndex(1);assert len(view.callbacks)==4
    p.sections.fields[0].setValue(20);p.sections.fields[1].setValue(80)
    p.angle.setValue(45);p.check();assert p.cache and not errors,errors
    result=p.cache[1];p.check();assert p.cache[1] is result
    assert obj.Shape.exportBrepToString()==before
    assert p.accept() and doc.events==['open','commit'] and doc.out.Shape.isValid() and not obj.ViewObject.Visibility,(errors,doc.events)
    assert not view.callbacks and view.root.getNumChildren()==0 and obj.Shape.exportBrepToString()==before
    obj.ViewObject.Visibility=True;p=BendPanel(obj);common.SESSION=p;gui.Control.showDialog(p);p.activate()
    p.mode.setCurrentIndex(1);p.angle.setValue(35);assert not obj.ViewObject.Visibility
    p.reject();assert not view.callbacks and view.root.getNumChildren()==0 and obj.ViewObject.Visibility
    p=BendPanel(obj);common.SESSION=p;gui.Control.showDialog(p);p.activate()
    p.mode.setCurrentIndex(1);assert p.accept() and obj.ViewObject.Visibility and doc.events==['open','commit']
print('PASS protected mode, percentage/mm, axial drag, reverse, mode toggles, shaded preview, radius, native check/cache, save, cancel, zero',flush=True)
