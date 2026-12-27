"""Offscreen Qt fields and actual CagePanel input handlers; stub Coin view."""
import os,sys,ast,types
from pathlib import Path
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root))
from PySide2 import QtWidgets
app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
from freeform_tools_math import transform_nodes
from freeform_tools_gizmo_math import AXES,scale_factor
class MovePanel:
    color=line=sphere=draw_move_gizmo=gizmo_size=getStandardButtons=lambda *a:None
    @staticmethod
    def write_field(w,v):
        old=w.blockSignals(True);w.setValue(v);w.blockSignals(old)
class CB:
    def getEvent(self):return types.SimpleNamespace(getPosition=lambda:types.SimpleNamespace(getValue=lambda:(0,0)))
    def setHandled(self):self.handled=True
ns=dict(MovePanel=MovePanel,AXES=AXES,scale_factor=scale_factor,axis_parameter=lambda *a:2.,radial=lambda *a:(0,1,0),signed_increment=lambda *a:40.,_fftr=lambda x:x,report=lambda x:None)
tree=ast.parse((root/'freeform_tools_cage.py').read_text())
node=next(x for x in tree.body if isinstance(x,ast.ClassDef) and x.name=='CagePanel')
exec(compile(ast.Module(body=[node],type_ignores=[]),'<actual cage panel>','exec'),ns)
for mesh in (False,True):
    p=ns['CagePanel'].__new__(ns['CagePanel']);p.mode=QtWidgets.QComboBox();p.mode.addItems(['move','rotate','scale'])
    p.fields=[QtWidgets.QDoubleSpinBox() for _ in range(3)]
    p.drag=p.stage=None;p.syncing_fields=p.loading=p.closed=False;p.box_start=None;p.mesh_mode=mesh
    p.status=QtWidgets.QLabel();p.redraw=lambda *a:None;p.ray=lambda *a:((0,0,0),(0,0,1))
    p.ids=[0,1];p.mode.currentIndexChanged.connect(p.mode_changed)
    for w in p.fields:w.setDecimals(4);w.valueChanged.connect(p.numeric)
    baseline=[(0.,0.,0.),(2.,0.,0.),(4.,4.,4.)]
    for mode in (0,1,2):
        p.controls=list(baseline);p.mode.setCurrentIndex(mode);p.mode_changed();p.start_stage()
        p.drag=dict(axis=2 if mode==1 else 0,mode=mode,origin=(0,0,0),start=0.,size=2.,total=0.,previous=(1,0,0))
        cb=CB();p.motion(cb);assert cb.handled,p.status.text()
        values=tuple(w.value() for w in p.fields)
        assert p.controls==transform_nodes(baseline,p.ids,**{('delta','angles','factors')[mode]:values})
        index=2 if mode==1 else 0;p.fields[index].setValue((5.,90.,3.)[mode])
        values=tuple(w.value() for w in p.fields)
        assert p.controls==transform_nodes(baseline,p.ids,**{('delta','angles','factors')[mode]:values})
        last=list(p.controls);p.end_stage()
        assert p.controls==last and tuple(w.value() for w in p.fields)==((1.,)*3 if mode==2 else (0.,)*3)
    print('PASS cage fields/drag:','mesh' if mesh else 'solid')
