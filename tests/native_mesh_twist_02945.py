"""Native mesh validation and actual Qt/Coin panel with a simulated task host."""
import os,sys,types,time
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
root=coin.SoSeparator();active=[];selection=[]
gui.activeDocument=lambda:types.SimpleNamespace(activeView=lambda:types.SimpleNamespace(getSceneGraph=lambda:root))
gui.Control=types.SimpleNamespace(activeDialog=lambda:bool(active),showDialog=lambda p:active.append(p),closeDialog=lambda:active.clear())
gui.Selection=types.SimpleNamespace(getSelectionEx=lambda:selection[:],clearSelection=lambda:selection.clear(),addSelection=lambda o:selection.append(o))
sys.modules['FreeCADGui']=gui
from freeform_tools_mesh_axial import mesh_frame,deform_mesh
from freeform_tools_global_twist_core import GlobalTwistField
from freeform_tools_mesh_cad import verified_native,native_arrays,signature
from freeform_tools_mesh_twist import MeshTwistPanel
from freeform_tools_solid_twist import TwistCommand
from freeform_tools_mesh_ffd import validate
import freeform_tools_commands as common
from test_mesh_axial_02945 import P,F
for name,source,axis,angle in (
    ('12-triangle box',Mesh.Mesh([tuple(P[i]) for i in F.ravel()]),2,180),
    ('full-turn box',Mesh.Mesh([tuple(P[i]) for i in F.ravel()]),2,360),
    ('two-turn box',Mesh.Mesh([tuple(P[i]) for i in F.ravel()]),2,720),
    ('hollow tube',MeshPart.meshFromShape(Shape=Part.makeCylinder(8,25).cut(Part.makeCylinder(4,25)),LinearDeflection=.15,AngularDeflection=.3,Relative=False),2,90),
    ('eccentric hole',MeshPart.meshFromShape(Shape=Part.makeBox(20,15,28).cut(Part.makeCylinder(3,30,App.Vector(6,7,-1))),LinearDeflection=.15,AngularDeflection=.3,Relative=False),0,-45)):
    t=time.time();p,f=native_arrays(source);q,g,info=deform_mesh(p,f,GlobalTwistField(*mesh_frame(p,axis),angle))
    m,n=verified_native(q,g,allow_exact=True)
    assert m.isSolid() and not m.hasNonManifolds() and not m.countNonUniformOrientedFacets()
    stored,tri=native_arrays(m);validate(stored,tri)
    print('PASS',name,len(f),'->',len(g),info,'note',n,'seconds',time.time()-t,flush=True)
# Actual panel: source world placement, preview, validated result, cancellation and commit.
source=Mesh.Mesh([tuple(P[i]) for i in F.ravel()])
class BrokenLabel(types.SimpleNamespace):
    @property
    def Label(self):
        raise RuntimeError('UTF8 conversion failure at PropertyString::getPyObject()')
bad_label=os.environ.get('FFT3D_TEST_BAD_LABEL')=='1'
def source_object(**kw):
    if bad_label:return BrokenLabel(**kw)
    return types.SimpleNamespace(Label='Empuñadura — edición',**kw)
obj=source_object(Name='Mesh',Mesh=source,PropertiesList=['Mesh'],Placement=App.Placement(App.Vector(30,40,50),App.Rotation()),ViewObject=types.SimpleNamespace(Visibility=True))
class Doc:
    def __init__(self):self.out=None;self.events=[]
    def getObject(self,name):return obj if name==obj.Name else None
    def openTransaction(self,*a):self.events.append('open')
    def commitTransaction(self):self.events.append('commit')
    def abortTransaction(self):self.events.append('abort')
    def recompute(self):pass
    def addObject(self,typ,name):
        self.out=types.SimpleNamespace(ViewObject=types.SimpleNamespace(Visibility=False),addProperty=lambda *a:None,setEditorMode=lambda *a:None)
        return self.out
doc=Doc();obj.Document=doc;before=signature(obj);errors=[]
with patch.object(App,'ActiveDocument',doc),patch.object(common,'message',side_effect=lambda e:errors.append(str(e))),patch('freeform_tools_mesh_twist.message',side_effect=lambda e:errors.append(str(e))):
    selection.append(types.SimpleNamespace(Object=obj,SubElementNames=[]))
    TwistCommand().Activated();panel=common.SESSION
    assert isinstance(panel,MeshTwistPanel) and active==[panel]
    assert np.min(panel.points[:,2])==50.
    panel.angle.setValue(90);panel.timer.stop();panel.preview()
    assert not obj.ViewObject.Visibility and panel.hidden and root.getNumChildren()==1
    panel.check();assert panel.cache and panel.cache[1].isSolid() and not errors,errors
    panel.reverse.setChecked(True);assert panel.cache is None
    panel.reject();assert obj.ViewObject.Visibility and common.SESSION is None and not active and root.getNumChildren()==0
    assert signature(obj)==before and not doc.events
    panel=MeshTwistPanel(obj);common.SESSION=panel;gui.Control.showDialog(panel);panel.activate()
    panel.angle.setValue(-60);panel.check();assert panel.cache
    assert panel.accept() and doc.events==['open','commit'] and doc.out.Mesh.isSolid()
    assert doc.out.Label.startswith('Mesh — ' if bad_label else 'Empuñadura — edición — '),doc.out.Label
    assert not obj.ViewObject.Visibility and doc.out.ViewObject.Visibility and signature(obj)==before
    assert common.SESSION is None and not active and root.getNumChildren()==0
    # zero is no-op, no document change.
    obj.ViewObject.Visibility=True;panel=MeshTwistPanel(obj);common.SESSION=panel;gui.Control.showDialog(panel);panel.activate()
    assert panel.accept() and doc.events==['open','commit'] and obj.ViewObject.Visibility
print('PASS dispatch, placed mesh, preview, check, cancel, commit, identity',flush=True)
