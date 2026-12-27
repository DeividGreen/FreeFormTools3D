"""Task panel for relocating and resizing analytic through holes."""
from freeform_tools_i18n import text as _fftr, texts as _fflist, add_choices as _ffchoices, choice as _ffchoice
import os, math
import FreeCAD as App
import FreeCADGui as Gui
from pivy import coin
import freeform_tools_commands as common
from freeform_tools_commands import MovePanel, QtWidgets, vec, message, report
from freeform_tools_region_object import source_shape
from freeform_tools_hole_object import CAD
from freeform_tools_hole_core import inspect, edit, tangent_basis, add, mul

class HolePanel:
    line=MovePanel.line; color=MovePanel.color
    def __init__(self,o,name):
        self.obj=o; self.doc=o.Document; self.live=source_shape(o); self.signature=self.live.exportBrepToString(); self.source=self.live.copy()
        self.cad=CAD(); self.h=inspect(self.cad,self.source,'face' if name.startswith('Face') else 'edge',int(name[4:])-1); self.u,self.v=tangent_basis(self.h.axis)
        self.view=Gui.activeDocument().activeView(); self.root=self.view.getSceneGraph(); self.overlay=None; self.closed=False; self.cache=None
        self.form=QtWidgets.QWidget(); self.form.setWindowTitle(_fftr('Editar taladro cilíndrico pasante')); layout=QtWidgets.QVBoxLayout(self.form)
        note=QtWidgets.QLabel(_fftr('Desplaza el taladro en su plano transversal o cambia su diámetro. Conserva el eje y la profundidad. U y V son direcciones globales indicadas abajo. Crea una copia BRep independiente.')); note.setWordWrap(True); layout.addWidget(note)
        self.form.setToolTip(_fftr((self.form.toolTip()+"\n\n"+note.text()).strip()));note.hide()
        fmt=lambda p:'(%+.4f, %+.4f, %+.4f)'%tuple(p)
        info=QtWidgets.QLabel(_fftr('Centro de referencia: '+fmt(self.h.centers[0])+' mm\nEje: '+fmt(self.h.axis)+'\nU: '+fmt(self.u)+'\nV: '+fmt(self.v)+'\nProfundidad: %.5f mm'%self.h.height)); info.setWordWrap(True); layout.addWidget(info)
        row=QtWidgets.QFormLayout(); self.du=MovePanel.spin(-1e8,1e8,0.,' mm',5,1.); self.dv=MovePanel.spin(-1e8,1e8,0.,' mm',5,1.); self.diameter=MovePanel.spin(.00002,2e8,self.h.radius*2,' mm',5,.5)
        row.addRow(_fftr('Desplazamiento U'),self.du); row.addRow(_fftr('Desplazamiento V'),self.dv); row.addRow(_fftr('Diámetro nuevo'),self.diameter); layout.addLayout(row)
        self.status=QtWidgets.QLabel(); self.status.setWordWrap(True); layout.addWidget(self.status)
        b=QtWidgets.QPushButton(_fftr('Calcular y validar geometría CAD')); b.clicked.connect(self.check); layout.addWidget(b)
        for c in (self.du,self.dv,self.diameter): c.valueChanged.connect(self.redraw)
    def getStandardButtons(self):
        b=QtWidgets.QDialogButtonBox.Ok|QtWidgets.QDialogButtonBox.Cancel; return int(getattr(b,'value',b))
    def activate(self):
        self.overlay=coin.SoSeparator(); self.root.addChild(self.overlay); self.redraw()
    def values(self): return add(mul(self.u,self.du.value()),mul(self.v,self.dv.value())),self.diameter.value()/2
    def read(self):
        for c in (self.du,self.dv,self.diameter): c.interpretText()
        return self.values()
    def redraw(self,*args):
        self.cache=None
        if self.closed or self.overlay is None: return
        self.overlay.removeAllChildren(); pick=coin.SoPickStyle(); pick.style.setValue(coin.SoPickStyle.UNPICKABLE); self.overlay.addChild(pick)
        light=coin.SoLightModel(); light.model.setValue(coin.SoLightModel.BASE_COLOR); self.overlay.addChild(light)
        try:
            delta,r=self.values()
            for i,c in enumerate(self.h.centers):
                def circle(center,radius): return [vec(add(center,add(mul(self.u,radius*math.cos(j*math.pi/32)),mul(self.v,radius*math.sin(j*math.pi/32))))) for j in range(65)]
                self.line(self.overlay,circle(c,self.h.radius),(.4,.8,1.),2); self.line(self.overlay,circle(add(c,delta),r),(1.,.75,.12),3)
                self.line(self.overlay,[vec(c),vec(add(c,delta))],(.3,1.,.4),2)
            self.line(self.overlay,[vec(add(c,delta)) for c in self.h.centers],(1.,.75,.12),2)
            self.status.setText(_fftr('Diámetro original %.5f → %.5f mm. Vista teórica; comprobar geometría CAD al aceptar.'%(2*self.h.radius,2*r)))
        except Exception as exc: self.status.setText(_fftr(str(exc)))
    def build(self):
        values=self.read()
        if self.cache is not None and self.cache[0]==values: return self.cache[1]
        result=edit(self.cad,self.source,self.h,*values); self.cache=(values,result); return result
    def check(self):
        try:
            s=self.build(); self.status.setText(_fftr('Geometría válida. %d caras; volumen %.5f mm³. Comprobación BOP correcta.'%(len(s.Faces),s.Volume)))
        except Exception as exc: self.status.setText(_fftr(str(exc))); message(exc); report(exc)
    def accept(self):
        try:
            o=self.doc.getObject(self.obj.Name)
            if o is None or App.ActiveDocument!=self.doc or source_shape(o).exportBrepToString()!=self.signature: raise ValueError('El sólido original cambió durante la edición.')
            delta,r=self.read()
            if math.sqrt(sum(x*x for x in delta))<1e-10 and abs(r-self.h.radius)<1e-10:
                self.cleanup(); Gui.Control.closeDialog(); return True
            s=self.build(); self.doc.openTransaction('FreeForm Tools 3D: editar taladro')
            try:
                result=self.doc.addObject('Part::Feature','FFT3DHoleEdit'); result.addProperty('App::PropertyString','FFT3DGeometry','FreeForm Tools 3D').FFT3DGeometry='AnalyticBRep'; result.setEditorMode('FFT3DGeometry',1)
                result.Shape=s; result.Label=o.Label+' — Taladro editado'; result.ViewObject.ShapeColor=o.ViewObject.ShapeColor; result.ViewObject.DisplayMode='Flat Lines'; self.doc.recompute()
                from freeform_tools_organic_policy import record_solid_warnings
                record_solid_warnings(result,result.Shape)
                if result.Shape.isNull() or not result.Shape.isValid(): raise ValueError('No se pudo guardar la modificación.')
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

class HoleCommand:
    def GetResources(self): return {'Accel':'J, D','Pixmap':os.path.join(common.ICONS,'hole.svg'),'MenuText':_fftr('Editar taladro cilíndrico pasante'),'ToolTip':_fftr('Desplaza o cambia el diámetro de un taladro interior pasante, seleccionando su pared o una arista circular completa.')}
    def IsActive(self): return App.ActiveDocument is not None and common.SESSION is None
    def Activated(self):
        panel=None
        try:
            if common.SESSION is not None or Gui.Control.activeDialog(): raise ValueError('Cierra primero el panel de tareas activo.')
            sels=Gui.Selection.getSelectionEx()
            if len(sels)!=1 or len(sels[0].SubElementNames)!=1: raise ValueError('Selecciona una pared cilíndrica interior o una arista circular de un taladro pasante.')
            o=sels[0].Object; name=sels[0].SubElementNames[0]
            if not (name.startswith('Face') or name.startswith('Edge')) or not name[4:].isdigit(): raise ValueError('Selecciona una cara o arista circular directamente en el sólido final.')
            panel=HolePanel(o,name); common.SESSION=panel; from freeform_tools_ui_help import compact_panel;compact_panel(panel);Gui.Control.showDialog(panel); panel.activate(); Gui.Selection.clearSelection()
        except Exception as exc:
            if panel is not None:
                panel.cleanup()
                try: Gui.Control.closeDialog()
                except Exception: pass
            message(exc); report(exc)
