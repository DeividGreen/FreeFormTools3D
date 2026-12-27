"""Reuse the validated MovePanel for general conforming UV patch editing."""
from freeform_tools_i18n import text as _fftr, texts as _fflist, add_choices as _ffchoices, choice as _ffchoice
import math
import numpy as np
from time import perf_counter
from freeform_tools_general_edit_core import linear_parts,edge_deform
import FreeCAD as App
import FreeCADGui as Gui
from freeform_tools_commands import MovePanel,QtWidgets,vec,tup,message,report
from freeform_tools_curved_object import checked_shape
from freeform_tools_solid_object import match
from freeform_tools_solid_selection import selection_nodes
from freeform_tools_general_edit_object import model,selection_on_refinement,editable_shape
from freeform_tools_inset_object import save_result

class GeneralPanel(MovePanel):
    def __init__(self,o,names,mode=0):
        self.source=editable_shape(o);self.open_surface=not bool(self.source.Solids);self.signature=o.Shape.exportBrepToString();self.model=model(self.source)
        world=[tuple(p) for p in self.model.points];ids,self.selected_edges=selection_on_refinement(self.source,self.model,names)
        from freeform_tools_uv_planarity import eligible_rings
        self.planar_faces={} if getattr(self.model,"organic",False) else eligible_rings(self.model);self.planarity_full=len(self.planar_faces)==len(self.model.faces);self.planar_rings=list(self.planar_faces.values()) or None;self.planarity_enabled=False
        self.samples=[];self.cache=None
        for i,e in enumerate(self.model.edges):
            self.samples.append(self.model._edge_grid(i,17))
        super().__init__(o,ids,mode,world_points=world)
        self.form.setWindowTitle(_fftr('Editar superficie CAD abierta' if self.open_surface else ('Editar sólido poliédrico CAD' if self.planarity_full else 'Editar superficies CAD — ajuste B-spline')))
        note=QtWidgets.QLabel(_fftr('Edición de superficies CAD con ajuste adaptativo. Las caras pueden curvarse; se conserva un sólido cerrado. Objetivo de ajuste %.3g mm. Las limitaciones de continuidad se informan; las restricciones explícitas se verifican.'%self.model.tol));self.form.setToolTip(_fftr(note.text()));self.form.layout().insertWidget(2,note);note.hide()
        if getattr(self.model,'organic',False):
            extra=QtWidgets.QLabel(_fftr('Edición orgánica de caras recortadas: puede cambiar la planitud y la tangencia. Se conservan los contornos y el sólido original.'));extra.setWordWrap(True);self.form.layout().insertWidget(3,extra);extra.hide()
        if self.model.source is not self.source:
            extra=QtWidgets.QLabel(_fftr('Retícula compatibilizada sin deformar: %d → %d caras. Se añaden cortes exactos para alinear los bordes de las tapas. Solo se guardan al aceptar una edición.'%(len(self.source.Faces),len(self.model.faces))));extra.setWordWrap(True);self.form.layout().insertWidget(3,extra);extra.hide()
        self.smooth_check=QtWidgets.QCheckBox(_fftr('Preservar continuidad de superficies'))
        self.smooth_check.setChecked(False)
        if self.model.pole_edges:self.smooth_check.setEnabled(False)
        self.smooth_check.setToolTip(_fftr('Favorece uniones suaves; puede modificar superficies vecinas.'))
        self.form.layout().insertWidget(3,self.smooth_check)
        if self.model.pole_edges:self.smooth_check.setToolTip(_fftr('Los parches UV con polos admiten edición directa; la continuidad avanzada todavía no está disponible.'))
        self.smooth_check.toggled.connect(self.smooth_changed)
        from freeform_tools_constraints_ui import RestrictionPanel
        self.restrictions=RestrictionPanel(self,self.source,self.form.layout())
        if self.planar_rings is not None:
            group=QtWidgets.QGroupBox(_fftr('Preservación de planitud'));layout=QtWidgets.QVBoxLayout(group)
            self.planarity_check=QtWidgets.QCheckBox(_fftr('Preservar planitud (desplazamiento)' if self.planarity_full else 'Preservar caras inicialmente planas (%d/%d)'%(len(self.planar_faces),len(self.model.faces))));layout.addWidget(self.planarity_check)
            self.planarity_scope=QtWidgets.QComboBox();self.planarity_scope.addItems(_fflist(['Todo el sólido','Vecinos por arista']));layout.addWidget(self.planarity_scope);self.planarity_scope.setEnabled(False)
            note=QtWidgets.QLabel(_fftr('Verde: nodos ajustados. Conserva las caras inicialmente planas de aristas rectas; no obliga a aplanar las caras curvas. Solo traslación, sin restricciones por ejes ni edición proporcional.'));note.setWordWrap(True);layout.addWidget(note)
            group.setToolTip(_fftr(note.text()));note.hide();self.form.layout().insertWidget(4,group);self.planarity_check.toggled.connect(self.toggle_planarity);self.planarity_scope.currentIndexChanged.connect(self.change_planarity_scope)
        else:
            note=QtWidgets.QLabel(_fftr('Planitud: ninguna cara de contorno recto compatible.'));note.setWordWrap(True);self.form.layout().insertWidget(4,note);note.hide()
        if self.planarity_full and not self.open_surface and self.model.source is self.source:
            self.merge_check=QtWidgets.QCheckBox(_fftr('Fusionar nodos coincidentes (aristas conectadas)'));self.merge_check.setToolTip(_fftr('Opcional. La referencia fija la coordenada del eje; no tiene que ser el destino de fusión. Fusiona parejas seleccionadas/no seleccionadas que coincidan en XYZ y compartan arista original. Puede eliminar caras degeneradas. Exige caras planas y BOP correcto.'));self.snap_options.layout().addRow(_fftr(self.merge_check));self.merge_check.toggled.connect(self.merge_changed)
        b=QtWidgets.QPushButton(_fftr('Calcular vista CAD y validar'));b.clicked.connect(self.check);self.form.layout().addWidget(b)
    def merge_pair(self):
        if not (getattr(self,'merge_check',None) is not None and self.merge_check.isChecked() and self.vertex_snap.isChecked() and self.snap_lock is not None):return None
        if self.radius>0 or self.smooth() or self.restrictions.names or any(abs(a)>1e-10 for a in self.angles) or any(abs(f-1)>1e-10 for f in self.factors):return None
        if self.snap_anchor_lock!=self.snap_anchor.currentData():return None
        return int(self.snap_anchor_lock),int(self.snap_lock)
    def merge_changed(self,*args):
        self.cache=None;self.redraw()
        if self.snap_lock is not None:
            try:self.snap_feedback()
            except ValueError as exc:self.snap_note.setText(_fftr(str(exc)))
    def planar_points(self,target=None):
        from freeform_tools_uv_planarity import solve
        if self.radius>0 or any(abs(a)>1e-10 for a in self.angles) or any(abs(f-1)>1e-10 for f in self.factors):raise ValueError('La planitud admite solo desplazamientos sin edición proporcional.')
        target=self.target if target is None else target
        return solve(self.model.points,self.planar_rings,self.indices,tup(target-self.origin),'all' if self.planarity_scope.currentIndex()==0 else 'neighbors',locked=(() if getattr(self,'snap_lock',None) is None else (self.snap_lock,)),merge_pair=self.merge_pair())
    def toggle_planarity(self,checked):
        self.drag=None
        if checked:
            try:
                if self.restrictions.names:raise ValueError('Libera primero las restricciones geométricas por ejes.')
                self.planar_points()
            except ValueError as exc:
                old=self.planarity_check.blockSignals(True);self.planarity_check.setChecked(False);self.planarity_check.blockSignals(old);message(exc);return
            self.smooth_check.setChecked(False)
        self.planarity_enabled=bool(checked);self.cache=None
        if checked:self.tabs.setCurrentIndex(0)
        for i in (1,2):self.tabs.setTabEnabled(i,not checked)
        for w in (self.proportional,self.radius_field,self.falloff_field,self.smooth_check,self.restrictions.group):w.setEnabled(not checked)
        self.planarity_scope.setEnabled(checked);self.redraw()
    def change_planarity_scope(self,index):
        if not self.planarity_enabled:return
        try:self.planar_points()
        except ValueError as exc:
            old=self.planarity_scope.blockSignals(True);self.planarity_scope.setCurrentIndex(1-index);self.planarity_scope.blockSignals(old);message(exc);return
        self.cache=None;self.drag=None;self.redraw()
    def restrictions_changed(self):
        self.cache=None;self.drag=None
        active=bool(self.restrictions.names)
        if active:self.smooth_check.setChecked(True)
        self.smooth_check.setEnabled(not active);self.redraw()
        self.status.setText(_fftr('Restricciones activas: modo suave obligatorio. La transición puede reducir la transformación solicitada.' if active else 'Restricciones liberadas.'))
    def mouse(self,cb):
        r=getattr(self,'restrictions',None)
        if r is not None and r.pick.isChecked():return
        return super().mouse(cb)
    def raw_points(self):return super().preview_points()
    def preview_points(self,target=None):
        if self.planarity_enabled:return [vec(tuple(p)) for p in self.planar_points(target)]
        pts=super().preview_points(target)
        r=getattr(self,'restrictions',None)
        if r is not None and r.names:
            return [vec(tuple(p)) for p in r.mask.apply(self.model.points,np.asarray([tup(p) for p in pts]))]
        return pts
    def smooth(self):
        return hasattr(self,'smooth_check') and self.smooth_check.isChecked()
    def smooth_changed(self,*args):
        self.cache=None;self.drag=None;self.redraw()
        self.status.setText(_fftr('Modo suave: las uniones se comprueban al validar.' if self.smooth() else 'Modo directo: edición localizada.'))
    def draw_geometry(self,pts):
        if self.planarity_enabled:
            delta=np.asarray([tup(p) for p in pts])-self.model.points;zero=np.zeros((len(pts),3,3))
            for k,(i,j) in enumerate(self.model.ends):
                path=[pts[i],pts[j]] if self.planarity_full else [vec(tuple(p)) for p in edge_deform(np.asarray(self.samples[k]),np.linspace(0,1,33),self.model.points,delta,zero,(i,j))]
                self.line(self.overlay,path,(1.,.55,.12) if k in self.selected_edges else (1.,.78,.13),4 if k in self.selected_edges else 2)
            for i,p in enumerate(pts):
                if i not in self.indices and math.dist(tup(p),self.world_coords[i])>1e-8:self.sphere(self.overlay,p,self.scale*.036,(.2,.95,.35))
            return
        linear=self.linear();r=getattr(self,'restrictions',None);active=r is not None and bool(r.names);delta=np.asarray([tup(p) for p in (self.raw_points() if active else pts)])-self.model.points
        field=None
        if self.smooth() or getattr(self.model,"organic",False):
            try:
                field,_=self.model.smooth_field(delta,linear) if getattr(self.model,"organic",False) else self.model.smooth_field(delta)
                if active:field=r.mask.wrap(field)
            except ValueError as exc:self.status.setText(_fftr(str(exc)));return
        for k,(ids,samples) in enumerate(zip(self.model.ends,self.samples)):
            q=np.asarray(samples)
            path=[vec(tuple(p)) for p in (field(q) if field is not None else edge_deform(q,np.linspace(0,1,33),self.model.points,delta,linear,ids))]
            self.line(self.overlay,path,(1.,.55,.12) if k in self.selected_edges else (1.,.78,.13),4 if k in self.selected_edges else 2)
        if active:r.draw(self.overlay)
    def linear(self):
        return linear_parts(self.world_coords,self.indices,self.angles,self.factors,self.radius,self.falloff)
    def calculate(self):
        for field in self.fields+self.relative_fields+self.angle_fields+self.scale_fields+[self.radius_field]:field.interpretText()
        pair=self.merge_pair()
        if pair is not None:
            from freeform_tools_snap import coincident_pair
            from freeform_tools_merge import build as merge_build
            pts=tuple(tup(p) for p in self.preview_points())
            if coincident_pair(pts):
                key=('merge',pts,pair)
                if self.cache is None or self.cache[0]!=key:
                    result,info=merge_build(self.model,pts,*pair,selected=self.indices);self.cache=(key,result,info)
                return pts,self.cache[1],self.cache[2]
        if self.planarity_enabled:
            from freeform_tools_uv_planarity import build,build_partial
            pts=tuple(tup(p) for p in self.preview_points());key=('planarity',pts)
            if self.cache is None or self.cache[0]!=key:
                s,info=build(self.model,pts) if self.planarity_full else build_partial(self.model,pts,self.planar_faces);self.cache=(key,s,info)
            return pts,self.cache[1],self.cache[2]
        pts=tuple(tup(p) for p in self.raw_points())
        linear=self.linear();r=self.restrictions;key=(pts,linear.tobytes(),self.smooth(),r.key())
        if self.cache is None or self.cache[0]!=key:
            started=perf_counter();hits=self.model.sample_hits
            if r.names:
                from freeform_tools_constraints_object import verify
                delta=np.asarray(pts)-self.model.points
                if np.max(np.abs(delta))<1e-10:raise ValueError('Desplaza algún elemento no fijado.')
                field,_=self.model.smooth_field(delta);field=r.mask.wrap(field)
                if np.max(np.abs(field(self.model.points)-self.model.points))<1e-10:raise ValueError('Los elementos seleccionados están inmovilizados. Reduce la transición o libera restricciones.')
                s,info=self.model.build_modifier(field,'restricted');info['fixed_error']=verify(self.source,s,r.names,self.model.tol,field)
            else:s,info=self.model.build(pts,linear,smooth=self.smooth())
            info.update(elapsed=perf_counter()-started,source_cache_hits=self.model.sample_hits-hits)
            if getattr(self.model,"input_preparation_notes",[]):info["warnings"]=list(dict.fromkeys(self.model.input_preparation_notes+info.get("warnings",[])))
            self.cache=(key,s,info)
        return pts,self.cache[1],self.cache[2]
    def check(self):
        try:
            _,s,info=self.calculate();self.redraw()
            text=_fftr('Sólido validado; %d caras; error de ajuste muestreado %.6g mm.'%(len(s.Faces),info['error']))
            if 'min_samples' in info:text+=_fftr(' Ajuste adaptativo: %d–%d muestras de interpolación por eje; %d puntos de muestreo previstos.'%(info['min_samples'],info['samples'],info['sample_points']))
            elif info.get('merged'):text+=_fftr(' Fusión válida: %d vértices y %d caras menos; caras planas.'%(info['merged_count'],info['removed_faces']))
            elif info.get('planarity'):text+=_fftr(' Todas las caras conservan la planitud; aristas rectas.')
            elif 'planarity_partial' in info:text+=_fftr(' %d caras inicialmente planas verificadas.'%info['planarity_partial'])
            else:text+=_fftr(' %d muestras/eje.'%info['samples'])
            if 'field_mode' in info:text+=_fftr(' Campo: %s.'%({'local':'local estabilizado','restricted':'con restricciones','organic-trimmed':'orgánico de contornos','affine':'afín'}.get(info['field_mode'],'global')))
            if 'max_angle' in info:text+=_fftr(' Uniones suaves: %d; aristas protegidas: %d; desviación tangencial máxima %.3f°.'%(info['smooth_edges'],info['sharp_edges'],info['max_angle']))
            if 'fixed_error' in info:text+=_fftr(' Desviación fija muestreada: %.6g mm.'%info['fixed_error'])
            if 'source_recovery_error' in info:text+=_fftr(' Reconstrucción previa validada; error muestreado %.6g mm.'%info['source_recovery_error'])
            if 'elapsed' in info:text+=_fftr(' Cálculo y validación: %.2f s; %d rejillas originales reutilizadas.'%(info['elapsed'],info['source_cache_hits']))
            if info.get('warnings'):text+='\nAvisos: '+ '; '.join(info['warnings'])
            if info.get('continuity_warning'):text+='\n'+info['continuity_warning']
            self.status.setText(_fftr(text))
        except Exception as exc:self.status.setText(_fftr(str(exc)));message(exc);report(exc)
    def accept(self):
        try:
            o=self.doc.getObject(self.obj.Name)
            if o is None or App.ActiveDocument!=self.doc or o.Shape.exportBrepToString()!=self.signature:raise ValueError('La geometría original cambió durante la edición.')
            pts,s,info=self.calculate()
            if s is not self.model.source:
                self.doc.openTransaction('FreeForm Tools 3D: editar subdivisiones CAD')
                try:
                    out=save_result(self.doc,o,s,' — Fusión de vértices' if info.get('merged') else (' — Edición superficie' if self.open_surface else ' — Edición UV'));out.addProperty('App::PropertyBool','FFT3DUVEditable','FreeForm Tools 3D').FFT3DUVEditable=True;out.setEditorMode('FFT3DUVEditable',1)
                    out.addProperty('App::PropertyFloat','FFT3DSampledError','FreeForm Tools 3D').FFT3DSampledError=info['error'];out.setEditorMode('FFT3DSampledError',1)
                    warnings=list(info.get('warnings',[]))+([info['continuity_warning']] if info.get('continuity_warning') else [])
                    if warnings:
                        from freeform_tools_organic_policy import store_warnings
                        store_warnings(out,warnings,merge=True)
                    if 'max_angle' in info:
                        out.addProperty('App::PropertyFloat','FFT3DMaxTangentAngle','FreeForm Tools 3D').FFT3DMaxTangentAngle=info['max_angle'];out.setEditorMode('FFT3DMaxTangentAngle',1)
                        out.addProperty('App::PropertyBool','FFT3DSmoothEdit','FreeForm Tools 3D').FFT3DSmoothEdit=True;out.setEditorMode('FFT3DSmoothEdit',1)
                    self.doc.recompute();self.doc.commitTransaction()
                except Exception:self.doc.abortTransaction();self.doc.recompute();raise
                if warnings:App.Console.PrintWarning('FreeForm Tools 3D: '+'; '.join(warnings)+'\n')
                Gui.Selection.clearSelection();Gui.Selection.addSelection(out)
            self.cleanup();Gui.Control.closeDialog();return True
        except Exception as exc:message(exc);report(exc);return False
