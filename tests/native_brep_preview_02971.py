"""Offscreen Qt/Coin test, real FreeCAD geometry with simulated GUI host."""
import os,sys,types
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
if os.path.isdir('/usr/lib/freecad-python3/lib'):
    sys.path.insert(0,'/usr/lib/freecad-python3/lib')
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
import FreeCAD as A, Part, MeshPart
try:
    import PySide
except ImportError:
    import PySide2;sys.modules['PySide']=PySide2
from PySide import QtWidgets
from pivy import coin
NS=types.SimpleNamespace
app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
coin.SoDB.init()
root=coin.SoSeparator()
gui=types.ModuleType('FreeCADGui')
gui.addCommand=lambda *a:None
gui.activeDocument=lambda:NS(activeView=lambda:NS(getSceneGraph=lambda:root))
gui.Control=NS(closeDialog=lambda:None)
gui.Selection=NS(clearSelection=lambda:None,addSelection=lambda *a:None)
sys.modules['FreeCADGui']=gui
from freeform_tools_brep_panel import ReconstructionPanel
import freeform_tools_brep_panel as panel
from freeform_tools_mesh_cad import signature
from freeform_tools_brep_inventory import native_inventory
doc=A.newDocument()
obj=doc.addObject('Mesh::Feature','Source')
obj.Mesh=MeshPart.meshFromShape(Shape=Part.makeCylinder(8,20),LinearDeflection=.06,AngularDeflection=.18,Relative=False)
doc.recompute()
sig=signature(obj)
views={}
def view(o):
    return views.setdefault(o.Name,NS(Visibility=True))
with patch.object(panel,'_view',view):
    p=ReconstructionPanel(obj)
    p.recognize()
    assert p.analysis is not None,p.status.text()
    assert root.getNumChildren()==1 and not view(obj).Visibility
    assert p.analysis_inventory['types']['cylinder']['regions']>=1,p.analysis_inventory['types']
    assert signature(obj)==sig
    p.analysis_view.setCurrentIndex(p.analysis_view.count()-1)
    assert root.getNumChildren()==0 and view(obj).Visibility
    p.analysis_view.setCurrentIndex(0)
    assert root.getNumChildren()==1
    p.build()
    assert p.result is not None and p.result.status=='complete',p.status.text()
    assert not p.closed and not p.commit_button.isHidden()
    assert p.output_inventory['types']['cylinder']['faces']>=1,p.output_inventory
    assert len(doc.Objects)==1
    assert p.diagnostic.data['outcome']=='validated_candidate'
    p.commit_analyzed()
    assert p.closed and len(doc.Objects)==2 and root.getNumChildren()==0
    assert doc.Objects[-1].Shape.isValid()
    assert 'Superficies nativas' in doc.Objects[-1].FFT3DReport or 'Native surfaces' in doc.Objects[-1].FFT3DReport
    assert signature(obj)==sig
    assert p.diagnostic.data['outcome']=='complete'
    # Tolerance edits clear the overlay and candidate state.
    view(obj).Visibility=True
    p=ReconstructionPanel(obj);p.recognize()
    assert root.getNumChildren()==1
    p.custom.setChecked(True)
    assert p.analysis is None and root.getNumChildren()==0 and view(obj).Visibility
    p.reject()
    # Direct flow unchanged.
    p=ReconstructionPanel(obj);p.build()
    assert p.closed and len(doc.Objects)==3,p.status.text()
    assert signature(obj)==sig
    # Initial and meridian partitions are distinct, including an actual torus fit.
    tube=Part.makeCylinder(10,18).cut(Part.makeCylinder(4.8,18))
    edges=[e for e in tube.Edges if type(e.Curve).__name__=='Circle' and abs(e.Curve.Radius-10)<1e-6 and e.CenterOfMass.z>16]
    tube=tube.makeFillet(2,edges)
    rounded=doc.addObject('Mesh::Feature','Rounded')
    rounded.Mesh=MeshPart.meshFromShape(Shape=tube,LinearDeflection=.035,AngularDeflection=.22,Relative=False)
    doc.recompute()
    p=ReconstructionPanel(rounded);p.recognize()
    assert p.meridian is not None,p.status.text()
    assert p.analysis_inventory['types']['torus']['regions']==0
    assert p.meridian_inventory['types']['torus']['regions']>=1
    p.analysis_view.setCurrentIndex(1)
    assert root.getNumChildren()==1
    p.reject()
    assert root.getNumChildren()==0 and view(rounded).Visibility
    # New independent-axis fixture: the original partition is still visible.
    from test_brep_expanded_02970 import stadium
    import Mesh
    pts,faces=stadium()
    source=doc.addObject('Mesh::Feature','Capsule')
    source.Mesh=Mesh.Mesh([[A.Vector(*pts[j]) for j in row] for row in faces])
    doc.recompute()
    p=ReconstructionPanel(source);p.recognize()
    assert p.secondary is not None,p.status.text()
    assert len(p.analysis.pending)>0 and len(p.secondary.pending)==0
    idx=p.analysis_view.findData('secondary')
    assert idx>=0 and p.analysis_view.currentData()=='secondary'
    assert p.diagnostic.data['displayed_recognition']=='secondary'
    p.analysis_view.setCurrentIndex(idx)
    assert root.getNumChildren()==1
    assert 'secondary_preview' in p.diagnostic.data['recognition']
    p.reject()
    assert root.getNumChildren()==0 and view(source).Visibility
    # End-to-end adaptive candidate: the 0.29.70 test only verified geometry.
    from test_brep_expanded_02970 import lobed
    pts,faces=lobed()
    source=doc.addObject('Mesh::Feature','Lobed')
    source.Mesh=Mesh.Mesh([[A.Vector(*pts[j]) for j in row] for row in faces])
    doc.recompute()
    p=ReconstructionPanel(source)
    p.custom.setChecked(True);p.tol.setValue(.10)
    p.recognize()
    assert len(p.analysis.pending)>0
    p.build()
    assert p.result is not None and p.result.status=='complete',p.status.text()
    assert p.diagnostic.data['outcome']=='validated_candidate'
    assert p.analysis_view.currentData()=='refined'
    assert p.refined_inventory['types']['pending']['triangles']==0
    assert not p.commit_button.isHidden()
    p.commit_analyzed()
    assert p.closed and doc.Objects[-1].Shape.isValid() and len(doc.Objects[-1].Shape.Faces)==3
    # Deliberately break presentation: a validated shape must still commit.
    p=ReconstructionPanel(obj)
    with patch.object(panel,'summary',side_effect=KeyError('synthetic report failure')):
        p.build()
    assert p.closed and doc.Objects[-1].Shape.isValid()
    assert p.diagnostic.data['outcome']=='complete'
    assert any(e['kind']=='report_presentation_failed' for e in p.diagnostic.data['events'])
assert native_inventory(Part.makeTorus(10,2))['types']['torus']['faces']==1
A.closeDocument(doc.Name)
print('PASS: analysis, original view, reconstructed native inventory, explicit commit, invalidation and direct reconstruction.')
