"""Exact or experimental smooth UV subdivision; legacy cutting is unchanged."""
from freeform_tools_i18n import text as _fftr, texts as _fflist, add_choices as _ffchoices, choice as _ffchoice
import FreeCAD as App
import FreeCADGui as Gui
from pivy import coin
import freeform_tools_commands as common
from freeform_tools_commands import QtWidgets,message,report
from freeform_tools_curved_extrude import CurvedExtrudePanel
from freeform_tools_curved_object import checked_shape
from freeform_tools_uv_object import build_uv_mode
from freeform_tools_uv_core import MAX_DIVISIONS,MAX_FACES
from freeform_tools_inset_object import save_result

class UVPanel(CurvedExtrudePanel):
    def __init__(self,o,names=()):
        self.obj=o;self.doc=o.Document;self.source=checked_shape(o,organic=True);self.signature=self.source.exportBrepToString()
        self.selected=tuple(sorted({int(n[4:])-1 for n in names if n.startswith('Face') and n[4:].isdigit()}))
        self.manual=tuple(sorted({int(n[4:])-1 for n in names if n.startswith('Edge') and n[4:].isdigit()}))
        if names and (any(not (n.startswith(('Face','Edge')) and n[4:].isdigit()) for n in names) or any(not 0<=i<len(self.source.Faces) for i in self.selected) or any(not 0<=i<len(self.source.Edges) for i in self.manual)):
            raise ValueError('Para UV selecciona caras, aristas a proteger o un sólido en el árbol.')
        self.view=Gui.activeDocument().activeView();self.root=self.view.getSceneGraph();self.overlay=None;self.closed=False;self.cache=None
        self.form=QtWidgets.QWidget();self.form.setWindowTitle(_fftr('Subdivisión CAD U/V — exacta o suave'));layout=QtWidgets.QVBoxLayout(self.form)
        note=QtWidgets.QLabel(_fftr('U/V son parámetros locales. Exacta conserva la geometría. Suave subdivide primero y modifica después la retícula compatible de todo el sólido; puede cambiar volumen y dimensiones. En cilindros completos sin protección redondea las tapas de forma circular; otras superficies curvas usan relajación, sin eliminar crestas. Crea una copia BRep validada.'));note.setWordWrap(True);layout.addWidget(note)
        self.form.setToolTip(_fftr((self.form.toolTip()+"\n\n"+note.text()).strip()));note.hide()
        row=QtWidgets.QFormLayout();self.mode=QtWidgets.QComboBox();self.mode.addItem(_fftr('Exacta (sin modificar geometría)'),'exact');self.mode.addItem(_fftr('Con suavizado'),'smooth');self.mode.setCurrentIndex(1 if self.manual else 0);row.addRow(_fftr('Modo'),self.mode);self.scope=QtWidgets.QComboBox()
        if self.selected:self.scope.addItem(_fftr('Caras seleccionadas'),'selected')
        self.scope.addItem(_fftr('Todas las caras curvas'),'curved');self.scope.addItem(_fftr('Todas las caras del sólido'),'all')
        if not self.selected and not any(type(f.Surface).__name__!='Plane' for f in self.source.Faces):self.scope.setCurrentIndex(self.scope.count()-1)
        row.addRow(_fftr('Región de los cortes'),self.scope)
        self.u=QtWidgets.QSpinBox();self.v=QtWidgets.QSpinBox()
        for w in (self.u,self.v):w.setRange(1,MAX_DIVISIONS);w.setValue(2)
        row.addRow(_fftr('Divisiones U (regiones)'),self.u);row.addRow(_fftr('Divisiones V (regiones)'),self.v)
        self.strength=QtWidgets.QSpinBox();self.strength.setRange(0,100);self.strength.setSuffix(' %');self.strength.setValue(50);row.addRow(_fftr('Intensidad de suavizado'),self.strength)
        self.protect=QtWidgets.QCheckBox(_fftr('Proteger aristas pronunciadas'));self.protect.setChecked(True);row.addRow(_fftr(self.protect))
        self.angle=QtWidgets.QSpinBox();self.angle.setRange(1,90);self.angle.setValue(30);self.angle.setSuffix(' °');row.addRow(_fftr('Umbral de protección'),self.angle)
        self.extra=QtWidgets.QCheckBox(_fftr('Refinamiento adicional ortogonal (lento)'));self.extra.setChecked(False);self.extra.setToolTip(_fftr('Solo para sólidos planos con preparación ortogonal, sin aristas protegidas. Puede consumir mucha memoria y tiempo; no añade caras ni relaja tolerancias.'));row.addRow(_fftr(self.extra))
        self.manual_note=QtWidgets.QLabel((_fftr(('%d aristas preseleccionadas: '%len(self.manual)+', '.join('Edge%d'%(i+1) for i in self.manual)+'. Se subdividirán igualmente; lo que se conserva es la cresta, no una arista única.') if self.manual else 'Para fijar aristas manualmente, selecciónalas antes de abrir J, V. Se subdividirán igualmente; lo que se conserva es la cresta.')));self.manual_note.setWordWrap(True);row.addRow(_fftr(self.manual_note))
        layout.addLayout(row)
        self.status=QtWidgets.QLabel();self.status.setWordWrap(True);layout.addWidget(self.status)
        b=QtWidgets.QPushButton(_fftr('Calcular vista CAD y validar'));b.clicked.connect(self.check);layout.addWidget(b)
        self.scope.currentIndexChanged.connect(self.redraw);self.u.valueChanged.connect(self.redraw);self.v.valueChanged.connect(self.redraw)
        self.mode.currentIndexChanged.connect(self.redraw);self.strength.valueChanged.connect(self.redraw);self.protect.toggled.connect(self.redraw);self.angle.valueChanged.connect(self.redraw);self.extra.toggled.connect(self.redraw);self.update_controls()
    def ids(self):
        mode=self.scope.currentData()
        if mode=='selected':return self.selected
        return tuple(i for i,f in enumerate(self.source.Faces) if mode=='all' or type(f.Surface).__name__!='Plane')
    def values(self):return self.ids(),self.u.value(),self.v.value(),self.mode.currentData(),self.strength.value()/100.,self.protect.isChecked(),self.angle.value(),self.manual,self.extra.isEnabled() and self.extra.isChecked()
    def update_controls(self):
        enabled=self.mode.currentData()=='smooth';self.strength.setEnabled(enabled);self.protect.setEnabled(enabled);self.angle.setEnabled(enabled and self.protect.isChecked());self.manual_note.setEnabled(enabled);self.extra.setEnabled(enabled and not self.protect.isChecked() and not self.manual and self.scope.currentData()=='all' and all(type(f.Surface).__name__=='Plane' for f in self.source.Faces))
    def result_text(self,s,info):
        text=_fftr('Sólido validado. %d → %d caras; %d aristas; %d vértices. Volumen %.8g → %.8g mm³.'%(info['before'],info['after'],len(s.Edges),len(s.Vertexes),info['volume_before'],info['volume_after']))
        if info.get('warnings'):text+='\nAvisos: '+'; '.join(info['warnings'])
        if info.get('mode')=='smooth':
            if info.get('method')=='cylinder_round':
                text+=_fftr('\nRedondeo circular CAD de ambas tapas: radio %.6g mm. Ángulo máximo %.5f°. Retícula curva U=%d, V=%d; núcleo de cada tapa %d × %d y %d regiones cuadrangulares en total por tapa.'%((info['radius'],info['max_angle'])+info['actual_uv']+info['cap_uv']+(info['cap_regions'],)))
                return text
            text+=_fftr('\nSuavizado: %d aristas protegidas; ajuste %.6g mm.'%(info.get('protected',0),info.get('error',0.)))
            if not info.get('movement'):text+=_fftr(' Sin desplazamiento apreciable (protección o retícula regular). ')
            elif info.get('method')=='organic-relax':text+=_fftr(' Relajación orgánica sobre los contornos CAD reales.')
            elif info.get('method')=='relax':
                text+=_fftr(' Relajación de superficies curvas; se conservan las crestas y las tapas recortadas incompatibles.')
            elif info.get('rounded'):text+=_fftr(' Ángulo máximo en antiguas crestas: %.3f°.'%info['rounded_angle'])
            if info.get('orthogonal_base'):text+=_fftr(' Preparación ortogonal exacta: %d caras base antes de subdividir.'%info['orthogonal_base'])
            if info.get('requested_uv')!=info.get('actual_uv'):
                text+=_fftr('\nRetícula ajustada automáticamente: U=%d, V=%d (evita aristas con extremos idénticos).'%info['actual_uv'])
        return text
    def redraw(self,*args):
        self.cache=None;self.update_controls()
        if self.closed or self.overlay is None:return
        self.overlay.removeAllChildren()
        ids,nu,nv,mode,*_=self.values();count=len(self.source.Faces)+len(ids)*(nu*nv-1)
        self.status.setText(_fftr('%d caras seleccionadas; hasta %d regiones previstas antes del recorte. Pulsa Calcular para ver el resultado CAD.'%(len(ids),count) if count<=MAX_FACES else 'La estimación antes del recorte es alta. Se comprobará el número de regiones reales al calcular.'))
    def check(self):
        try:
            self.u.interpretText();self.v.interpretText();self.strength.interpretText();self.angle.interpretText();self.redraw()
            vals=self.values();s,info=build_uv_mode(self.source,*vals);self.cache=(vals,s,info)
            pick=coin.SoPickStyle();pick.style.setValue(coin.SoPickStyle.UNPICKABLE);self.overlay.addChild(pick)
            light=coin.SoLightModel();light.model.setValue(coin.SoLightModel.BASE_COLOR);self.overlay.addChild(light)
            layer=coin.SoAnnotation();self.overlay.addChild(layer)
            for e in s.Edges:
                try:self.line(layer,e.discretize(Number=33),(.25,.85,.95),2)
                except Exception:pass
            self.status.setText(_fftr(self.result_text(s,info)))
        except Exception as exc:self.status.setText(_fftr(str(exc)));message(exc);report(exc)
    def accept(self):
        try:
            self.u.interpretText();self.v.interpretText();self.strength.interpretText();self.angle.interpretText();o=self.doc.getObject(self.obj.Name)
            if o is None or App.ActiveDocument!=self.doc or checked_shape(o,organic=True).exportBrepToString()!=self.signature:raise ValueError('El sólido original cambió durante la edición.')
            vals=self.values();s,info=(self.cache[1],self.cache[2]) if self.cache is not None and self.cache[0]==vals else build_uv_mode(self.source,*vals)
            self.doc.openTransaction('FreeForm Tools 3D: subdivisión UV')
            try:
                out=save_result(self.doc,o,s,' — Subdivisión suave' if info.get('mode')=='smooth' and info.get('method')!='exact-fallback' else ' — Subdivisión UV');out.addProperty('App::PropertyBool','FFT3DUVEditable','FreeForm Tools 3D').FFT3DUVEditable=True;out.setEditorMode('FFT3DUVEditable',1)
                if info.get('warnings'):
                    from freeform_tools_organic_policy import store_warnings
                    store_warnings(out,list(info['warnings']),merge=True)
                self.doc.commitTransaction()
            except Exception:self.doc.abortTransaction();self.doc.recompute();raise
            if info.get('warnings'):App.Console.PrintWarning('FreeForm Tools 3D: '+'; '.join(info['warnings'])+'\n')
            Gui.Selection.clearSelection();Gui.Selection.addSelection(out);self.cleanup();Gui.Control.closeDialog();return True
        except Exception as exc:message(exc);report(exc);return False

class UVCommand:
    def GetResources(self):return {'Pixmap':common.ICONS+'/subdivideuv.svg','Accel':'J, V','MenuText':_fftr('Subdivisión CAD U/V (exacta o suave)'),'ToolTip':_fftr('Divide superficies CAD en U/V; suavizado opcional. J, V. Selecciona caras, aristas a proteger o el sólido completo.')}
    def IsActive(self):return App.ActiveDocument is not None and common.SESSION is None
    def Activated(self):
        panel=None
        try:
            if hasattr(Gui.Control,'activeDialog') and Gui.Control.activeDialog():raise ValueError('Cierra primero el panel de tareas activo.')
            sels=Gui.Selection.getSelectionEx()
            if not sels or any(s.Object!=sels[0].Object for s in sels):raise ValueError('Selecciona caras o un sólido en el árbol.')
            panel=UVPanel(sels[0].Object,[n for s in sels for n in s.SubElementNames]);common.SESSION=panel;from freeform_tools_ui_help import compact_panel;compact_panel(panel);Gui.Control.showDialog(panel);panel.activate();Gui.Selection.clearSelection()
        except Exception as exc:
            if panel is not None:
                panel.cleanup()
                try:Gui.Control.closeDialog()
                except Exception:pass
            message(exc);report(exc)
Gui.addCommand('FFT3D_SubdivideUV',UVCommand())
