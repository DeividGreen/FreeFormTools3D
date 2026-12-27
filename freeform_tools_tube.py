"""Task panel: edit circles, not the seam vertices of periodic surfaces."""
from freeform_tools_i18n import text as _fftr, texts as _fflist, add_choices as _ffchoices, choice as _ffchoice
import os,json,math
import FreeCAD as App
import FreeCADGui as Gui
from pivy import coin
import freeform_tools_commands as common
from freeform_tools_commands import QtWidgets,MovePanel,vec,message,report
from freeform_tools_solid_object import xyz
from freeform_tools_region_object import source_shape
from freeform_tools_tube_object import CAD,TubeProxy,TYPE,extract,build
from freeform_tools_tube_math import validate,rotate,section,extend,orient_centers,sampled_section_index
from freeform_tools_tube_gizmo import TubeGizmo

def source_object(o):
    parent=getattr(o,'getParentGeoFeatureGroup',lambda:None)()
    return parent if parent is not None and getattr(parent,'Tip',None)==o else o

def selected_section(rows,selection):
    samples=[]
    for e in selection:
        if e.ShapeType=='Edge': edges=[e]
        elif e.ShapeType=='Face' and type(e.Surface).__name__=='Plane': edges=e.Edges
        else: raise ValueError('Selecciona una arista del anillo, una cara extrema o el tubo en el árbol.')
        for edge in edges:
            # Loft may divide one exact circle into several B-spline arcs.
            samples.append([xyz(edge.valueAt(edge.FirstParameter+(edge.LastParameter-edge.FirstParameter)*i/16)) for i in range(17)])
    return sampled_section_index(rows,samples) if samples else 0

class TubePanel(TubeGizmo):
    def __init__(self,o,selection,mode=None):
        self.obj=o; self.doc=o.Document; self.live=source_shape(o); self.edit=getattr(getattr(o,'Proxy',None),'Type',None)==TYPE
        self.original=o.Sections if self.edit else None
        self.rows=validate(json.loads(self.original)) if self.edit else extract(o)
        self.index=selected_section(self.rows,selection); self.overlay=None; self.closed=False; self.loading=False; self.drag=None; self.callbacks=[]
        self.view=Gui.activeDocument().activeView(); self.root=self.view.getSceneGraph()
        self.form=QtWidgets.QWidget(); self.form.setWindowTitle(_fftr('Editar secciones circulares de tubo')); layout=QtWidgets.QVBoxLayout(self.form)
        note=QtWidgets.QLabel(_fftr('Secciones circulares completas: mueve el centro, inclina la normal o cambia los radios. El conducto interior se reconstruye junto al exterior. Selecciona una sección de la lista, un centro o una arista de anillo.'));note.setWordWrap(True);layout.addWidget(note)
        self.form.setToolTip(_fftr((self.form.toolTip()+"\n\n"+note.text()).strip()));note.hide()
        self.combo=QtWidgets.QComboBox();layout.addWidget(self.combo)
        self.mode=QtWidgets.QComboBox();self.mode.addItems(_fflist(['Mover centro (flechas XYZ)','Girar normal (aros XYZ)','Escalar ambos radios (tiradores)']));self.mode.setCurrentIndex(mode if mode in (0,1,2) else 0);layout.addWidget(self.mode)
        self.axis_check=QtWidgets.QCheckBox(_fftr('Mostrar eje central y centros de secciones'));self.axis_check.setChecked(True);layout.addWidget(self.axis_check)
        self.auto=QtWidgets.QCheckBox(_fftr('Autoorientar todas las secciones según los centros'));layout.addWidget(self.auto)
        hint=QtWidgets.QLabel(_fftr('Clic sobre un centro para elegir sección. Arrastra el manejador. Escala uniforme: ambos radios. Vista isométrica recomendada.'));hint.setWordWrap(True);layout.addWidget(hint)
        self.form.setToolTip(_fftr((self.form.toolTip()+"\n\n"+hint.text()).strip()));hint.hide()
        form=QtWidgets.QFormLayout(); self.center=[MovePanel.spin(-1e7,1e7,0,' mm',5,1) for _ in range(3)]
        for a,w in zip('XYZ',self.center):form.addRow(_fftr('Centro '+a),w)
        self.normal=[MovePanel.spin(-1.,1.,0,'',6,.1) for _ in range(3)]
        for a,w in zip('XYZ',self.normal):form.addRow(_fftr('Normal '+a),w)
        self.outer=MovePanel.spin(.0001,1e6,10,' mm',5,1);self.inner=MovePanel.spin(0,1e6,0,' mm',5,1)
        form.addRow(_fftr('Radio exterior'),self.outer);form.addRow(_fftr('Radio interior'),self.inner);layout.addLayout(form)
        self.inner.setEnabled(self.rows[0][3]>0)
        self.axis=QtWidgets.QComboBox();self.axis.addItems(_fflist(['X','Y','Z']));self.axis.setCurrentIndex(1)
        self.angle=MovePanel.spin(-180,180,90,' °',3,5)
        rot=QtWidgets.QHBoxLayout();rot.addWidget(self.axis);rot.addWidget(self.angle);b=QtWidgets.QPushButton(_fftr('Girar normal'));b.clicked.connect(self.turn);rot.addWidget(b);layout.addLayout(rot)
        self.insert_button=QtWidgets.QPushButton(_fftr('Insertar sección a mitad del tramo siguiente'));self.insert_button.clicked.connect(self.insert);layout.addWidget(self.insert_button)
        self.distance=MovePanel.spin(.001,1e6,20,' mm',4,1);row=QtWidgets.QFormLayout();row.addRow(_fftr('Longitud de prolongación'),self.distance);layout.addLayout(row)
        ext=QtWidgets.QHBoxLayout();self.front_button=QtWidgets.QPushButton(_fftr('Prolongar inicio'));self.front_button.clicked.connect(lambda:self.append(True));ext.addWidget(self.front_button);self.end_button=QtWidgets.QPushButton(_fftr('Prolongar final'));self.end_button.clicked.connect(lambda:self.append(False));ext.addWidget(self.end_button);layout.addLayout(ext)
        self.status=QtWidgets.QLabel();self.status.setWordWrap(True);layout.addWidget(self.status)
        b=QtWidgets.QPushButton(_fftr('Calcular vista CAD y validar'));b.clicked.connect(self.check);layout.addWidget(b)
        self.refresh(self.index);self.combo.currentIndexChanged.connect(self.change)
        for w in self.center+self.normal+[self.outer,self.inner]:w.valueChanged.connect(self.redraw)
        self.mode.currentIndexChanged.connect(self.mode_changed);self.axis_check.toggled.connect(self.redraw);self.auto.toggled.connect(self.auto_changed)
        if mode==3:
            if selection and self.index not in (0,len(self.rows)-1):raise ValueError('Para prolongar, selecciona una sección extrema.')
            (self.front_button if self.index==0 and selection else self.end_button).setFocus()
        elif mode==4:self.insert_button.setFocus()
    def getStandardButtons(self):
        b=QtWidgets.QDialogButtonBox.Ok|QtWidgets.QDialogButtonBox.Cancel;return int(getattr(b,'value',b))
    def fields(self):return self.center+self.normal+[self.outer,self.inner]
    def current(self):return (tuple(w.value() for w in self.center),tuple(w.value() for w in self.normal),self.outer.value(),self.inner.value())
    def snapshot(self):
        rows=list(self.rows);rows[self.index]=self.current();return orient_centers(rows) if self.auto.isChecked() else validate(rows)
    def store(self):self.rows=self.snapshot()
    def refresh(self,i):
        self.loading=True
        try:
            self.index=i;self.combo.clear()
            self.insert_button.setText(_fftr('Insertar sección a mitad del tramo anterior' if i==len(self.rows)-1 else 'Insertar sección a mitad del tramo siguiente'))
            for k,(c,n,r,h) in enumerate(self.rows):self.combo.addItem(_fftr('%d — (%.3f; %.3f; %.3f)'%(k+1,*c)))
            self.combo.setCurrentIndex(i);c,n,r,h=self.rows[i]
            for w,x in zip(self.fields(),(*c,*n,r,h)):w.setValue(x)
        finally:self.loading=False
        self.redraw()
    def change(self,i):
        if self.loading or i<0:return
        self.drag=None
        try:self.store();self.refresh(i)
        except Exception as e:
            old=self.combo.blockSignals(True);self.combo.setCurrentIndex(self.index);self.combo.blockSignals(old);message(e)
    def turn(self):
        try:
            if self.auto.isChecked():self.store();self.auto.setChecked(False)
            n=rotate(self.current()[1],self.axis.currentIndex(),self.angle.value());self.loading=True
            try:
                for w,x in zip(self.normal,n):w.setValue(x)
            finally:self.loading=False
            self.redraw()
        except Exception as e:message(e)
    def insert(self):
        try:
            self.store();i=min(self.index,len(self.rows)-2);rows=list(self.rows);rows.insert(i+1,section(rows[i],rows[i+1],.5));self.rows=orient_centers(rows) if self.auto.isChecked() else validate(rows);self.refresh(i+1)
        except Exception as e:message(e)
    def append(self,front):
        try:self.store();self.rows=validate(extend(self.rows,self.distance.value(),front));self.refresh(0 if front else len(self.rows)-1)
        except Exception as e:message(e)
    def redraw(self,*args):
        if self.loading or self.closed or self.overlay is None:return
        self.overlay.removeAllChildren();p=coin.SoPickStyle();p.style.setValue(coin.SoPickStyle.UNPICKABLE);self.overlay.addChild(p);l=coin.SoLightModel();l.model.setValue(coin.SoLightModel.BASE_COLOR);self.overlay.addChild(l)
        try:
            rows=self.snapshot()
            if self.auto.isChecked():self.rows=rows
            self.draw_controls(rows)
            self.status.setText(_fftr('%d secciones. Centro %d: (%.3f; %.3f; %.3f). Vista de control; calcula la geometría CAD antes de aceptar.'%(len(rows),self.index+1,*rows[self.index][0])))
        except Exception as e:self.status.setText(_fftr(str(e)))
    def check(self):
        try:
            for w in self.fields():w.interpretText()
            self.redraw();s=build(self.snapshot())
            self.status.setText(_fftr('Sólido válido: %d caras; volumen %.5f mm³. BOP correcto.'%(len(s.Faces),s.Volume)))
            for e in s.Edges:self.line(self.overlay,e.discretize(Number=33),(1.,.75,.12),2)
        except Exception as e:self.status.setText(_fftr(str(e)));message(e);report(e)
    def accept(self):
        try:
            for w in self.fields():w.interpretText()
            rows=self.snapshot();o=self.doc.getObject(self.obj.Name)
            if o is None or App.ActiveDocument!=self.doc:raise ValueError('El documento original no está activo.')
            s=source_shape(o)
            if not s.isEqual(self.live) and s.exportBrepToString()!=self.live.exportBrepToString():raise ValueError('La geometría cambió durante la edición.')
            if self.edit and o.Sections!=self.original:raise ValueError('Las secciones cambiaron durante la edición.')
            build(rows);self.doc.openTransaction('FreeForm Tools 3D: secciones circulares')
            try:
                if self.edit:result=o;result.Sections=json.dumps(rows)
                else:
                    result=self.doc.addObject('Part::FeaturePython','FFT3DCircularSections');TubeProxy(result,rows);result.ViewObject.Proxy=0;result.Label=o.Label+' — Secciones circulares';result.ViewObject.ShapeColor=o.ViewObject.ShapeColor;result.ViewObject.DisplayMode='Flat Lines'
                self.doc.recompute()
                if result.Status!='OK' or result.Shape.isNull() or not result.Shape.isValid():raise ValueError('No se pudo guardar: '+result.Status)
                if not self.edit:o.ViewObject.Visibility=False
                result.ViewObject.Visibility=True;self.doc.commitTransaction()
            except Exception:self.doc.abortTransaction();self.doc.recompute();raise
            Gui.Selection.clearSelection();self.cleanup();Gui.Control.closeDialog();return True
        except Exception as e:message(e);report(e);return False
    def reject(self):self.cleanup();Gui.Control.closeDialog();return True
    def cleanup(self):
        self.closed=True;self.drag=None
        from freeform_tools_drag_guard import uninstall
        uninstall(self)
        for kind,token in self.callbacks:
            try:self.view.removeEventCallbackPivy(kind,token)
            except Exception:pass
        self.callbacks=[]
        if self.overlay is not None:
            try:self.root.removeChild(self.overlay)
            except Exception:pass
            self.overlay=None
        if common.SESSION is self:common.SESSION=None
class TubeCommand:
    def __init__(self,mode=None):self.mode=mode
    def GetResources(self):return {'Accel':'J, H','Pixmap':os.path.join(common.ICONS,'tube.svg'),'MenuText':_fftr('Editar secciones circulares de tubo'),'ToolTip':_fftr('Desplazar, inclinar y escalar secciones circulares; insertar y prolongar extremos. J, H')}
    def IsActive(self):return App.ActiveDocument is not None and common.SESSION is None
    def Activated(self):
        panel=None
        try:
            if hasattr(Gui.Control,'activeDialog') and Gui.Control.activeDialog():raise ValueError('Cierra primero el panel de tareas activo.')
            sels=Gui.Selection.getSelectionEx()
            if not sels or any(s.Object!=sels[0].Object for s in sels):raise ValueError('Selecciona un único cilindro o tubo.')
            o=source_object(sels[0].Object)
            panel=TubePanel(o,[e for s in sels for e in s.SubObjects],self.mode);common.SESSION=panel;from freeform_tools_ui_help import compact_panel;compact_panel(panel);Gui.Control.showDialog(panel);panel.activate();Gui.Selection.clearSelection()
        except Exception as e:
            if panel is not None:
                panel.cleanup()
                try:Gui.Control.closeDialog()
                except Exception:pass
            message(e);report(e)
