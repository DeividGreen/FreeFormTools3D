"""Local face extrusion with an editable ring, without a boolean union/refine."""
from freeform_tools_i18n import text as _fftr, texts as _fflist, add_choices as _ffchoices, choice as _ffchoice
import os, math
import FreeCAD as App
import FreeCADGui as Gui
from pivy import coin
import freeform_tools_commands as common
from freeform_tools_commands import MovePanel, QtWidgets, vec, tup, message, report
from freeform_tools_solid import geometry, selected
from freeform_tools_solid_object import build, SolidProxy, is_editable, reconstruction_mode
from freeform_tools_solid_math import MODES, edges
from freeform_tools_solid_extrude_math import extrude_face, check_extrude_source, editable_volume
from freeform_tools_vertex_labels import draw_labels

class ExtrudePanel:
    color=MovePanel.color; line=MovePanel.line; sphere=MovePanel.sphere
    def __init__(self,o,ids,base,loops,world):
        self.obj=o; self.doc=o.Document; self.view=Gui.activeDocument().activeView(); self.root=self.view.getSceneGraph(); self.overlay=None; self.closed=False
        self.ids=ids; self.base=base; self.initial_loops=loops; self.points=world
        self.allow_ruled=bool(is_editable(o) and reconstruction_mode(o)==MODES[1]); self.loops,_=check_extrude_source(world,loops,ids,self.allow_ruled)
        self.form=QtWidgets.QWidget(); self.form.setWindowTitle(_fftr('Extruir cara de sólido 3D')); layout=QtWidgets.QVBoxLayout(self.form)
        note=QtWidgets.QLabel(_fftr('Extrusión de una cara plana según su normal. Distancia negativa: vaciado ciego de sección constante, sin alcanzar otras caras. Crea una copia editable independiente y conserva el anillo original. La cara seleccionada debe ser plana y convexa; las demás pueden ser regladas en sólidos de nuestro editor.')); note.setWordWrap(True); layout.addWidget(note)
        self.form.setToolTip(_fftr((self.form.toolTip()+"\n\n"+note.text()).strip()));note.hide()
        row=QtWidgets.QFormLayout(); self.distance=MovePanel.spin(-1e8,1e8,10.,' mm',5,1.); self.factor=MovePanel.spin(.001,1000.,1.,' ×',4,.1)
        row.addRow(_fftr('Distancia (+ / −)'),self.distance); row.addRow(_fftr('Escala de la cara nueva'),self.factor); layout.addLayout(row)
        self.numbers=QtWidgets.QCheckBox(_fftr('Mostrar numeración de vértices')); layout.addWidget(self.numbers)
        self.status=QtWidgets.QLabel(); self.status.setWordWrap(True); layout.addWidget(self.status)
        self.distance.valueChanged.connect(self.update_direction); self.distance.valueChanged.connect(self.redraw); self.factor.valueChanged.connect(self.redraw); self.numbers.toggled.connect(self.redraw)
    def getStandardButtons(self):
        buttons=QtWidgets.QDialogButtonBox.Ok|QtWidgets.QDialogButtonBox.Cancel; return int(getattr(buttons,'value',buttons))
    def activate(self):
        self.overlay=coin.SoSeparator(); self.root.addChild(self.overlay); self.redraw()
    def update_direction(self,*args):
        inward=self.distance.value()<0
        if inward: self.factor.setValue(1.)
        self.factor.setEnabled(not inward)
    def calculate(self): return extrude_face(self.points,self.loops,self.ids,self.distance.value(),self.factor.value(),allow_ruled=self.allow_ruled)
    def redraw(self,*args):
        if self.closed or self.overlay is None: return
        self.overlay.removeAllChildren(); pick=coin.SoPickStyle(); pick.style.setValue(coin.SoPickStyle.UNPICKABLE); self.overlay.addChild(pick)
        light=coin.SoLightModel(); light.model.setValue(coin.SoLightModel.BASE_COLOR); self.overlay.addChild(light)
        try:
            if self.distance.value()<0:
                from freeform_tools_solid_math import normal
                from freeform_tools_solid_extrude_math import face_loop
                loop=face_loop(self.loops,self.ids); n=normal(self.points,loop); d=vec(n)*self.distance.value()
                layer=coin.SoAnnotation(); self.overlay.addChild(layer)
                for i,j in edges(loop):
                    self.line(layer,[vec(self.points[i])+d,vec(self.points[j])+d],(1.,.55,.12),3)
                    self.line(layer,[vec(self.points[i]),vec(self.points[i])+d],(.25,.85,.95),2)
                self.status.setText(_fftr('Vaciado ciego: %.5g mm de profundidad. Vista alámbrica; validación CAD al aceptar.'%(-self.distance.value()))); return
            p,f,new=self.calculate(); pairs={tuple(sorted(e)) for loop in f for e in edges(loop)}; ring=set(self.ids); cap=set(new)
            for i,j in sorted(pairs):
                c=(.25,.8,1.) if i in ring and j in ring else (1.,.55,.12) if i in cap and j in cap else (1.,.78,.13)
                self.line(self.overlay,[vec(p[i]),vec(p[j])],c,3 if i in cap and j in cap else 2)
            if self.numbers.isChecked(): draw_labels(self.overlay,[vec(x) for x in p],new)
            self.status.setText(_fftr('Vista alámbrica: %d caras, %d aristas, %d vértices. Volumen: %.4f mm³. La validación CAD completa se realiza al aceptar.'%(len(f),len(pairs),len(p),editable_volume(p,f))))
        except Exception as exc: self.status.setText(_fftr(str(exc)))
    def accept(self):
        try:
            self.distance.interpretText(); self.factor.interpretText(); o=self.doc.getObject(self.obj.Name)
            if o is None or App.ActiveDocument!=self.doc: raise ValueError('El documento original ya no está activo.')
            base,loops,world=geometry(o)
            if base!=self.base or loops!=self.initial_loops or len(world)!=len(self.points) or any(math.dist(a,b)>1e-7 for a,b in zip(world,self.points)):
                raise ValueError('El sólido cambió durante la edición.')
            if is_editable(o) and (reconstruction_mode(o)==MODES[1])!=self.allow_ruled: raise ValueError('El modo de reconstrucción cambió durante la edición.')
            if self.distance.value()<0:
                from freeform_tools_inset_object import build_recess,save_result
                from freeform_tools_curved_object import checked_shape
                from freeform_tools_solid_object import match,xyz
                shape=checked_shape(o)
                matches=[i+1 for i,f in enumerate(shape.Faces) if {match(world,xyz(v.Point)) for v in f.Vertexes}==set(self.ids)]
                if len(matches)!=1: raise ValueError('No se pudo identificar una cara única.')
                s=build_recess(shape,'Face%d'%matches[0],-self.distance.value())
                self.doc.openTransaction('FreeForm Tools 3D: vaciado ciego')
                try:
                    save_result(self.doc,o,s,' — Vaciado'); self.doc.commitTransaction()
                except Exception: self.doc.abortTransaction(); self.doc.recompute(); raise
                Gui.Selection.clearSelection(); self.cleanup(); Gui.Control.closeDialog(); return True
            p,f,new=self.calculate(); build(p,f,mode=MODES[1])
            self.doc.openTransaction('FreeForm Tools 3D: extruir cara')
            try:
                result=self.doc.addObject('Part::FeaturePython','FFT3DEditableSolid'); SolidProxy(result,p,f,MODES[1],allow_ruled_base=self.allow_ruled); result.ViewObject.Proxy=0
                result.Label=o.Label+' — Extrusión editable'; result.ViewObject.ShapeColor=o.ViewObject.ShapeColor; result.ViewObject.DisplayMode='Flat Lines'
                self.doc.recompute()
                if result.Status!='OK' or result.Shape.isNull() or not result.Shape.isValid(): raise ValueError('No se pudo recalcular el sólido: '+result.Status)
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

class ExtrudeCommand:
    def GetResources(self):
        return {'Accel':'J, E','Pixmap':os.path.join(common.ICONS,'solidextrude.svg'),'MenuText':_fftr('Extruir cara de sólido 3D'),'ToolTip':_fftr('Extruye una cara plana (distancia negativa: vaciado ciego de sección constante), conservando el anillo de vértices original. Admite caras planas perforadas y parches curvos UV compatibles (dirección normal central).')}
    def IsActive(self): return App.ActiveDocument is not None and common.SESSION is None
    def Activated(self):
        panel=None
        try:
            if hasattr(Gui.Control,'activeDialog') and Gui.Control.activeDialog(): raise ValueError('Cierra primero el panel de tareas activo.')
            from freeform_tools_curved_object import is_curved_family
            sels=Gui.Selection.getSelectionEx()
            from freeform_tools_tube_dispatch import dispatch
            if dispatch(sels,3): return
            if len(sels)!=1 or len(sels[0].SubElementNames)!=1:
                raise ValueError('Selecciona exactamente una cara completa del sólido.')
            o=sels[0].Object; name=sels[0].SubElementNames[0]
            if not name.startswith('Face') or not name[4:].isdigit():
                raise ValueError('Selecciona exactamente una cara completa del sólido.')
            try:
                if is_curved_family(o):
                    from freeform_tools_curved_extrude import CurvedExtrudePanel
                    panel=CurvedExtrudePanel(o,name)
                else:
                    o,ids,base,loops,world,entities=selected()
                    if len(entities)!=1 or entities[0][0]!='Face': raise ValueError('Selecciona una cara.')
                    panel=ExtrudePanel(o,ids,base,loops,world)
            except ValueError:
                # Other geometry: preserve the entire face (including inner wires)
                # and the unmodified BRep rather than reconstructing vertex loops.
                from freeform_tools_curved_extrude import AnalyticExtrudePanel
                try: panel=AnalyticExtrudePanel(o,name)
                except ValueError:
                    from freeform_tools_curved_object import checked_shape
                    if type(checked_shape(o).getElement(name).Surface).__name__=='Plane':raise
                    from freeform_tools_curved_local import SurfaceExtrudePanel
                    panel=SurfaceExtrudePanel(o,name)
            common.SESSION=panel; from freeform_tools_ui_help import compact_panel;compact_panel(panel);Gui.Control.showDialog(panel); panel.activate(); Gui.Selection.clearSelection()
        except Exception as exc:
            if panel is not None:
                panel.cleanup()
                try: Gui.Control.closeDialog()
                except Exception: pass
            message(exc); report(exc)
Gui.addCommand('FFT3D_SolidExtrude',ExtrudeCommand())
