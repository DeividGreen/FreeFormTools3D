"""Native mesh validation on synthetic closed meshes; real Qt/Coin panel with simulated host."""
import os,sys,types,time,math
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'tests'))
if os.path.isdir('/usr/lib/freecad-python3/lib'):sys.path.insert(0,'/usr/lib/freecad-python3/lib')
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
import FreeCAD as A,Part,Mesh,MeshPart,numpy as np
from test_mesh_bend_02954 import P,F
from freeform_tools_mesh_bend_core import deform_bend_mesh
from freeform_tools_mesh_cad import native_arrays,verified_native,signature
from freeform_tools_mesh_ffd import validate
from freeform_tools_mesh_axial import mesh_frame
from freeform_tools_bend_core import BendField
from freeform_tools_bend_region import ProtectedBendField
from freeform_tools_bend_free import FreePlaneField
box=Mesh.Mesh([tuple(P[i]) for i in F.ravel()])
def mesh(shape):return MeshPart.meshFromShape(Shape=shape,LinearDeflection=.15,AngularDeflection=.3,Relative=False)
if 'core' in sys.argv:
    tube=mesh(Part.makeCylinder(8,50).cut(Part.makeCylinder(5,50)))
    holed=mesh(Part.makeBox(20,15,50).cut(Part.makeCylinder(3,55,A.Vector(6,7,-1))))
    for name,m,mode,angle in [('box',box,'total',60),('tube',tube,'parallel',40),('holed',holed,'total',-45),('oblique',box,'free',35)]:
        start=time.monotonic();p,f=native_arrays(m)
        b,a,L=mesh_frame(p,2)
        field=(FreePlaneField([5,4,10],[.2,0,1],[5,4,40],[-.25,.1,-1],angle,[1,0,0]) if mode=='free' else
               ProtectedBendField(b,a,L,angle,[1,0,0],.22,.81) if mode=='parallel' else BendField(b,a,L,angle,[1,0,0]))
        q,g,i=deform_bend_mesh(p,f,field);r,n=verified_native(q,g,allow_exact=True)
        validate(*native_arrays(r))
        print('PASS',name,len(f),'->',len(g),i,n,'seconds',round(time.monotonic()-start,2),flush=True)
    # Successive bend, independent cuts on an already deformed mesh;
    # use physical centers and tangents from the first bend.
    p,f=native_arrays(box);b,a,L=mesh_frame(p,2)
    first=BendField(b,a,L,35,[1,0,0])
    q,g,_=deform_bend_mesh(p,f,first);m,_=verified_native(q,g,allow_exact=True)
    p,f=native_arrays(m)
    lo,hi=.183,.817
    c0=first(b+lo*L*a);c1=first(b+hi*L*a)
    n0=a*np.cos(first.k*lo*L)+first.direction*np.sin(first.k*lo*L)
    n1=-a*np.cos(first.k*hi*L)-first.direction*np.sin(first.k*hi*L)
    field=FreePlaneField(c0,n0,c1,n1,-30,[0,1,0])
    q,g,i=deform_bend_mesh(p,f,field);m,n=verified_native(q,g,allow_exact=True)
    validate(*native_arrays(m))
    print('PASS successive oblique',len(f),'->',len(g),i,n,flush=True)
    sys.exit(0)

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
from freeform_tools_bend import BendCommand
from freeform_tools_mesh_bend import MeshBendPanel
import freeform_tools_commands as common
class Event:
    def __init__(self,pos,up=False):self.pos=pos;self.up=up;self.handled=False
    def getEvent(self):return self
    def getPosition(self):return NS(getValue=lambda:self.pos)
    def getButton(self):return coin.SoMouseButtonEvent.BUTTON1
    def getState(self):return coin.SoButtonEvent.UP if self.up else coin.SoButtonEvent.DOWN
    def setHandled(self):self.handled=True
obj=NS(Name='Mesh',Label='Mesh',Mesh=box,PropertiesList=['Mesh'],Placement=A.Placement(A.Vector(30,40,50),A.Rotation()),ViewObject=NS(Visibility=True))
class Doc:
    def __init__(self):self.events=[];self.out=None
    def getObject(self,name):return obj if name==obj.Name else None
    def openTransaction(self,*a):self.events.append('open')
    def commitTransaction(self):self.events.append('commit')
    def abortTransaction(self):self.events.append('abort')
    def recompute(self):pass
    def addObject(self,typ,name):
        assert typ=='Mesh::Feature'
        self.out=NS(ViewObject=NS(Visibility=False),setEditorMode=lambda *a:None);self.out.addProperty=lambda *a:self.out
        return self.out
doc=Doc();obj.Document=doc;before=signature(obj);errors=[]
with patch.object(A,'ActiveDocument',doc),patch('freeform_tools_bend.message',side_effect=lambda e:errors.append(str(e))),patch('freeform_tools_mesh_bend.message',side_effect=lambda e:errors.append(str(e))):
    selection.append(NS(Object=obj,SubElementNames=[]));BendCommand().Activated();p=common.SESSION
    assert isinstance(p,MeshBendPanel) and active==[p] and len(view.callbacks)==2,errors
    assert p.source[0][:,2].min()==50
    # Angle and azimuth handles, numeric radius.
    kind,pos,c,n,factor=p.handles[0];pixel=view.getPointOnScreen(A.Vector(*pos))
    e=Event(pixel);p.mouse(e);assert e.handled and p.drag
    d=pos-c;target=c+np.array([np.linalg.norm(d)*.5,0,np.linalg.norm(d)*math.sqrt(.75)])
    e=Event(view.getPointOnScreen(A.Vector(*target)));p.motion(e);assert abs(p.angle.value()-60)<1
    p.mouse(Event(e.pos,up=True));p.radius.setValue(100);assert abs(p.angle.value()-math.degrees(.5))<1e-5
    view.xy=True;kind,pos,c,n,factor=p.handles[1];e=Event(view.getPointOnScreen(A.Vector(*pos)));p.mouse(e);assert e.handled
    d=pos-c;p.motion(Event(view.getPointOnScreen(A.Vector(*(c+np.array([0,np.linalg.norm(d),0])))))) ;p.mouse(Event(e.pos,up=True))
    assert abs(p.azimuth.value()-90)<1;p.azimuth.setValue(0);view.xy=False
    p.check();assert p.cache and not errors and p.hidden,errors
    p.mode.setCurrentIndex(1);p.angle.setValue(35);p.check();assert p.cache and not errors,errors
    p.plane_type.setCurrentIndex(1);p.free.active.setCurrentIndex(1);p.free.el.setValue(-75);p.free.az.setValue(180)
    p.check();assert p.cache and not errors,(p.status.text(),errors)
    result=p.cache[1];p.check();assert p.cache[1] is result
    assert signature(obj)==before
    assert p.accept() and doc.events==['open','commit'] and doc.out.Mesh.isSolid() and not obj.ViewObject.Visibility,(errors,doc.events)
    assert not view.callbacks and view.root.getNumChildren()==0 and signature(obj)==before
    obj.ViewObject.Visibility=True;p=MeshBendPanel(obj);common.SESSION=p;gui.Control.showDialog(p);p.activate();p.angle.setValue(30)
    p.reject();assert not view.callbacks and obj.ViewObject.Visibility and common.SESSION is None
    p=MeshBendPanel(obj);common.SESSION=p;gui.Control.showDialog(p);p.activate()
    assert p.accept() and obj.ViewObject.Visibility and doc.events==['open','commit']
print('PASS mesh dispatch, placed mesh, angle/azimuth/radius, three modes, cache, save, cancel, zero',flush=True)
