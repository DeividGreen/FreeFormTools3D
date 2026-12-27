"""Numeric tangent editor with a temporary Coin3D preview, no model mutation until OK."""
from freeform_tools_i18n import text as _fftr, texts as _fflist, add_choices as _ffchoices, choice as _ffchoice
import FreeCADGui as Gui
from pivy import coin
from freeform_tools_commands import QtWidgets, vec, tup, MovePanel, report
from freeform_tools_edit import WireEdit
from freeform_tools_pole_tangent_math import endpoint_data, adjust_poles
from freeform_tools_spline_object import build_edge, linked_splines, TYPE
from freeform_tools_fillet_math import validate_rounds

DIRECTIONS=('Dirección actual','Vector XYZ','+X','−X','+Y','−Y','+Z','−Z')
AXES=((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1))

class PoleTangentDialog:
    def __init__(self,obj):
        self.obj=obj; self.edit=WireEdit(obj.ControlPolygon)
        self.points=[tup(p) for p in self.edit.world]; self.initial=endpoint_data(self.points)
        self.result=None; self.root=None; self.overlay=None; self.controls=[]
        self.dialog=QtWidgets.QDialog(Gui.getMainWindow()); self.dialog.setWindowTitle(_fftr('Control de tangencias 3D — B-spline por polos'))
        layout=QtWidgets.QVBoxLayout(self.dialog)
        self.dialog.setToolTip(_fftr('Direcciones globales XYZ en el sentido del recorrido de la curva. Se recolocan los polos adyacentes; los extremos permanecen fijos. No se crean restricciones permanentes.'))
        if len(self.points)==3:
            warning=QtWidgets.QLabel(_fftr('Tres polos: ambos extremos comparten el polo central. Cambiar una tangencia también puede cambiar la otra.')); warning.setWordWrap(True); layout.addWidget(warning)
        for title,(u,length) in zip(('Tangente inicial','Tangente final'),self.initial):
            group=QtWidgets.QGroupBox(_fftr(title)); group.setCheckable(True); group.setChecked(False)
            form=QtWidgets.QFormLayout(group); box=QtWidgets.QComboBox(); box.addItems(_fflist(list(DIRECTIONS))); form.addRow(_fftr('Dirección'),box)
            fields=[]
            for axis,v in zip('XYZ',u):
                f=QtWidgets.QDoubleSpinBox(); f.setDecimals(8); f.setRange(-1e8,1e8); f.setValue(v); f.setKeyboardTracking(False); fields.append(f); form.addRow(_fftr(axis),f)
            dist=QtWidgets.QDoubleSpinBox(); dist.setDecimals(6); dist.setRange(.000002,2e8); dist.setValue(length); dist.setSuffix(' mm'); dist.setKeyboardTracking(False); form.addRow(_fftr('Distancia entre polos'),dist)
            self.controls.append((group,box,fields,dist)); layout.addWidget(group)
            def sync(*args,box=box,fields=fields):
                for f in fields: f.setEnabled(box.currentIndex()==1)
                self.refresh()
            box.currentIndexChanged.connect(sync)
            for f in fields: f.setEnabled(False); f.valueChanged.connect(self.refresh)
            dist.valueChanged.connect(self.refresh); group.toggled.connect(self.refresh)
        self.preview=QtWidgets.QCheckBox(_fftr('Previsualizar curva y polos')); self.preview.setChecked(True); layout.addWidget(self.preview)
        self.status=QtWidgets.QLabel(''); self.status.setWordWrap(True); layout.addWidget(self.status)
        self.buttons=QtWidgets.QDialogButtonBox(QtWidgets.QDialogButtonBox.Ok|QtWidgets.QDialogButtonBox.Cancel); layout.addWidget(self.buttons)
        self.buttons.accepted.connect(self.accept); self.buttons.rejected.connect(self.dialog.reject); self.preview.toggled.connect(self.refresh)

    def setting(self,index):
        group,box,fields,dist=self.controls[index]
        if not group.isChecked(): return None
        original_u,original_d=self.initial[index]; mode=box.currentIndex()
        u=original_u if mode==0 else tuple(f.value() for f in fields) if mode==1 else AXES[mode-2]
        # Avoid rounding the unchanged length merely by enabling an endpoint.
        length=original_d if abs(dist.value()-original_d)<=.500001e-6 else dist.value()
        return u,length

    def clear_preview(self):
        if self.overlay is not None: self.overlay.removeAllChildren()

    def color(self,parent,c): MovePanel.color(self,parent,c)
    def line(self,pts,c,width): MovePanel.line(self,self.overlay,[vec(p) for p in pts],c,width)

    def draw(self,edge,points):
        self.clear_preview()
        if self.overlay is None or not self.preview.isChecked() or points==self.points: return
        pick=coin.SoPickStyle(); pick.style.setValue(coin.SoPickStyle.UNPICKABLE); self.overlay.addChild(pick)
        lighting=coin.SoLightModel(); lighting.model.setValue(coin.SoLightModel.BASE_COLOR); self.overlay.addChild(lighting)
        self.line([tup(p) for p in edge.discretize(Number=100)],(.25,.8,1.),4)
        self.line(points,(1.,.78,.13),2)
        self.line(points[:2],(.18,.85,.35),4); self.line(points[-2:],(.18,.85,.35),4)

    def refresh(self,*args):
        self.result=None
        try:
            points=adjust_poles(self.points,self.setting(0),self.setting(1))
            validate_rounds(self.edit.obj,points)
            # Validate all dependent curves with the actual CAD kernel.
            from freeform_tools_interpolation_object import validate_interpolated
            validate_interpolated(self.edit.obj,points)
            edge,_=build_edge([vec(p) for p in points],int(self.obj.Degree))
            for other in linked_splines(self.edit.obj):
                if other.Name!=self.obj.Name and getattr(other.Proxy,'Type',None)==TYPE:
                    build_edge([vec(p) for p in points],int(other.Degree))
            self.result=points
            data=endpoint_data(points)
            self.status.setText(_fftr('Resultado: inicial '+self.describe(data[0])+'\nFinal '+self.describe(data[1])))
            try: self.draw(edge,points)
            except Exception as e:
                self.clear_preview(); self.status.setText(_fftr(self.status.text()+'\nPrevisualización gráfica no disponible: '+str(e)))
        except Exception as e:
            self.clear_preview(); self.status.setText(_fftr(str(e)))
        self.buttons.button(QtWidgets.QDialogButtonBox.Ok).setEnabled(self.result is not None)

    @staticmethod
    def describe(data):
        u,d=data; return f'({u[0]:.6f}, {u[1]:.6f}, {u[2]:.6f}); {d:.6f} mm'

    def accept(self):
        for group,box,fields,dist in self.controls:
            for f in fields+[dist]: f.interpretText()
        self.refresh()
        if self.result is not None: self.dialog.accept()

    def run(self):
        try:
            try:
                self.root=Gui.activeDocument().activeView().getSceneGraph(); self.overlay=coin.SoSeparator(); self.root.addChild(self.overlay)
            except Exception as e: self.overlay=None; report(e)
            self.refresh()
            from freeform_tools_ui_help import compact_panel
            compact_panel(self)
            execute=getattr(self.dialog,'exec',None) or self.dialog.exec_
            return self.result if execute()==QtWidgets.QDialog.Accepted else None
        finally:
            if self.root is not None and self.overlay is not None:
                try: self.root.removeChild(self.overlay)
                except Exception as e: report(e)
            self.root=None; self.overlay=None
