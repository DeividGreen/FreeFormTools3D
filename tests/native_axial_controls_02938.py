"""Real Qt/Coin/FreeCAD panel integration with an orthographic view double."""
import os,sys,types,math
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
if os.path.isdir('/usr/lib/freecad-python3/lib'):sys.path.insert(0,'/usr/lib/freecad-python3/lib')
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
import FreeCAD as A,Part
try:import PySide
except ImportError:
    import PySide2
    sys.modules["PySide"]=PySide2
from PySide import QtWidgets
from pivy import coin
app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
class View:
    def __init__(self):self.root=coin.SoSeparator();self.callbacks={};self.token=0
    def getSceneGraph(self):return self.root
    def getPointOnScreen(self,p):return (round(400+10*p.x),round(300+10*p.z))
    def projectPointToLine(self,x,y):return A.Vector((x-400)/10,-100,(y-300)/10),A.Vector((x-400)/10,100,(y-300)/10)
    def getCameraOrientation(self):return A.Rotation()
    def getCamera(self):return 'test-camera'
    def getSize(self):return (900,900)
    def addEventCallbackPivy(self,k,cb):self.token+=1;self.callbacks[self.token]=cb;return self.token
    def removeEventCallbackPivy(self,k,t):del self.callbacks[t]
view=View()
gui=types.ModuleType('FreeCADGui');gui.addCommand=lambda *a:None;gui.activeDocument=lambda:types.SimpleNamespace(activeView=lambda:view);sys.modules['FreeCADGui']=gui
from freeform_tools_region import RegionPanel
from freeform_tools_region_object import RegionProxy
from freeform_tools_local_axis import LocalAxisPanel
from freeform_tools_commands import vec
class Event:
    def __init__(self,pos,button=True,up=False):self.pos=pos;self.up=up
    def getEvent(self):return self
    def getPosition(self):return types.SimpleNamespace(getValue=lambda:self.pos)
    def getButton(self):return coin.SoMouseButtonEvent.BUTTON1
    def getState(self):return coin.SoButtonEvent.UP if self.up else coin.SoButtonEvent.DOWN
    def setHandled(self):self.handled=True
def near(x,y):assert math.isclose(x,y,abs_tol=1e-7),(x,y)
def drag(p,index,delta):
    i,start,end,axis,length=p.sections.handles[index]
    pix=view.getPointOnScreen(vec(end));e=Event(pix);p.sections.mouse(e)
    assert p.sections.drag is not None
    dest=tuple(a+b*delta for a,b in zip(end,axis));m=Event(view.getPointOnScreen(vec(dest)))
    p.sections.motion(m);assert m.handled
    p.sections.mouse(Event(m.pos,up=True));assert p.sections.drag is None
doc=A.newDocument('AxialControlsTest')
o=doc.addObject('Part::Feature','Piece');o.Shape=Part.makeBox(20,30,100,A.Vector(-12,-4,40))
doc.recompute()
original=o.Shape.exportBrepToString()
for cls in (RegionPanel,LocalAxisPanel):
    p=cls(o,False) if cls is RegionPanel else cls(o)
    try:
        p.activate();c=p.sections
        assert p.axis.currentIndex()==2 and len(c.handles)==2 and len(view.callbacks)==2
        initial=c.values()
        c.units.setCurrentIndex(1);near(c.fields[0].value(),initial[0]);near(c.fields[1].value(),initial[1])
        c.fields[0].setValue(12.5);near(c.values()[0],12.5)
        c.units.setCurrentIndex(0);near(c.fields[0].value(),12.5)
        c.units.setCurrentIndex(1);near(c.values()[0],12.5)
        drag(p,0,10.);near(c.values()[0],22.5)
        drag(p,1,-5.);near(c.values()[1],initial[1]-5.)
        p.axis.setCurrentIndex(0);near(c.fields[0].value(),4.5)
        p.axis.setCurrentIndex(2);near(c.fields[0].value(),22.5)
        p.reverse.setChecked(True)
        near(c.handles[0][1][2],117.5 if cls is LocalAxisPanel else 62.5)
        drag(p,0,5.);near(c.values()[0],27.5)
        # Changing display units must not invalidate an identical CAD result.
        p.cache=('sentinel',);c.units.setCurrentIndex(0);assert p.cache==('sentinel',)
        c.fields[0].setValue(25.)
        assert p.cache is None
        if cls is RegionPanel:near(p.values()[1],25.)
        else:near(p.field().start,.25)
        # The two handles cannot pass through one another.
        drag(p,0,200.);assert c.values()[0]<c.values()[1]
        c.fields[0].setValue(25.);c.fields[1].setValue(75.);p.angle.setValue(20.)
        if cls is RegionPanel:
            from freeform_tools_region_object import build_region
            name='freeform_tools_region.build_region';fn=build_region
        else:
            from freeform_tools_local_axis_core import build_local_axis
            name='freeform_tools_local_axis.build_local_axis';fn=build_local_axis
        with patch(name,wraps=fn) as run:
            q=p.calculate();shape=q if cls is RegionPanel else q[0]
            assert shape.isValid() and len(shape.Solids)==1 and shape.isClosed()
            c.units.setCurrentIndex(1);p.calculate();assert run.call_count==1
        assert o.Shape.exportBrepToString()==original
        print('PASS',cls.__name__,'units, both drags, reverse, axis, clamp, cache, source',flush=True)
    finally:p.cleanup()
    assert not view.callbacks and view.root.getNumChildren()==0 and c.timer is None
# The older parametric result opens with the exact saved percentages.
r=doc.addObject('Part::FeaturePython','Region')
RegionProxy(r,o.Shape,2,12.345,67.89,0,True);r.Shape=o.Shape
p=RegionPanel(r,True)
try:
    assert p.sections.values()==(12.345,67.89)
    p.sections.units.setCurrentIndex(1);near(p.sections.fields[0].value(),12.345)
finally:p.cleanup()
A.closeDocument(doc.Name)
print('PASS old RegionProxy parameters',flush=True)
