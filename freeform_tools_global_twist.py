"""Whole-object twist task panel, separate from the legacy prism/local panels."""
import numpy as np
import FreeCAD as App
import FreeCADGui as Gui
from pivy import coin
import freeform_tools_commands as common
from freeform_tools_commands import MovePanel, QtWidgets, vec, tup, message, report
from freeform_tools_i18n import text as tr, texts as trs
from freeform_tools_curved_object import checked_shape
from freeform_tools_geometry_kind import surface_planar
from freeform_tools_global_twist_core import GlobalTwistField, frame, build_global_twist
from freeform_tools_inset_object import save_result


class GlobalTwistPanel:
    line = MovePanel.line
    color = MovePanel.color
    sphere = MovePanel.sphere
    transaction_name = 'FreeForm Tools 3D: torsión total CAD'
    result_suffix = ' — Torsión total'

    def __init__(self, obj, face_name=None):
        self.obj = obj
        self.doc = obj.Document
        self.root = Gui.activeDocument().activeView().getSceneGraph()
        self.source = checked_shape(obj, organic=True)
        self.signature = self.source.exportBrepToString()
        self.closed = False
        self.overlay = None
        self.cache = None
        self.face_frame = None
        if face_name:
            face = self.source.getElement(face_name)
            if not surface_planar(face):
                raise ValueError('Selecciona el sólido completo o una cara plana para definir el eje de torsión.')
            u,v,s,t = face.ParameterRange
            normal = tup(face.normalAt((u+v)/2, (s+t)/2))
            self.face_frame = frame(self.source, normal, tup(face.CenterOfMass))
        self.frames = [frame(self.source, a) for a in np.eye(3)]
        self.samples = []
        # Sample only source edges; no preliminary reconstruction, no
        # nearest-node matching, and no document changes during preview.
        from freeform_tools_general_edit_object import CAD
        cad = CAD()
        for edge in self.source.Edges:
            self.samples.append(cad.edge_samples(edge, np.linspace(0,1,97)))
        self.form = QtWidgets.QWidget()
        self.form.setWindowTitle(tr('Torsión total CAD'))
        layout = QtWidgets.QVBoxLayout(self.form)
        controls = QtWidgets.QFormLayout()
        self.axis = QtWidgets.QComboBox()
        self.axis.addItems(trs(['X global','Y global','Z global']))
        if self.face_frame is not None:
            self.axis.addItem(tr('Normal de la cara'))
            self.axis.setCurrentIndex(3)
        else:
            self.axis.setCurrentIndex(2)
        controls.addRow(tr('Eje de torsión'), self.axis)
        self.angle = MovePanel.spin(-720,720,0,' °',3,5)
        controls.addRow(tr('Giro total'), self.angle)
        layout.addLayout(controls)
        self.reverse = QtWidgets.QCheckBox(tr('Invertir extremo fijo'))
        layout.addWidget(self.reverse)
        self.span = QtWidgets.QLabel()
        self.span.setWordWrap(True)
        layout.addWidget(self.span)
        reset = QtWidgets.QPushButton(tr('Restablecer giro a 0°'))
        reset.clicked.connect(lambda: self.angle.setValue(0))
        layout.addWidget(reset)
        self.status = QtWidgets.QLabel()
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        check = QtWidgets.QPushButton(tr('Calcular y validar CAD'))
        check.clicked.connect(self.check)
        layout.addWidget(check)
        self.axis.currentIndexChanged.connect(self.redraw)
        self.angle.valueChanged.connect(self.redraw)
        self.reverse.toggled.connect(self.redraw)

    def getStandardButtons(self):
        b = QtWidgets.QDialogButtonBox.Ok | QtWidgets.QDialogButtonBox.Cancel
        return int(getattr(b,'value',b))

    def activate(self):
        self.overlay = coin.SoSeparator()
        self.root.addChild(self.overlay)
        self.redraw()

    def field(self):
        i = self.axis.currentIndex()
        base,a,length = self.face_frame if i == 3 else self.frames[i]
        if self.reverse.isChecked():
            base,a = base + length*a, -a
        self.span.setText(tr('Longitud axial: %.4f mm.' % length))
        return GlobalTwistField(base,a,length,self.angle.value())

    def redraw(self,*args):
        self.cache = None
        if self.closed or self.overlay is None:
            return
        self.overlay.removeAllChildren()
        pick = coin.SoPickStyle()
        pick.style.setValue(coin.SoPickStyle.UNPICKABLE)
        self.overlay.addChild(pick)
        light = coin.SoLightModel()
        light.model.setValue(coin.SoLightModel.BASE_COLOR)
        self.overlay.addChild(light)
        try:
            f = self.field()
            for ps in self.samples:
                q = f(ps)
                self.line(self.overlay,[vec(tuple(p)) for p in q],(1.,.78,.13),1)
            lo,hi = f.base,f.base + f.axis*f.length
            self.line(self.overlay,[vec(tuple(lo)),vec(tuple(hi))],(.25,.8,1.),2)
            self.sphere(self.overlay,vec(tuple(lo)),max(f.length*.009,1e-4),(.25,.8,1.))
            self.status.setText(tr('Vista teórica · %d caras. Validación CAD pendiente.' % len(self.source.Faces)))
        except Exception as exc:
            self.status.setText(tr(str(exc)))

    def calculate(self):
        self.angle.interpretText()
        f = self.field()
        key = (tuple(f.base),tuple(f.axis),f.length,f.angle)
        if self.cache is None or self.cache[0] != key:
            s,info = build_global_twist(self.source,f)
            self.cache = key,s,info
        return self.cache[1:]

    def check(self,*args):
        try:
            s,info = self.calculate()
            if s is self.source:
                self.status.setText(tr('Sin cambios: no es necesario reconstruir.'))
                return
            status = tr('Sólido validado; %d caras; error muestreado %.6g mm.' % (len(s.Faces),info['error']))
            status += '\n'+tr('Variación de volumen CAD: %.4f %%.' % info['volume_error_percent'])
            if info.get('warnings'):
                status += '\n'+tr('Avisos: ')+'; '.join(info['warnings'])
            self.status.setText(status)
        except Exception as exc:
            self.status.setText(tr(str(exc)))
            message(exc)
            report(exc)

    def accept(self):
        try:
            o = self.doc.getObject(self.obj.Name)
            if (o is None or App.ActiveDocument != self.doc or
                checked_shape(o,organic=True).exportBrepToString() != self.signature):
                raise ValueError('El sólido original cambió durante la edición.')
            s,info = self.calculate()
            if s is not self.source:
                self.doc.openTransaction(self.transaction_name)
                try:
                    out = save_result(self.doc,o,s,self.result_suffix)
                    out.addProperty('App::PropertyBool','FFT3DUVEditable','FreeForm Tools 3D').FFT3DUVEditable = True
                    out.setEditorMode('FFT3DUVEditable',1)
                    for name,v in [('FFT3DSampledError',info['error']),
                                   ('FFT3DVolumeDeviationPercent',info['volume_error_percent']),
                                   ('FFT3DMaxTangentAngle',info.get('max_angle'))]:
                        if v is not None:
                            out.addProperty('App::PropertyFloat',name,'FreeForm Tools 3D')
                            setattr(out,name,v)
                            out.setEditorMode(name,1)
                    warnings = list(info.get('warnings',[]))
                    if info.get('continuity_warning'):
                        warnings.append(info['continuity_warning'])
                    if warnings:
                        from freeform_tools_organic_policy import store_warnings
                        store_warnings(out,warnings,merge=True)
                    self.doc.recompute()
                    self.doc.commitTransaction()
                except Exception:
                    self.doc.abortTransaction()
                    self.doc.recompute()
                    raise
                Gui.Selection.clearSelection()
                Gui.Selection.addSelection(out)
            self.cleanup()
            Gui.Control.closeDialog()
            return True
        except Exception as exc:
            message(exc)
            report(exc)
            return False

    def reject(self):
        self.cleanup()
        Gui.Control.closeDialog()
        return True

    def cleanup(self):
        self.closed = True
        if self.overlay is not None:
            try: self.root.removeChild(self.overlay)
            except Exception: pass
            self.overlay = None
        if common.SESSION is self:
            common.SESSION = None
