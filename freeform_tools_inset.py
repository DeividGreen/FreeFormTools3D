"""Insert a local face without propagating cuts to neighbouring faces."""
from freeform_tools_i18n import text as _fftr, texts as _fflist, add_choices as _ffchoices, choice as _ffchoice
import os
import FreeCAD as App
import FreeCADGui as Gui
from pivy import coin
import freeform_tools_commands as common
from freeform_tools_commands import MovePanel, QtWidgets, vec, message, report
from freeform_tools_curved_extrude import CurvedExtrudePanel
from freeform_tools_curved_object import checked_shape
from freeform_tools_inset_object import inset_data, build_inset, save_result
from freeform_tools_inset_core import inset_ring
from freeform_tools_vertex_labels import draw_labels

class InsetPanel(CurvedExtrudePanel):
    def __init__(self,o,name):
        self.obj=o; self.doc=o.Document; self.name=name; self.source=checked_shape(o)
        self.points=inset_data(self.source,name)
        self.view=Gui.activeDocument().activeView(); self.root=self.view.getSceneGraph(); self.overlay=None; self.closed=False
        self.form=QtWidgets.QWidget(); self.form.setWindowTitle(_fftr('Inset — insertar cara interior')); layout=QtWidgets.QVBoxLayout(self.form)
        note=QtWidgets.QLabel(_fftr('Inserta un contorno paralelo hacia dentro, con margen constante. Solo modifica la cara seleccionada, que debe ser plana, convexa y de aristas rectas, sin agujeros. Conserva el volumen y crea una copia independiente. Después puedes extruir la cara interior con J, E (distancia positiva o negativa).')); note.setWordWrap(True); layout.addWidget(note)
        self.form.setToolTip(_fftr((self.form.toolTip()+"\n\n"+note.text()).strip()));note.hide()
        row=QtWidgets.QFormLayout(); self.distance=MovePanel.spin(.00001,1e8,1.,' mm',5,.5); self.factor=None
        row.addRow(_fftr('Margen interior'),self.distance); layout.addLayout(row)
        self.numbers=QtWidgets.QCheckBox(_fftr('Mostrar numeración de nuevos vértices')); layout.addWidget(self.numbers)
        self.status=QtWidgets.QLabel(); self.status.setWordWrap(True); layout.addWidget(self.status)
        self.distance.valueChanged.connect(self.redraw); self.numbers.toggled.connect(self.redraw)
    def redraw(self,*args):
        if self.closed or self.overlay is None: return
        self.overlay.removeAllChildren(); pick=coin.SoPickStyle(); pick.style.setValue(coin.SoPickStyle.UNPICKABLE); self.overlay.addChild(pick)
        light=coin.SoLightModel(); light.model.setValue(coin.SoLightModel.BASE_COLOR); self.overlay.addChild(light)
        try:
            q=inset_ring(self.points,self.distance.value()); n=len(q)
            # Annotation keeps coplanar preview visible without depth fighting.
            layer=coin.SoAnnotation(); self.overlay.addChild(layer)
            for i,p in enumerate(q):
                self.line(layer,[vec(p),vec(q[(i+1)%n])],(1.,.72,.13),3)
                self.line(layer,[vec(self.points[i]),vec(p)],(.25,.85,.95),2)
            if self.numbers.isChecked(): draw_labels(self.overlay,[v.Point for v in self.source.Vertexes]+[vec(p) for p in q],range(len(self.source.Vertexes),len(self.source.Vertexes)+n))
            self.status.setText(_fftr('Se añaden %d caras, %d aristas y %d vértices. Volumen sin cambios. Validación CAD al aceptar.'%(n,2*n,n)))
        except Exception as exc: self.status.setText(_fftr(str(exc)))
    def accept(self):
        try:
            self.distance.interpretText(); o=self.doc.getObject(self.obj.Name)
            if o is None or App.ActiveDocument!=self.doc: raise ValueError('El documento original ya no está activo.')
            current=checked_shape(o)
            if not current.isEqual(self.source) and current.exportBrepToString()!=self.source.exportBrepToString(): raise ValueError('El sólido original cambió durante la edición.')
            s=build_inset(self.source,self.name,self.distance.value())
            self.doc.openTransaction('FreeForm Tools 3D: Inset')
            try:
                save_result(self.doc,o,s,' — Inset'); self.doc.commitTransaction()
            except Exception: self.doc.abortTransaction(); self.doc.recompute(); raise
            Gui.Selection.clearSelection(); self.cleanup(); Gui.Control.closeDialog(); return True
        except Exception as exc: message(exc); report(exc); return False

class InsetCommand:
    def GetResources(self): return {'Accel':'J, I','Pixmap':os.path.join(common.ICONS,'inset.svg'),'MenuText':_fftr('Inset — insertar cara interior'),'ToolTip':_fftr('Crea una cara interior de margen constante y un anillo de caras cuadrangulares, sin propagar cortes ni cambiar el volumen. Para contornos planos curvos se ofrece un Inset por escala; en parches curvos rectangulares, Inset UV experimental. J, E permite extruir o vaciar la nueva cara.')}
    def IsActive(self): return App.ActiveDocument is not None and common.SESSION is None
    def Activated(self):
        panel=None
        try:
            if hasattr(Gui.Control,'activeDialog') and Gui.Control.activeDialog(): raise ValueError('Cierra primero el panel de tareas activo.')
            sels=Gui.Selection.getSelectionEx()
            if len(sels)!=1 or len(sels[0].SubElementNames)!=1: raise ValueError('Selecciona exactamente una cara completa.')
            o=sels[0].Object; name=sels[0].SubElementNames[0]
            if not name.startswith('Face') or not name[4:].isdigit(): raise ValueError('Selecciona exactamente una cara completa.')
            try: panel=InsetPanel(o,name)
            except ValueError:
                from freeform_tools_cap_panel import ScaledInsetPanel
                try: panel=ScaledInsetPanel(o,name)
                except ValueError:
                    if type(checked_shape(o).getElement(name).Surface).__name__=='Plane':raise
                    from freeform_tools_curved_local import CurvedInsetPanel
                    panel=CurvedInsetPanel(o,name)
            common.SESSION=panel; Gui.Control.showDialog(panel); panel.activate(); Gui.Selection.clearSelection()
        except Exception as exc:
            if panel is not None:
                panel.cleanup()
                try: Gui.Control.closeDialog()
                except Exception: pass
            message(exc); report(exc)
Gui.addCommand('FFT3D_Inset',InsetCommand())
