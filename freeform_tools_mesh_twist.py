"""Whole-mesh twist panel: same axis/angle convention as total CAD twist."""
from freeform_tools_object_label import source_label
import numpy as np
import FreeCAD as App
import FreeCADGui as Gui
from pivy import coin
import freeform_tools_commands as common
from freeform_tools_commands import MovePanel, QtCore, QtWidgets, vec, message, report
from freeform_tools_i18n import text as tr, texts as trs
from freeform_tools_mesh_cad import source_arrays, signature, verified_native, native_arrays
from freeform_tools_mesh_ffd import validate
from freeform_tools_mesh_axial import mesh_frame, auto_tolerance, deform_mesh
from freeform_tools_global_twist_core import GlobalTwistField


class MeshTwistPanel:
    line=MovePanel.line
    color=MovePanel.color
    sphere=MovePanel.sphere
    transaction_name='FreeForm Tools 3D: mesh twist'
    result_name='FFT3DMeshTwist'
    result_label='Torsión total'
    method='Total mesh twist 0.29.45'

    def __init__(self,obj):
        self.obj=obj;self.doc=obj.Document
        self.root=Gui.activeDocument().activeView().getSceneGraph()
        self.points,self.faces=source_arrays(obj,.05)
        # Reject malformed input, without silently repairing or reorienting it.
        self.volume=validate(self.points,self.faces)
        self.source_key=signature(obj)
        self.tolerance=auto_tolerance(self.points)
        self.visibility=bool(obj.ViewObject.Visibility)
        self.closed=False;self.busy=False;self.overlay=None;self.cache=None;self.hidden=False;self.source_note=None
        self.form=QtWidgets.QWidget();self.form.setWindowTitle(tr('Torsión total de malla'))
        layout=QtWidgets.QVBoxLayout(self.form)
        controls=QtWidgets.QFormLayout()
        self.axis=QtWidgets.QComboBox();self.axis.addItems(trs(['X global','Y global','Z global']));self.axis.setCurrentIndex(2)
        controls.addRow(tr('Eje de torsión'),self.axis)
        self.angle=MovePanel.spin(-720,720,0,' °',3,5)
        controls.addRow(tr('Giro total'),self.angle);layout.addLayout(controls)
        self.reverse=QtWidgets.QCheckBox(tr('Invertir extremo fijo'));layout.addWidget(self.reverse)
        self.span=QtWidgets.QLabel();self.span.setWordWrap(True);layout.addWidget(self.span)
        reset=QtWidgets.QPushButton(tr('Restablecer giro a 0°'));reset.clicked.connect(lambda:self.angle.setValue(0));layout.addWidget(reset)
        self.live=QtWidgets.QCheckBox(tr('Vista previa en directo'));self.live.setChecked(True);layout.addWidget(self.live)
        self.status=QtWidgets.QLabel();self.status.setWordWrap(True);layout.addWidget(self.status)
        self.check_button=QtWidgets.QPushButton(tr('Calcular y validar malla'));self.check_button.clicked.connect(self.check);layout.addWidget(self.check_button)
        self.timer=QtCore.QTimer(self.form);self.timer.setSingleShot(True);self.timer.setInterval(140);self.timer.timeout.connect(self.preview)
        for signal in (self.axis.currentIndexChanged,self.angle.valueChanged,self.reverse.toggled,self.live.toggled):
            signal.connect(self.redraw)

    def getStandardButtons(self):
        b=QtWidgets.QDialogButtonBox.Ok|QtWidgets.QDialogButtonBox.Cancel
        return int(getattr(b,'value',b))

    def activate(self):
        self.overlay=coin.SoSeparator();self.root.addChild(self.overlay);self.redraw()

    def field(self):
        base,axis,length=mesh_frame(self.points,self.axis.currentIndex(),self.reverse.isChecked())
        self.span.setText(tr('Longitud axial: %.4f mm.')%length)
        return GlobalTwistField(base,axis,length,self.angle.value())

    def operation_needed(self,field):
        return abs(field.angle)>=1e-12

    def deform(self,field,tolerance):
        return deform_mesh(self.points,self.faces,field,tolerance=tolerance)

    def key(self):
        return self.axis.currentIndex(),self.angle.value(),self.reverse.isChecked()

    def guard(self):
        if self.closed or App.ActiveDocument!=self.doc or self.doc.getObject(self.obj.Name)!=self.obj:
            raise ValueError('El documento original no está activo.')
        if signature(self.obj)!=self.source_key:
            raise ValueError('La geometría original cambió durante la edición.')

    def restore(self):
        if self.hidden:
            try:self.obj.ViewObject.Visibility=self.visibility
            except Exception:pass
            self.hidden=False

    def clear(self):
        if self.overlay is not None:self.overlay.removeAllChildren()
        self.restore()

    def axis_guide(self,field):
        self.overlay.removeAllChildren()
        pick=coin.SoPickStyle();pick.style.setValue(coin.SoPickStyle.UNPICKABLE);self.overlay.addChild(pick)
        sep=coin.SoSeparator();light=coin.SoLightModel();light.model.setValue(coin.SoLightModel.BASE_COLOR);sep.addChild(light)
        self.line(sep,[vec(field.base),vec(field.base+field.axis*field.length)],(.25,.8,1.),2)
        self.sphere(sep,vec(field.base),max(field.length*.009,1e-4),(.25,.8,1.));self.overlay.addChild(sep)

    def display(self,p,f,field):
        self.axis_guide(field)
        group=coin.SoSeparator();self.overlay.addChild(group)
        material=coin.SoMaterial();material.diffuseColor.setValue(.65,.77,.82);group.addChild(material)
        light=coin.SoLightModel();light.model.setValue(coin.SoLightModel.PHONG);group.addChild(light)
        hints=coin.SoShapeHints();hints.vertexOrdering.setValue(coin.SoShapeHints.COUNTERCLOCKWISE);hints.creaseAngle.setValue(.45);group.addChild(hints)
        coords=coin.SoCoordinate3();coords.point.setValues(0,len(p),list(map(tuple,p.tolist())));group.addChild(coords)
        face=coin.SoIndexedFaceSet();ix=np.column_stack((f,np.full(len(f),-1,dtype=np.int64))).ravel().tolist()
        face.coordIndex.setValues(0,len(ix),ix);group.addChild(face)
        self.obj.ViewObject.Visibility=False;self.hidden=True

    def redraw(self,*args):
        if self.closed or self.overlay is None:return
        self.timer.stop();self.cache=None
        try:
            field=self.field()
            if not self.live.isChecked() or not self.operation_needed(field):
                self.clear();self.axis_guide(field)
                self.status.setText(tr('Sin cambios: no es necesario reconstruir.') if not self.operation_needed(field) else tr('Vista previa desactivada. Calcula y valida la malla.'))
                return
            self.status.setText(tr('Actualizando vista previa de malla…'));self.timer.start()
        except Exception as exc:self.clear();self.status.setText(tr(str(exc)))

    def preview(self):
        if self.closed or not self.live.isChecked() or self.busy:return
        try:
            field=self.field()
            q,f,info=self.deform(field,self.tolerance*4.)
            self.display(q,f,field)
            self.status.setText(tr('Vista provisional: %d triángulos. Validación pendiente.')%len(f))
        except Exception as exc:
            self.clear()
            self.status.setText(tr('Vista previa no disponible: ')+tr(str(exc)))

    def calculate(self):
        self.timer.stop();self.angle.interpretText();self.timer.stop()
        self.guard()
        key=self.key()
        if self.cache is not None and self.cache[0]==key:return self.cache[1:]
        field=self.field()
        if not self.operation_needed(field):return None,None
        # Audit source and actual result. No repair, decimation or relaxed self-intersection check.
        if self.source_note is None:
            _,self.source_note=verified_native(self.points,self.faces,allow_exact=True,log=report)
        q,f,info=self.deform(field,self.tolerance)
        mesh,note=verified_native(q,f,allow_exact=True,log=report)
        stored,tri=native_arrays(mesh)
        vol=validate(stored,tri)
        info=dict(info,volume=vol,volume_error_percent=100*(vol/self.volume-1),note='; '.join(x for x in (self.source_note,note) if x))
        self.cache=key,mesh,info
        return mesh,info

    def check(self,*args):
        if self.busy or self.closed:return
        self.busy=True
        try:
            mesh,info=self.calculate()
            if mesh is None:
                self.clear();self.axis_guide(self.field());self.status.setText(tr('Sin cambios: no es necesario reconstruir.'));return
            p,f=native_arrays(mesh);self.display(p,f,self.field())
            self.status.setText(tr('Malla validada: %d → %d triángulos. Error muestreado %.4g mm. Variación de volumen %.3f %%.')%(len(self.faces),mesh.CountFacets,info['error'],info['volume_error_percent'])+('\n'+info['note'] if info['note'] else ''))
        except Exception as exc:
            self.clear();self.cache=None;self.status.setText(tr(str(exc)));message(exc);report(exc)
        finally:self.busy=False

    def accept(self):
        if self.busy:return False
        self.busy=True
        try:
            mesh,info=self.calculate()
            if mesh is not None:
                self.restore()
                self.doc.openTransaction(self.transaction_name)
                try:
                    out=self.doc.addObject('Mesh::Feature',self.result_name)
                    out.Mesh=mesh;out.Label=source_label(self.obj, log=report)+' — '+tr(self.result_label)
                    for typ,name,value in (
                        ('String','FFT3DMethod',self.method),
                        ('Float','FFT3DSampledError',info['error']),
                        ('Float','FFT3DVolumeDeviationPercent',info['volume_error_percent']),
                        ('String','FFT3DValidation',info['note'])):
                        out.addProperty('App::Property'+typ,name,'FreeForm Tools 3D')
                        setattr(out,name,value);out.setEditorMode(name,1)
                    self.doc.recompute()
                    self.obj.ViewObject.Visibility=False;out.ViewObject.Visibility=True
                    self.doc.commitTransaction()
                except Exception:
                    self.doc.abortTransaction();self.doc.recompute();self.obj.ViewObject.Visibility=self.visibility;raise
                Gui.Selection.clearSelection();Gui.Selection.addSelection(out)
            self.cleanup();Gui.Control.closeDialog();return True
        except Exception as exc:
            self.clear();self.cache=None;self.status.setText(tr(str(exc)));message(exc);report(exc);return False
        finally:self.busy=False

    def reject(self):
        if self.busy:return False
        self.cleanup();Gui.Control.closeDialog();return True

    def cleanup(self):
        self.closed=True;self.timer.stop();self.restore()
        if self.overlay is not None:
            try:self.root.removeChild(self.overlay)
            except Exception:pass
            self.overlay=None
        if common.SESSION is self:common.SESSION=None
