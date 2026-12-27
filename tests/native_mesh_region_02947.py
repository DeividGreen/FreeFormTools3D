"""Native mesh cuts, rigid ends and protected-region panel."""
import os,sys,types,time,math
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'tests'))
if os.path.isdir('/usr/lib/freecad-python3/lib'):sys.path.insert(0,'/usr/lib/freecad-python3/lib')
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
import FreeCAD as App,Part,Mesh,MeshPart,numpy as np
try:import PySide
except ImportError:
    import PySide2
    sys.modules['PySide']=PySide2
from PySide import QtWidgets
from pivy import coin
app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
gui=types.ModuleType('FreeCADGui');commands={}
gui.addCommand=lambda k,v:commands.update({k:v})
class View:
    def __init__(self):self.root=coin.SoSeparator();self.callbacks={};self.token=0
    def getSceneGraph(self):return self.root
    def getPointOnScreen(self,p):return (round(400+10*p.x),round(300+10*p.z))
    def projectPointToLine(self,x,y):return App.Vector((x-400)/10,-100,(y-300)/10),App.Vector((x-400)/10,100,(y-300)/10)
    def getCameraOrientation(self):return App.Rotation()
    def getCamera(self):return 'test-camera'
    def getSize(self):return (900,900)
    def addEventCallbackPivy(self,k,cb):self.token+=1;self.callbacks[self.token]=cb;return self.token
    def removeEventCallbackPivy(self,k,t):del self.callbacks[t]
view=View();root=view.root;active=[];selection=[]
gui.activeDocument=lambda:types.SimpleNamespace(activeView=lambda:view)
gui.Control=types.SimpleNamespace(activeDialog=lambda:bool(active),showDialog=lambda p:active.append(p),closeDialog=lambda:active.clear())
gui.Selection=types.SimpleNamespace(getSelectionEx=lambda:selection[:],clearSelection=lambda:selection.clear(),addSelection=lambda o:selection.append(o))
sys.modules['FreeCADGui']=gui
from freeform_tools_mesh_axial import mesh_frame,deform_mesh
from freeform_tools_local_axis_core import LocalAxisField
from freeform_tools_mesh_cad import verified_native,native_arrays,signature
from freeform_tools_mesh_region import MeshRegionPanel
from freeform_tools_region import RegionCommand
from freeform_tools_mesh_ffd import validate
import freeform_tools_commands as common
from test_mesh_axial_02945 import P,F
from freeform_tools_commands import vec
box=Mesh.Mesh([tuple(P[i]) for i in F.ravel()])
tube=MeshPart.meshFromShape(Shape=Part.makeCylinder(8,25).cut(Part.makeCylinder(4,25)),LinearDeflection=.15,AngularDeflection=.3,Relative=False)
hole=MeshPart.meshFromShape(Shape=Part.makeBox(20,15,28).cut(Part.makeCylinder(3,30,App.Vector(6,7,-1))),LinearDeflection=.15,AngularDeflection=.3,Relative=False)
from freeform_tools_mesh_region_core import region_field,deform_region
for name,source,axis,angle,lo,hi,rev in (
    ('box cuts only',box,2,0,30,70,False),
    ('box protected 90',box,2,90,30,70,False),
    ('box protected 180',box,2,180,20,80,False),
    ('narrow band',box,2,60,45,55,False),
    ('tube cuts only',tube,2,0,15,85,True),
    ('tube reverse',tube,2,-30,15,85,True),
    ('tube reverse 45 (limit)',tube,2,-45,15,85,True),
    ('hole cuts only',hole,2,0,30,70,False),
    ('hole twist',hole,2,30,20,80,False)):
    t=time.time();p,f=native_arrays(source);field=region_field(p,axis,lo,hi,angle,rev)
    q,g,info=deform_region(p,f,field)
    try:m,n=verified_native(q,g,allow_exact=True)
    except ValueError as exc:
        if name!='tube reverse 45 (limit)' or 'Autointersecciones' not in str(exc):raise
        print('REJECTED (expected limit)',name,len(g),getattr(exc,'details',{}).get('exact_reason',''),flush=True)
        continue
    assert m.isSolid() and not m.hasNonManifolds() and not m.countNonUniformOrientedFacets()
    stored,tri=native_arrays(m);validate(stored,tri)
    for pct in (lo,hi):
        level=p[:,axis].min()+np.ptp(p[:,axis])*pct/100.
        z=stored[tri,axis]-level
        assert not np.any((z.min(axis=1)<-1e-5)&(z.max(axis=1)>1e-5)),name
    print('PASS',name,len(f),'->',len(g),info,'note',n,'seconds',time.time()-t,flush=True)
class Event:
    def __init__(self,pos,up=False):self.pos=pos;self.up=up
    def getEvent(self):return self
    def getPosition(self):return types.SimpleNamespace(getValue=lambda:self.pos)
    def getButton(self):return coin.SoMouseButtonEvent.BUTTON1
    def getState(self):return coin.SoButtonEvent.UP if self.up else coin.SoButtonEvent.DOWN
    def setHandled(self):self.handled=True
def drag(p,index,delta):
    i,start,end,axis,length=p.sections.handles[index]
    p.sections.mouse(Event(view.getPointOnScreen(vec(end))))
    assert p.sections.drag is not None
    dest=tuple(a+b*delta for a,b in zip(end,axis));m=Event(view.getPointOnScreen(vec(dest)))
    p.sections.motion(m);assert m.handled
    p.sections.mouse(Event(m.pos,up=True));assert p.sections.drag is None
class BrokenLabel(types.SimpleNamespace):
    @property
    def Label(self):
        raise RuntimeError('UTF8 conversion failure at PropertyString::getPyObject()')
bad_label=os.environ.get('FFT3D_TEST_BAD_LABEL')=='1'
def source_object(**kw):
    if bad_label:return BrokenLabel(**kw)
    return types.SimpleNamespace(Label='Empuñadura — edición',**kw)
obj=source_object(Name='Mesh',Mesh=box,PropertiesList=['Mesh'],Placement=App.Placement(App.Vector(30,40,50),App.Rotation()),ViewObject=types.SimpleNamespace(Visibility=True))
class Doc:
    def __init__(self):self.out=None;self.events=[]
    def getObject(self,name):return obj if name==obj.Name else None
    def openTransaction(self,*a):self.events.append('open')
    def commitTransaction(self):self.events.append('commit')
    def abortTransaction(self):self.events.append('abort')
    def recompute(self):pass
    def addObject(self,typ,name):
        self.out=types.SimpleNamespace(Name=name,ViewObject=types.SimpleNamespace(Visibility=False),addProperty=lambda *a:None,setEditorMode=lambda *a:None)
        return self.out
doc=Doc();obj.Document=doc;before=signature(obj);errors=[]
with patch.object(App,'ActiveDocument',doc),patch.object(common,'message',side_effect=lambda e:errors.append(str(e))),patch('freeform_tools_mesh_twist.message',side_effect=lambda e:errors.append(str(e))):
    selection.append(types.SimpleNamespace(Object=obj,SubElementNames=[]))
    RegionCommand().Activated();panel=common.SESSION
    assert isinstance(panel,MeshRegionPanel) and active==[panel]
    c=panel.sections;assert len(c.handles)==2 and len(view.callbacks)==2
    c.units.setCurrentIndex(1);assert abs(c.fields[0].value()-7.5)<1e-8
    drag(panel,0,2.5);assert abs(c.values()[0]-40.)<1e-7
    drag(panel,1,2.5);assert abs(c.values()[1]-80.)<1e-7
    plane=c.handles[0][1]
    panel.reverse.setChecked(True);assert c.handles[0][1]==plane
    assert np.allclose(panel.field().axis,[0,0,-1])
    panel.axis.setCurrentIndex(0);assert abs(c.fields[0].value()-4.)<1e-7
    panel.axis.setCurrentIndex(2);panel.reverse.setChecked(False)
    panel.timer.stop();panel.preview()
    assert not obj.ViewObject.Visibility and panel.hidden and root.getNumChildren()==2
    panel.check();assert panel.cache and panel.cache[1].isSolid() and not errors,errors
    result=panel.cache;c.units.setCurrentIndex(0);assert panel.cache is result
    assert panel.cache[1].CountFacets>box.CountFacets
    panel.angle.setValue(60);panel.check();assert panel.cache and not errors,errors
    panel.reject();assert obj.ViewObject.Visibility and common.SESSION is None and not active and root.getNumChildren()==0 and not view.callbacks
    assert signature(obj)==before and not doc.events
    panel=MeshRegionPanel(obj);common.SESSION=panel;gui.Control.showDialog(panel);panel.activate()
    panel.check();assert panel.cache
    assert panel.accept() and doc.events==['open','commit'] and doc.out.Mesh.isSolid()
    assert doc.out.Label.startswith('Mesh — ' if bad_label else 'Empuñadura — edición — '),doc.out.Label
    assert doc.out.Name=='FFT3DMeshProtectedRegion' and doc.out.FFT3DMethod.startswith('Protected')
    assert doc.out.Mesh.CountFacets>box.CountFacets
    assert not obj.ViewObject.Visibility and doc.out.ViewObject.Visibility and signature(obj)==before
    assert common.SESSION is None and not active and root.getNumChildren()==0 and not view.callbacks
print('PASS dispatch, %/mm, both drags, reverse, axis, zero preview, cache, cancellation, cut-only commit',flush=True)
