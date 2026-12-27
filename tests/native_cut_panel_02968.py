"""Qt task panel and real CAD calculation with a simulated viewport."""
import sys,os,types
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
if os.path.isdir('/usr/lib/freecad-python3/lib'):sys.path.insert(0,'/usr/lib/freecad-python3/lib')
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
import FreeCAD as A,Part
try:import PySide
except ImportError:
    import PySide2;sys.modules['PySide']=PySide2
from PySide import QtWidgets
from pivy import coin
from unittest.mock import patch
NS=types.SimpleNamespace
app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
root=coin.SoSeparator();active=[];selection=[];selected=[];callbacks={};messages=[]
class View:
    camera='Perspective';shift=0.
    def getCameraType(self):return self.camera
    def setCameraType(self,v):self.camera=v
    def getSceneGraph(self):return root
    def getPoint(self,x,y):return A.Vector(x/10+self.shift,y/10,10)
    def addEventCallbackPivy(self,k,cb):
        token=len(callbacks)+1;callbacks[token]=cb;return token
    def removeEventCallbackPivy(self,k,t):del callbacks[t]
    def redraw(self):pass
view=View()
gui=types.ModuleType('FreeCADGui');gui.addCommand=lambda *a:None;gui.activeDocument=lambda:NS(activeView=lambda:view)
gui.Control=NS(activeDialog=lambda:bool(active),showDialog=lambda p:active.append(p),closeDialog=lambda:active.clear())
gui.Selection=NS(getSelectionEx=lambda:selection[:],clearSelection=lambda:selection.clear(),addSelection=lambda o:selected.append(o))
sys.modules['FreeCADGui']=gui
import freeform_tools_cut as cut
import freeform_tools_commands as common
class Doc:
    def getObject(self,n):return obj
    def openTransaction(self,n):self.tx=True
    def commitTransaction(self):assert self.tx;self.tx=False
    def abortTransaction(self):self.tx=False
    def recompute(self):pass
doc=Doc();s=Part.makeBox(20,20,20);sig=s.exportBrepToString()
obj=NS(Name='Solid',Label='Solid',Document=doc,Shape=s,ViewObject=NS(Visibility=True))
save=[]
def save_result(doc,o,s,suffix):
    result=NS(Shape=s,Label=o.Label+suffix);save.append(result);o.ViewObject.Visibility=False;return result
with patch.object(cut,'App',NS(ActiveDocument=doc)),patch.object(cut,'message',side_effect=lambda e:messages.append(str(e))),patch.object(cut,'save_result',side_effect=save_result),patch.object(cut,'store_warnings'):
    for idx,points in [(0,[(30,40),(90,140)]),(1,[(100,100),(140,100)]),(2,[(20,20),(120,20),(120,50),(50,50),(50,120),(20,120)])]:
        selection.append(NS(Object=obj,SubElementNames=[]));cut.CutCommand().Activated()
        p=common.SESSION;assert isinstance(p,cut.CutPanel),messages
        assert view.camera=='Orthographic' and root.getNumChildren()==1 and len(callbacks)==2
        p.kind.setCurrentIndex(idx)
        assert not p.check_btn.isEnabled()
        if idx==2:
            for a in points:p.begin_gesture(a);p.end_gesture(a)
            assert p.close_btn.isEnabled();p.restore_native_selection()
        else:
            p.begin_gesture(points[0]);p.move_pointer(points[1]);p.end_gesture(points[1])
        assert p.complete and root.getNumChildren()==1
        p.operation.setCurrentIndex(2);p.check();assert p.cache and len(p.cache)==2,messages
        assert obj.Shape.exportBrepToString()==sig and obj.ViewObject.Visibility
        if idx==2:
            # accept creates two results inside one transaction
            assert p.accept();assert len(save)==2 and not obj.ViewObject.Visibility
        else:p.reject()
        assert common.SESSION is None and not active and not callbacks and root.getNumChildren()==0
        print('PASS Qt contour',idx,flush=True)
    obj.ViewObject.Visibility=True
    selection.append(NS(Object=obj,SubElementNames=[]));cut.CutCommand().Activated();p=common.SESSION
    p.begin_gesture((20,20));view.shift=2.
    try:p.end_gesture((60,60))
    except ValueError:pass
    else:raise AssertionError('Changed camera accepted')
    assert not p.complete and not p.check_btn.isEnabled()
    p.reject();assert not callbacks and not root.getNumChildren()
    assert obj.ViewObject.Visibility and obj.Shape.exportBrepToString()==sig
    assert not messages,messages
print('PASS frozen view and cleanup',flush=True)
