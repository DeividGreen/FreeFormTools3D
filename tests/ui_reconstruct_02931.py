"""Offscreen Qt/Coin smoke test of the actual panel class, with a stub document
and view (no FreeCAD desktop session). Native geometry calculation is real.
"""
import os,sys,ast,types
from pathlib import Path
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
root=Path(__file__).resolve().parents[1]
# Use the actual CAD adapter bootstrap, without running its test fixtures.
fixture=(root/'tests/native_reconstruct_02930.py').read_text(encoding='utf-8')
exec(fixture[:fixture.index("print('FreeCAD'")].replace('root=Path(__file__).resolve().parents[1]', 'root=Path(__file__).resolve().parents[1]'))
from PySide2 import QtWidgets
from pivy import coin
from freeform_tools_reconstruct_auto import automatic, basic, selection, DEFAULT_TOLERANCE
from unittest.mock import patch
app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
source=grid(2,2)
obj=types.SimpleNamespace(Shape=source,Name='Test',Label='Test',ViewObject=types.SimpleNamespace(Visibility=True,DisplayMode='Flat Lines'))
doc=types.SimpleNamespace(getObject=lambda name:obj)
obj.Document=doc
events=[]
saved=[]
doc.openTransaction=lambda name:events.append('open')
doc.commitTransaction=lambda:events.append('commit')
doc.abortTransaction=lambda:events.append('abort')
doc.recompute=lambda:None
rootnode=coin.SoSeparator()
class View:
    def getSceneGraph(self):return rootnode
gui=types.SimpleNamespace(activeDocument=lambda:types.SimpleNamespace(activeView=lambda:View()),
                         Selection=types.SimpleNamespace(clearSelection=lambda:None),
                         Control=types.SimpleNamespace(closeDialog=lambda:None))
class MovePanel:
    @staticmethod
    def spin(a,b,value,suffix,decimals,step):
        q=QtWidgets.QDoubleSpinBox();q.setRange(a,b);q.setDecimals(decimals);q.setSingleStep(step);q.setSuffix(suffix);q.setValue(value);return q
class LocalPanel:
    def line(self,parent,pts,c,width):
        coords=coin.SoCoordinate3();coords.point.setValues(0,len(pts),[(p.x,p.y,p.z) for p in pts]);parent.addChild(coords)
    def cleanup(self):
        self.closed=True
        if self.overlay is not None:rootnode.removeChild(self.overlay);self.overlay=None
def save_result(doc,o,s,suffix):
    events.append('save')
    result=types.SimpleNamespace(Shape=s)
    saved.append(result)
    def addProperty(*args):return result
    result.addProperty=addProperty;result.setEditorMode=lambda *a:None
    o.ViewObject.Visibility=False
    return result
ns.update(QtWidgets=QtWidgets,coin=coin,LocalPanel=LocalPanel,MovePanel=MovePanel,
          Gui=gui,CAD=type(cad),_fftr=lambda x:x,root_coordinates=lambda o:None,
          automatic=automatic,basic=basic,selection=selection,DEFAULT_TOLERANCE=DEFAULT_TOLERANCE,
          save_result=save_result,message=lambda x:events.append(str(x)),report=lambda x:events.append(str(x)))
# Only the GUI state and transactions are stubbed; actual panel, kernel,
# Qt controls, scene preview geometry and tolerance invalidation run.
module=ast.parse((root/'freeform_tools_reconstruct.py').read_text(encoding='utf-8'))
defs=[x for x in module.body if isinstance(x,(ast.ClassDef,ast.FunctionDef)) and x.name in ('ReconstructPanel','checked_reconstruct_shape')]
exec(compile(ast.Module(body=defs,type_ignores=[]),'<actual panel>','exec'),ns)
Panel=ns['ReconstructPanel']
from freeform_tools_build import DEVELOPMENT
ns['DEVELOPMENT']=DEVELOPMENT
p=Panel(obj,names(plane(source,2,10.)))
assert len(p.form.findChildren(QtWidgets.QDoubleSpinBox))==1
assert not p.form.findChildren(QtWidgets.QComboBox)
assert p.tol.value()==.1 and p.tol.maximum()==5.
p.overlay=coin.SoSeparator();rootnode.addChild(p.overlay)
p.check()
assert p.cache and p.info['before']==16 and p.info['after']==13,p.status.text()
assert not obj.ViewObject.Visibility,'actual preview must hide original'
assert p.overlay.getNumChildren()>1
p.tol.setValue(.05)
assert p.cache is None and obj.ViewObject.Visibility
p.check();assert p.cache
# Warning must NOT save until acknowledged. Actual UI question call intercepted.
p.info['warnings']=['Error in Edge: BOPAlgo_InvalidCurveOnSurface']
with patch.object(App,'ActiveDocument',doc),patch.object(QtWidgets.QMessageBox,'question',return_value=QtWidgets.QMessageBox.No):
    assert not p.accept()
assert not events,events
with patch.object(App,'ActiveDocument',doc),patch.object(QtWidgets.QMessageBox,'question',return_value=QtWidgets.QMessageBox.Yes):
    assert p.accept(),events
assert events==['open','save','commit'],events
assert p.closed and not obj.ViewObject.Visibility
# Cancellation after a second preview restores initial visibility.
obj.ViewObject.Visibility=True
panel=Panel(obj,[]) # whole-solid from tree
assert len(panel.names)==16
panel.overlay=coin.SoSeparator();rootnode.addChild(panel.overlay)
panel.check()
assert panel.cache and panel.info['after']==6
panel.cleanup()
assert obj.ViewObject.Visibility
print('Qt/Coin smoke test: one tolerance, no mode selector, native preview, invalidation, BOP refusal/confirmation, whole-solid selection, cancellation PASS')

# Actual approximate result, with analytical loss displayed and persisted.
p=[V(0,0,0),V(6,0,0),V(6,5,0),V(0,5,0)]
t=[V(0,0,5),V(6,0,5),V(6,5,5.28),V(0,5,5)]
def poly(points):return Part.Face(Part.makePolygon(points+[points[0]]))
faces=[poly(p[::-1]),*[poly([p[i],p[(i+1)%4],t[(i+1)%4],t[i]]) for i in range(4)],poly([t[0],t[1],t[2]]),poly([t[0],t[2],t[3]])]
obj.Shape=sew(cad,faces,.001)
ids=[i for i,f in enumerate(obj.Shape.Faces) if f.normalAt(*f.Surface.parameter(f.CenterOfMass)).z>.8]
panel=Panel(obj,names(ids))
panel.overlay=coin.SoSeparator();rootnode.addChild(panel.overlay)
panel.tol.setValue(.5)
panel.check()
assert panel.cache and panel.info['analytic_replaced']=={'Plane':2},panel.status.text()
assert 'superficies analíticas' in panel.status.text(),panel.status.text()
assert 'Carta física recortada' in panel.detail.toPlainText()
with patch.object(App,'ActiveDocument',doc):
    assert panel.accept(),events
assert saved[-1].FFT3DAnalyticSurfacesReplaced==['Plane: 2']
print('Analytic-loss notice and result property PASS')
