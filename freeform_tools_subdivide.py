"""Task panel for conforming subdivision of solid faces and edges."""
from freeform_tools_i18n import text as _fftr, texts as _fflist, add_choices as _ffchoices, choice as _ffchoice
import os
import FreeCAD as App
import FreeCADGui as Gui
from pivy import coin
import freeform_tools_commands as common
from freeform_tools_commands import MovePanel,QtWidgets,vec,message,report
from freeform_tools_curved_object import checked_shape
from freeform_tools_subdivide_object import Subdivision
from freeform_tools_vertex_labels import draw_labels
from freeform_tools_solid_object import SolidProxy,xyz
from freeform_tools_curved_edit_object import CurvedEditProxy,copy_local
from freeform_tools_solid_math import MODES
from freeform_tools_subdivide_math import cut_positions,fractions_of

class SubdividePanel:
    line=MovePanel.line; color=MovePanel.color
    def __init__(self,o,names):
        self.obj=o; self.doc=o.Document; self.source=checked_shape(o); self.names=tuple(names); self.calc=Subdivision(self.source,names); self.valid=True
        self.view=Gui.activeDocument().activeView(); self.root=self.view.getSceneGraph(); self.overlay=None; self.closed=False
        self.form=QtWidgets.QWidget(); self.form.setWindowTitle(_fftr('Subdividir caras y aristas de sólido 3D')); layout=QtWidgets.QVBoxLayout(self.form)
        note=QtWidgets.QLabel(_fftr('Cortes paramétricos UV configurables. El sentido se toma de la arista seleccionada. Los cortes se propagan por caras cuadrangulares; las caras poligonales planas terminan el corte con una subdivisión radial. Con un corte al 50 % se intentan conservar cuadriláteros; otros casos pueden generar triángulos. La forma original se conserva. Crea una copia independiente.')); note.setWordWrap(True); layout.addWidget(note)
        self.form.setToolTip(_fftr((self.form.toolTip()+"\n\n"+note.text()).strip()));note.hide()
        controls=QtWidgets.QFormLayout(); layout.addLayout(controls)
        self.count=QtWidgets.QSpinBox(); self.count.setRange(1,12); self.count.setValue(1); controls.addRow(_fftr('Número de cortes por dirección'),self.count)
        self.position=QtWidgets.QDoubleSpinBox(); self.position.setRange(1,99); self.position.setValue(50); self.position.setDecimals(2); self.position.setSuffix(' %'); controls.addRow(_fftr('Posición (un solo corte)'),self.position)
        self.bias=QtWidgets.QDoubleSpinBox(); self.bias.setRange(-90,90); self.bias.setDecimals(2); self.bias.setSuffix(' %'); controls.addRow(_fftr('Desplazar distribución (varios)'),self.bias); self.bias.setEnabled(False)
        self.reverse=QtWidgets.QCheckBox(_fftr('Invertir sentido de las aristas')); layout.addWidget(self.reverse)
        self.numbers=QtWidgets.QCheckBox(_fftr('Mostrar numeración de vértices (nuevos en amarillo)')); layout.addWidget(self.numbers); self.numbers.toggled.connect(self.redraw)
        c=self.calc; self.status=QtWidgets.QLabel(_fftr('%d → %d caras; %d → %d aristas; %d → %d vértices. %d caras originales afectadas. Validación BOP al aceptar.'%(len(c.faces),len(c.cells),len(self.source.Edges),len(c.keys),len(c.points),len(c.nodes),len(c.plan)+len(c.radial)))); self.status.setWordWrap(True); layout.addWidget(self.status)
        self.count.valueChanged.connect(self.recalculate); self.position.valueChanged.connect(self.recalculate); self.bias.valueChanged.connect(self.recalculate); self.reverse.toggled.connect(self.recalculate)
    def recalculate(self,*args):
        try:
            single=self.count.value()==1; self.position.setEnabled(single); self.bias.setEnabled(not single)
            ts=(round(self.position.value()/100,12),) if single else cut_positions(self.count.value(),self.bias.value()/100)
            self.calc=Subdivision(self.source,self.names,ts,self.reverse.isChecked()); self.valid=True
            c=self.calc; self.status.setText(_fftr('%d → %d caras; %d → %d aristas; %d → %d vértices. Validación BOP al aceptar.'%(len(c.faces),len(c.cells),len(self.source.Edges),len(c.keys),len(c.points),len(c.nodes))))
        except Exception as exc:
            self.valid=False; self.status.setText(_fftr(str(exc)))
        self.redraw()
    def getStandardButtons(self):
        buttons=QtWidgets.QDialogButtonBox.Ok|QtWidgets.QDialogButtonBox.Cancel; return int(getattr(buttons,'value',buttons))
    def activate(self):
        self.overlay=coin.SoSeparator(); self.root.addChild(self.overlay); self.redraw()
    def redraw(self,*args):
        if self.closed or self.overlay is None: return
        self.overlay.removeAllChildren(); pick=coin.SoPickStyle(); pick.style.setValue(coin.SoPickStyle.UNPICKABLE); self.overlay.addChild(pick)
        light=coin.SoLightModel(); light.model.setValue(coin.SoLightModel.BASE_COLOR); self.overlay.addChild(light)
        if not self.valid: return
        c=self.calc
        try:
            for i,(u,v) in c.plan.items():
                for t in fractions_of(u): self.line(self.overlay,[vec(c.value(i,t,j/48)) for j in range(49)],(.25,.85,.95),3)
                for t in fractions_of(v): self.line(self.overlay,[vec(c.value(i,j/48,t)) for j in range(49)],(.25,.85,.95),3)
            for i in c.radial:
                # Draw each internal radial edge once, excluding the existing contour.
                from collections import Counter
                from freeform_tools_solid_math import edges
                counts=Counter(tuple(sorted(e)) for j,_,f in c.cells if j==i for e in edges(f))
                for (a,b),n in counts.items():
                    if n==2: self.line(self.overlay,[vec(c.nodes[a]),vec(c.nodes[b])],(.25,.85,.95),3)
            if self.numbers.isChecked(): draw_labels(self.overlay,[vec(p) for p in c.nodes],range(len(c.points),len(c.nodes)))
        except Exception as exc: report(exc)
    def accept(self):
        try:
            self.count.interpretText(); self.position.interpretText(); self.bias.interpretText(); self.recalculate()
            if not self.valid: raise ValueError(self.status.text())
            o=self.doc.getObject(self.obj.Name)
            if o is None or App.ActiveDocument!=self.doc or not checked_shape(o).isEqual(self.source): raise ValueError('El sólido original cambió durante la edición.')
            s=self.calc.build(); self.doc.openTransaction('FreeForm Tools 3D: subdivisión')
            try:
                if self.calc.polyhedral_mode:
                    result=self.doc.addObject('Part::FeaturePython','FFT3DSubdividedSolid'); SolidProxy(result,self.calc.nodes,[f for _,_,f in self.calc.cells],MODES[1],allow_ruled_base=not self.calc.all_planar); result.ViewObject.Proxy=0
                else:
                    result=self.doc.addObject('Part::FeaturePython','FFT3DSubdividedBRep'); placement=s.Placement
                    local=copy_local(s); local_nodes=[xyz(placement.inverse().multVec(vec(p))) for p in self.calc.nodes]
                    CurvedEditProxy(result,local,local_nodes); result.Placement=placement; result.ViewObject.Proxy=0
                result.Label=o.Label+' — Subdivisión'; result.ViewObject.ShapeColor=o.ViewObject.ShapeColor; result.ViewObject.DisplayMode='Flat Lines'; self.doc.recompute()
                if result.Status!='OK' or result.Shape.isNull() or not result.Shape.isValid() or len(result.Shape.Faces)!=len(self.calc.cells) or len(result.Shape.Vertexes)!=len(self.calc.nodes): raise ValueError('No se pudo guardar la subdivisión.')
                if self.calc.warnings:result.addProperty('App::PropertyStringList','FFT3DGeometryWarnings','FreeForm Tools 3D').FFT3DGeometryWarnings=self.calc.warnings;result.setEditorMode('FFT3DGeometryWarnings',1)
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

class SubdivideCommand:
    def GetResources(self): return {'Accel':'J, L','Pixmap':os.path.join(common.ICONS,'subdivide.svg'),'MenuText':_fftr('Subdividir caras y aristas de sólido 3D'),'ToolTip':_fftr('Cortes en anillo y subdivisión CAD. En caras no compatibles con el editor original abre la división U/V. J, V fuerza U/V.')}
    def IsActive(self): return App.ActiveDocument is not None and common.SESSION is None
    def Activated(self):
        panel=None
        try:
            if hasattr(Gui.Control,'activeDialog') and Gui.Control.activeDialog(): raise ValueError('Cierra primero el panel de tareas activo.')
            sels=Gui.Selection.getSelectionEx()
            from freeform_tools_tube_dispatch import dispatch
            if not sels or any(s.Object!=sels[0].Object for s in sels): raise ValueError('Selecciona caras o aristas de un mismo sólido.')
            o=sels[0].Object; names=[n for s in sels for n in s.SubElementNames]
            # Retain section editing only for legacy parametric tube objects.
            # A cylindrical side or whole solid uses the exact UV tool.
            all_faces=bool(names) and all(n.startswith('Face') and n[4:].isdigit() for n in names)
            side=all_faces and any(type(o.Shape.getElement(n).Surface).__name__!='Plane' for n in names)
            if names and not side and dispatch(sels,4): return
            from freeform_tools_uv_panel import UVPanel
            if not names: panel=UVPanel(o)
            else:
                try: panel=SubdividePanel(o,names)
                except ValueError:
                    if not all_faces: raise
                    panel=UVPanel(o,names)
            common.SESSION=panel; from freeform_tools_ui_help import compact_panel;compact_panel(panel);Gui.Control.showDialog(panel); panel.activate(); Gui.Selection.clearSelection()
        except Exception as exc:
            if panel is not None:
                panel.cleanup()
                try: Gui.Control.closeDialog()
                except Exception: pass
            message(exc); report(exc)
Gui.addCommand('FFT3D_SubdivideSolid',SubdivideCommand())
