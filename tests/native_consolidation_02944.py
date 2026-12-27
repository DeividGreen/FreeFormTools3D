"""Actual imports/Qt controls with a simulated FreeCAD view and task host."""
import os,sys,types
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
if os.path.isdir('/usr/lib/freecad-python3/lib'):sys.path.insert(0,'/usr/lib/freecad-python3/lib')
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
import FreeCAD as App,Part,Mesh
try:import PySide
except ImportError:
    import PySide2
    sys.modules['PySide']=PySide2
from PySide import QtCore,QtWidgets
from pivy import coin
app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
gui=types.ModuleType('FreeCADGui')
registered={}
class Workbench:
    def appendToolbar(self,title,commands):self.toolbar=commands
    def appendMenu(self,title,commands):self.menu=commands
gui.Workbench=Workbench
gui.addCommand=lambda name,command:registered.update({name:command})
root=coin.SoSeparator()
gui.activeDocument=lambda:types.SimpleNamespace(activeView=lambda:types.SimpleNamespace(getSceneGraph=lambda:root))
gui.Selection=types.SimpleNamespace(clearSelection=lambda:None)
active=[]
gui.Control=types.SimpleNamespace(activeDialog=lambda:bool(active),showDialog=lambda p:active.append(p),closeDialog=lambda:active.clear())
sys.modules['FreeCADGui']=gui
from freeform_tools_workbench import FreeFormTools3DWorkbench
from freeform_tools_session import install
wb=FreeFormTools3DWorkbench();wb.Initialize()
retired={'FFT3D_CircularSections','FFT3D_HoleEdit','FFT3D_RepairMesh','FFT3D_InspectMesh'}
assert not retired.intersection(wb.menu+wb.toolbar+list(registered))
assert 'FFT3D_MeshToBRep' in wb.menu and 'FFT3D_MeshToBRep' in wb.toolbar
assert not set(wb.menu+wb.toolbar)-set(registered)-{'Separator'}
print('PASS workbench real registration, no retired commands',flush=True)
from freeform_tools_tube_dispatch import candidate,TYPE
for s in (Part.makeCylinder(4,12),Part.makeCylinder(4,12).cut(Part.makeCylinder(2,12))):
    assert not candidate([types.SimpleNamespace(Object=types.SimpleNamespace(Shape=s))])
assert candidate([types.SimpleNamespace(Object=types.SimpleNamespace(Proxy=types.SimpleNamespace(Type=TYPE)))])
print('PASS normal cylinders/tubes not intercepted, legacy proxy retained',flush=True)
from freeform_tools_brep_panel import ReconstructionPanel,DeveloperReconstructionPanel
from freeform_tools_mesh_inspect_panel import MeshInspectionPanel
from freeform_tools_mesh_cad import signature
import freeform_tools_commands as common
# use real native mesh, with document/view doubles as the headless FreeCAD
# build does not provide a desktop ViewObject.
mesh=Mesh.Mesh([[(0,0,0),(10,0,0),(0,10,0)]])
obj=types.SimpleNamespace(Name='Mesh',Label='Mesh',Mesh=mesh,PropertiesList=['Mesh'],Placement=App.Placement(),ViewObject=types.SimpleNamespace(Visibility=True))
doc=types.SimpleNamespace(getObject=lambda name:obj if name==obj.Name else None)
obj.Document=doc
before=signature(obj)
errors=[]
with patch.object(App,'ActiveDocument',doc),patch.object(common,'message',side_effect=lambda e:errors.append(str(e))):
    for Panel in (ReconstructionPanel,DeveloperReconstructionPanel):
        panel=Panel(obj);common.SESSION=panel;gui.Control.showDialog(panel)
        assert not panel.mesh_tools.isHidden() and panel.mesh_tools.isEnabled()
        button=panel.mesh_tools.findChild(QtWidgets.QPushButton)
        if Panel is ReconstructionPanel:
            panel.busy=True;button.click();app.processEvents()
            assert common.SESSION is panel and not panel.closed
            panel.busy=False
        button.click();app.processEvents()
        assert panel.closed and isinstance(common.SESSION,MeshInspectionPanel),errors
        new=common.SESSION
        assert new.report is not None and new.report.counts['open_edges']==3,errors
        assert signature(obj)==before and obj.ViewObject.Visibility
        new.reject()
        assert common.SESSION is None and not active and root.getNumChildren()==0
    assert not errors,errors
print('PASS repair immediately available in both reconstruction panels; native open-edge analysis and source preserved',flush=True)
