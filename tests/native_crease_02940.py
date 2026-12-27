"""Native validation of fillet search plus Qt/Coin panel with a view double."""
import sys,os,types,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
if os.path.isdir('/usr/lib/freecad-python3/lib'):sys.path.insert(0,'/usr/lib/freecad-python3/lib')
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
import FreeCAD as A,Part
try:import PySide
except ImportError:
    import PySide2
    sys.modules['PySide']=PySide2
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
from freeform_tools_crease import CAD,CreasePanel
from freeform_tools_crease_limit import search_limit,search_extremes,search_face_limits
from freeform_tools_crease_core import blend
from freeform_tools_commands import vec
cad=CAD()
class Event:
    def __init__(self,pos,up=False):self.pos=pos;self.up=up
    def getEvent(self):return self
    def getPosition(self):return types.SimpleNamespace(getValue=lambda:self.pos)
    def getButton(self):return coin.SoMouseButtonEvent.BUTTON1
    def getState(self):return coin.SoButtonEvent.UP if self.up else coin.SoButtonEvent.DOWN
    def setHandled(self):self.handled=True
def drag(p,index,delta):
    i,start,end,axis=p.handles.handles[index]
    pix=view.getPointOnScreen(vec(end));e=Event(pix);p.handles.mouse(e)
    assert p.handles.drag is not None
    dest=tuple(a+b*delta for a,b in zip(end,axis));m=Event(view.getPointOnScreen(vec(dest)))
    p.handles.motion(m);assert m.handled
    p.handles.mouse(Event(m.pos,up=True));assert p.handles.drag is None
doc=A.newDocument('Crease39');o=doc.addObject('Part::Feature','Piece');o.Shape=Part.makeBox(20,10,10);doc.recompute()
s=o.Shape;before=s.exportBrepToString()
for names,a,b in ((['Edge1'],1.,None),(['Edge1','Edge2'],1.,None),(['Edge1'],1.,.5),(['Edge1'],40.,None),(['Face1'],1.,None)):
    result=search_limit(cad,s,names,a,5.,b,seconds=25)
    i=result['info'];assert i and i['radius']>0
    shape=result['shape'];assert shape.isValid() and len(shape.Solids)==1 and isinstance(cad.fillet_warnings(shape),list)
    q,j=blend(cad,s,names,i['radius'],5.,False,i['end_radius'])
    assert q.isValid() and isinstance(cad.fillet_warnings(q),list)
    print('MAX',names,i['radius'],i['end_radius'],'attempts',result['attempts'],'failed',result['failed_at'],flush=True)
    assert s.exportBrepToString()==before
r=search_limit(cad,s,['Edge1'],1.,5.,progress=lambda n:n<1)
assert r['stopped'] and r['info']['radius']==1.
print('PASS cancel preserves only tested result',flush=True)
cyl=Part.makeCylinder(5,20);idx=next(i for i,e in enumerate(cyl.Edges) if e.isClosed())
res=search_limit(cad,cyl,['Edge%d'%(idx+1)],1.,5.)
assert res['info'] and res['shape'].isValid() and isinstance(cad.fillet_warnings(res['shape']),list)
print('MAX circular edge',res['info']['radius'],flush=True)
for direction in (0,1):
    res=search_extremes(cad,s,['Edge1'],1.,5.,.5,minimum_end=direction,seconds=25)
    i=res['info'];assert i
    pair=(i['radius'],i['end_radius']);assert pair[direction]<pair[1-direction]
    q,j=blend(cad,s,['Edge1'],pair[0],5.,False,pair[1]);assert q.isValid() and isinstance(cad.fillet_warnings(q),list)
    print('EXTREMES',direction,pair,res['attempts'],flush=True)
# Unequal-radius faces on a rectangular prism. Verify each independently.
face_source=Part.makeBox(30,20,10)
faces=search_face_limits(cad,face_source,['Face1','Face5'],1.,5.,seconds=30)
assert len(faces)==2 and all(r is not None for _,r,_ in faces)
for name,r,_ in faces:
    q,j=blend(cad,face_source,[name],r);assert q.isValid() and isinstance(cad.fillet_warnings(q),list)
assert faces[0][1]!=faces[1][1]
print('FACE LIMITS',faces,flush=True)
limited=search_face_limits(cad,s,['Face1','Face3'],1.,5.,budget=1)
assert limited[1][2]=='pending'
p=CreasePanel(o,['Edge1'])
try:
    p.activate()
    assert p.form.toolTip()=='' and p.radius.toolTip()!=p.threshold.toolTip()
    assert p.end_radius.isHidden() and p.advanced_panel.isHidden()
    assert len(p.handles.handles)==1 and len(view.callbacks)==2
    # Headless kernel has no ViewObject: simulate its visibility only.
    oldobj=p.obj;vo=types.SimpleNamespace(Visibility=True);p.obj=types.SimpleNamespace(ViewObject=vo)
    try:
        p.live.run();assert p.live.layer.getNumChildren()>0 and not vo.Visibility and p.cache is None
        p.radius.setValue(100.);p.live.run();assert p.live.layer.getNumChildren()==0 and vo.Visibility
        p.radius.setValue(1.);p.live.run();assert not vo.Visibility
        p.live_preview.setChecked(False);assert vo.Visibility and p.live.layer.getNumChildren()==0
        p.live_preview.setChecked(True)
    finally:p.live.clear();p.obj=oldobj
    a=p.radius.value();drag(p,0,1.);assert abs(p.radius.value()-a-1.)<.2
    p.mode.setCurrentIndex(1);assert not p.end_radius.isHidden() and len(p.handles.handles)==2
    b=p.end_radius.value();drag(p,1,1.);assert abs(p.end_radius.value()-b-1.)<.2
    p.radius.setValue(1.);p.end_radius.setValue(.5);p.check();assert p.cache and p.cache[1].isValid()
    p.find_limit();assert p.limit and p.limit[1]['info']['radius']<p.limit[1]['info']['end_radius']
    p.use_limit();assert p.cache and p.cache[1].isValid()
    p.mode.setCurrentIndex(0);p.radius.setValue(1.);p.find_limit();assert p.limit is not None
    p.use_limit();assert p.cache and p.cache[1].isValid() and isinstance(cad.fillet_warnings(p.cache[1]),list)
    print('PASS native panel, both arrows, maximum, validated cache',flush=True)
finally:p.cleanup()
assert not view.callbacks and view.root.getNumChildren()==0 and p.handles.timer is None
assert o.Shape.exportBrepToString()==before
p=CreasePanel(o,['Face1','Face3'])
try:
    p.activate();assert not p.maximum_faces.isHidden()
    p.find_face_limits();assert 'Face1' in p.face_report.toPlainText() and 'Face3' in p.face_report.toPlainText()
finally:p.cleanup()
assert not view.callbacks and view.root.getNumChildren()==0
A.closeDocument(doc.Name)
