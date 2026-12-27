"""FFD cage editor with temporary Coin controls and shared XYZ manipulators."""
from freeform_tools_object_label import source_label
from freeform_tools_build import DEVELOPMENT
from freeform_tools_i18n import text as _fftr, texts as _fflist, add_choices as _ffchoices, choice as _ffchoice
import os,math,traceback
import FreeCAD as App
import FreeCADGui as Gui
from pivy import coin
import freeform_tools_commands as common
from freeform_tools_commands import QtWidgets,MovePanel,vec,tup,COLORS,message,report
from freeform_tools_solid_object import xyz
from freeform_tools_curved_object import checked_shape
from freeform_tools_tube import source_object
from freeform_tools_cage_object import TYPE,CageProxy,source_data,build,PreparedCage
from freeform_tools_cage_math import lattice,indices,links,offsets,weights,apply_weights,preview_lines
from freeform_tools_math import group_center,transform_nodes,axis_parameter,segment_distance
from freeform_tools_gizmo_math import AXES,ring_points,ring_hit,radial,signed_increment,scale_factor
from freeform_tools_gizmo import cube
from freeform_tools_vertex_labels import draw_labels


class CagePanel:
    color=MovePanel.color;line=MovePanel.line;sphere=MovePanel.sphere
    draw_move_gizmo=MovePanel.draw_move_gizmo;gizmo_size=MovePanel.gizmo_size
    getStandardButtons=MovePanel.getStandardButtons
    def __init__(self,o,new_cage=False,mesh_field=None,mesh_signature=None):
        self.obj=o;self.doc=o.Document;self.mesh_mode=mesh_field is not None
        self.mesh_field=mesh_field;self.mesh_signature=mesh_signature;self.mesh_overlay=None;self.mesh_committed=False;self.mesh_hidden=False
        if self.mesh_mode:
            self.mesh_visibility=bool(o.ViewObject.Visibility)
            self.edit=False;self.bounds=mesh_field.bounds;self.dims=(3,3,3);self.controls=lattice(self.bounds,self.dims)
        else:
            self.live=checked_shape(o,organic=True);self.edit=not new_cage and getattr(getattr(o,'Proxy',None),'Type',None)==TYPE
            self.source=o.BaseBRep if self.edit else self.live
            self.prepared=PreparedCage(self.source,allow_direct=not self.edit or bool(getattr(o,'CageDirect',False)));self.bounds=self.prepared.bounds
            self.dims=tuple(o.CageDimensions) if self.edit else (3,3,3)
            self.controls=[xyz(p) for p in o.CageControls] if self.edit else lattice(self.bounds,self.dims)
        self.original=(self.dims,tuple(self.controls));self.base=lattice(self.bounds,self.dims);offsets(self.base,self.controls)
        self.view=Gui.activeDocument().activeView();self.root=self.view.getSceneGraph();self.overlay=None;self.callbacks=[];self.closed=False;self.loading=False;self.drag=None;self.box_start=None;self.cursor_overlay=None;self.validated_cache=None;self.stage=None;self.syncing_fields=False
        self.form=QtWidgets.QWidget();self.form.setWindowTitle(_fftr('Jaula de deformación libre (FFD)'));layout=QtWidgets.QVBoxLayout(self.form)
        note=QtWidgets.QLabel(_fftr('Deforma una malla cerrada mediante la misma jaula de Bernstein. El resultado es una malla independiente; no conserva superficies CAD exactas.' if self.mesh_mode else 'Deforma superficies completas con una jaula global XYZ de 2 a 4 nodos por eje. Intenta conservar caras y curvar tapas recortadas mediante FFD directa; si no es compatible, usa la retícula habitual. La compresión de la caja es orientativa; las advertencias no críticas se muestran al validar. Selecciona nodos o capas y calcula CAD al terminar.'));note.setWordWrap(True);layout.addWidget(note);note.hide()
        if self.mesh_mode:
            self.mesh_label=QtWidgets.QLabel(_fftr('Malla — %d → %d triángulos. Resultado STL, no BRep.'%(mesh_field.input_count,len(mesh_field.faces))));self.mesh_label.setWordWrap(True);layout.addWidget(self.mesh_label)
        row=QtWidgets.QHBoxLayout();self.res=[]
        for a,n in zip('XYZ',self.dims):
            row.addWidget(QtWidgets.QLabel(_fftr(a)));w=QtWidgets.QSpinBox();w.setRange(2,4);w.setValue(n);self.res.append(w);w.setToolTip(_fftr('Número de nodos de control en este eje.'));row.addWidget(w)
        layout.addLayout(row);b=QtWidgets.QPushButton(_fftr('Restablecer jaula (descarta cambios de esta etapa)'));b.clicked.connect(self.reset);b.setToolTip(_fftr('Reinicia los nodos a su posición inicial.'));layout.addWidget(b)
        self.mode=QtWidgets.QComboBox();self.mode.addItems(_fflist(['Mover nodos (flechas XYZ)','Girar grupo (aros XYZ)','Escalar grupo (tiradores XYZ)']));self.mode.setToolTip(_fftr('Transformación de los nodos seleccionados.'));layout.addWidget(self.mode)
        self.list=QtWidgets.QListWidget();selection_enum=getattr(QtWidgets.QAbstractItemView,'SelectionMode',QtWidgets.QAbstractItemView);self.list.setSelectionMode(selection_enum.ExtendedSelection);self.list.setMaximumHeight(115);self.list.setToolTip(_fftr('Selecciona uno o varios nodos de control.'));layout.addWidget(self.list)
        row=QtWidgets.QHBoxLayout();self.layer_axis=QtWidgets.QComboBox();self.layer_axis.addItems(_fflist(list('XYZ')));row.addWidget(self.layer_axis);self.layer=QtWidgets.QSpinBox();self.layer.setMinimum(1);row.addWidget(self.layer);b=QtWidgets.QPushButton(_fftr('Seleccionar capa'));b.clicked.connect(self.select_layer);row.addWidget(b);layout.addLayout(row)
        row=QtWidgets.QHBoxLayout();b=QtWidgets.QPushButton(_fftr('Todos'));b.clicked.connect(lambda:self.select(range(len(self.controls))));row.addWidget(b);b=QtWidgets.QPushButton(_fftr('Ninguno'));b.clicked.connect(lambda:self.select([]));row.addWidget(b);layout.addLayout(row)
        self.box_select=QtWidgets.QCheckBox(_fftr('Marco rectangular (atraviesa la jaula; se desactiva al soltar)'));layout.addWidget(self.box_select);self.box_select.toggled.connect(self.box_mode_changed);self.box_select.setToolTip(_fftr('Selecciona nodos dentro de un rectángulo.'))
        self.numbers=QtWidgets.QCheckBox(_fftr('Numerar nodos'));self.numbers.setChecked(True);self.numbers.setToolTip(_fftr('Muestra el identificador de cada nodo.'));layout.addWidget(self.numbers)
        self.preview=QtWidgets.QCheckBox(_fftr('Mostrar superficie de malla deformada' if self.mesh_mode else 'Mostrar retícula de superficies deformadas'));self.preview.setChecked(True);self.preview.setToolTip(_fftr('Muestra el efecto provisional de la deformación.'));layout.addWidget(self.preview)
        hint=QtWidgets.QLabel(_fftr('Clic sobre un nodo para elegirlo; Ctrl+clic para añadir/quitar. También puedes seleccionar varios en la lista. Los nodos son polos de control: el sólido no tiene por qué pasar por ellos. Un nodo interior puede tener poca o ninguna influencia sobre la superficie. Para girar o escalar, selecciona varios nodos.'));hint.setWordWrap(True);layout.addWidget(hint);hint.hide()
        form=QtWidgets.QFormLayout();self.fields=[MovePanel.spin(-1e7,1e7,0.,' mm',4,1.) for _ in range(3)]
        for a,w in zip('XYZ',self.fields):form.addRow(_fftr('Incremento '+a),w);w.setToolTip(_fftr('Transformación en este eje respecto a la etapa actual.'));w.valueChanged.connect(self.numeric)
        layout.addLayout(form);b=QtWidgets.QPushButton(_fftr('Nueva transformación'));b.setToolTip(_fftr('Conserva la transformación actual y pone los campos a cero (o a uno para escala).'));b.clicked.connect(self.end_stage);layout.addWidget(b)
        if self.mesh_mode:
            self.restrictions=_MeshNoRestrictions()
            self.mesh_manual=QtWidgets.QCheckBox(_fftr('Ajustes manuales de validación (avanzados)'));layout.addWidget(self.mesh_manual)
            self.mesh_advanced=QtWidgets.QWidget();advanced_layout=QtWidgets.QVBoxLayout(self.mesh_advanced);advanced_layout.setContentsMargins(0,0,0,0);layout.addWidget(self.mesh_advanced);self.mesh_advanced.hide()
            self.mesh_manual.toggled.connect(self.mesh_advanced.setVisible)
            self.mesh_manual.toggled.connect(lambda _: setattr(self,'validated_cache',None))
            self.mesh_manual.setToolTip(_fftr('Por defecto el motor elige automáticamente las estrategias de recuperación y refinamiento.'))
            self.mesh_retry=QtWidgets.QCheckBox(_fftr('Reintentar con otra triangulación si falla la validación'));self.mesh_retry.setChecked(True);self.mesh_retry.setToolTip(_fftr('Puede variar la triangulación, incluida una deflexión de 0,05 mm si se pidió una más fina. Se limita el número de reintentos.'));advanced_layout.addWidget(self.mesh_retry)
            self.mesh_retry.toggled.connect(lambda _: setattr(self,'validated_cache',None))
            self.mesh_exact=QtWidgets.QCheckBox(_fftr('Contrastar alertas de intersección con aritmética exacta'));self.mesh_exact.setChecked(True);self.mesh_exact.setToolTip(_fftr('Solo admite una discrepancia si todas las facetas denunciadas superan la auditoría exacta. Desactiva para exigir la validación nativa estricta.'));advanced_layout.addWidget(self.mesh_exact)
            self.mesh_exact.toggled.connect(lambda _: setattr(self,'validated_cache',None))
            self.mesh_adaptive=QtWidgets.QCheckBox(_fftr('Refinamiento adaptativo según deformación'));self.mesh_adaptive.setChecked(True);advanced_layout.addWidget(self.mesh_adaptive)
            self.mesh_adaptive.setToolTip(_fftr('Subdivide localmente antes de validar, según el error de aproximación muestreado. No repara una malla de partida autointersectada.'))
            self.mesh_tol=MovePanel.spin(.001,10.,.02,' mm',3,.01);self.mesh_tol.setEnabled(True)
            adaptive_form=QtWidgets.QFormLayout();adaptive_form.addRow(_fftr('Tolerancia de deformación (muestreada)'),self.mesh_tol);advanced_layout.addLayout(adaptive_form)
            self.mesh_adaptive.toggled.connect(self.mesh_tol.setEnabled)
            self.mesh_adaptive.toggled.connect(lambda _: setattr(self,'validated_cache',None))
            self.mesh_tol.valueChanged.connect(lambda _: setattr(self,'validated_cache',None))
            self.mesh_best=QtWidgets.QCheckBox(_fftr('Priorizar detalle dentro del presupuesto'));self.mesh_best.setChecked(True);self.mesh_best.setEnabled(True);advanced_layout.addWidget(self.mesh_best)
            self.mesh_best.setToolTip(_fftr('Permite no alcanzar la tolerancia objetivo si se agota el presupuesto. Se informa del error muestreado real y se mantienen las comprobaciones geométricas.'))
            self.mesh_adaptive.toggled.connect(self.mesh_best.setEnabled)
            self.mesh_best.toggled.connect(lambda _: setattr(self,'validated_cache',None))
            if DEVELOPMENT:
                b=QtWidgets.QPushButton(_fftr('Guardar diagnóstico de malla'));b.clicked.connect(self.save_mesh_diagnostic);layout.addWidget(b)
            label=QtWidgets.QLabel(_fftr('Las restricciones CAD por elementos todavía no están disponibles en modo malla.'));label.setWordWrap(True);layout.addWidget(label)
        else:
            from freeform_tools_cage_rigid_ui import ProtectionPanel
            self.restrictions=ProtectionPanel(self,self.source,layout,tuple(getattr(o,'CageFixedElements',())) if self.edit else (),float(getattr(o,'CageFixedWidth',0.)) if self.edit else None,self.edit,tuple(getattr(o,'CageRigidGroups',())) if self.edit else (),bool(getattr(o,'CagePreserveForm',False)) if self.edit else True)
            self.original_restrictions=(tuple(getattr(o,'CageFixedElements',())),float(getattr(o,'CageFixedWidth',0.)),tuple(getattr(o,'CageRigidGroups',())),bool(getattr(o,'CagePreserveForm',False)))
        self.status=QtWidgets.QLabel();self.status.setWordWrap(True);layout.addWidget(self.status)
        b=QtWidgets.QPushButton(_fftr('Validar malla deformada' if self.mesh_mode else 'Calcular vista CAD y validar'));b.clicked.connect(self.check);layout.addWidget(b)
        self.layer_axis.currentIndexChanged.connect(self.layer_range);self.mode.currentIndexChanged.connect(self.mode_changed);self.numbers.toggled.connect(self.redraw);self.preview.toggled.connect(self.redraw)
        self.populate();self.list.itemSelectionChanged.connect(self.selection_changed)
    def restrictions_changed(self):
        self.validated_cache=None;self.end_stage();self.redraw()
    def box_mode_changed(self,enabled):
        self.box_start=None;self.draw_box(None)
        if not enabled and hasattr(self,'box_input'):self.box_input.release()
    def activate(self):
        if self.mesh_mode:self.setup_mesh_preview()
        self.overlay=coin.SoSeparator();self.root.addChild(self.overlay);self.cursor_overlay=coin.SoSeparator();self.root.addChild(self.cursor_overlay)
        for event,cb in ((coin.SoMouseButtonEvent,self.mouse),(coin.SoLocation2Event,self.motion)):
            kind=event.getClassTypeId();self.callbacks.append((kind,self.view.addEventCallbackPivy(kind,cb)))
        from freeform_tools_drag_guard import install
        install(self)
        from freeform_tools_cage_input import BoxInput
        self.box_input=BoxInput(self)
        self.redraw()
    def cache_preview(self):
        if self.mesh_mode:
            self.mesh_field.prepare(self.dims);return
        # Cap transient geometry; CAD always reconstructs every face.
        import numpy as np
        self.samples=[(np.asarray(line,float),np.asarray([weights(p,self.bounds,self.dims) for p in line],float)) for line in self.prepared.lines]
    def populate(self):
        self.loading=True
        try:
            self.list.clear()
            for i,(a,b,c) in enumerate(indices(self.dims)):self.list.addItem(_fftr('%d — X%d Y%d Z%d'%(i+1,a+1,b+1,c+1)))
            self.ids=[];self.end_stage();self.layer_range();self.cache_preview()
        finally:self.loading=False
        self.redraw()
    def layer_range(self,*args):self.layer.setMaximum(self.dims[self.layer_axis.currentIndex()])
    def select_layer(self):
        a=self.layer_axis.currentIndex();k=self.layer.value()-1;self.select(i for i,q in enumerate(indices(self.dims)) if q[a]==k)
    def select(self,ids):
        ids=set(ids);self.loading=True
        try:
            for i in range(len(self.controls)):self.list.item(i).setSelected(i in ids)
        finally:self.loading=False
        self.selection_changed()
    def selection_changed(self):
        if self.loading:return
        self.ids=[i for i in range(len(self.controls)) if self.list.item(i).isSelected()];self.end_stage();self.redraw()
    def reset(self):
        self.box_start=None;self.draw_box(None);self.box_select.setChecked(False);self.drag=None;self.dims=tuple(w.value() for w in self.res);self.base=lattice(self.bounds,self.dims);self.controls=list(self.base);self.populate()
    def sync_fields(self,values):
        self.syncing_fields=True
        try:
            for w,value in zip(self.fields,values):MovePanel.write_field(w,float(value))
        finally:self.syncing_fields=False
    def end_stage(self,*args):
        self.drag=None;self.stage=None
        if hasattr(self,'fields'):self.sync_fields((1.,)*3 if self.mode.currentIndex()==2 else (0.,)*3)
    def start_stage(self):
        from freeform_tools_cage_stage import CageTransform
        self.stage=CageTransform(self.controls,self.ids,self.mode.currentIndex())
    def apply_stage(self,values,sync=True):
        if sync:
            values=tuple(round(max(w.minimum(),min(w.maximum(),v)),w.decimals()) for w,v in zip(self.fields,values))
        if self.stage is None:self.start_stage()
        self.controls=self.stage.preview(values)
        if sync:self.sync_fields(values)
        self.validated_cache=None;self.redraw()
    def mode_changed(self,*args):
        self.end_stage();mode=self.mode.currentIndex()
        self.syncing_fields=True
        try:
            for w in self.fields:
                old=w.blockSignals(True)
                try:
                    w.setRange(*((-1e7,1e7) if mode==0 else (-36000.,36000.) if mode==1 else (.001,1000.)));w.setSuffix((' mm',' °',' ×')[mode]);w.setSingleStep((1.,5.,.1)[mode]);w.setValue(1. if mode==2 else 0.)
                finally:w.blockSignals(old)
        finally:self.syncing_fields=False
        self.redraw()
    def numeric(self,*args):
        if self.syncing_fields or self.loading or self.closed or not self.ids:return
        try:
            self.drag=None;self.apply_stage(tuple(w.value() for w in self.fields),sync=False)
        except Exception as e:
            self.sync_fields(self.stage.values if self.stage else ((1.,)*3 if self.mode.currentIndex()==2 else (0.,)*3))
            self.status.setText(_fftr(str(e)))
    def redraw(self,*args):
        if self.loading or self.closed or self.overlay is None:return
        self.overlay.removeAllChildren();p=coin.SoPickStyle();p.style.setValue(coin.SoPickStyle.UNPICKABLE);self.overlay.addChild(p);l=coin.SoLightModel();l.model.setValue(coin.SoLightModel.BASE_COLOR);self.overlay.addChild(l)
        try:
            self.target=vec(group_center(self.controls,self.ids) if self.ids else group_center(self.controls,range(len(self.controls))));self.scale=self.drag['size'] if self.drag else self.gizmo_size()
            delta=offsets(self.base,self.controls)
            layer=coin.SoAnnotation();self.overlay.addChild(layer)
            if self.mesh_mode:self.update_mesh_preview()
            else:
                import numpy as np
                from freeform_tools_cage_general import CageField
                field=self.restrictions.field(CageField(self.bounds,self.dims,self.controls)) if self.restrictions.moving and self.restrictions.names else None
                if self.preview.isChecked():
                    shift=np.asarray(delta,float)
                    for q,w in self.samples:
                        r=field(q) if self.restrictions.moving and self.restrictions.names else q+w@shift
                        if not self.restrictions.moving and self.restrictions.names:r=self.restrictions.fixed.mask.apply(q,r)
                        self.line(layer,[vec(tuple(p)) for p in r],(.3,.9,.45),1.5)
                self.restrictions.draw(layer,field)

            for a,b in links(self.dims):self.line(layer,[vec(self.controls[a]),vec(self.controls[b])],(.2,.8,1.),1.4)
            for i,p in enumerate(self.controls):self.sphere(layer,vec(p),self.scale*(.052 if i in self.ids else .032),(1.,.75,.12) if i in self.ids else (.2,.8,1.))
            if self.numbers.isChecked():draw_labels(self.overlay,[vec(p) for p in self.controls],self.ids)
            if self.ids:
                original=self.overlay;self.overlay=layer
                try:
                    mode=self.mode.currentIndex()
                    if mode==0:self.draw_move_gizmo()
                    else:
                        for i,(axis,col) in enumerate(zip(AXES,COLORS)):
                            if mode==1:self.line(layer,[vec(p) for p in ring_points(tup(self.target),axis,self.scale*(.78+.10*i))],col,3)
                            else:
                                end=self.target+vec(axis)*self.scale;self.line(layer,[self.target,end],col,3);cube(self,layer,end,self.scale*.13,col)
                finally:self.overlay=original
            self.status.setText(_fftr(('%d nodos, %d seleccionados. Previsualización de malla; valida antes de aceptar.' if self.mesh_mode else '%d nodos, %d seleccionados. Retícula verde = previsualización; calcula CAD para validar.')%(len(self.controls),len(self.ids))))
        except Exception as e:self.status.setText(_fftr(str(e)));report(traceback.format_exc())
    def ray(self,p):
        a,b=self.view.projectPointToLine(int(p[0]),int(p[1]));return tup(a),tup(b)
    def begin_box(self,p,ctrl):
        if self.box_start is None:self.box_start=(tuple(p),bool(ctrl));self.drag=None;self.draw_box(p)
    def finish_box(self,p):
        if self.box_start is None:return
        from freeform_tools_paint_math import in_box
        a,add=self.box_start;self.box_start=None
        ids={i for i,q in enumerate(self.controls) if in_box(tuple(self.view.getPointOnScreen(vec(q))),a,p)}
        self.box_select.setChecked(False);self.draw_box(None);self.select(set(self.ids)|ids if add else ids)
    def mouse(self,cb):
        if self.closed:return
        try:
            e=cb.getEvent()
            if self.restrictions.pick.isChecked():
                button=e.getButton()
                if button in (coin.SoMouseButtonEvent.BUTTON1,coin.SoMouseButtonEvent.BUTTON3):
                    if e.getState()==coin.SoButtonEvent.DOWN:self.restrictions.hit(e.getPosition().getValue(),button==coin.SoMouseButtonEvent.BUTTON3)
                    cb.setHandled()
                return
            if e.getButton()!=coin.SoMouseButtonEvent.BUTTON1:return
            if e.getState()==coin.SoButtonEvent.UP:
                if self.box_start is not None:
                    self.finish_box(e.getPosition().getValue());cb.setHandled();return
                if self.drag is not None:self.drag=None;cb.setHandled();self.redraw()
                return
            if e.getState()!=coin.SoButtonEvent.DOWN:return
            p=e.getPosition().getValue();ctrl=e.wasCtrlDown();hits=[];mode=self.mode.currentIndex()
            if self.box_select.isChecked():self.begin_box(p,ctrl);cb.setHandled();return
            if self.ids and not ctrl:
                origin=tup(self.target);a,b=self.ray(p)
                for i,axis in enumerate(AXES):
                    if mode==1:
                        ring=ring_points(origin,axis,self.scale*(.78+.10*i));dist=ring_hit(p,[self.view.getPointOnScreen(vec(q)) for q in ring]);param=radial(a,b,origin,axis)
                        if dist<=10 and param is not None:hits.append((dist,i,param))
                    else:
                        start=self.view.getPointOnScreen(self.target);end=self.view.getPointOnScreen(self.target+vec(axis)*self.scale)
                        if math.dist(start,end)<14:continue
                        dist,t=segment_distance(p,start,end);param=axis_parameter(origin,axis,a,b)
                        if mode==2:dist=math.dist(p,end)
                        if dist<=11 and (mode==2 or .16<=t<=1.18) and param is not None:hits.append((dist,i,param))
                if hits:
                    _,i,param=min(hits,key=lambda h:h[0]);self.end_stage();self.start_stage();self.drag=dict(mode=mode,axis=i,origin=origin,start=param,previous=param,total=0.,size=self.scale,points=list(self.controls),ids=list(self.ids));cb.setHandled();return
            d,i=min((math.dist(p,self.view.getPointOnScreen(vec(q))),i) for i,q in enumerate(self.controls))
            if d<=12:self.select(set(self.ids)^{i} if ctrl else [i]);cb.setHandled()
        except Exception as e:self.drag=None;self.box_start=None;self.draw_box(None);self.status.setText(_fftr(str(e)));report(traceback.format_exc())
    def draw_box(self,p):
        if self.cursor_overlay is None:return
        self.cursor_overlay.removeAllChildren()
        if p is None or self.box_start is None:return
        a,_=self.box_start;b=p;outline=(a,(b[0],a[1]),b,(a[0],b[1]),a)
        pick=coin.SoPickStyle();pick.style.setValue(coin.SoPickStyle.UNPICKABLE);self.cursor_overlay.addChild(pick)
        light=coin.SoLightModel();light.model.setValue(coin.SoLightModel.BASE_COLOR);self.cursor_overlay.addChild(light)
        group=coin.SoAnnotation();self.cursor_overlay.addChild(group)
        self.line(group,[self.view.getPoint(round(x),round(y)) for x,y in outline],(.3,.9,1.),2)
    def motion(self,cb):
        if self.closed:return
        if getattr(self,'box_start',None) is not None:
            try:self.draw_box(cb.getEvent().getPosition().getValue());cb.setHandled()
            except Exception as e:self.box_start=None;self.draw_box(None);report(traceback.format_exc())
            return
        if self.drag is None:return
        try:
            d=self.drag;axis=AXES[d['axis']];a,b=self.ray(cb.getEvent().getPosition().getValue());mode=d['mode'];i=d['axis']
            if mode==1:
                r=radial(a,b,d['origin'],axis)
                if r is None:return
                d['total']+=signed_increment(d['previous'],r,axis);d['previous']=r;amount=d['total'];v=[0.]*3;v[i]=amount;args={'angles':tuple(v)}
            else:
                param=axis_parameter(d['origin'],axis,a,b)
                if param is None:return
                amount=param-d['start'];v=[0.]*3 if mode==0 else [1.]*3;v[i]=amount if mode==0 else scale_factor(1.,amount,d['size']);args={'delta' if mode==0 else 'factors':tuple(v)}
            self.apply_stage(tuple(v));cb.setHandled()
        except Exception as e:self.drag=None;self.status.setText(_fftr(str(e)));report(traceback.format_exc())
    def validate_current(self):
        key=(tuple(self.dims),tuple(tuple(p) for p in self.controls),self.restrictions.key())
        if self.validated_cache is None or self.validated_cache[0]!=key:
            self.validated_cache=(key,self.prepared.build(self.dims,self.controls,*self.restrictions.key()))
        return self.validated_cache[1]
    def setup_mesh_preview(self):
        import numpy as np
        self.mesh_overlay=coin.SoSeparator();self.root.addChild(self.mesh_overlay)
        pick=coin.SoPickStyle();pick.style.setValue(coin.SoPickStyle.UNPICKABLE);self.mesh_overlay.addChild(pick)
        self.mesh_switch=coin.SoSwitch();self.mesh_overlay.addChild(self.mesh_switch)
        group=coin.SoSeparator();self.mesh_switch.addChild(group)
        mat=coin.SoMaterial();mat.diffuseColor.setValue(.65,.77,.82);group.addChild(mat)
        light=coin.SoLightModel();light.model.setValue(coin.SoLightModel.PHONG);group.addChild(light)
        hints=coin.SoShapeHints();hints.vertexOrdering.setValue(coin.SoShapeHints.COUNTERCLOCKWISE);hints.creaseAngle.setValue(.45);group.addChild(hints)
        self.mesh_coords=coin.SoCoordinate3();group.addChild(self.mesh_coords)
        face=coin.SoIndexedFaceSet();f=self.mesh_field.faces
        ix=np.column_stack((f,np.full(len(f),-1,dtype=np.int64))).ravel().tolist()
        face.coordIndex.setValues(0,len(ix),ix);group.addChild(face)
        self.mesh_preview_key=None
    def update_mesh_preview(self):
        if self.mesh_overlay is None:return
        enabled=self.preview.isChecked()
        self.mesh_switch.whichChild.setValue(0 if enabled else -1)
        if enabled:
            key=(tuple(self.dims),tuple(tuple(p) for p in self.controls))
            if key!=self.mesh_preview_key:
                pts=self.mesh_field.deform(self.dims,self.controls)
                self.mesh_coords.point.setValues(0,len(pts),[tuple(p) for p in pts.tolist()]);self.mesh_preview_key=key
            self.obj.ViewObject.Visibility=False;self.mesh_hidden=True
        elif self.mesh_hidden:
            self.obj.ViewObject.Visibility=self.mesh_visibility;self.mesh_hidden=False
    def gizmo_size(self):
        if not self.mesh_mode:return MovePanel.gizmo_size(self)
        try:return MovePanel.gizmo_size(self)
        except Exception:return max(.01,math.dist(*(tuple(r[i] for r in self.bounds) for i in (0,1)))*.22)
    def validate_mesh(self):
        from freeform_tools_mesh_cad import validate_with_recovery
        key=(tuple(self.dims),tuple(tuple(p) for p in self.controls))
        if self.validated_cache is None or self.validated_cache[0]!=key:
            def log(msg):App.Console.PrintMessage('FreeForm Tools 3D: '+msg+'\n')
            try:
                manual=self.mesh_manual.isChecked()
                result,volume,minimum,used,diagnostic=validate_with_recovery(
                    self.mesh_field,self.dims,self.controls,self.obj,
                    getattr(self.mesh_field,'cad_deflection',.05),self.mesh_retry.isChecked() if manual else True,log,self.mesh_exact.isChecked() if manual else True,
                    (self.mesh_tol.value() if self.mesh_adaptive.isChecked() else None) if manual else .02,self.mesh_best.isChecked() if manual else True,automatic=not manual)
            except Exception as exc:
                self.mesh_last_error=str(exc)
                raise
            self.mesh_last_error=''
            if used is not self.mesh_field:
                used.cad_deflection=getattr(used,'cad_deflection',getattr(self.mesh_field,'cad_deflection',.05))
                used.cad_angular=getattr(used,'cad_angular',getattr(self.mesh_field,'cad_angular',.25))
                self.mesh_field=used
                self.mesh_label.setText(_fftr('Malla — %d → %d triángulos. Resultado STL, no BRep.'%(used.input_count,len(used.faces))))
                if self.mesh_overlay is not None:
                    self.root.removeChild(self.mesh_overlay);self.mesh_overlay=None
                    self.setup_mesh_preview();self.update_mesh_preview()
            self.mesh_diagnostic=diagnostic
            self.validated_cache=(key,(result,volume,minimum))
        return self.validated_cache[1]
    def save_mesh_diagnostic(self):
        if not DEVELOPMENT:return
        from freeform_tools_mesh_cad import save_diagnostic
        try:
            path,_=QtWidgets.QFileDialog.getSaveFileName(Gui.getMainWindow(),_fftr('Guardar diagnóstico de malla'),'FFT3D_mesh_diagnostic.npz','NumPy (*.npz)')
            if not path:return
            if not path.lower().endswith('.npz'):path+='.npz'
            manual=self.mesh_manual.isChecked()
            save_diagnostic(path,self.mesh_field,self.dims,self.controls,self.mesh_exact.isChecked() if manual else True,self.mesh_retry.isChecked() if manual else True,(self.mesh_tol.value() if self.mesh_adaptive.isChecked() else None) if manual else .02,getattr(self,"mesh_last_error", ""),self.mesh_best.isChecked() if manual else True,automatic=not manual)
            self.status.setText(_fftr('Diagnóstico de malla guardado.')+' '+path)
        except Exception as e:message(e);report(traceback.format_exc())
    def check_mesh(self):
        m,v,j=self.validate_mesh()
        status=_fftr('Malla cerrada válida: %d triángulos; volumen %.5f mm³. Jacobiano mínimo muestreado %.4f.'%(m.CountFacets,v,j))
        self.status.setText(status+('\n'+self.mesh_diagnostic if self.mesh_diagnostic else ''))
    def accept_mesh(self):
        from freeform_tools_mesh_cad import signature
        o=self.doc.getObject(self.obj.Name)
        if o is None or App.ActiveDocument!=self.doc:raise ValueError('El documento original no está activo.')
        if signature(o)!=self.mesh_signature:raise ValueError('La geometría original cambió durante la edición.')
        mesh,volume,minimum=self.validate_mesh()
        # Restore source visibility before opening the transaction so Undo has the original state.
        if self.mesh_hidden:self.obj.ViewObject.Visibility=self.mesh_visibility;self.mesh_hidden=False
        self.doc.openTransaction('FreeForm Tools 3D: FFD mesh')
        try:
            result=self.doc.addObject('Mesh::Feature','FFT3DDeformedMesh');result.Mesh=mesh;result.Label=source_label(o, log=report)+' — '+_fftr('Malla FFD')
            result.addProperty('App::PropertyString','FFT3DMethod','FreeForm Tools 3D');result.FFT3DMethod='FFD mesh 0.27.9';result.setEditorMode('FFT3DMethod',1)
            if getattr(self,'mesh_diagnostic',''):
                result.addProperty('App::PropertyString','FFT3DValidation','FreeForm Tools 3D');result.FFT3DValidation=self.mesh_diagnostic;result.setEditorMode('FFT3DValidation',1)
            self.doc.recompute();o.ViewObject.Visibility=False;result.ViewObject.Visibility=True;self.doc.commitTransaction()
        except Exception:
            self.doc.abortTransaction();self.doc.recompute();self.update_mesh_preview();raise
        self.mesh_committed=True;Gui.Selection.clearSelection();self.cleanup();Gui.Control.closeDialog();Gui.Selection.addSelection(result);return True
    def check(self):
        try:
            if self.mesh_mode:self.check_mesh();return
            self.redraw();s=self.validate_current()
            for edge in s.Edges:self.line(self.overlay,edge.discretize(Number=33),(1.,.75,.12),2)
            warning=' Aviso: compresión/pliegue del campo en la caja; sólido validado.' if self.prepared.field_min is not None and self.prepared.field_min<=.02 else ''
            if self.prepared.unverified_edges:warning+=' Tangencia no verificable en %d aristas.'%self.prepared.unverified_edges
            if self.prepared.warnings:warning+='\nAvisos: '+'; '.join(self.prepared.warnings)
            if self.prepared.direct_info is not None:warning+=' Ajuste muestreado %.6g mm.'%self.prepared.direct_info.get('error',0.)
            self.status.setText(_fftr('Sólido válido: %d → %d caras; volumen %.5f mm³. Método: %s.'%(len(self.source.Faces),len(s.Faces),s.Volume,self.prepared.last_method or 'jaula FFD')+warning))
        except Exception as e:self.status.setText(_fftr(str(e)));message(e);report(traceback.format_exc())
    def accept(self):
        try:
            if self.mesh_mode:return self.accept_mesh()
            o=self.doc.getObject(self.obj.Name)
            if o is None or App.ActiveDocument!=self.doc:raise ValueError('El documento original no está activo.')
            live=checked_shape(o,organic=True)
            if not live.isEqual(self.live) and live.exportBrepToString()!=self.live.exportBrepToString():raise ValueError('El sólido original cambió durante la edición.')
            if self.edit and (tuple(o.CageDimensions),tuple(xyz(p) for p in o.CageControls))!=self.original:raise ValueError('La jaula original cambió durante la edición.')
            if self.edit and (tuple(getattr(o,'CageFixedElements',())),float(getattr(o,'CageFixedWidth',0.)),tuple(getattr(o,'CageRigidGroups',())),bool(getattr(o,'CagePreserveForm',False)))!=self.original_restrictions:raise ValueError('Las restricciones originales cambiaron durante la edición.')
            # Validate before creating an object or replacing its persisted controls.
            validated=self.validate_current()
            self.doc.openTransaction('FreeForm Tools 3D: jaula FFD')
            try:
                if self.edit:result=o;result.CageDimensions=[int(x) for x in self.dims];result.CageControls=[vec(p) for p in self.controls]
                else:
                    result=self.doc.addObject('Part::FeaturePython','FFT3DDeformationCage');CageProxy(result,self.source,self.dims,self.controls);result.ViewObject.Proxy=0;result.Label=o.Label+' — Jaula FFD';result.ViewObject.ShapeColor=o.ViewObject.ShapeColor;result.ViewObject.DisplayMode='Flat Lines'
                result.Proxy.ensure_restrictions(result);names,width,groups,profile=self.restrictions.key();result.CageFixedElements=list(names);result.CageFixedWidth=width;result.CageRigidGroups=list(groups);result.CagePreserveForm=profile
                result.Proxy.set_validated(result,validated)
                if not hasattr(result,'FFT3DGeometryWarnings'):result.addProperty('App::PropertyStringList','FFT3DGeometryWarnings','FreeForm Tools 3D');result.setEditorMode('FFT3DGeometryWarnings',1)
                result.FFT3DGeometryWarnings=list(self.prepared.warnings)
                self.doc.recompute()
                if result.Status!='OK' or result.Shape.isNull() or not result.Shape.isValid():raise ValueError('No se pudo guardar: '+result.Status)
                # UV-compatible results can be edited with the general editor.
                if self.prepared.kind!='legacy' or self.restrictions.names:
                    if self.prepared.last_method=='orgánica (contornos CAD)':editable=True
                    elif self.prepared.last_method in ('directa','esférica','retícula compatible'):
                        # Do not silently run expensive conforming again just
                        # to assign a routing flag. Later editing prepares its
                        # own model on demand.
                        cad=self.prepared.cad
                        editable=all(cad.planar(f) or cad.direct_rectangular(f) for f in validated.Faces)
                    else:
                        from freeform_tools_general_edit_object import model
                        try:model(validated);editable=True
                        except ValueError:editable=False
                    if not hasattr(result,'FFT3DUVEditable'):result.addProperty('App::PropertyBool','FFT3DUVEditable','FreeForm Tools 3D');result.setEditorMode('FFT3DUVEditable',1)
                    result.FFT3DUVEditable=editable
                if not self.edit:o.ViewObject.Visibility=False
                result.ViewObject.Visibility=True;self.doc.commitTransaction()
            except Exception:self.doc.abortTransaction();self.doc.recompute();raise
            if self.prepared.warnings:App.Console.PrintWarning('FreeForm Tools 3D: '+'; '.join(self.prepared.warnings)+'\n')
            if self.prepared.unverified_edges:App.Console.PrintWarning('FreeForm Tools 3D: tangencia no verificable en %d aristas de la jaula; sólido aceptado tras BOP.\n'%self.prepared.unverified_edges)
            Gui.Selection.clearSelection();self.cleanup();Gui.Control.closeDialog();Gui.Selection.addSelection(result);return True
        except Exception as e:message(e);report(traceback.format_exc());return False
    def reject(self):self.cleanup();Gui.Control.closeDialog();return True
    def cleanup(self):
        self.closed=True;self.drag=None;self.box_start=None
        if self.mesh_mode:
            if self.mesh_overlay is not None:
                try:self.root.removeChild(self.mesh_overlay)
                except Exception:pass
                self.mesh_overlay=None
            if not self.mesh_committed and self.mesh_hidden:
                try:self.obj.ViewObject.Visibility=self.mesh_visibility
                except Exception:pass
            self.mesh_hidden=False
        from freeform_tools_drag_guard import uninstall
        uninstall(self)
        if hasattr(self,'box_input'):self.box_input.detach()
        for kind,token in self.callbacks:
            try:self.view.removeEventCallbackPivy(kind,token)
            except Exception:pass
        self.callbacks=[]
        if self.overlay is not None:
            try:self.root.removeChild(self.overlay)
            except Exception:pass
            self.overlay=None
        if self.cursor_overlay is not None:
            try:self.root.removeChild(self.cursor_overlay)
            except Exception:pass
            self.cursor_overlay=None
        if common.SESSION is self:common.SESSION=None


class _MeshNoRestrictions:
    names=()
    class pick:
        @staticmethod
        def isChecked():return False
    def draw(self,parent):pass


def choose_mesh_mode(obj):
    from freeform_tools_mesh_cad import is_mesh
    if is_mesh(obj):return True
    dlg=QtWidgets.QMessageBox(Gui.getMainWindow());dlg.setWindowTitle(_fftr('Motor de deformación FFD'));dlg.setText(_fftr('Elige el tipo de resultado. El original se conserva.'))
    roles=getattr(QtWidgets.QMessageBox,'ButtonRole',QtWidgets.QMessageBox)
    cad=dlg.addButton(_fftr('Sólido CAD (BRep)'),roles.AcceptRole);mesh=dlg.addButton(_fftr('Malla poligonal'),roles.ActionRole);dlg.addButton(_fftr('Cancelar'),roles.RejectRole);dlg.setDefaultButton(cad)
    (getattr(dlg,'exec',None) or dlg.exec_)();chosen=dlg.clickedButton()
    return False if chosen==cad else True if chosen==mesh else None


def prepare_mesh_mode(obj):
    from freeform_tools_mesh_cad import is_mesh,source_arrays,signature
    from freeform_tools_mesh_ffd import MeshField
    import numpy as np
    deflection=.05;angular=.25
    if not is_mesh(obj):
        deflection,ok=QtWidgets.QInputDialog.getDouble(Gui.getMainWindow(),_fftr('Triangulación CAD'),_fftr('Deflexión lineal (mm):'),.05,.001,100.,3)
        if not ok:return None
        angular,ok=QtWidgets.QInputDialog.getDouble(Gui.getMainWindow(),_fftr('Triangulación CAD'),_fftr('Deflexión angular (rad; menor = más detalle):'),.25,.05,1.5,2)
        if not ok:return None
    pts,faces=source_arrays(obj,deflection,angular)
    default=max(.00001,float(np.linalg.norm(np.ptp(pts,axis=0)))/24.)
    edge,ok=QtWidgets.QInputDialog.getDouble(Gui.getMainWindow(),_fftr('Resolución de deformación'),_fftr('Longitud máxima objetivo de arista (mm; 0 = sin subdividir):'),default,0.,1e7,5)
    if not ok:return None
    field=MeshField(pts,faces,edge);field.cad_deflection=deflection;field.cad_angular=angular
    return field,signature(obj)


class CageCommand:
    def GetResources(self):return {'Accel':'J, K','Pixmap':os.path.join(common.ICONS,'cage.svg'),'MenuText':_fftr('Jaula de deformación libre (FFD)'),'ToolTip':_fftr('Deforma sólidos CAD compatibles o mallas cerradas mediante una jaula de Bernstein de 2–4 nodos por eje. Selecciona nodos o capas y mueve, gira o escala. J, K')}
    def IsActive(self):return App.ActiveDocument is not None and common.SESSION is None
    def Activated(self):
        panel=None
        try:
            if hasattr(Gui.Control,'activeDialog') and Gui.Control.activeDialog():raise ValueError('Cierra primero el panel de tareas activo.')
            sels=Gui.Selection.getSelectionEx()
            if not sels or any(s.Object!=sels[0].Object for s in sels):raise ValueError('Selecciona un único sólido o malla.')
            obj=source_object(sels[0].Object);new=False
            mesh_mode=choose_mesh_mode(obj)
            if mesh_mode is None:return
            if mesh_mode:
                prepared=prepare_mesh_mode(obj)
                if prepared is None:return
                panel=CagePanel(obj,mesh_field=prepared[0],mesh_signature=prepared[1]);common.SESSION=panel;from freeform_tools_ui_help import compact_panel;compact_panel(panel);Gui.Control.showDialog(panel);panel.activate();Gui.Selection.clearSelection();return
            if getattr(getattr(obj,'Proxy',None),'Type',None)==TYPE:
                dlg=QtWidgets.QMessageBox(Gui.getMainWindow());dlg.setWindowTitle(_fftr('Jaula FFD existente'));dlg.setText(_fftr('¿Qué deseas hacer con la jaula?'))
                roles=getattr(QtWidgets.QMessageBox,'ButtonRole',QtWidgets.QMessageBox)
                fresh=dlg.addButton(_fftr('Nueva jaula sobre el sólido deformado'),roles.AcceptRole)
                old=dlg.addButton(_fftr('Editar la jaula anterior'),roles.ActionRole)
                dlg.addButton(_fftr('Cancelar'),roles.RejectRole);dlg.setDefaultButton(fresh)
                (getattr(dlg,'exec',None) or dlg.exec_)();chosen=dlg.clickedButton()
                if chosen not in (fresh,old):return
                new=chosen==fresh
            panel=CagePanel(obj,new_cage=new);common.SESSION=panel;from freeform_tools_ui_help import compact_panel;compact_panel(panel);Gui.Control.showDialog(panel);panel.activate();Gui.Selection.clearSelection()
        except Exception as e:
            if panel is not None:
                panel.cleanup()
                try:Gui.Control.closeDialog()
                except Exception:pass
            message(e);report(traceback.format_exc())
Gui.addCommand('FFT3D_DeformationCage',CageCommand())
