"""Axial cut and protected-end twist task panel for external CAD solids."""
from freeform_tools_i18n import text as _fftr, texts as _fflist, add_choices as _ffchoices, choice as _ffchoice
import os
import FreeCAD as App
import FreeCADGui as Gui
from pivy import coin
import freeform_tools_commands as common
from freeform_tools_commands import MovePanel, QtWidgets, vec, message, report
from freeform_tools_region_object import CAD, RegionProxy, source_shape, build_region
from freeform_tools_region_math import stations
from freeform_tools_axial_controls import AxialControls

TYPE=RegionProxy.Type

class RegionPanel:
    color=MovePanel.color; line=MovePanel.line
    def __init__(self,o,edit):
        self.obj=o; self.doc=o.Document; self.edit=edit; self.live=source_shape(o)
        self.source=o.BaseBRep.copy() if edit else self.live.copy()
        self.base_key=o.BaseBRep.exportBrepToString() if edit else None
        self.bounds=CAD().bounds(self.source)
        self.initial=(str(o.RegionAxis),float(o.RegionStart),float(o.RegionEnd),float(o.RegionAngle),bool(o.ReverseEnd)) if edit else None
        self.view=Gui.activeDocument().activeView(); self.root=self.view.getSceneGraph(); self.overlay=None; self.closed=False; self.cache=None
        axis,lo,hi,angle,reverse=self.initial or ('XYZ'[max(range(3),key=lambda i:self.bounds[i][1]-self.bounds[i][0])],30.,70.,0.,False)
        self.form=QtWidgets.QWidget(); self.form.setWindowTitle(_fftr('Secciones axiales y torsión con extremos protegidos')); layout=QtWidgets.QVBoxLayout(self.form)
        note=QtWidgets.QLabel(_fftr('Dos planos perpendiculares al eje global elegido. Giro 0°: solo crear cortes. Para torsionar se reconstruye únicamente el tramo central; se conservan las superficies de los extremos protegidos. Admite secciones curvas, perforadas o múltiples si la unión es válida.')); note.setWordWrap(True); layout.addWidget(note)
        self.form.setToolTip(_fftr((self.form.toolTip()+"\n\n"+note.text()).strip()));note.hide()
        row=QtWidgets.QFormLayout(); self.axis=QtWidgets.QComboBox(); self.axis.addItems(_fflist(['X','Y','Z'])); self.axis.setCurrentText(axis); row.addRow(_fftr('Eje global'),self.axis)
        self.sections=AxialControls(self,row,('Primer corte','Segundo corte'),(lo,hi),self.section_frame,self.bounds,(.01,99.99))
        self.angle=MovePanel.spin(-180.,180.,angle,' °',3,5.)
        row.addRow(_fftr('Giro total'),self.angle); layout.addLayout(row)
        self.reverse=QtWidgets.QCheckBox(_fftr('Girar extremo de coordenada menor')); self.reverse.setChecked(reverse); layout.addWidget(self.reverse)
        self.status=QtWidgets.QLabel(); self.status.setWordWrap(True); layout.addWidget(self.status)
        self.preview=QtWidgets.QPushButton(_fftr('Calcular y previsualizar geometría CAD')); self.preview.clicked.connect(self.check); layout.addWidget(self.preview)
        self.angle.valueChanged.connect(self.redraw)
        self.axis.currentIndexChanged.connect(self.sections.reset_drag)
        self.axis.currentIndexChanged.connect(self.redraw); self.reverse.toggled.connect(self.redraw)
    def getStandardButtons(self):
        buttons=QtWidgets.QDialogButtonBox.Ok|QtWidgets.QDialogButtonBox.Cancel; return int(getattr(buttons,'value',buttons))
    def activate(self):
        self.overlay=coin.SoSeparator(); self.root.addChild(self.overlay); self.sections.activate(); self.redraw()
    def section_frame(self):
        axis=self.axis.currentIndex();lo,hi=self.bounds[axis]
        base=[(a+b)/2 for a,b in self.bounds];base[axis]=lo
        direction=[0.,0.,0.];direction[axis]=1.
        return base,direction,hi-lo
    def values(self): return self.axis.currentIndex(),*self.sections.values(),self.angle.value(),self.reverse.isChecked()
    def redraw(self,*args):
        self.cache=None
        if self.closed or self.overlay is None: return
        self.overlay.removeAllChildren(); pick=coin.SoPickStyle(); pick.style.setValue(coin.SoPickStyle.UNPICKABLE); self.overlay.addChild(pick)
        light=coin.SoLightModel(); light.model.setValue(coin.SoLightModel.BASE_COLOR); self.overlay.addChild(light)
        try:
            self.sections.draw()
            axis,lo,hi,a,rev=self.values(); x,y=stations(self.bounds,axis,lo,hi)
            self.status.setText(_fftr('Coordenadas globales de corte: %.5f y %.5f mm. Tramo: %.5f mm. Calcula la vista alámbrica CAD antes de aceptar.'%(x,y,y-x)))
        except Exception as exc: self.status.setText(_fftr(str(exc)))
    def calculate(self):
        self.sections.commit(); self.angle.interpretText()
        key=self.values()
        if self.cache is None or self.cache[0]!=key:self.cache=(key,build_region(self.source,*key))
        return self.cache[1]
    def check(self):
        try:
            self.sections.commit(); self.angle.interpretText()
            cached=self.cache; self.redraw(); self.cache=cached; s=self.calculate()
            self.status.setText(_fftr('Geometría válida: %d caras, %d aristas, %d vértices; volumen %.5f mm³. BOP correcto.'%(len(s.Faces),len(s.Edges),len(s.Vertexes),s.Volume)))
            try:
                for e in s.Edges: self.line(self.overlay,e.discretize(Number=33),(1.,.78,.13),2)
            except Exception as exc: report('Vista alámbrica: '+str(exc))
        except Exception as exc: self.status.setText(_fftr(str(exc))); message(exc); report(exc)
    def accept(self):
        try:
            self.sections.commit(); self.angle.interpretText()
            o=self.doc.getObject(self.obj.Name)
            if o is None or App.ActiveDocument!=self.doc: raise ValueError('El documento original ya no está activo.')
            # Keep original shape handle, not a deep copy (isEqual compares TShape identity).
            current=source_shape(o)
            if not current.isEqual(self.live) and current.exportBrepToString()!=self.live.exportBrepToString():
                raise ValueError('La geometría cambió durante la edición.')
            axis,lo,hi,a,rev=self.values(); shape=self.calculate()
            if self.edit and self.base_key!=o.BaseBRep.exportBrepToString(): raise ValueError('La geometría base cambió durante la edición.')
            if self.edit and self.initial!=(str(o.RegionAxis),float(o.RegionStart),float(o.RegionEnd),float(o.RegionAngle),bool(o.ReverseEnd)): raise ValueError('Los parámetros cambiaron durante la edición.')
            self.doc.openTransaction('FreeForm Tools 3D: secciones axiales')
            try:
                if self.edit:
                    result=o; result.RegionAxis='XYZ'[axis]; result.RegionStart=lo; result.RegionEnd=hi; result.RegionAngle=a; result.ReverseEnd=rev
                else:
                    result=self.doc.addObject('Part::FeaturePython','FFT3DProtectedRegion'); RegionProxy(result,self.source,axis,lo,hi,a,rev); result.ViewObject.Proxy=0; result.Label=o.Label+' — Secciones axiales'; result.ViewObject.ShapeColor=o.ViewObject.ShapeColor; result.ViewObject.DisplayMode='Flat Lines'
                result.Proxy.stage_validated(result,self.base_key if self.edit else result.BaseBRep.exportBrepToString(),(axis,lo,hi,a,rev),shape)
                self.doc.recompute()
                if result.Status!='OK' or result.Shape.isNull() or not result.Shape.isValid(): raise ValueError('No se pudo guardar el sólido: '+result.Status)
                if not self.edit: o.ViewObject.Visibility=False
                result.ViewObject.Visibility=True; self.doc.commitTransaction()
            except Exception: self.doc.abortTransaction(); self.doc.recompute(); raise
            Gui.Selection.clearSelection(); self.cleanup(); Gui.Control.closeDialog(); return True
        except Exception as exc: message(exc); report(exc); return False
    def reject(self): self.cleanup(); Gui.Control.closeDialog(); return True
    def cleanup(self):
        self.closed=True
        self.sections.cleanup()
        if self.overlay is not None:
            try: self.root.removeChild(self.overlay)
            except Exception: pass
            self.overlay=None
        if common.SESSION is self: common.SESSION=None

class RegionCommand:
    def GetResources(self): return {'Accel':'J, U','Pixmap':os.path.join(common.ICONS,'region.svg'),'MenuText':_fftr('Secciones axiales y torsión con extremos protegidos'),'ToolTip':_fftr('Dos cortes axiales en sólidos o mallas; gira un extremo rígido conservando su forma.')}
    def IsActive(self): return App.ActiveDocument is not None and common.SESSION is None
    def Activated(self):
        panel=None
        try:
            if hasattr(Gui.Control,'activeDialog') and Gui.Control.activeDialog(): raise ValueError('Cierra primero el panel de tareas activo.')
            sels=Gui.Selection.getSelectionEx()
            if not sels or any(s.Object!=sels[0].Object for s in sels): raise ValueError('Selecciona un único sólido CAD o una malla en el árbol.')
            o=sels[0].Object
            if 'Mesh' in getattr(o,'PropertiesList',()):
                from freeform_tools_mesh_cad import is_mesh
                if is_mesh(o):
                    from freeform_tools_mesh_region import MeshRegionPanel
                    panel=MeshRegionPanel(o); common.SESSION=panel; from freeform_tools_ui_help import compact_panel;compact_panel(panel);Gui.Control.showDialog(panel); panel.activate(); Gui.Selection.clearSelection()
                    return
            # If a visible Tip was selected, use its Body's final geometry.
            parent=getattr(o,'getParentGeoFeatureGroup',lambda:None)()
            if parent is not None and getattr(parent,'Tip',None)==o: o=parent
            edit=getattr(getattr(o,'Proxy',None),'Type',None)==TYPE and not any(s.SubElementNames for s in sels)
            panel=RegionPanel(o,edit); common.SESSION=panel; from freeform_tools_ui_help import compact_panel;compact_panel(panel);Gui.Control.showDialog(panel); panel.activate(); Gui.Selection.clearSelection()
        except Exception as exc:
            if panel is not None:
                panel.cleanup()
                try: Gui.Control.closeDialog()
                except Exception: pass
            message(exc); report(exc)
Gui.addCommand('FFT3D_ProtectedRegion',RegionCommand())
