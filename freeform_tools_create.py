"""Direct spatial polyline creation; no document changes until acceptance."""
from freeform_tools_i18n import text as _fftr, texts as _fflist, add_choices as _ffchoices, choice as _ffchoice
import FreeCAD as App
import FreeCADGui as Gui
from pivy import coin
import os
import freeform_tools_commands as common
from freeform_tools_commands import QtWidgets, tup, vec, message, report, make_wire
from freeform_tools_math import plane_point, absolute_point, check_new_point, view_plane

class CreatePanel:
    def __init__(self, doc, extension=None):
        self.doc=doc; self.view=Gui.activeDocument().activeView()
        self.root=self.view.getSceneGraph(); self.overlay=None; self.callbacks=[]
        self.closed=False; self.points=[]; self.candidate=None
        self.extension=extension; self.minimum=0; self.auto_normal=2; self.timer=None
        if extension is not None:
            self.points=[tup(p) for p in extension.world]
            if extension.reverse: self.points.reverse()
            self.minimum=len(self.points)
        self.form=QtWidgets.QWidget(); self.form.setWindowTitle(_fftr('Dibujar trayectoria 3D'))
        layout=QtWidgets.QVBoxLayout(self.form)
        layout.addWidget(QtWidgets.QLabel(_fftr('<b>FreeForm Tools 3D · BETA 0.26.24</b>')))
        hint=QtWidgets.QLabel(_fftr('Añade puntos con clics o XYZ. Automático sigue las vistas principales y conserva el último plano en vistas oblicuas. Aceptar confirma la trayectoria.')); hint.setWordWrap(True); layout.addWidget(hint)
        self.form.setToolTip(_fftr((self.form.toolTip()+"\n\n"+hint.text()).strip()));hint.hide()
        self.clicks=QtWidgets.QCheckBox(_fftr('Dibujar con clic izquierdo en la vista 3D')); self.clicks.setChecked(True); layout.addWidget(self.clicks)
        grid=QtWidgets.QFormLayout(); self.plane=QtWidgets.QComboBox(); self.plane.addItems(_fflist(['Automático según vista','XY (Z fijo)','XZ (Y fijo)','YZ (X fijo)'])); grid.addRow(_fftr('Plano de dibujo'),self.plane)
        self.effective=QtWidgets.QLabel(); grid.addRow(_fftr('Plano activo'),self.effective)
        self.follow=QtWidgets.QCheckBox(_fftr('Plano por el último punto (origen si vacío)')); self.follow.setChecked(True); grid.addRow(_fftr(self.follow))
        self.offset=self.spin(); grid.addRow(_fftr('Cota del plano (mm)'),self.offset)
        self.snap=QtWidgets.QCheckBox(_fftr('Ajustar clics a múltiplos globales de')); self.step=self.spin(1.,.001,10000.,3); row=QtWidgets.QHBoxLayout(); row.addWidget(self.snap); row.addWidget(self.step); grid.addRow(_fftr(row)); layout.addLayout(grid)
        self.cursor=QtWidgets.QLabel(_fftr('Cursor: —')); self.cursor.setWordWrap(True); layout.addWidget(self.cursor)
        self.mode=QtWidgets.QComboBox(); self.mode.addItems(_fflist(['XYZ globales absolutas','ΔXYZ desde el último punto'])); layout.addWidget(self.mode)
        fields=QtWidgets.QFormLayout(); self.fields=[]
        for name in 'XYZ':
            f=self.spin(); self.fields.append(f); fields.addRow(_fftr(name),f)
        layout.addLayout(fields)
        add=QtWidgets.QPushButton(_fftr('Añadir punto por XYZ')); add.clicked.connect(self.add_numeric); layout.addWidget(add)
        self.table=QtWidgets.QPlainTextEdit(); self.table.setReadOnly(True); self.table.setMaximumHeight(115); layout.addWidget(self.table)
        self.number_check=QtWidgets.QCheckBox(_fftr('Mostrar numeración de vértices')); layout.addWidget(self.number_check); self.number_check.toggled.connect(lambda *_:self.redraw())
        self.undo=QtWidgets.QPushButton(_fftr('Quitar último punto')); self.undo.clicked.connect(self.remove_last); layout.addWidget(self.undo)
        self.label=QtWidgets.QLineEdit(extension.obj.Label if extension else 'Trayectoria 3D'); self.label.setReadOnly(extension is not None); layout.addWidget(QtWidgets.QLabel(_fftr('Nombre de la trayectoria'))); layout.addWidget(self.label)
        self.status=QtWidgets.QLabel(_fftr('Cambia de vista o selecciona un plano manualmente.')); self.status.setWordWrap(True); layout.addWidget(self.status)
        for control,signal in [(self.clicks,'toggled'),(self.plane,'currentIndexChanged'),(self.follow,'toggled'),(self.offset,'valueChanged'),(self.snap,'toggled'),(self.step,'valueChanged')]:
            getattr(control,signal).connect(self.settings_changed)
        self.mode.currentIndexChanged.connect(self.reset_fields)
        for f in self.fields: f.valueChanged.connect(self.numeric_preview)
        self.settings_changed(); self.reset_fields(); self.refresh()

    def spin(self,value=0.,minimum=-1e8,maximum=1e8,decimals=4):
        f=QtWidgets.QDoubleSpinBox(); f.setDecimals(decimals); f.setRange(minimum,maximum); f.setSingleStep(1.); f.setSuffix(' mm'); f.setKeyboardTracking(False); f.setValue(value); return f

    def getStandardButtons(self):
        buttons=QtWidgets.QDialogButtonBox.Ok | QtWidgets.QDialogButtonBox.Cancel
        return int(getattr(buttons,'value',buttons))

    def normal(self):
        idx=self.plane.currentIndex()
        return self.auto_normal if idx==0 else (2,1,0)[idx-1]

    def sync_plane(self,*args):
        if self.closed or self.plane.currentIndex()!=0: return
        if App.ActiveDocument!=self.doc: return
        try:
            direction=self.view.getCameraOrientation().multVec(App.Vector(0,0,1))
            new=view_plane(tup(direction),self.auto_normal)
            if new!=self.auto_normal:
                self.auto_normal=new; self.settings_changed()
        except Exception as e:
            if not getattr(self,'camera_error',False):
                self.camera_error=True; report(e); self.status.setText(_fftr('No se pudo detectar la vista; selecciona el plano manualmente.'))


    def settings_changed(self,*args):
        if self.plane.currentIndex()!=0: self.auto_normal=self.normal()
        self.effective.setText(_fftr(('YZ (X fijo)','XZ (Y fijo)','XY (Z fijo)')[self.normal()])); self.offset.setEnabled(not self.follow.isChecked()); self.step.setEnabled(self.snap.isChecked())
        if self.follow.isChecked():
            old=self.offset.blockSignals(True); self.offset.setValue(self.points[-1][self.normal()] if self.points else 0.); self.offset.blockSignals(old)
        self.candidate=None; self.cursor.setText(_fftr('Cursor: —')); self.redraw()

    def reset_fields(self,*args):
        vals=(0.,0.,0.) if self.mode.currentIndex() or not self.points else self.points[-1]
        for f,v in zip(self.fields,vals):
            old=f.blockSignals(True); f.setValue(v); f.blockSignals(old)
        self.candidate=None; self.redraw()

    def numeric_point(self): return absolute_point([f.value() for f in self.fields],self.points[-1] if self.points else None,self.mode.currentIndex()==1)

    def numeric_preview(self,*args):
        try: self.candidate=self.numeric_point(); self.redraw()
        except Exception as e: self.status.setText(_fftr(str(e)))

    def add_numeric(self,*args):
        try:
            for f in self.fields: f.interpretText()
            self.add_point(self.numeric_point())
        except Exception as e: self.status.setText(_fftr(str(e)))

    def add_point(self,p):
        check_new_point(self.points,p); self.points.append(tuple(p)); self.refresh(); self.settings_changed(); self.reset_fields(); self.status.setText(_fftr('Punto añadido. Continúa o pulsa Aceptar.'))

    def remove_last(self,*args):
        if len(self.points)<=self.minimum: return
        self.points.pop()
        self.refresh(); self.settings_changed(); self.reset_fields(); self.status.setText(_fftr('Último punto eliminado.'))

    def refresh(self):
        self.undo.setEnabled(len(self.points)>self.minimum); self.table.setPlainText('\n'.join('%d:  %.4f, %.4f, %.4f' % (i+1,*p) for i,p in enumerate(self.points)) or 'Todavía no hay puntos.'); self.redraw()

    def activate(self):
        self.overlay=coin.SoSeparator(); self.root.addChild(self.overlay)
        pick=coin.SoPickStyle(); pick.style.setValue(coin.SoPickStyle.UNPICKABLE); self.overlay.addChild(pick)
        light=coin.SoLightModel(); light.model.setValue(coin.SoLightModel.BASE_COLOR); self.overlay.addChild(light)
        # Separate retained scene nodes: only field values change during motion.
        self.geometry=[]
        for c,kind in [((1.,.78,.13),'line'),((1.,.78,.13),'points'),((.35,.8,1.),'line'),((.35,.8,1.),'points')]:
            sep=coin.SoSeparator(); col=coin.SoBaseColor(); col.rgb.setValue(*c); sep.addChild(col)
            style=coin.SoDrawStyle(); style.lineWidth.setValue(3.); style.pointSize.setValue(8.); sep.addChild(style)
            coord=coin.SoCoordinate3(); sep.addChild(coord)
            shape=coin.SoLineSet() if kind=='line' else coin.SoPointSet(); sep.addChild(shape)
            switch=coin.SoSwitch(); switch.addChild(sep); switch.whichChild.setValue(-1); self.overlay.addChild(switch)
            self.geometry.append((switch,coord,shape,kind))
        self.label_overlay=coin.SoSeparator(); self.overlay.addChild(self.label_overlay); self._label_key=None
        for event,cb in ((coin.SoMouseButtonEvent,self.mouse),(coin.SoLocation2Event,self.motion)):
            kind=event.getClassTypeId(); token=self.view.addEventCallbackPivy(kind,cb); self.callbacks.append((kind,token))
        self.sync_plane()
        self.timer=common.QtCore.QTimer(self.form); self.timer.setInterval(100); self.timer.timeout.connect(self.sync_plane); self.timer.start()
        self.redraw()

    def draw(self,item,points):
        switch,coord,shape,kind=item
        if len(points)<(2 if kind=='line' else 1): switch.whichChild.setValue(-1); return
        coord.point.setValues(0,len(points),points)
        if kind=='line': shape.numVertices.setValue(len(points))
        else: shape.numPoints.setValue(len(points))
        switch.whichChild.setValue(0)

    def redraw(self):
        if self.closed or self.overlay is None: return
        self.draw(self.geometry[0],self.points); self.draw(self.geometry[1],self.points)
        self.draw(self.geometry[2],[self.points[-1],self.candidate] if self.points and self.candidate is not None else [])
        self.draw(self.geometry[3],[self.candidate] if self.candidate is not None else [])
        key=tuple(self.points) if self.number_check.isChecked() else ()
        if key!=self._label_key:
            self.label_overlay.removeAllChildren(); self._label_key=key
            if key:
                from freeform_tools_vertex_labels import draw_labels
                draw_labels(self.label_overlay,[vec(p) for p in key])

    def from_event(self,event):
        self.sync_plane()
        pos=event.getPosition().getValue(); a,b=self.view.projectPointToLine(int(pos[0]),int(pos[1]))
        return plane_point(tup(a),tup(b),self.normal(),self.offset.value(),self.step.value() if self.snap.isChecked() else 0.)

    def mouse(self,cb):
        if self.closed or not self.clicks.isChecked() or App.ActiveDocument!=self.doc: return
        try:
            event=cb.getEvent()
            if event.getButton()!=coin.SoMouseButtonEvent.BUTTON1 or event.getState()!=coin.SoButtonEvent.DOWN: return
            if event.wasCtrlDown() or event.wasShiftDown() or event.wasAltDown(): return
            cb.setHandled(); p=self.from_event(event)
            if p is None: self.status.setText(_fftr('Plano casi de canto: gira la vista, cambia de plano o usa XYZ.')); return
            self.add_point(p)
        except Exception as e: self.status.setText(_fftr(str(e))); report(e)

    def motion(self,cb):
        if self.closed or not self.clicks.isChecked() or App.ActiveDocument!=self.doc: return
        try:
            self.candidate=self.from_event(cb.getEvent())
            self.cursor.setText(_fftr('Cursor XYZ: %.3f, %.3f, %.3f mm' % self.candidate if self.candidate is not None else 'Plano casi de canto: cambia la vista o el plano.')); self.redraw()
        except Exception as e: self.status.setText(_fftr(str(e)))

    def accept(self):
        try:
            if App.ActiveDocument!=self.doc: raise ValueError('Activa el documento original antes de aceptar.')
            if len(self.points)<2: raise ValueError('Añade al menos dos puntos confirmados. Los campos XYZ no se añaden hasta pulsar Añadir punto.')
            if self.extension:
                if len(self.points)<=self.minimum: raise ValueError('Añade al menos un punto nuevo.')
                points=list(reversed(self.points)) if self.extension.reverse else self.points
                o=self.extension.commit(points,'FreeForm Tools 3D: prolongar trayectoria')
            else:
                o=make_wire(self.doc,[vec(p) for p in self.points],self.label.text().strip() or 'Trayectoria 3D')
        except Exception as e: message(e); return False
        self.cleanup(); Gui.Control.closeDialog()
        try: Gui.Selection.clearSelection(); Gui.Selection.addSelection(o); self.view.fitAll()
        except Exception: pass
        return True

    def reject(self): self.cleanup(); Gui.Control.closeDialog(); return True

    def cleanup(self):
        if self.closed: return
        self.closed=True
        if self.timer is not None: self.timer.stop()
        for kind,token in self.callbacks:
            try: self.view.removeEventCallbackPivy(kind,token)
            except Exception: pass
        self.callbacks=[]
        if self.overlay is not None:
            try: self.root.removeChild(self.overlay)
            except Exception: pass
            self.overlay=None
        if common.SESSION is self: common.SESSION=None

class CreateCommand:
    def GetResources(self): return {'Pixmap':os.path.join(common.ICONS,'create.svg'),'MenuText':_fftr('Dibujar trayectoria 3D'),'ToolTip':_fftr('Dibuja una polilínea espacial mediante planos XY/XZ/YZ o coordenadas absolutas y relativas.')}
    def IsActive(self): return App.ActiveDocument is not None and common.SESSION is None
    def Activated(self):
        panel=None
        try:
            if hasattr(Gui.Control,'activeDialog') and Gui.Control.activeDialog(): raise ValueError('Cierra primero el panel de tareas activo.')
            panel=CreatePanel(App.ActiveDocument); common.SESSION=panel
            Gui.Selection.clearSelection(); Gui.Control.showDialog(panel); panel.activate()
        except Exception as e:
            if panel is not None:
                panel.cleanup()
                try: Gui.Control.closeDialog()
                except Exception: pass
            message(e); report(e)

Gui.addCommand('FFT3D_CreateWire',CreateCommand())
