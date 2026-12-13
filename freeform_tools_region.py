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

TYPE=RegionProxy.Type

class RegionPanel:
    color=MovePanel.color; line=MovePanel.line
    def __init__(self,o,edit):
        self.obj=o; self.doc=o.Document; self.edit=edit; self.live=source_shape(o)
        self.source=o.BaseBRep.copy() if edit else self.live.copy()
        self.bounds=CAD().bounds(self.source)
        self.initial=(str(o.RegionAxis),float(o.RegionStart),float(o.RegionEnd),float(o.RegionAngle),bool(o.ReverseEnd)) if edit else None
        self.view=Gui.activeDocument().activeView(); self.root=self.view.getSceneGraph(); self.overlay=None; self.closed=False
        axis,lo,hi,angle,reverse=self.initial or ('XYZ'[max(range(3),key=lambda i:self.bounds[i][1]-self.bounds[i][0])],30.,70.,0.,False)
        self.form=QtWidgets.QWidget(); self.form.setWindowTitle(_fftr('Secciones axiales y torsión con extremos protegidos')); layout=QtWidgets.QVBoxLayout(self.form)
        note=QtWidgets.QLabel(_fftr('Dos planos perpendiculares al eje global elegido. Giro 0°: solo crear cortes, también en cilindros y tubos con sección perforada conectada. Otro giro: el tramo central debe ser un prisma recto poligonal; los extremos se conservan rígidos, incluidos sus agujeros y redondeos.')); note.setWordWrap(True); layout.addWidget(note)
        self.form.setToolTip(_fftr((self.form.toolTip()+"\n\n"+note.text()).strip()));note.hide()
        row=QtWidgets.QFormLayout(); self.axis=QtWidgets.QComboBox(); self.axis.addItems(_fflist(['X','Y','Z'])); self.axis.setCurrentText(axis); row.addRow(_fftr('Eje global'),self.axis)
        self.low=MovePanel.spin(.01,99.99,lo,' %',3,1.); self.high=MovePanel.spin(.01,99.99,hi,' %',3,1.); self.angle=MovePanel.spin(-180.,180.,angle,' °',3,5.)
        row.addRow(_fftr('Primer corte'),self.low); row.addRow(_fftr('Segundo corte'),self.high); row.addRow(_fftr('Giro total'),self.angle); layout.addLayout(row)
        self.reverse=QtWidgets.QCheckBox(_fftr('Girar extremo de coordenada menor')); self.reverse.setChecked(reverse); layout.addWidget(self.reverse)
        self.status=QtWidgets.QLabel(); self.status.setWordWrap(True); layout.addWidget(self.status)
        self.preview=QtWidgets.QPushButton(_fftr('Calcular y previsualizar geometría CAD')); self.preview.clicked.connect(self.check); layout.addWidget(self.preview)
        for control in (self.low,self.high,self.angle): control.valueChanged.connect(self.redraw)
        self.axis.currentIndexChanged.connect(self.redraw); self.reverse.toggled.connect(self.redraw)
    def getStandardButtons(self):
        buttons=QtWidgets.QDialogButtonBox.Ok|QtWidgets.QDialogButtonBox.Cancel; return int(getattr(buttons,'value',buttons))
    def activate(self):
        self.overlay=coin.SoSeparator(); self.root.addChild(self.overlay); self.redraw()
    def values(self): return self.axis.currentIndex(),self.low.value(),self.high.value(),self.angle.value(),self.reverse.isChecked()
    def redraw(self,*args):
        if self.closed or self.overlay is None: return
        self.overlay.removeAllChildren(); pick=coin.SoPickStyle(); pick.style.setValue(coin.SoPickStyle.UNPICKABLE); self.overlay.addChild(pick)
        light=coin.SoLightModel(); light.model.setValue(coin.SoLightModel.BASE_COLOR); self.overlay.addChild(light)
        try:
            axis,lo,hi,a,rev=self.values(); x,y=stations(self.bounds,axis,lo,hi); others=[i for i in range(3) if i!=axis]
            for k,t in enumerate((x,y)):
                pts=[]
                for i,j in ((0,0),(1,0),(1,1),(0,1),(0,0)):
                    p=[0.,0.,0.]; p[axis]=t; p[others[0]]=self.bounds[others[0]][i]; p[others[1]]=self.bounds[others[1]][j]; pts.append(vec(p))
                self.line(self.overlay,pts,(1.,.7,.1) if k==(0 if rev else 1) and a else (.25,.8,1.),3)
            self.status.setText(_fftr('Cortes: %.5f y %.5f mm. Tramo: %.5f mm. La vista indica los planos; calcula la vista alámbrica CAD antes de aceptar.'%(x,y,y-x)))
        except Exception as exc: self.status.setText(_fftr(str(exc)))
    def check(self):
        try:
            for control in (self.low,self.high,self.angle): control.interpretText()
            self.redraw(); s=build_region(self.source,*self.values())
            self.status.setText(_fftr('Geometría válida: %d caras, %d aristas, %d vértices; volumen %.5f mm³. BOP correcto.'%(len(s.Faces),len(s.Edges),len(s.Vertexes),s.Volume)))
            try:
                for e in s.Edges: self.line(self.overlay,e.discretize(Number=33),(1.,.78,.13),2)
            except Exception as exc: report('Vista alámbrica: '+str(exc))
        except Exception as exc: self.status.setText(_fftr(str(exc))); message(exc); report(exc)
    def accept(self):
        try:
            for control in (self.low,self.high,self.angle): control.interpretText()
            o=self.doc.getObject(self.obj.Name)
            if o is None or App.ActiveDocument!=self.doc: raise ValueError('El documento original ya no está activo.')
            # Keep original shape handle, not a deep copy (isEqual compares TShape identity).
            current=source_shape(o)
            if not current.isEqual(self.live) and current.exportBrepToString()!=self.live.exportBrepToString():
                raise ValueError('La geometría cambió durante la edición.')
            axis,lo,hi,a,rev=self.values(); build_region(self.source,axis,lo,hi,a,rev)
            if self.edit and self.initial!=(str(o.RegionAxis),float(o.RegionStart),float(o.RegionEnd),float(o.RegionAngle),bool(o.ReverseEnd)): raise ValueError('Los parámetros cambiaron durante la edición.')
            self.doc.openTransaction('FreeForm Tools 3D: secciones axiales')
            try:
                if self.edit:
                    result=o; result.RegionAxis='XYZ'[axis]; result.RegionStart=lo; result.RegionEnd=hi; result.RegionAngle=a; result.ReverseEnd=rev
                else:
                    result=self.doc.addObject('Part::FeaturePython','FFT3DProtectedRegion'); RegionProxy(result,self.source,axis,lo,hi,a,rev); result.ViewObject.Proxy=0; result.Label=o.Label+' — Secciones axiales'; result.ViewObject.ShapeColor=o.ViewObject.ShapeColor; result.ViewObject.DisplayMode='Flat Lines'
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
        if self.overlay is not None:
            try: self.root.removeChild(self.overlay)
            except Exception: pass
            self.overlay=None
        if common.SESSION is self: common.SESSION=None

class RegionCommand:
    def GetResources(self): return {'Accel':'J, U','Pixmap':os.path.join(common.ICONS,'region.svg'),'MenuText':_fftr('Secciones axiales y torsión con extremos protegidos'),'ToolTip':_fftr('Dos cortes axiales; gira un extremo rígido conservando taladros y redondeos.')}
    def IsActive(self): return App.ActiveDocument is not None and common.SESSION is None
    def Activated(self):
        panel=None
        try:
            if hasattr(Gui.Control,'activeDialog') and Gui.Control.activeDialog(): raise ValueError('Cierra primero el panel de tareas activo.')
            sels=Gui.Selection.getSelectionEx()
            if not sels or any(s.Object!=sels[0].Object for s in sels): raise ValueError('Selecciona un único cuerpo sólido en el árbol.')
            o=sels[0].Object
            # If a visible Tip was selected, use its Body's final geometry.
            parent=getattr(o,'getParentGeoFeatureGroup',lambda:None)()
            if parent is not None and getattr(parent,'Tip',None)==o: o=parent
            edit=getattr(getattr(o,'Proxy',None),'Type',None)==TYPE and not any(s.SubElementNames for s in sels)
            panel=RegionPanel(o,edit); common.SESSION=panel; Gui.Control.showDialog(panel); panel.activate(); Gui.Selection.clearSelection()
        except Exception as exc:
            if panel is not None:
                panel.cleanup()
                try: Gui.Control.closeDialog()
                except Exception: pass
            message(exc); report(exc)
Gui.addCommand('FFT3D_ProtectedRegion',RegionCommand())
