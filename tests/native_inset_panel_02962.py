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
for s,curved in ((Part.makeBox(20,10,5),False),(Part.makeCylinder(10,20).cut(Part.makeCylinder(6,20)),False),(Part.makeCylinder(12,30,V(),V(0,0,1),90),True)):
    i=next(i for i,f in enumerate(s.Faces) if (type(f.Surface).__name__!='Plane')==curved)
    obj=NS(Name='Solid',Label='Solid',Document=object(),Shape=s,ViewObject=NS(Visibility=True))
    selection.append(NS(Object=obj,SubElementNames=['Face%d'%(i+1)]))
    errors=[]
    with patch('freeform_tools_inset.message',side_effect=lambda e:errors.append(str(e))),patch('freeform_tools_cap_panel.message',side_effect=lambda e:errors.append(str(e))):
        InsetCommand().Activated();p=common.SESSION
        assert isinstance(p,CurvedInsetPanel if curved else ScaledInsetPanel),errors
        for mode in ((0,1,2) if curved else (0,1)):
            p.mode.setCurrentIndex(mode)
            if mode in (0,2):p.margin.setValue(.5)
            else:p.scale.setValue(75)
            assert root.getNumChildren()==1
            p.check();assert p.cache is not None, (errors,p.status.text())
        p.reject();assert not root.getNumChildren() and common.SESSION is None and not active
        assert not errors,errors
    print('PASS native Qt Inset',type(p).__name__,flush=True)
