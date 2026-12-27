"""Sweep wizard: select sections, validate, preview and commit once."""
from freeform_tools_i18n import text as _fftr, texts as _fflist, add_choices as _ffchoices, choice as _ffchoice
import os
import FreeCAD as App
import FreeCADGui as Gui
import Part
from pivy import coin
import freeform_tools_commands as common
from freeform_tools_commands import QtWidgets, QtCore, message, report
from freeform_tools_spline import ready
from freeform_tools_profile_object import is_profile, ordered_path, settings, sample_path
from freeform_tools_sweep_object import SweepProxy, is_sweep, build
from freeform_tools_sweep_math import ORIENTATIONS, TRANSITIONS, mixed_topology
from freeform_tools_sweep_advanced import (ADVANCED_MODES, ORIENTATION_CHOICES, object_options,
    ensure_properties, encode_orders, parse_order)
from freeform_tools_hollow import loops_and_face
from freeform_tools_sweep_frames import LAWS

class SweepDialog:
    def __init__(self,path,profiles,selected,obj=None):
        self.path=path; self.profiles=profiles; self.obj=obj; self.root=None; self.overlay=None; self.result=None; self.validated=None
        self.dialog=QtWidgets.QDialog(Gui.getMainWindow()); self.dialog.setWindowTitle(_fftr('Asistente de barridos 3D')); self.dialog.resize(690,690)
        layout=QtWidgets.QVBoxLayout(self.dialog)

        label=QtWidgets.QLabel(_fftr('Trayectoria: '+path.Label)); label.setWordWrap(True); layout.addWidget(label); self.dialog.setToolTip(_fftr('Marca un perfil al inicio para sección constante, o perfiles al 0 % y 100 % más los intermedios que desees. Se ordenan por distancia automáticamente.'))
        self.list=QtWidgets.QListWidget(); layout.addWidget(self.list,1)
        # Sort the display in the normal path direction; actual sweep order follows Reverse.
        rows=[]
        for p in profiles:
            try:
                s=settings(p); _,_,d,L=sample_path(path,s[3],s[4],s[5]); txt=f'{p.Label} [{p.Name}] — {100*d/L:.3f} % · {d:.3f} mm · {len(p.Shape.Edges)} arista(s) · {max(0,len(p.Shape.Wires)-1)} agujero(s)'+(' (inverso)' if s[5] else '')
                rows.append((L-d if s[5] else d,p,txt))
            except Exception as exc: rows.append((float('inf'),p,p.Label+' — '+str(exc)))
        self.profiles=[]
        for _,p,txt in sorted(rows,key=lambda a:a[0]):
            self.profiles.append(p); item=QtWidgets.QListWidgetItem(_fftr(txt)); item.setFlags(item.flags()|QtCore.Qt.ItemIsUserCheckable); item.setCheckState(QtCore.Qt.Checked if p in selected else QtCore.Qt.Unchecked); self.list.addItem(_fftr(item))
        self.advanced=object_options(obj) if obj else dict(mode=ADVANCED_MODES[0],binormal=(0,0,1),guide=None,guide_reverse=False,orders={})
        self.orders=dict(self.advanced['orders'])
        form=QtWidgets.QFormLayout(); layout.addLayout(form)
        self.solid=QtWidgets.QCheckBox(_fftr('Crear sólido cerrado')); self.solid.setChecked(bool(obj.Solid) if obj else True); form.addRow(_fftr(self.solid))
        self.orientation=QtWidgets.QComboBox(); _ffchoices(self.orientation, list(ORIENTATION_CHOICES)); self.orientation.setCurrentText(_fftr(self.advanced['mode'] if self.advanced['mode']!=ADVANCED_MODES[0] else str(obj.OrientationMode) if obj else ORIENTATIONS[0])); form.addRow(_fftr('Orientación:'),self.orientation)
        self.axis_widget=QtWidgets.QWidget(); axis_layout=QtWidgets.QHBoxLayout(self.axis_widget); axis_layout.setContentsMargins(0,0,0,0)
        self.axes=[]
        for name,value in zip('XYZ',self.advanced['binormal']):
            axis_layout.addWidget(QtWidgets.QLabel(_fftr(name))); spin=QtWidgets.QDoubleSpinBox(); spin.setDecimals(6); spin.setRange(-1000000,1000000); spin.setValue(value); axis_layout.addWidget(spin); self.axes.append(spin)
        for name,v in [('X',(1,0,0)),('Y',(0,1,0)),('Z',(0,0,1))]:
            b=QtWidgets.QPushButton(_fftr('+'+name)); b.clicked.connect(lambda checked=False,v=v:self.set_axis(v)); axis_layout.addWidget(b)
        form.addRow(_fftr('Binormal global:'),self.axis_widget)
        self.guide_widget=QtWidgets.QWidget(); gl=QtWidgets.QVBoxLayout(self.guide_widget); gl.setContentsMargins(0,0,0,0)
        self.guide_combo=QtWidgets.QComboBox(); self.guide_objects=[None]; self.guide_combo.addItem(_fftr('Selecciona una trayectoria auxiliar…')); gl.addWidget(self.guide_combo)
        forbidden=[path,*profiles]
        if obj: forbidden.extend([obj,*getattr(obj,'InListRecursive',[])])
        for candidate in path.Document.Objects:
            if candidate in forbidden: continue
            try: ordered_path(candidate)
            except Exception: continue
            self.guide_objects.append(candidate); self.guide_combo.addItem(_fftr(candidate.Label+' ['+candidate.Name+']'))
        if self.advanced['guide'] in self.guide_objects: self.guide_combo.setCurrentIndex(self.guide_objects.index(self.advanced['guide']))
        self.guide_reverse=QtWidgets.QCheckBox(_fftr('Invertir sentido de la guía')); self.guide_reverse.setChecked(self.advanced['guide_reverse']); gl.addWidget(self.guide_reverse)
        form.addRow(_fftr('Guía auxiliar:'),self.guide_widget)
        self.twist_widget=QtWidgets.QWidget(); tl=QtWidgets.QFormLayout(self.twist_widget); tl.setContentsMargins(0,0,0,0)
        self.twist_angle=QtWidgets.QDoubleSpinBox(); self.twist_angle.setRange(-720,720); self.twist_angle.setDecimals(2); self.twist_angle.setSuffix(' °'); self.twist_angle.setValue(self.advanced.get('twist_angle',90.)); tl.addRow(_fftr('Giro total:'),self.twist_angle)
        self.twist_law=QtWidgets.QComboBox(); _ffchoices(self.twist_law, list(LAWS)); self.twist_law.setCurrentText(_fftr(self.advanced.get('twist_law',LAWS[0]))); tl.addRow(_fftr('Ley de giro:'),self.twist_law); form.addRow(_fftr(self.twist_widget))
        self.sample_count=QtWidgets.QSpinBox(); self.sample_count.setRange(9,241); self.sample_count.setValue(self.advanced.get('sample_count',41)); self.sample_count.setPrefix('Secciones mínimas: '); form.addRow(_fftr(self.sample_count))
        self.mapping_button=QtWidgets.QPushButton(_fftr('Correspondencia de agujeros…')); form.addRow(_fftr(self.mapping_button))
        self.mapping_status=QtWidgets.QLabel(); self.mapping_status.setWordWrap(True); form.addRow(_fftr(self.mapping_status))
        self.transition=QtWidgets.QComboBox(); _ffchoices(self.transition, list(TRANSITIONS)); self.transition.setCurrentText(_fftr(str(obj.TransitionMode) if obj else TRANSITIONS[1])); form.addRow(_fftr('Transición en esquinas:'),self.transition)
        self.hide=QtWidgets.QCheckBox(_fftr('Ocultar trayectoria y perfiles al aceptar (se conservan)')); self.hide.setChecked(obj is None); form.addRow(_fftr(self.hide))
        self.orientation.setToolTip(_fftr('Frenet corregido reduce giros sin garantizar torsión cero. La binormal fija exige no ser paralela a la tangente; la guía auxiliar orienta por longitud relativa y no obliga a contacto con el borde. Las aristas del contorno se corresponden automáticamente. Los agujeros admiten orden manual (por defecto, centroide local X/Y). Guía auxiliar suave y Torsión angular: un perfil inicial, interpolación por secciones sobre curvas suaves (no barrido nativo exacto). Revisa siempre el resultado.'))
        self.preview=QtWidgets.QPushButton(_fftr('Calcular y previsualizar barrido')); layout.addWidget(self.preview)
        self.summary=QtWidgets.QLabel(_fftr('Pulsa Calcular para verificar la geometría.')); self.summary.setWordWrap(True); layout.addWidget(self.summary)
        self.buttons=QtWidgets.QDialogButtonBox(QtWidgets.QDialogButtonBox.Ok|QtWidgets.QDialogButtonBox.Cancel); layout.addWidget(self.buttons)
        self.buttons.button(QtWidgets.QDialogButtonBox.Ok).setEnabled(False)
        self.preview.clicked.connect(self.refresh); self.buttons.accepted.connect(self.accept); self.buttons.rejected.connect(self.dialog.reject)
        self.list.itemChanged.connect(self.invalidate); self.solid.toggled.connect(self.invalidate); self.orientation.currentIndexChanged.connect(self.orientation_changed); self.transition.currentIndexChanged.connect(self.invalidate)
        for spin in self.axes: spin.valueChanged.connect(self.invalidate)
        self.guide_combo.currentIndexChanged.connect(self.invalidate); self.guide_reverse.toggled.connect(self.invalidate)
        self.twist_angle.valueChanged.connect(self.invalidate); self.twist_law.currentIndexChanged.connect(self.invalidate); self.sample_count.valueChanged.connect(self.invalidate)
        self.mapping_button.clicked.connect(self.edit_mapping); self.update_mapping_status(); self.orientation_changed()
    def set_axis(self,values):
        for spin,value in zip(self.axes,values): spin.setValue(value)
    def orientation_changed(self,*args):
        mode=_ffchoice(self.orientation)
        self.axis_widget.setVisible(mode==ADVANCED_MODES[1]); self.guide_widget.setVisible(mode in (ADVANCED_MODES[2],ADVANCED_MODES[3])); self.twist_widget.setVisible(mode==ADVANCED_MODES[4]); self.sample_count.setVisible(mode in ADVANCED_MODES[3:]); self.transition.setEnabled(mode not in ADVANCED_MODES[3:]); self.invalidate()
    def update_mapping_status(self):
        self.mapping_status.setText(_fftr('Correspondencia manual: '+str(len(self.orders))+' perfil(es).' if self.orders else 'Correspondencia de canales: automática.'))
    def edit_mapping(self,*args):
        try:
            selected=[p for i,p in enumerate(self.profiles) if self.list.item(i).checkState()==QtCore.Qt.Checked]
            rows=[]
            for p in selected:
                shape=p.Shape
                if shape.isNull(): raise ValueError('Perfil sin geometría válida: '+p.Label)
                loops,_=loops_and_face(Part,shape)
                if len(loops)<=2 and p.Name not in self.orders: continue
                inv=shape.Placement.inverse()
                details=[]
                for i,w in enumerate(loops[1:],1):
                    c=inv.multVec(Part.Face(w).CenterOfMass)
                    details.append(f'{i}: X={c.x:.3f}, Y={c.y:.3f}')
                rows.append((p,len(loops)-1,('\n'.join(details) or 'Sin agujeros; borra la correspondencia anterior.')))
            if not rows:
                QtWidgets.QMessageBox.information(self.dialog,_fftr('Correspondencia'),_fftr('Selecciona perfiles con dos o más agujeros para definir su correspondencia manual.')); return
            d=QtWidgets.QDialog(self.dialog); d.setWindowTitle(_fftr('Correspondencia de canales')); d.resize(660,400)
            layout=QtWidgets.QVBoxLayout(d); d.setToolTip(_fftr('Los agujeros se numeran por centroide local X, luego Y. Para cada perfil indica qué agujero corresponde a los canales 1, 2, … (ejemplo 2,1 invierte dos agujeros). Deja el campo vacío para usar el orden automático. Las coordenadas de la tabla son locales al perfil.'))
            scroll=QtWidgets.QScrollArea(); scroll.setWidgetResizable(True); content=QtWidgets.QWidget(); form=QtWidgets.QFormLayout(content); scroll.setWidget(content); layout.addWidget(scroll,1)
            fields=[]
            for p,n,detail in rows:
                box=QtWidgets.QWidget(); bl=QtWidgets.QVBoxLayout(box); bl.setContentsMargins(0,0,0,0); lab=QtWidgets.QLabel(_fftr(detail)); bl.addWidget(lab)
                field=QtWidgets.QLineEdit(','.join(map(str,self.orders.get(p.Name,[])))); field.setPlaceholderText(_fftr(','.join(map(str,range(1,n+1)))+' (automático)')); bl.addWidget(field); form.addRow(_fftr(p.Label+' ['+p.Name+']'),box); fields.append((p,n,field))
            status=QtWidgets.QLabel(''); status.setWordWrap(True); layout.addWidget(status)
            buttons=QtWidgets.QDialogButtonBox(QtWidgets.QDialogButtonBox.Ok|QtWidgets.QDialogButtonBox.Cancel); layout.addWidget(buttons); buttons.rejected.connect(d.reject)
            result={}
            def apply():
                try:
                    for p,n,field in fields:
                        text=field.text().strip(); order=parse_order(text,n)
                        result[p.Name]=order if text else None
                    d.accept()
                except Exception as exc: status.setText(_fftr(str(exc)))
            buttons.accepted.connect(apply)
            from freeform_tools_ui_help import compact_panel
            compact_panel(d)
            execute=getattr(d,'exec',None) or d.exec_
            if execute()==QtWidgets.QDialog.Accepted:
                for name,order in result.items():
                    if order: self.orders[name]=order
                    else: self.orders.pop(name,None)
                self.update_mapping_status(); self.invalidate()
        except Exception as exc: message(exc); report(exc)
    def values(self):
        selected=[p for i,p in enumerate(self.profiles) if self.list.item(i).checkState()==QtCore.Qt.Checked]
        mode=_ffchoice(self.orientation); advanced=mode if mode in ADVANCED_MODES[1:] else ADVANCED_MODES[0]
        opts=dict(mode=advanced,binormal=tuple(v.value() for v in self.axes),guide=self.guide_objects[self.guide_combo.currentIndex()] if advanced in (ADVANCED_MODES[2],ADVANCED_MODES[3]) else None,guide_reverse=self.guide_reverse.isChecked(),orders={p.Name:self.orders[p.Name] for p in selected if p.Name in self.orders})
        opts.update(twist_angle=self.twist_angle.value(),twist_law=_ffchoice(self.twist_law),sample_count=self.sample_count.value())
        return (selected,self.solid.isChecked(),mode if mode in ORIENTATIONS else ORIENTATIONS[0],_ffchoice(self.transition),opts)
    def invalidate(self,*args):
        self.validated=None; self.clear(); self.summary.setText(_fftr('Parámetros modificados. Pulsa Calcular.')); self.buttons.button(QtWidgets.QDialogButtonBox.Ok).setEnabled(False)
    def clear(self):
        if self.overlay is not None: self.overlay.removeAllChildren()
    def color(self,parent,c): common.MovePanel.color(self,parent,c)
    def draw(self,shape):
        if self.overlay is None: return
        pick=coin.SoPickStyle(); pick.style.setValue(coin.SoPickStyle.UNPICKABLE); self.overlay.addChild(pick)
        lighting=coin.SoLightModel(); lighting.model.setValue(coin.SoLightModel.BASE_COLOR); self.overlay.addChild(lighting)
        for edge in shape.Edges:
            pts=edge.discretize(Number=60)
            if len(pts)>1: common.MovePanel.line(self,self.overlay,pts,(1.,.78,.13),2)
    def refresh(self,*args):
        self.clear(); self.validated=None; self.buttons.button(QtWidgets.QDialogButtonBox.Ok).setEnabled(False)
        try:
            vals=self.values(); shape,records,total=build(self.path,*vals)
            text=f'{len(records)} sección(es) · Trayectoria: {total:.4f} mm\n'+('Sólido válido · Volumen: %.4f mm³'%shape.Volume if vals[1] else 'Superficie válida')+'\n'+', '.join(f'{100*d/total:.2f} %' for d,_ in records)
            counts=[len(s.Edges) for _,(_,s,_) in records]
            text+='\nAristas por sección: '+ ' → '.join(map(str,counts))
            holes=[max(0,len(s.Wires)-1) for _,(_,s,_) in records]
            if any(holes): text+='\nBarrido hueco · Canales: '+str(holes[0])+' · Bocas abiertas.'
            if mixed_topology(counts): text+=' · Topología variable (correspondencia automática de aristas). Revisa la forma.'
            if vals[4]['mode']!=ADVANCED_MODES[0]: text+='\nOrientación: '+vals[4]['mode']
            if vals[4]['mode'] in ADVANCED_MODES[3:]: text+=' · Loft suave por secciones (aproximación). '+('Torsión: %.2f°'%vals[4]['twist_angle'] if vals[4]['mode']==ADVANCED_MODES[4] else '')
            if vals[4]['orders']: text+='\nCorrespondencia manual de canales: '+str(len(vals[4]['orders']))+' perfil(es).'
            self.validated=([p for _,(p,_,_) in records],*vals[1:]); self.buttons.button(QtWidgets.QDialogButtonBox.Ok).setEnabled(True)
            try:
                self.draw(shape)
                guide=vals[4]['guide']
                if guide is not None and self.overlay is not None:
                    for edge in guide.Shape.Edges:
                        pts=edge.discretize(Number=60)
                        if len(pts)>1: common.MovePanel.line(self,self.overlay,pts,(.15,.85,.85),2)
            except Exception as exc: self.clear(); text+='\nPrevisualización gráfica no disponible: '+str(exc)
            self.summary.setText(_fftr(text))
        except Exception as exc: self.summary.setText(_fftr('No se pudo calcular: '+str(exc))); report(exc)
    def accept(self):
        if self.validated is not None: self.result=(*self.validated,self.hide.isChecked()); self.dialog.accept()
    def run(self):
        try:
            try:
                self.root=Gui.activeDocument().activeView().getSceneGraph(); self.overlay=coin.SoSeparator(); self.root.addChild(self.overlay)
            except Exception as exc: self.overlay=None; report(exc)
            from freeform_tools_ui_help import compact_panel
            compact_panel(self)
            execute=getattr(self.dialog,'exec',None) or self.dialog.exec_
            return self.result if execute()==QtWidgets.QDialog.Accepted else None
        finally:
            if self.root is not None and self.overlay is not None:
                try: self.root.removeChild(self.overlay)
                except Exception as exc: report(exc)
            self.root=None; self.overlay=None

class SweepCommand:
    def GetResources(self): return {'Pixmap':os.path.join(common.ICONS,'sweep.svg'),'MenuText':_fftr('Asistente de barridos 3D'),'ToolTip':_fftr('Selecciona una trayectoria o sus perfiles vinculados; crea un barrido constante o multisección, también entre contornos con distinto número de aristas, guía auxiliar y correspondencia manual de canales. Selecciona un barrido existente para editarlo.')}
    def IsActive(self): return App.ActiveDocument is not None and common.SESSION is None
    def Activated(self):
        try:
            ready(); doc=App.ActiveDocument; objs=list(Gui.Selection.getSelection()); obj=None
            if len(objs)==1 and is_sweep(objs[0]): obj=objs[0]; path=obj.Path; selected=list(obj.Profiles)
            else:
                selected=[p for p in objs if is_profile(p)]; paths=[p for p in objs if not is_profile(p)]
                if len(paths)>1 or not objs: raise ValueError('Selecciona una trayectoria o uno o varios perfiles vinculados a ella.')
                path=paths[0] if paths else selected[0].Path
                if any(p.Path!=path for p in selected): raise ValueError('Los perfiles seleccionados deben pertenecer a la misma trayectoria.')
            if path is None or path.Document!=doc: raise ValueError('Selecciona una trayectoria del documento activo.')
            ordered_path(path)
            profiles=[p for p in doc.Objects if is_profile(p) and p.Path==path]
            if not profiles: raise ValueError('Crea primero uno o varios perfiles perpendiculares vinculados a esta trayectoria.')
            if not selected: selected=profiles
            result=SweepDialog(path,profiles,selected,obj).run()
            if result is None: return
            if App.ActiveDocument!=doc: raise ValueError('Activa el documento original.')
            profiles,solid,orientation,transition,advanced,hide=result
            doc.openTransaction('FreeForm Tools 3D: barrido')
            try:
                if obj is None:
                    obj=doc.addObject('Part::FeaturePython','FFT3DComplexSweep'); obj.Label='Barrido 3D — '+path.Label; SweepProxy(obj,path); obj.ViewObject.Proxy=0; obj.ViewObject.ShapeColor=(.72,.82,.92)
                ensure_properties(obj)
                obj.Profiles=profiles; obj.Solid=solid; obj.OrientationMode=orientation; obj.TransitionMode=transition
                obj.AdvancedMode=advanced['mode']; obj.BinormalDirection=App.Vector(*advanced['binormal']); obj.GuidePath=advanced['guide']; obj.GuideReverse=advanced['guide_reverse']; obj.ChannelOrders=encode_orders(advanced['orders']); obj.TwistAngle=advanced['twist_angle']; obj.TwistLaw=advanced['twist_law']; obj.SampleCount=advanced['sample_count']; doc.recompute()
                if obj.Shape.isNull() or not obj.Shape.isValid() or obj.Status!='OK': raise ValueError('No se pudo guardar el barrido: '+str(obj.Status))
                doc.commitTransaction()
            except Exception:
                doc.abortTransaction(); doc.recompute(); raise
            if hide:
                for p in [path,*profiles]: p.ViewObject.Visibility=False
            if advanced['mode'] in ADVANCED_MODES[2:]:
                try:
                    obj.ViewObject.Deviation=0.05; obj.ViewObject.AngularDeflection=5.0
                except Exception: pass
            obj.ViewObject.Visibility=True; Gui.Selection.clearSelection(); Gui.Selection.addSelection(obj)
        except Exception as exc: message(exc); report(exc)

Gui.addCommand('FFT3D_ComplexSweep',SweepCommand())
