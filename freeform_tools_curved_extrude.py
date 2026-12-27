"""Task panel for extrusion without flattening pre-existing curved surfaces."""
from freeform_tools_i18n import text as _fftr, texts as _fflist, add_choices as _ffchoices, choice as _ffchoice
import FreeCAD as App
import FreeCADGui as Gui
from pivy import coin
import freeform_tools_commands as common
from freeform_tools_commands import MovePanel, QtWidgets, vec, message, report
from freeform_tools_curved_object import checked_shape, extrusion_data, extrude_brep
from freeform_tools_curved_math import extrusion_ring
from freeform_tools_vertex_labels import draw_labels

class CurvedExtrudePanel:
    color=MovePanel.color; line=MovePanel.line
    def __init__(self,o,name):
        self.obj=o; self.doc=o.Document; self.name=name; self.source=checked_shape(o)
        self.original_source=self.source
        from freeform_tools_cad_input_recovery import prepare_selected
        self.source,mapped,self.preparation_notes=prepare_selected(self.source,(name,))
        self.name=name=mapped[0]
        self.face,self.points,self.loop,self.normal=extrusion_data(self.source,name)
        self.view=Gui.activeDocument().activeView(); self.root=self.view.getSceneGraph(); self.overlay=None; self.closed=False
        self.form=QtWidgets.QWidget(); self.form.setWindowTitle(_fftr('Extruir cara — conservar superficies curvas')); layout=QtWidgets.QVBoxLayout(self.form)
        note=QtWidgets.QLabel(_fftr('Extrusión BRep. Distancia negativa: vaciado ciego de sección constante. Se conservan las superficies existentes y el anillo original; la cara seleccionada debe ser plana, convexa y de aristas rectas. Crea una copia independiente.')); note.setWordWrap(True); layout.addWidget(note)
        self.form.setToolTip(_fftr((self.form.toolTip()+"\n\n"+note.text()).strip()));note.hide()
        row=QtWidgets.QFormLayout(); self.distance=MovePanel.spin(-1e8,1e8,10.,' mm',5,1.); self.factor=MovePanel.spin(.001,1000.,1.,' ×',4,.1)
        row.addRow(_fftr('Distancia (+ / −)'),self.distance); row.addRow(_fftr('Escala de la cara nueva'),self.factor); layout.addLayout(row)
        self.numbers=QtWidgets.QCheckBox(_fftr('Mostrar numeración de vértices')); layout.addWidget(self.numbers)
        self.status=QtWidgets.QLabel(); self.status.setWordWrap(True); layout.addWidget(self.status)
        self.distance.valueChanged.connect(self.update_direction); self.distance.valueChanged.connect(self.redraw); self.factor.valueChanged.connect(self.redraw); self.numbers.toggled.connect(self.redraw)
    def update_direction(self,*args):
        if self.factor is not None:
            inward=self.distance.value()<0
            if inward: self.factor.setValue(1.)
            self.factor.setEnabled(not inward)
    def getStandardButtons(self):
        buttons=QtWidgets.QDialogButtonBox.Ok|QtWidgets.QDialogButtonBox.Cancel; return int(getattr(buttons,'value',buttons))
    def activate(self):
        self.overlay=coin.SoSeparator(); self.root.addChild(self.overlay); self.redraw()
    def redraw(self,*args):
        if self.closed or self.overlay is None: return
        self.overlay.removeAllChildren(); pick=coin.SoPickStyle(); pick.style.setValue(coin.SoPickStyle.UNPICKABLE); self.overlay.addChild(pick)
        light=coin.SoLightModel(); light.model.setValue(coin.SoLightModel.BASE_COLOR); self.overlay.addChild(light)
        try:
            d=self.distance.value()
            if d<0:
                layer=coin.SoAnnotation(); self.overlay.addChild(layer); delta=vec(self.normal)*d
                for i,j in enumerate(self.loop):
                    k=self.loop[(i+1)%len(self.loop)]
                    self.line(layer,[vec(self.points[j])+delta,vec(self.points[k])+delta],(1.,.55,.12),3)
                    self.line(layer,[vec(self.points[j]),vec(self.points[j])+delta],(.25,.85,.95),2)
                self.status.setText(_fftr('Vaciado ciego: %.5g mm de profundidad. Validación CAD al aceptar.'%(-d))); return
            new=extrusion_ring(self.points,self.loop,self.normal,d,self.factor.value())
            for i,j in enumerate(self.loop):
                k=(i+1)%len(new); self.line(self.overlay,[vec(self.points[j]),vec(new[i])],(1.,.78,.13),2); self.line(self.overlay,[vec(new[i]),vec(new[k])],(1.,.55,.12),3)
            if self.numbers.isChecked(): draw_labels(self.overlay,[vec(p) for p in self.points+new],range(len(self.points),len(self.points)+len(new)))
            self.status.setText(_fftr('Vista previa de la nueva extensión. %d caras; %d vértices. Validación BOP al aceptar.'%(len(self.source.Faces)+len(new),len(self.points)+len(new))))
        except Exception as exc: self.status.setText(_fftr(str(exc)))
    def build_result(self):
        return extrude_brep(self.source,self.name,self.distance.value(),self.factor.value())
    geometry_tag='CurvedBRep'
    result_suffix=' — Extrusión BRep'
    def accept(self):
        try:
            self.distance.interpretText();
            if self.factor is not None: self.factor.interpretText()
            o=self.doc.getObject(self.obj.Name)
            if o is None or App.ActiveDocument!=self.doc: raise ValueError('El documento original ya no está activo.')
            current=checked_shape(o)
            if not current.isEqual(self.original_source) and current.exportBrepToString()!=self.original_source.exportBrepToString(): raise ValueError('El sólido original cambió durante la edición.')
            inward=self.distance.value()<0
            if inward:
                from freeform_tools_inset_object import build_recess,save_result
                s=build_recess(self.source,self.name,-self.distance.value())
            else: s=self.build_result()
            self.doc.openTransaction('FreeForm Tools 3D: extrusión BRep')
            try:
                if inward:
                    result=save_result(self.doc,o,s,' — Vaciado')
                    if self.source is not self.original_source:
                        from freeform_tools_organic_policy import store_warnings
                        store_warnings(result,self.preparation_notes,merge=True)
                    self.doc.commitTransaction()
                else:
                    result=self.doc.addObject('Part::Feature','FFT3DCurvedExtrusion'); result.addProperty('App::PropertyString','FFT3DGeometry','FreeForm Tools 3D').FFT3DGeometry=self.geometry_tag; result.setEditorMode('FFT3DGeometry',1)
                    result.Shape=s; result.Label=o.Label+self.result_suffix; result.ViewObject.ShapeColor=o.ViewObject.ShapeColor; result.ViewObject.DisplayMode='Flat Lines'; self.doc.recompute()
                    from freeform_tools_organic_policy import record_solid_warnings
                    record_solid_warnings(result,result.Shape)
                    if self.source is not self.original_source:
                        from freeform_tools_organic_policy import store_warnings
                        store_warnings(result,self.preparation_notes,merge=True)
                    if result.Shape.isNull() or not result.Shape.isValid(): raise ValueError('No se pudo guardar la extrusión.')
                    o.ViewObject.Visibility=False; result.ViewObject.Visibility=True; self.doc.commitTransaction()
            except Exception: self.doc.abortTransaction(); self.doc.recompute(); raise
            Gui.Selection.clearSelection(); self.cleanup(); Gui.Control.closeDialog(); return True
        except Exception as exc: message(exc); report(exc); return False
    def reject(self): self.cleanup(); Gui.Control.closeDialog(); return True
    def cleanup(self):
        self.closed=True
        if self.overlay is not None:
            try: self.root.removeChild(self.overlay)
            except Exception: pass
            self.overlay=None
        if common.SESSION is self: common.SESSION=None

class AnalyticExtrudePanel(CurvedExtrudePanel):
    geometry_tag='AnalyticBRep'
    result_suffix=' — Extrusión de contornos'
    def __init__(self,o,name):
        from freeform_tools_analytic_extrude import preview_data
        self.obj=o; self.doc=o.Document; self.name=name; self.source=checked_shape(o)
        self.original_source=self.source
        from freeform_tools_cad_input_recovery import prepare_selected
        self.source,mapped,self.preparation_notes=prepare_selected(self.source,(name,))
        self.name=name=mapped[0]
        self.face,self.normal,self.area,self.paths=preview_data(self.source,name)
        self.view=Gui.activeDocument().activeView(); self.root=self.view.getSceneGraph(); self.overlay=None; self.closed=False
        self.form=QtWidgets.QWidget(); self.form.setWindowTitle(_fftr('Extruir cara — contornos y agujeros')); layout=QtWidgets.QVBoxLayout(self.form)
        note=QtWidgets.QLabel(_fftr('Extrusión BRep de sección constante. Distancia negativa: vaciado ciego. Se conservan todos los contornos, incluidos los agujeros, y las superficies anteriores. No se simplifican las uniones. Crea una copia independiente.')); note.setWordWrap(True); layout.addWidget(note)
        self.form.setToolTip(_fftr((self.form.toolTip()+"\n\n"+note.text()).strip()));note.hide()
        row=QtWidgets.QFormLayout(); self.distance=MovePanel.spin(-1e8,1e8,10.,' mm',5,1.); self.factor=None
        row.addRow(_fftr('Distancia (+ / −)'),self.distance); layout.addLayout(row)
        self.numbers=QtWidgets.QCheckBox(_fftr('Mostrar numeración de vértices')); layout.addWidget(self.numbers)
        self.status=QtWidgets.QLabel(); self.status.setWordWrap(True); layout.addWidget(self.status)
        self.distance.valueChanged.connect(self.redraw); self.numbers.toggled.connect(self.redraw)
    def redraw(self,*args):
        if self.closed or self.overlay is None: return
        self.overlay.removeAllChildren(); pick=coin.SoPickStyle(); pick.style.setValue(coin.SoPickStyle.UNPICKABLE); self.overlay.addChild(pick)
        light=coin.SoLightModel(); light.model.setValue(coin.SoLightModel.BASE_COLOR); self.overlay.addChild(light)
        try:
            d=vec(self.normal)*self.distance.value()
            layer=self.overlay
            if self.distance.value()<0: layer=coin.SoAnnotation(); self.overlay.addChild(layer)
            for path in self.paths:
                self.line(layer,[vec(p)+d for p in path],(1.,.55,.12),3)
                for p in (path[0],path[len(path)//2],path[-1]): self.line(layer,[vec(p),vec(p)+d],(1.,.78,.13),2)
            if self.numbers.isChecked():
                pts=[v.Point+d for v in self.face.Vertexes]; draw_labels(self.overlay,pts,range(len(pts)))
            self.status.setText(_fftr('Contornos: %d (agujeros: %d). Variación de volumen prevista: %.6g mm³. Validación BOP e intersección al aceptar.'%(len(self.face.Wires),len(self.face.Wires)-1,self.area*self.distance.value())))
        except Exception as exc: self.status.setText(_fftr(str(exc)))
    def build_result(self):
        from freeform_tools_analytic_extrude import extrude_analytic
        return extrude_analytic(self.source,self.name,self.distance.value())
