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
app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
NS=types.SimpleNamespace
root=coin.SoSeparator();active=[];selection=[]
gui=types.ModuleType('FreeCADGui');gui.addCommand=lambda *a:None;gui.activeDocument=lambda:NS(activeView=lambda:NS(getSceneGraph=lambda:root))
gui.Control=NS(activeDialog=lambda:bool(active),showDialog=lambda p:active.append(p),closeDialog=lambda:active.clear())
gui.Selection=NS(getSelectionEx=lambda:selection[:],clearSelection=lambda:selection.clear())
sys.modules['FreeCADGui']=gui
from freeform_tools_inset import InsetCommand
from freeform_tools_cap_panel import ScaledInsetPanel
from freeform_tools_curved_local import CurvedInsetPanel
import freeform_tools_commands as common
V=A.Vector

doc=A.newDocument()
o=doc.addObject('Part::Ellipsoid','Truncated')
o.Radius1=2;o.Radius2=4;o.Radius3=4;o.Angle1=0;o.Angle2=90
doc.recompute()
s=o.Shape;before=s.exportBrepToString()
from freeform_tools_inset_planar import planar_face
for i,f in enumerate(s.Faces):
    try:planar_face(f)
    except ValueError:continue
    name='Face%d'%(i+1);break
else:raise AssertionError('No planar cap')
obj=NS(Name='Solid',Label='Solid',Document=object(),Shape=s,ViewObject=NS(Visibility=True))
selection.append(NS(Object=obj,SubElementNames=[name]))
errors=[]
with patch('freeform_tools_inset.message',side_effect=lambda e:errors.append(str(e))),patch('freeform_tools_cap_panel.message',side_effect=lambda e:errors.append(str(e))):
    InsetCommand().Activated();p=common.SESSION
    assert isinstance(p,ScaledInsetPanel),errors
    p.mode.setCurrentIndex(0);p.margin.setValue(.2)
    p.check();assert p.cache is not None,(errors,p.status.text())
    assert p.original_source.exportBrepToString()==before
    print('PASS native Qt recovered Inset',name,p.name,flush=True)
    p.reject();assert not root.getNumChildren() and common.SESSION is None and not active
    assert not errors,errors
A.closeDocument(doc.Name)
