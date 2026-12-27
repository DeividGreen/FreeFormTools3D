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
    p.mode.setCurrentIndex(1);p.plane_type.setCurrentIndex(1)
    assert p.free_mode() and len(view.callbacks)==2 and not p.axis.isEnabled(),p.status.text()
    f=p.field();assert np.isclose(f.length,30,atol=.01)
    # Align to original end faces, then offset towards interior.
    for index,z in ((0,0),(1,50)):
        p.free.active.setCurrentIndex(index)
        j=next(j for j,(c,n) in enumerate(p.free.planar) if abs(c[2]-z)<1e-8)
        p.free.face.setCurrentIndex(j);p.free.align()
        p.free.offset.setValue(10);p.free.shift()
        assert abs(p.free.pose()[0][2]-(10 if index==0 else 40))<1e-6
    p.free.active.setCurrentIndex(0)
    # actual drag using projected cube
    kind,c,a,end=p.free.handles[0];px=view.getPointOnScreen(A.Vector(*end));e=Event(px);p.mouse(e)
    assert e.handled and p.free.drag,p.status.text()
    p.motion(Event((px[0],px[1]+20)));p.mouse(Event(px,up=True))
    assert abs(p.free.pose()[0][2]-12)<.15 and p.free.drag is None
    # ring rotation in XZ projection (axis Y)
    kind,c,a,points=next(h for h in p.free.handles[1:] if abs(h[2][1])>.9)
    q=np.asarray(points[0]);px=view.getPointOnScreen(A.Vector(*q));e=Event(px);p.mouse(e)
    assert e.handled and p.free.drag and p.free.drag[0]=='rotate',(p.free.drag,p.status.text())
    theta=math.radians(15);r=q-c;dest=c+r*math.cos(theta)+np.cross(a,r)*math.sin(theta)
    p.motion(Event(view.getPointOnScreen(A.Vector(*dest))));p.mouse(Event(px,up=True))
    assert abs(p.free.pose()[1][2])<.995,p.free.pose()
    p.free.active.setCurrentIndex(1);p.free.az.setValue(180);p.free.el.setValue(-75)
    poses=[c.copy() for c,n in p.free.ordered()]
    p.reverse.setChecked(True);assert np.allclose(p.field().base,poses[1])
    p.reverse.setChecked(False);p.plane_type.setCurrentIndex(0);assert len(view.callbacks)==4
    p.plane_type.setCurrentIndex(1);assert len(view.callbacks)==2 and np.allclose(p.field().base,poses[0])
    p.angle.setValue(25);assert p.hidden and p.region_preview is not None,p.status.text()
    p.check();assert p.cache and not errors,(p.status.text(),errors)
    result=p.cache[1];p.check();assert p.cache[1] is result
    assert p.accept() and doc.events==['open','commit'] and doc.out.Shape.isValid(),(errors,doc.events)
    assert not view.callbacks and view.root.getNumChildren()==0 and obj.Shape.exportBrepToString()==before
    obj.ViewObject.Visibility=True;p=BendPanel(obj);common.SESSION=p;gui.Control.showDialog(p);p.activate()
    p.mode.setCurrentIndex(1);p.plane_type.setCurrentIndex(1);p.angle.setValue(15)
    p.reject();assert not view.callbacks and view.root.getNumChildren()==0 and obj.ViewObject.Visibility
print('PASS independent plane alignment, offset, cube and ring drag, reverse, toggles, native check/cache, save, cancel',flush=True)
