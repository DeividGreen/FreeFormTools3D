"""FFD cage editor with temporary Coin controls and shared XYZ manipulators."""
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
    def __init__(self,o,new_cage=False):
        self.obj=o;self.doc=o.Document;self.live=checked_shape(o);self.edit=not new_cage and getattr(getattr(o,'Proxy',None),'Type',None)==TYPE
        self.source=o.BaseBRep if self.edit else self.live
        self.prepared=PreparedCage(self.source,allow_direct=not self.edit or bool(getattr(o,'CageDirect',False)));self.bounds=self.prepared.bounds
        self.dims=tuple(o.CageDimensions) if self.edit else (3,3,3)
        self.controls=[xyz(p) for p in o.CageControls] if self.edit else lattice(self.bounds,self.dims)
        self.original=(self.dims,tuple(self.controls));self.base=lattice(self.bounds,self.dims);offsets(self.base,self.controls)
        self.view=Gui.activeDocument().activeView();self.root=self.view.getSceneGraph();self.overlay=None;self.callbacks=[];self.closed=False;self.loading=False;self.drag=None;self.box_start=None;self.cursor_overlay=None;self.validated_cache=None
        self.form=QtWidgets.QWidget();self.form.setWindowTitle(_fftr('Jaula de deformación libre (FFD)'));layout=QtWidgets.QVBoxLayout(self.form)
        note=QtWidgets.QLabel(_fftr('Deforma superficies completas con una jaula global XYZ de 2 a 4 nodos por eje. Intenta conservar caras y curvar tapas recortadas mediante FFD directa; si no es compatible, usa la retícula habitual. La compresión de la caja es orientativa: el sólido debe superar BOP. Selecciona nodos o capas y calcula CAD al terminar.'));note.setWordWrap(True);layout.addWidget(note)
        self.form.setToolTip(_fftr((self.form.toolTip()+"\n\n"+note.text()).strip()));note.hide()
        row=QtWidgets.QHBoxLayout();self.res=[]
        for a,n in zip('XYZ',self.dims):
            row.addWidget(QtWidgets.QLabel(_fftr(a)));w=QtWidgets.QSpinBox();w.setRange(2,4);w.setValue(n);self.res.append(w);row.addWidget(w)
        layout.addLayout(row);b=QtWidgets.QPushButton(_fftr('Restablecer jaula (descarta cambios de esta etapa)'));b.clicked.connect(self.reset);layout.addWidget(b)
        self.mode=QtWidgets.QComboBox();self.mode.addItems(_fflist(['Mover nodos (flechas XYZ)','Girar grupo (aros XYZ)','Escalar grupo (tiradores XYZ)']));layout.addWidget(self.mode)
        self.list=QtWidgets.QListWidget();selection_enum=getattr(QtWidgets.QAbstractItemView,'SelectionMode',QtWidgets.QAbstractItemView);self.list.setSelectionMode(selection_enum.ExtendedSelection);self.list.setMaximumHeight(115);layout.addWidget(self.list)
        row=QtWidgets.QHBoxLayout();self.layer_axis=QtWidgets.QComboBox();self.layer_axis.addItems(_fflist(list('XYZ')));row.addWidget(self.layer_axis);self.layer=QtWidgets.QSpinBox();self.layer.setMinimum(1);row.addWidget(self.layer);b=QtWidgets.QPushButton(_fftr('Seleccionar capa'));b.clicked.connect(self.select_layer);row.addWidget(b);layout.addLayout(row)
        row=QtWidgets.QHBoxLayout();b=QtWidgets.QPushButton(_fftr('Todos'));b.clicked.connect(lambda:self.select(range(len(self.controls))));row.addWidget(b);b=QtWidgets.QPushButton(_fftr('Ninguno'));b.clicked.connect(lambda:self.select([]));row.addWidget(b);layout.addLayout(row)
        self.box_select=QtWidgets.QCheckBox(_fftr('Marco rectangular (atraviesa la jaula; se desactiva al soltar)'));layout.addWidget(self.box_select);self.box_select.toggled.connect(self.box_mode_changed)
        self.numbers=QtWidgets.QCheckBox(_fftr('Numerar nodos'));self.numbers.setChecked(True);layout.addWidget(self.numbers)
        self.preview=QtWidgets.QCheckBox(_fftr('Mostrar retícula de superficies deformadas'));self.preview.setChecked(True);layout.addWidget(self.preview)
        hint=QtWidgets.QLabel(_fftr('Clic sobre un nodo para elegirlo; Ctrl+clic para añadir/quitar. También puedes seleccionar varios en la lista. Los nodos son polos de control: el sólido no tiene por qué pasar por ellos. Un nodo interior puede tener poca o ninguna influencia sobre la superficie. Para girar o escalar, selecciona varios nodos.'));hint.setWordWrap(True);layout.addWidget(hint)
        self.form.setToolTip(_fftr((self.form.toolTip()+"\n\n"+hint.text()).strip()));hint.hide()
        form=QtWidgets.QFormLayout();self.fields=[MovePanel.spin(-1e7,1e7,0.,' mm',4,1.) for _ in range(3)]
        for a,w in zip('XYZ',self.fields):form.addRow(_fftr('Incremento '+a),w)
        layout.addLayout(form);b=QtWidgets.QPushButton(_fftr('Aplicar transformación numérica al grupo'));b.clicked.connect(self.numeric);layout.addWidget(b)
        from freeform_tools_constraints_ui import RestrictionPanel
        self.restrictions=RestrictionPanel(self,self.source,layout,tuple(getattr(o,'CageFixedElements',())) if self.edit else (),float(getattr(o,'CageFixedWidth',0.)) if self.edit else None,reference_only=self.edit)
        self.original_restrictions=(tuple(getattr(o,'CageFixedElements',())),float(getattr(o,'CageFixedWidth',0.)))
        self.status=QtWidgets.QLabel();self.status.setWordWrap(True);layout.addWidget(self.status)
        b=QtWidgets.QPushButton(_fftr('Calcular vista CAD y validar'));b.clicked.connect(self.check);layout.addWidget(b)
        self.layer_axis.currentIndexChanged.connect(self.layer_range);self.mode.currentIndexChanged.connect(self.mode_changed);self.numbers.toggled.connect(self.redraw);self.preview.toggled.connect(self.redraw)
        self.populate();self.list.itemSelectionChanged.connect(self.selection_changed)
    def restrictions_changed(self):
        self.validated_cache=None;self.drag=None;self.redraw()
    def box_mode_changed(self,enabled):
        self.box_start=None;self.draw_box(None)
        if not enabled and hasattr(self,'box_input'):self.box_input.release()
    def activate(self):
        self.overlay=coin.SoSeparator();self.root.addChild(self.overlay);self.cursor_overlay=coin.SoSeparator();self.root.addChild(self.cursor_overlay)
        for event,cb in ((coin.SoMouseButtonEvent,self.mouse),(coin.SoLocation2Event,self.motion)):
            kind=event.getClassTypeId();self.callbacks.append((kind,self.view.addEventCallbackPivy(kind,cb)))
        from freeform_tools_drag_guard import install
        install(self)
        from freeform_tools_cage_input import BoxInput
        self.box_input=BoxInput(self)
        self.redraw()
    def cache_preview(self):
        # Cap transient geometry; CAD always reconstructs every face.
        import numpy as np
        self.samples=[(np.asarray(line,float),np.asarray([weights(p,self.bounds,self.dims) for p in line],float)) for line in self.prepared.lines]
    def populate(self):
        self.loading=True
        try:
            self.list.clear()
            for i,(a,b,c) in enumerate(indices(self.dims)):self.list.addItem(_fftr('%d — X%d Y%d Z%d'%(i+1,a+1,b+1,c+1)))
            self.ids=[];self.layer_range();self.cache_preview()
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
        self.ids=[i for i in range(len(self.controls)) if self.list.item(i).isSelected()];self.drag=None;self.redraw()
    def reset(self):
        self.box_start=None;self.draw_box(None);self.box_select.setChecked(False);self.drag=None;self.dims=tuple(w.value() for w in self.res);self.base=lattice(self.bounds,self.dims);self.controls=list(self.base);self.populate()
    def mode_changed(self,*args):
        self.drag=None;mode=self.mode.currentIndex()
        for w in self.fields:
            w.setRange(*((-1e7,1e7) if mode==0 else (-360.,360.) if mode==1 else (.001,1000.)));w.setSuffix((' mm',' °',' ×')[mode]);w.setSingleStep((1.,5.,.1)[mode]);w.setValue(1. if mode==2 else 0.)
        self.redraw()
    def numeric(self):
        try:
            if not self.ids:raise ValueError('Selecciona uno o varios nodos.')
            for w in self.fields:w.interpretText()
            v=tuple(w.value() for w in self.fields);mode=self.mode.currentIndex();args=({'delta':v},{'angles':v},{'factors':v})[mode]
            self.controls=transform_nodes(self.controls,self.ids,**args);self.drag=None;self.redraw()
            for w in self.fields:w.setValue(1. if mode==2 else 0.)
        except Exception as e:self.status.setText(_fftr(str(e)));message(e)
    def redraw(self,*args):
        if self.loading or self.closed or self.overlay is None:return
        self.overlay.removeAllChildren();p=coin.SoPickStyle();p.style.setValue(coin.SoPickStyle.UNPICKABLE);self.overlay.addChild(p);l=coin.SoLightModel();l.model.setValue(coin.SoLightModel.BASE_COLOR);self.overlay.addChild(l)
        try:
            self.target=vec(group_center(self.controls,self.ids) if self.ids else group_center(self.controls,range(len(self.controls))));self.scale=self.drag['size'] if self.drag else self.gizmo_size()
            delta=offsets(self.base,self.controls)
            layer=coin.SoAnnotation();self.overlay.addChild(layer)
            if self.preview.isChecked():
                import numpy as np
                shift=np.asarray(delta,float)
                for q,w in self.samples:
                    r=q+w@shift;r=self.restrictions.mask.apply(q,r) if self.restrictions.names else r
                    self.line(layer,[vec(tuple(p)) for p in r],(.3,.9,.45),1.5)
            self.restrictions.draw(layer)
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
            self.status.setText(_fftr('%d nodos, %d seleccionados. Retícula verde = previsualización; calcula CAD para validar.'%(len(self.controls),len(self.ids))))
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
        if self.closed or self.restrictions.pick.isChecked():return
        try:
            e=cb.getEvent()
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
                    _,i,param=min(hits,key=lambda h:h[0]);self.drag=dict(mode=mode,axis=i,origin=origin,start=param,previous=param,total=0.,size=self.scale,points=list(self.controls),ids=list(self.ids));cb.setHandled();return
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
            self.controls=transform_nodes(d['points'],d['ids'],**args);self.redraw();cb.setHandled()
        except Exception as e:self.drag=None;self.status.setText(_fftr(str(e)));report(traceback.format_exc())
    def validate_current(self):
        key=(tuple(self.dims),tuple(tuple(p) for p in self.controls),self.restrictions.key())
        if self.validated_cache is None or self.validated_cache[0]!=key:
            self.validated_cache=(key,self.prepared.build(self.dims,self.controls,*self.restrictions.key()))
        return self.validated_cache[1]
    def check(self):
        try:
            self.redraw();s=self.validate_current()
            for edge in s.Edges:self.line(self.overlay,edge.discretize(Number=33),(1.,.75,.12),2)
            warning=' Aviso: compresión/pliegue del campo en la caja; el sólido resultante supera BOP.' if self.prepared.field_min is not None and self.prepared.field_min<=.02 else ''
            if self.prepared.unverified_edges:warning+=' Tangencia no verificable en %d aristas; BOP correcto.'%self.prepared.unverified_edges
            self.status.setText(_fftr('Sólido válido: %d → %d caras; volumen %.5f mm³. BOP correcto. Método: %s.'%(len(self.source.Faces),len(s.Faces),s.Volume,self.prepared.last_method or 'jaula FFD')+warning))
        except Exception as e:self.status.setText(_fftr(str(e)));message(e);report(traceback.format_exc())
    def accept(self):
        try:
            o=self.doc.getObject(self.obj.Name)
            if o is None or App.ActiveDocument!=self.doc:raise ValueError('El documento original no está activo.')
            live=checked_shape(o)
            if not live.isEqual(self.live) and live.exportBrepToString()!=self.live.exportBrepToString():raise ValueError('El sólido original cambió durante la edición.')
            if self.edit and (tuple(o.CageDimensions),tuple(xyz(p) for p in o.CageControls))!=self.original:raise ValueError('La jaula original cambió durante la edición.')
            if self.edit and (tuple(getattr(o,'CageFixedElements',())),float(getattr(o,'CageFixedWidth',0.)))!=self.original_restrictions:raise ValueError('Las restricciones originales cambiaron durante la edición.')
            # Validate before creating an object or replacing its persisted controls.
            validated=self.validate_current()
            self.doc.openTransaction('FreeForm Tools 3D: jaula FFD')
            try:
                if self.edit:result=o;result.CageDimensions=[int(x) for x in self.dims];result.CageControls=[vec(p) for p in self.controls]
                else:
                    result=self.doc.addObject('Part::FeaturePython','FFT3DDeformationCage');CageProxy(result,self.source,self.dims,self.controls);result.ViewObject.Proxy=0;result.Label=o.Label+' — Jaula FFD';result.ViewObject.ShapeColor=o.ViewObject.ShapeColor;result.ViewObject.DisplayMode='Flat Lines'
                result.Proxy.ensure_restrictions(result);result.CageFixedElements=list(self.restrictions.names);result.CageFixedWidth=self.restrictions.width.value()
                result.Proxy.set_validated(result,validated)
                self.doc.recompute()
                if result.Status!='OK' or result.Shape.isNull() or not result.Shape.isValid():raise ValueError('No se pudo guardar: '+result.Status)
                # UV-compatible results can be edited with the general editor.
                if self.prepared.kind!='legacy' or self.restrictions.names:
                    if self.prepared.last_method in ('directa','esférica','retícula compatible'):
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
            if self.prepared.unverified_edges:App.Console.PrintWarning('FreeForm Tools 3D: tangencia no verificable en %d aristas de la jaula; sólido aceptado tras BOP.\n'%self.prepared.unverified_edges)
            Gui.Selection.clearSelection();self.cleanup();Gui.Control.closeDialog();Gui.Selection.addSelection(result);return True
        except Exception as e:message(e);report(traceback.format_exc());return False
    def reject(self):self.cleanup();Gui.Control.closeDialog();return True
    def cleanup(self):
        self.closed=True;self.drag=None;self.box_start=None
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


class CageCommand:
    def GetResources(self):return {'Accel':'J, K','Pixmap':os.path.join(common.ICONS,'cage.svg'),'MenuText':_fftr('Jaula de deformación libre (FFD)'),'ToolTip':_fftr('Deforma superficies CAD compatibles, cilindros y esferas completos mediante una jaula de Bernstein de 2–4 nodos por eje. Selecciona nodos o capas y mueve, gira o escala. J, K')}
    def IsActive(self):return App.ActiveDocument is not None and common.SESSION is None
    def Activated(self):
        panel=None
        try:
            if hasattr(Gui.Control,'activeDialog') and Gui.Control.activeDialog():raise ValueError('Cierra primero el panel de tareas activo.')
            sels=Gui.Selection.getSelectionEx()
            if not sels or any(s.Object!=sels[0].Object for s in sels):raise ValueError('Selecciona un único sólido.')
            obj=source_object(sels[0].Object);new=False
            if getattr(getattr(obj,'Proxy',None),'Type',None)==TYPE:
                dlg=QtWidgets.QMessageBox(Gui.getMainWindow());dlg.setWindowTitle(_fftr('Jaula FFD existente'));dlg.setText(_fftr('¿Qué deseas hacer con la jaula?'))
                roles=getattr(QtWidgets.QMessageBox,'ButtonRole',QtWidgets.QMessageBox)
                fresh=dlg.addButton(_fftr('Nueva jaula sobre el sólido deformado'),roles.AcceptRole)
                old=dlg.addButton(_fftr('Editar la jaula anterior'),roles.ActionRole)
                dlg.addButton(_fftr('Cancelar'),roles.RejectRole);dlg.setDefaultButton(fresh)
                (getattr(dlg,'exec',None) or dlg.exec_)();chosen=dlg.clickedButton()
                if chosen not in (fresh,old):return
                new=chosen==fresh
            panel=CagePanel(obj,new_cage=new);common.SESSION=panel;Gui.Control.showDialog(panel);panel.activate();Gui.Selection.clearSelection()
        except Exception as e:
            if panel is not None:
                panel.cleanup()
                try:Gui.Control.closeDialog()
                except Exception:pass
            message(e);report(traceback.format_exc())
Gui.addCommand('FFT3D_DeformationCage',CageCommand())
