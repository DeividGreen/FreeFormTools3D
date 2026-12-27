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

from freeform_tools_uv_object import build_uv
from freeform_tools_organic_policy import solid_bop
doc=A.newDocument()
o=doc.addObject('Part::Ellipsoid','Ellipsoid')
o.Radius1=20;o.Radius2=13;o.Radius3=9;doc.recompute()
s,_=build_uv(o.Shape,[0],2,2)
sig=s.exportBrepToString()
obj=NS(Name='Solid',Label='Solid',Document=object(),Shape=s,ViewObject=NS(Visibility=True))
selection.append(NS(Object=obj,SubElementNames=['Face2']))
errors=[]
with patch('freeform_tools_inset.message',side_effect=lambda e:errors.append(str(e))),patch('freeform_tools_cap_panel.message',side_effect=lambda e:errors.append(str(e))):
    InsetCommand().Activated();p=common.SESSION
    assert isinstance(p,CurvedInsetPanel),errors
    assert p.mode.currentIndex()==2 and not p.uv_compatible
    assert not p.mode.model().item(0).isEnabled() and not p.mode.model().item(1).isEnabled()
    p.margin.setValue(1.)
    p.check();assert p.cache is not None,(errors,p.status.text())
    solid_bop(p.cache[1]);assert len(p.cache[1].Faces)==5
    assert s.exportBrepToString()==sig
    p.reject();assert not root.getNumChildren() and common.SESSION is None and not active
    assert not errors,errors
print('PASS native Qt polar Inset panel',flush=True)
A.closeDocument(doc.Name)
