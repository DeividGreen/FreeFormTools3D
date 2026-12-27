"""Draw/link interpolated spatial curves and edit their endpoint tangents."""
from freeform_tools_i18n import text as _fftr, texts as _fflist, add_choices as _ffchoices, choice as _ffchoice
import os
import FreeCAD as App
import FreeCADGui as Gui
import freeform_tools_commands as common
from freeform_tools_commands import QtWidgets, vec, message, report
from freeform_tools_create import CreatePanel
from freeform_tools_spline import SplinePanel, style_wire, ready, reveal
from freeform_tools_spline_object import linked_splines, is_spline
from freeform_tools_interpolation_math import MODES, is_interpolated, linked_interpolated
from freeform_tools_interpolation_object import InterpolationProxy, build_edge, sample_edge, settings


def add_interpolated(doc,wire,label):
    common.supported_wire(wire)
    if linked_splines(wire): raise ValueError('La polilínea ya controla una curva. Usa otra polilínea para crear una nueva.')
    obj=doc.addObject('Part::FeaturePython','FFT3DInterpolatedSpline'); obj.Label=label
    InterpolationProxy(obj,wire); obj.ViewObject.Proxy=0
    obj.ViewObject.LineColor=(.22,.68,.94); obj.ViewObject.LineWidth=3.
    try: obj.ViewObject.Deviation=.1
    except Exception: pass
    doc.recompute()
    if obj.Shape.isNull() or not obj.Shape.isValid() or len(obj.Shape.Edges)!=1: raise ValueError('FreeCAD no pudo generar la curva interpolada.')
    wire.ViewObject.Visibility=True
    return obj


class InterpolationPanel(SplinePanel):
    def __init__(self,doc):
        self.curve_geometry=None
        CreatePanel.__init__(self,doc)
        self.form.setWindowTitle(_fftr('Dibujar curva por puntos 3D')); self.label.setText(_fftr('Curva por puntos 3D'))
        hint=QtWidgets.QLabel(_fftr('La curva pasa por todos los puntos XYZ. Tangencias automáticas al crear; después puedes editarlas con Control de tangencias.')); hint.setWordWrap(True)
        self.form.setToolTip(_fftr((self.form.toolTip()+"\n\n"+hint.text()).strip()));hint.hide()
        self.form.layout().insertWidget(2,hint)
    def redraw(self,*args):
        CreatePanel.redraw(self)
        if self.closed or self.overlay is None or self.curve_geometry is None: return
        samples=[]
        if len(self.points)>=3:
            try: samples=sample_edge(build_edge(self.points))
            except Exception as e: self.status.setText(_fftr('Previsualización: '+str(e)))
        self.draw(self.curve_geometry,samples)
    def accept(self):
        try:
            import Draft
            if App.ActiveDocument!=self.doc: raise ValueError('Activa el documento original.')
            build_edge(self.points)
            self.doc.openTransaction('FreeForm Tools 3D: crear curva interpolada')
            try:
                label=self.label.text().strip() or 'Curva por puntos 3D'
                wire=Draft.make_wire([vec(p) for p in self.points],closed=False,face=False)
                if wire is None: raise ValueError('No se pudo crear la polilínea de control.')
                wire.Label=label+' — Puntos de paso'; style_wire(wire); self.doc.recompute()
                obj=add_interpolated(self.doc,wire,label); self.doc.commitTransaction()
            except Exception:
                self.doc.abortTransaction(); self.doc.recompute(); raise
        except Exception as e: message(e); return False
        self.cleanup(); Gui.Control.closeDialog()
        try: reveal(obj); self.view.fitAll()
        except Exception: pass
        return True


class DrawCommand:
    def GetResources(self): return {'Pixmap':os.path.join(common.ICONS,'interp_draw.svg'),'MenuText':_fftr('Dibujar curva por puntos 3D'),'ToolTip':_fftr('Dibuja una B-spline que pasa por todos los puntos de paso.')}
    def IsActive(self): return App.ActiveDocument is not None and common.SESSION is None
    def Activated(self):
        panel=None
        try:
            ready(); panel=InterpolationPanel(App.ActiveDocument); common.SESSION=panel
            Gui.Selection.clearSelection(); from freeform_tools_ui_help import compact_panel;compact_panel(panel);Gui.Control.showDialog(panel); panel.activate()
        except Exception as e:
            if panel is not None:
                panel.cleanup()
                try: Gui.Control.closeDialog()
                except Exception: pass
            message(e); report(e)


class LinkCommand:
    def GetResources(self): return {'Pixmap':os.path.join(common.ICONS,'interp_link.svg'),'MenuText':_fftr('Curva por puntos desde polilínea'),'ToolTip':_fftr('Interpola todos los vértices de una polilínea Draft abierta.')}
    def IsActive(self): return App.ActiveDocument is not None and common.SESSION is None
    def Activated(self):
        try:
            ready(); wire=common.selected_one().Object; common.supported_wire(wire)
            if len(wire.Points)<3: raise ValueError('Selecciona una polilínea de al menos tres vértices.')
            doc=wire.Document; doc.openTransaction('FreeForm Tools 3D: vincular curva interpolada')
            try:
                obj=add_interpolated(doc,wire,wire.Label+' — Curva por puntos'); doc.commitTransaction()
            except Exception:
                doc.abortTransaction(); doc.recompute(); raise
            reveal(obj)
        except Exception as e: message(e); report(e)


class TangentDialog:
    def __init__(self,obj):
        self.obj=obj; self.dialog=QtWidgets.QDialog(Gui.getMainWindow()); self.dialog.setWindowTitle(_fftr('Control de tangencias 3D'))
        layout=QtWidgets.QVBoxLayout(self.dialog); self.controls=[]
        note=QtWidgets.QLabel(_fftr('Direcciones en coordenadas globales XYZ, siempre desde el primer punto hacia el último. La magnitud del vector no importa.')); note.setWordWrap(True); layout.addWidget(note)
        self.dialog.setToolTip(_fftr((self.dialog.toolTip()+"\n\n"+note.text()).strip()));note.hide()
        sm,em,s,e=settings(obj)
        for title,mode,values in (('Tangente inicial',sm,s),('Tangente final',em,e)):
            group=QtWidgets.QGroupBox(_fftr(title)); form=QtWidgets.QFormLayout(group); box=QtWidgets.QComboBox(); box.addItems(_fflist(list(MODES))); box.setCurrentIndex(MODES.index(mode)); form.addRow(_fftr('Modo'),box)
            fields=[]
            for axis,v in zip('XYZ',values):
                f=QtWidgets.QDoubleSpinBox(); f.setRange(-1e8,1e8); f.setDecimals(6); f.setValue(v); f.setKeyboardTracking(False); fields.append(f); form.addRow(_fftr(axis),f)
            def sync(*args,box=box,fields=fields):
                for f in fields: f.setEnabled(box.currentIndex()==2)
            box.currentIndexChanged.connect(sync); sync(); self.controls.append((box,fields)); layout.addWidget(group)
        self.status=QtWidgets.QLabel(''); self.status.setWordWrap(True); layout.addWidget(self.status)
        buttons=QtWidgets.QDialogButtonBox(QtWidgets.QDialogButtonBox.Ok|QtWidgets.QDialogButtonBox.Cancel); buttons.accepted.connect(self.accept); buttons.rejected.connect(self.dialog.reject); layout.addWidget(buttons)
        self.result=None
    def accept(self):
        try:
            modes=[]; vectors=[]
            for box,fields in self.controls:
                for f in fields: f.interpretText()
                modes.append(MODES[box.currentIndex()]); vectors.append(tuple(f.value() for f in fields))
            wire=self.obj.ControlPolygon; common.supported_wire(wire)
            wp=wire.getGlobalPlacement() if hasattr(wire,'getGlobalPlacement') else wire.Placement
            values=(*modes,*vectors); build_edge([wp.multVec(p) for p in wire.Points],*values)
            self.result=values; self.dialog.accept()
        except Exception as e: self.status.setText(_fftr(str(e)))
    def run(self):
        from freeform_tools_ui_help import compact_panel
        compact_panel(self)
        execute=getattr(self.dialog,'exec',None) or self.dialog.exec_
        return self.result if execute()==QtWidgets.QDialog.Accepted else None


class TangentCommand:
    def GetResources(self): return {'Pixmap':os.path.join(common.ICONS,'interp_tangent.svg'),'MenuText':_fftr('Control de tangencias 3D'),'ToolTip':_fftr('Edita las tangentes inicial y final de una B-spline por polos o por puntos de paso.')}
    def IsActive(self): return App.ActiveDocument is not None and common.SESSION is None
    def Activated(self):
        try:
            ready(); obj=common.selected_one().Object
            if not is_spline(obj):
                curves=linked_splines(obj)
                if len(curves)!=1: raise ValueError('Selecciona una B-spline de FreeForm Tools 3D o su polígono de control. Si hay varias curvas vinculadas, selecciona la curva directamente.')
                obj=curves[0]
            if not is_interpolated(obj):
                from freeform_tools_pole_tangent import PoleTangentDialog
                panel=PoleTangentDialog(obj); points=panel.run()
                if points is not None and points!=panel.points:
                    panel.edit.commit(points,'FreeForm Tools 3D: tangencias por polos')
                    reveal(obj)
                return
            result=TangentDialog(obj).run()
            if result is None or result==settings(obj): return
            doc=obj.Document; doc.openTransaction('FreeForm Tools 3D: editar tangencias')
            try:
                sm,em,s,e=result; obj.StartMode=sm; obj.EndMode=em; obj.StartVector=vec(s); obj.EndVector=vec(e); doc.recompute()
                if obj.Shape.isNull() or not obj.Shape.isValid(): raise ValueError('No se pudo recalcular la curva.')
                doc.commitTransaction()
            except Exception:
                doc.abortTransaction(); doc.recompute(); raise
        except Exception as e: message(e); report(e)

Gui.addCommand('FFT3D_DrawInterpolated',DrawCommand())
Gui.addCommand('FFT3D_LinkInterpolated',LinkCommand())
Gui.addCommand('FFT3D_Tangents',TangentCommand())
