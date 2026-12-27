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
    assert isinstance(p,BendPanel) and active==[p] and len(view.callbacks)==2
    p.angle.setValue(60);assert p.hidden and not obj.ViewObject.Visibility,p.status.text()
    assert abs(p.radius.value()-50/math.radians(60))<1e-5
    p.radius.setValue(100);assert abs(p.angle.value()-math.degrees(.5))<1e-5
    p.reverse.setChecked(True);assert p.field().axis[2]==-1
    p.reverse.setChecked(False);p.angle.setValue(0)
    # Drag from zero chord toward +X; this is a genuine callback, view is simulated.
    kind,pos,c,n,factor=p.handles[0];pixel=view.getPointOnScreen(A.Vector(*pos))
    e=Event(pixel);p.mouse(e);assert e.handled and p.drag
    d=pos-c;target=c+np.array([np.linalg.norm(d)*.5,0,np.linalg.norm(d)*math.sqrt(.75)])
    e=Event(view.getPointOnScreen(A.Vector(*target)));p.motion(e);assert abs(p.angle.value()-60)<1,p.angle.value()
    p.mouse(Event(e.pos,up=True));assert p.drag is None
    view.xy=True
    kind,pos,c,n,factor=p.handles[1];e=Event(view.getPointOnScreen(A.Vector(*pos)));p.mouse(e);assert e.handled
    d=pos-c;target=c+np.array([0,np.linalg.norm(d),0]);p.motion(Event(view.getPointOnScreen(A.Vector(*target))))
    assert abs(p.azimuth.value()-90)<1,p.azimuth.value()
    p.mouse(Event(e.pos,up=True));p.azimuth.setValue(0);view.xy=False
    p.angle.setValue(45);p.check();assert p.cache and not errors,errors
    result=p.cache[1];p.check();assert p.cache[1] is result
    assert obj.Shape.exportBrepToString()==before
    p.reject();assert not view.callbacks and view.root.getNumChildren()==0 and obj.ViewObject.Visibility and common.SESSION is None and not doc.events
    p=BendPanel(obj);common.SESSION=p;gui.Control.showDialog(p);p.activate();p.angle.setValue(-30);p.check()
    assert p.accept() and doc.events==['open','commit'] and doc.out.Shape.isValid() and not obj.ViewObject.Visibility,(errors,doc.events)
    assert not view.callbacks and view.root.getNumChildren()==0 and obj.Shape.exportBrepToString()==before
    obj.ViewObject.Visibility=True;p=BendPanel(obj);common.SESSION=p;gui.Control.showDialog(p);p.activate()
    assert p.accept() and obj.ViewObject.Visibility and doc.events==['open','commit']
print('PASS dispatch, angle/radius, both drag callbacks, reverse, shaded preview, cache, cancel, save, zero',flush=True)
