"""FreeForm Tools 3D beta: non-destructive preview, then a single undoable edit."""
from freeform_tools_i18n import text as _fftr, texts as _fflist, add_choices as _ffchoices, choice as _ffchoice
import os
import math
import FreeCAD as App
import FreeCADGui as Gui
from pivy import coin
try:
    from PySide import QtCore, QtWidgets
except ImportError:
    from PySide import QtCore, QtGui as QtWidgets
from freeform_tools_math import axis_parameter, segment_distance, chain_segments, arrow_rotation, group_center, translate_nodes, check_new_point, transform_nodes, influence_weights

ICONS = os.path.join(os.path.dirname(__file__), 'Resources', 'icons')
AXES = ((1.,0.,0.), (0.,1.,0.), (0.,0.,1.))
COLORS = ((0.95,0.22,0.22), (0.18,0.8,0.32), (0.25,0.52,1.0))
SESSION = None

def tup(v):
    return (float(v.x), float(v.y), float(v.z))

def vec(p):
    return App.Vector(*p)

def message(s):
    QtWidgets.QMessageBox.warning(Gui.getMainWindow(), _fftr('FreeForm Tools 3D'), _fftr(str(s)))

def report(s):
    App.Console.PrintError('FreeForm Tools 3D: ' + str(s) + '\n')

def selected_one():
    sels = Gui.Selection.getSelectionEx()
    if len(sels)!=1:
        raise ValueError('Selecciona un único objeto o vértice en la vista 3D.')
    return sels[0]

def supported_wire(o):
    if getattr(getattr(o,'Proxy',None),'Type',None)!='Wire' or 'Points' not in o.PropertiesList:
        raise ValueError('selecciona una línea o polilínea Draft. Para un sketch, usa Convertir sketch a trayectoria 3D.')
    if len(o.Points)<2 or getattr(o,'Closed',False):
        raise ValueError('Esta beta admite únicamente cadenas abiertas de segmentos rectos.')
    if any(getattr(o,k,None) for k in ('Base','Tool')):
        raise ValueError('No se admiten polilíneas derivadas de otros objetos.')
    if any(abs(float(getattr(getattr(o,k,0),'Value',getattr(o,k,0))))>1e-9 for k in ('FilletRadius','ChamferSize','Subdivisions')):
        raise ValueError('No se admiten todavía redondeos, chaflanes o subdivisiones.')
    if str(getattr(o,'MapMode','Deactivated')) not in ('Deactivated',''):
        raise ValueError('Desactiva el soporte de la polilínea antes de editarla.')
    if hasattr(o,'getGlobalPlacement'):
        gp=o.getGlobalPlacement()
        if (gp.Base-o.Placement.Base).Length>1e-7 or (gp.Rotation.multVec(App.Vector(1,0,0))-o.Placement.Rotation.multVec(App.Vector(1,0,0))).Length>1e-7 or (gp.Rotation.multVec(App.Vector(0,1,0))-o.Placement.Rotation.multVec(App.Vector(0,1,0))).Length>1e-7:
            raise ValueError('Por ahora no se admiten objetos dentro de contenedores transformados.')
    if any(p[0]=='Points' for p in getattr(o,'ExpressionEngine',[])):
        raise ValueError('Points está controlado por una expresión.')

def make_wire(doc, points, label):
    import Draft
    if App.ActiveDocument != doc:
        raise ValueError('Activa el documento de destino.')
    doc.openTransaction(label)
    try:
        obj=Draft.make_wire(points, closed=False, face=False)
        if obj is None:
            raise RuntimeError('Draft no pudo crear la trayectoria.')
        obj.Label=label
        obj.ViewObject.LineWidth=2.5
        obj.ViewObject.PointSize=7.0
        try: obj.ViewObject.DisplayMode='Flat Lines'
        except Exception: pass
        doc.recompute()
        if obj.Shape.isNull() or not obj.Shape.isValid():
            raise RuntimeError('La trayectoria generada no es válida.')
        doc.commitTransaction()
        return obj
    except Exception:
        doc.abortTransaction()
        raise

def current_doc():
    return App.ActiveDocument or App.newDocument('VertexToolsDemo')

def safe_clear_session():
    global SESSION
    if SESSION is not None:
        SESSION.cleanup()
        SESSION=None

class MovePanel:
    def __init__(self, obj, indices, mode=0, world_points=None):
        self.obj=obj; self.doc=obj.Document; self.view=Gui.activeDocument().activeView()
        self.root=self.view.getSceneGraph(); self.overlay=None; self.callbacks=[]
        self.indices=tuple(sorted(set(indices))); self.closed=False; self.drag=None
        self.placement=obj.Placement
        self.local=[App.Vector(p.x,p.y,p.z) for p in obj.Points] if world_points is None else [self.placement.inverse().multVec(vec(p)) for p in world_points]
        self.world=[self.placement.multVec(p) for p in self.local] if world_points is None else [vec(p) for p in world_points]
        self.world_coords=[tup(p) for p in self.world]
        self.origin=vec(group_center(self.world_coords,self.indices)); self.target=vec(tup(self.origin))
        self.angles=(0.,0.,0.); self.factors=(1.,1.,1.); self.radius=0.; self.falloff='smooth' 
        self.form=QtWidgets.QWidget(); self.form.setWindowTitle(_fftr('Transformar vértices 3D'))
        layout=QtWidgets.QVBoxLayout(self.form)
        title=QtWidgets.QLabel(); layout.addWidget(title); title.hide()
        info=QtWidgets.QLabel(_fftr(f'{obj.Label} — {len(self.indices)} de {len(self.local)} vértices seleccionados')); info.setWordWrap(True); layout.addWidget(info)
        nodes=QtWidgets.QLabel(_fftr('Nodos: '+', '.join(str(i+1) for i in self.indices))); nodes.setWordWrap(True); layout.addWidget(nodes); nodes.hide()
        if len(self.indices)>1:
            pivot=QtWidgets.QLabel(_fftr('Pivote: centro de los vértices seleccionados. XYZ son las coordenadas globales de ese centro.')); pivot.setWordWrap(True); layout.addWidget(pivot)
            self.form.setToolTip(_fftr((self.form.toolTip()+"\n\n"+pivot.text()).strip()));pivot.hide()
        self.number_check=QtWidgets.QCheckBox(_fftr("Mostrar numeración de vértices")); layout.addWidget(self.number_check); self.number_check.toggled.connect(lambda *_: self.redraw())
        self.hint=QtWidgets.QLabel(); self.hint.setWordWrap(True); layout.addWidget(self.hint); self.hint.hide()
        tabs=QtWidgets.QTabWidget(); self.tabs=tabs; layout.addWidget(tabs)
        move=QtWidgets.QWidget(); move_layout=QtWidgets.QVBoxLayout(move); tabs.addTab(move,_fftr('Mover')+' (⇧G)')
        grid=QtWidgets.QFormLayout(); self.fields=[]; self.relative_fields=[]
        for i,name in enumerate(('X','Y','Z')):
            field=self.spin(-1e8,1e8,tup(self.target)[i],' mm',4,1.)
            self.fields.append(field); field.valueChanged.connect(lambda value,i=i:self.coordinate_changed(i,value,False))
            grid.addRow(_fftr(name+(' centro' if len(self.indices)>1 else ' global')),field)
        move_layout.addLayout(grid)
        heading=QtWidgets.QLabel(_fftr('Incrementos desde la posición inicial:'));move_layout.addWidget(heading);heading.hide()
        relative=QtWidgets.QFormLayout()
        for i,name in enumerate(('X','Y','Z')):
            field=self.spin(-2e8,2e8,0.,' mm',4,1.)
            self.relative_fields.append(field); field.valueChanged.connect(lambda value,i=i:self.coordinate_changed(i,value,True))
            relative.addRow(_fftr('Δ'+name),field)
        move_layout.addLayout(relative)
        # Snap to the original coordinates of another vertex, without welding.
        self.vertex_snap=QtWidgets.QCheckBox(_fftr('Snap a vértices (eje activo)'));move_layout.addWidget(self.vertex_snap)
        self.vertex_snap.setToolTip(_fftr('Durante el arrastre, acerca el nodo de referencia al vértice destino. Solo se iguala la coordenada del eje activo; no se fusionan nodos. Fija el vértice de referencia durante el ajuste de planitud. Sin edición proporcional ni restricciones geométricas.'))
        self.snap_anchor=QtWidgets.QComboBox()
        for i in self.indices:self.snap_anchor.addItem(_fftr('Nodo %d'%(i+1)),i)
        self.snap_reference=QtWidgets.QComboBox()
        for i,p in enumerate(self.world_coords):
            if i not in self.indices:self.snap_reference.addItem(_fftr('Nodo %d (%.3f; %.3f; %.3f)'%((i+1,)+tuple(p))),i)
        self.snap_axis=QtWidgets.QComboBox();self.snap_axis.addItems(_fflist(['X','Y','Z']))
        self.snap_options=QtWidgets.QWidget();sr=QtWidgets.QFormLayout(self.snap_options);sr.addRow(_fftr('Nodo móvil'),self.snap_anchor);sr.addRow(_fftr('Referencia original'),self.snap_reference);sr.addRow(_fftr('Eje'),self.snap_axis);move_layout.addWidget(self.snap_options)
        self.snap_pick=QtWidgets.QPushButton(_fftr('Elegir y alinear en visor'));self.snap_pick.setCheckable(True);self.snap_pick.setToolTip(_fftr('Elige el eje y el nodo móvil, pulsa aquí y haz clic en un vértice turquesa. Esc cancela la elección.'));sr.addRow(_fftr(self.snap_pick));self.snap_pick.toggled.connect(self.snap_pick_changed)
        b=QtWidgets.QPushButton(_fftr('Alinear coordenada'));sr.addRow(_fftr(b));b.clicked.connect(self.align_vertex);b.setToolTip(_fftr('Iguala solo la coordenada del eje indicado. Si ya coincide no desplaza nada.'));self.snap_note=QtWidgets.QLabel();self.snap_note.setWordWrap(True);sr.addRow(_fftr(self.snap_note));self.snap_options.hide();self.vertex_snap.toggled.connect(self.snap_options.setVisible);self.vertex_snap.toggled.connect(self.snap_toggled)
        self.vertex_snap.setEnabled(self.snap_reference.count()>0);b.setEnabled(self.snap_reference.count()>0)
        self.snap_marker=None;self.snap_lock=None;self.snap_anchor_lock=None;self.snap_pick_release=False
        rotation=QtWidgets.QWidget(); rotation_layout=QtWidgets.QVBoxLayout(rotation); tabs.addTab(rotation,_fftr('Girar')+' (⇧R)')
        scaling=QtWidgets.QWidget(); scaling_layout=QtWidgets.QVBoxLayout(scaling); tabs.addTab(scaling,_fftr('Escalar')+' (⇧S)')
        for i,key in enumerate(('G','R','S')):tabs.setTabToolTip(i,_fftr('Atajo con el visor activo: Shift+')+key)
        note=QtWidgets.QLabel(_fftr('Pivote: centro inicial. Escala XYZ global, giro X → Y → Z y desplazamiento final. Con un solo nodo, gira o escala los vecinos si activas la influencia proporcional.')); note.setWordWrap(True); rotation_layout.addWidget(note)
        self.form.setToolTip(_fftr((self.form.toolTip()+"\n\n"+note.text()).strip()));note.hide()
        form=QtWidgets.QFormLayout(); self.angle_fields=[]; self.scale_fields=[]
        for axis in 'XYZ':
            field=self.spin(-360.,360.,0.,' °',3,5.); self.angle_fields.append(field); form.addRow(_fftr('Giro '+axis),field)
            field.valueChanged.connect(self.transform_changed)
        rotation_layout.addLayout(form)
        heading=QtWidgets.QLabel(_fftr('Factores respecto al centro inicial de la selección.'));scaling_layout.addWidget(heading);heading.hide()
        form=QtWidgets.QFormLayout()
        self.uniform=QtWidgets.QCheckBox(_fftr('Escala uniforme (XYZ)')); self.uniform.setChecked(True); scaling_layout.addWidget(self.uniform)
        for i,axis in enumerate('XYZ'):
            field=self.spin(.001,1000.,1.,' ×',4,.1); self.scale_fields.append(field); form.addRow(_fftr('Factor '+axis),field)
            field.valueChanged.connect(self.transform_changed)
            if i: field.setEnabled(False)
        self.uniform.toggled.connect(self.uniform_changed)
        scaling_layout.addLayout(form)
        tabs.setCurrentIndex(mode)
        influence=QtWidgets.QGroupBox(_fftr('Edición proporcional (común a las tres herramientas)')); influence_layout=QtWidgets.QVBoxLayout(influence); layout.addWidget(influence)
        self.proportional=QtWidgets.QCheckBox(_fftr('Activar edición proporcional')); influence_layout.addWidget(self.proportional)
        influence.setToolTip(_fftr('Influencia según distancia 3D inicial al nodo seleccionado más cercano.'))
        f=QtWidgets.QFormLayout(); self.radius_field=self.spin(.001,1e8,max(.001,min(1e8,float(obj.Shape.BoundBox.DiagonalLength)*.3)),' mm',3,1.)
        self.falloff_field=QtWidgets.QComboBox(); self.falloff_field.addItems(_fflist(['Suave','Lineal'])); f.addRow(_fftr('Radio'),self.radius_field); f.addRow(_fftr('Influencia'),self.falloff_field); influence_layout.addLayout(f)
        self.proportional.toggled.connect(self.transform_changed); self.radius_field.valueChanged.connect(self.transform_changed); self.falloff_field.currentIndexChanged.connect(self.transform_changed)
        self.delta=QtWidgets.QLabel(); self.delta.setWordWrap(True); layout.addWidget(self.delta)
        self.snap=QtWidgets.QCheckBox(_fftr('Paso de arrastre')); self.snap.setChecked(False)
        self.step=QtWidgets.QDoubleSpinBox(); self.step.setRange(.001,10000); self.step.setDecimals(3); self.step.setValue(1); self.step.setSuffix(' mm')
        row=QtWidgets.QHBoxLayout(); row.addWidget(self.snap); row.addWidget(self.step); layout.addLayout(row)
        reset=QtWidgets.QPushButton(_fftr('Restablecer transformación')); reset.clicked.connect(self.reset); layout.addWidget(reset)
        self.status=QtWidgets.QLabel(); self.status.setWordWrap(True); layout.addWidget(self.status)
        self.scale=self.gizmo_size(); self.update_delta()
        self.snap_steps=[1.,5.,.1]; self.last_tab=mode; tabs.currentChanged.connect(self.tab_changed); self.tab_changed(mode)

    def tab_changed(self,index):
        self.drag=None
        if index!=0:self.snap_pick.setChecked(False)
        self.snap_steps[self.last_tab]=self.step.value() if self.last_tab!=index else self.snap_steps[self.last_tab]
        self.last_tab=index
        self.step.setSuffix((' mm',' °',' ×')[index]); self.step.setValue(self.snap_steps[index])
        self.hint.setText(_fftr(('Flechas XYZ','Aros de giro','Tiradores de escala')[index]+' · Amarillo: vista previa'))
        self.hint.setToolTip(_fftr(('Arrastra una flecha XYZ.','Arrastra un aro de color. Usa una vista donde el aro no quede de canto.','Arrastra un cubo de color. Desactiva escala uniforme para modificar un solo eje.')[index]+' Aceptar aplica los cambios.'))
        self.redraw()

    @staticmethod
    def spin(low,high,value,suffix,decimals,step):
        field=QtWidgets.QDoubleSpinBox(); field.setDecimals(decimals); field.setRange(low,high); field.setSingleStep(step); field.setSuffix(suffix); field.setKeyboardTracking(False); field.setValue(value)
        return field

    @staticmethod
    def write_field(field,value):
        previous=field.blockSignals(True); field.setValue(value); field.blockSignals(previous)

    def sync_fields(self):
        for field,value in zip(self.fields,tup(self.target)): self.write_field(field,value)
        for field,value in zip(self.relative_fields,tup(self.target-self.origin)): self.write_field(field,value)

    def uniform_changed(self,checked):
        for field in self.scale_fields[1:]: field.setEnabled(not checked)
        self.transform_changed()

    def transform_changed(self,*args):
        if self.closed: return
        self.drag=None
        old=(self.angles,self.factors,self.radius,self.falloff)
        self.angles=tuple(f.value() for f in self.angle_fields)
        self.factors=tuple(f.value() for f in self.scale_fields)
        if self.uniform.isChecked():
            self.factors=(self.factors[0],)*3
            for f,v in zip(self.scale_fields,self.factors): self.write_field(f,v)
        self.radius=self.radius_field.value() if self.proportional.isChecked() else 0.
        self.falloff='smooth' if self.falloff_field.currentIndex()==0 else 'linear'
        try: self.preview_points()
        except ValueError as e:
            self.angles,self.factors,self.radius,self.falloff=old
            for f,v in zip(self.angle_fields,self.angles): self.write_field(f,v)
            for f,v in zip(self.scale_fields,self.factors): self.write_field(f,v)
            previous=self.proportional.blockSignals(True); self.proportional.setChecked(self.radius>0); self.proportional.blockSignals(previous)
            if self.radius>0: self.write_field(self.radius_field,self.radius)
            previous=self.falloff_field.blockSignals(True); self.falloff_field.setCurrentIndex(0 if self.falloff=='smooth' else 1); self.falloff_field.blockSignals(previous)
            # If a uniform toggle was invalid, restore independent factors.
            if len(set(self.factors))>1:
                previous=self.uniform.blockSignals(True); self.uniform.setChecked(False); self.uniform.blockSignals(previous)
                for f in self.scale_fields[1:]: f.setEnabled(True)
            self.status.setText(_fftr(str(e))); return
        self.redraw(); self.status.setText(_fftr('Transformación en vista previa. Pulsa Aceptar para aplicar.'))

    def getStandardButtons(self):
        buttons = QtWidgets.QDialogButtonBox.Ok | QtWidgets.QDialogButtonBox.Cancel
        return int(getattr(buttons, 'value', buttons))

    def gizmo_size(self):
        try:
            center=self.view.getPointOnScreen(self.target)
            a=self.view.getPoint(center[0],center[1]); b=self.view.getPoint(center[0]+85,center[1]); size=(b-a).Length
            if math.isfinite(size) and size>1e-8:
                return size
        except Exception:
            pass
        return max(.01, self.obj.Shape.BoundBox.DiagonalLength*.22)

    def activate(self):
        self.overlay=coin.SoSeparator(); self.root.addChild(self.overlay)
        for event,cb in ((coin.SoMouseButtonEvent,self.mouse),(coin.SoLocation2Event,self.motion)):
            kind=event.getClassTypeId(); token=self.view.addEventCallbackPivy(kind,cb); self.callbacks.append((kind,token))
        from freeform_tools_drag_guard import install
        install(self)
        from freeform_tools_snap_input import install as install_snap
        install_snap(self)
        from freeform_tools_panel_keys import install as install_keys
        install_keys(self,'transform')
        self.redraw()

    def color(self,parent,c):
        mat=coin.SoBaseColor(); mat.rgb.setValue(*c); parent.addChild(mat)

    def line(self,parent,pts,c,width):
        sep=coin.SoSeparator(); self.color(sep,c)
        style=coin.SoDrawStyle(); style.lineWidth.setValue(width); sep.addChild(style)
        coords=coin.SoCoordinate3(); coords.point.setValues(0,len(pts),[tup(p) for p in pts]); sep.addChild(coords)
        line=coin.SoLineSet(); line.numVertices.setValue(len(pts)); sep.addChild(line); parent.addChild(sep)

    def sphere(self,parent,p,r,c):
        sep=coin.SoSeparator(); self.color(sep,c); tr=coin.SoTranslation(); tr.translation.setValue(*tup(p)); sep.addChild(tr)
        s=coin.SoSphere(); s.radius.setValue(r); sep.addChild(s); parent.addChild(sep)

    def preview_points(self, target=None):
        target=self.target if target is None else target
        return [vec(p) for p in transform_nodes(self.world_coords,self.indices,tup(target-self.origin),self.angles,self.factors,self.radius,self.falloff)]

    def redraw(self):
        if self.closed or self.overlay is None: return
        self.overlay.removeAllChildren()
        pick=coin.SoPickStyle(); pick.style.setValue(coin.SoPickStyle.UNPICKABLE); self.overlay.addChild(pick)
        lighting=coin.SoLightModel(); lighting.model.setValue(coin.SoLightModel.BASE_COLOR); self.overlay.addChild(lighting)
        try:pts=self.preview_points()
        except ValueError as exc:
            self.status.setText(_fftr(str(exc)))
            if self.vertex_snap.isChecked():self.snap_note.setText(_fftr(str(exc)))
            return
        self.draw_geometry(pts)
        for index in self.indices:
            self.sphere(self.overlay,pts[index],self.scale*.042,(1.,.78,.13))
        if self.radius>0:
            for index,w in enumerate(influence_weights(self.world_coords,self.indices,self.radius,self.falloff)):
                if index not in self.indices and w>0:
                    self.sphere(self.overlay,pts[index],self.scale*(.022+.018*w),(.15,.80,.85))
        if len(self.indices)>1:
            self.sphere(self.overlay,self.target,self.scale*.032,(.95,.95,.95))
        if self.tabs.currentIndex()==0:
            self.draw_move_gizmo()
        else:
            from freeform_tools_gizmo import draw
            draw(self)
        if getattr(self,'snap_marker',None) is not None and self.tabs.currentIndex()==0:
            self.sphere(self.overlay,vec(self.snap_marker),self.scale*.055,(.1,.95,.8))
        if self.snap_pick.isChecked() and self.tabs.currentIndex()==0:
            for i,q in self.snap_references():self.sphere(self.overlay,vec(q),self.scale*.036,(.1,.95,.8))
            anchor=self.snap_anchor.currentData()
            if anchor is not None:self.sphere(self.overlay,pts[int(anchor)],self.scale*.058,(1.,.55,.12))
        self.update_delta()
        if self.number_check.isChecked():
            from freeform_tools_vertex_labels import draw_labels
            draw_labels(self.overlay,pts,self.indices)

    def draw_geometry(self,pts):
        self.line(self.overlay,pts,(1.,.78,.13),3)
        # Preview the actual linked spline shape using its clamped knot basis.
        from freeform_tools_spline_object import linked_splines
        from freeform_tools_spline_math import sample_curve
        for spline in linked_splines(self.obj):
            if spline.ViewObject.Visibility:
                if getattr(spline.Proxy,'Type',None)=='FFT3D_InterpolatedSpline':
                    from freeform_tools_interpolation_object import preview_edge, sample_edge
                    try: samples=sample_edge(preview_edge(spline,pts))
                    except Exception: samples=[]  # invalid previews must not interrupt dragging
                else: samples=sample_curve([tup(p) for p in pts],int(spline.Degree))
                if len(samples)>=2: self.line(self.overlay,[vec(p) for p in samples],(.25,.8,1.),3)

    def draw_move_gizmo(self):
        for i,(axis,c) in enumerate(zip(AXES,COLORS)):
            direction=vec(axis); end=self.target+direction*self.scale
            self.line(self.overlay,[self.target,end],c,3)
            sep=coin.SoSeparator(); self.color(sep,c)
            tr=coin.SoTranslation(); tr.translation.setValue(*tup(end-direction*self.scale*.10)); sep.addChild(tr)
            # SoCone points along +Y. SoSFRotation accepts axis + radians,
            # not the two-vector overload provided by SbRotation.
            rotation_axis, angle = arrow_rotation(i)
            rot=coin.SoRotation()
            rot.rotation.setValue(coin.SbVec3f(*rotation_axis), float(angle))
            sep.addChild(rot)
            cone=coin.SoCone(); cone.height.setValue(self.scale*.20); cone.bottomRadius.setValue(self.scale*.065); sep.addChild(cone); self.overlay.addChild(sep)

    def update_delta(self):
        d=self.target-self.origin
        self.delta.setText(_fftr('ΔX: %+.4f    ΔY: %+.4f    ΔZ: %+.4f mm' % tup(d)))

    def set_target(self,p,snap_lock=None):
        if not all(math.isfinite(x) and abs(x)<=1e8 for x in tup(p)):
            self.sync_fields(); self.status.setText(_fftr('Coordenadas fuera de rango.')); return False
        old_lock=getattr(self,'snap_lock',None);old_anchor=getattr(self,'snap_anchor_lock',None);self.snap_lock=snap_lock;self.snap_anchor_lock=int(self.snap_anchor.currentData()) if snap_lock is not None else None
        try:
            self.preview_points(p)
        except ValueError as e:
            self.status.setText(_fftr(str(e)))
            self.snap_lock=old_lock;self.snap_anchor_lock=old_anchor;self.sync_fields(); return False
        self.target=p;self.snap_marker=self.world_coords[snap_lock] if snap_lock is not None else None
        if snap_lock is None and hasattr(self,'snap_note'):self.snap_note.setText('')
        self.sync_fields(); self.redraw();return True

    def snap_toggled(self,enabled):
        if not enabled:self.snap_pick.setChecked(False)
        if self.snap_lock is None:self.snap_marker=None
        if enabled:self.number_check.setChecked(True)
        self.redraw()

    def snap_references(self):
        return [(i,q) for i,q in enumerate(self.world_coords) if i not in self.indices]

    def snap_pick_changed(self,enabled):
        self.drag=None
        r=getattr(self,'restrictions',None)
        if enabled and (self.radius>0 or getattr(r,'names',()) or (r is not None and r.pick.isChecked())):
            self.snap_pick.setChecked(False)
            self.status.setText(_fftr('Desactiva edición proporcional y selección/restricciones geométricas antes del snap.'));return
        self.snap_note.setText(_fftr('Haz clic en el nodo destino.' if enabled else ''));self.snap_pick.setText(_fftr('Cancelar elección en visor' if enabled else 'Elegir y alinear en visor'))
        self.status.setText(_fftr('Haz clic en un vértice turquesa de referencia (Esc cancela).' if enabled else 'Selección gráfica finalizada.'))
        self.redraw()

    def choose_snap_reference(self,position):
        from freeform_tools_snap import pick_screen
        try:
            hit=pick_screen(position,self.snap_references(),lambda q:self.view.getPointOnScreen(vec(q)))
            if hit is None:
                self.status.setText(_fftr('No hay un vértice de referencia cerca del clic.'));
                if hasattr(self,'snap_note'):self.snap_note.setText(_fftr(self.status.text()))
                return False
            index=self.snap_reference.findData(hit[1])
            if index<0:return False
            self.snap_reference.setCurrentIndex(index)
            self.snap_pick.setChecked(False)
            self.align_vertex();return True
        except Exception as exc:
            self.status.setText(_fftr(str(exc)));
            if hasattr(self,'snap_note'):self.snap_note.setText(_fftr(str(exc)))
            return False

    def snap_feedback(self):
        if self.snap_lock is None:return False
        from freeform_tools_snap import coincident_pair,coincidence_message
        pair=coincident_pair([tup(p) for p in self.preview_points()])
        text=coincidence_message(pair) if pair else 'Referencia: nodo %d. Alineación sin fusionar.'%(self.snap_lock+1)
        if pair and getattr(self,'merge_check',None) is not None:
            if self.merge_check.isChecked() and self.merge_pair() is not None:
                from freeform_tools_merge import collapse
                try:q,loops,_=collapse([tup(p) for p in self.preview_points()],self.planar_rings,*self.merge_pair(),selected=self.indices)
                except ValueError as exc:text=str(exc)
                else:text='Fusión prevista: %d vértices y %d caras menos (BOP pendiente).'%(len(self.world_coords)-len(q),len(self.planar_rings)-len(loops))
            elif not self.merge_check.isChecked():text+=' Activa la fusión opcional si están unidos por una arista.'
        self.status.setText(_fftr(text));self.snap_note.setText(_fftr(text))
        return True

    def align_vertex(self,*args):
        from freeform_tools_snap import align_axis
        try:
            self.drag=None
            i=self.snap_anchor.currentData();j=self.snap_reference.currentData()
            if i is None or j is None:return
            if self.radius>0 or getattr(getattr(self,'restrictions',None),'names',()):raise ValueError('Desactiva la edición proporcional y las restricciones geométricas antes de alinear.')
            anchor=tup(self.preview_points()[int(i)]);ref=self.world_coords[int(j)];axis=self.snap_axis.currentIndex()
            amount=ref[axis]-anchor[axis]
            if self.set_target(vec(align_axis(tup(self.target),anchor,ref,axis)),snap_lock=int(j)):
                self.snap_feedback()
                from freeform_tools_snap import coincident_pair
                if not coincident_pair([tup(p) for p in self.preview_points()]):
                    text=('Los nodos ya coinciden en %s; sin desplazamiento.'%'XYZ'[axis] if abs(amount)<1e-8 else 'Alineado en %s: %+.6f mm.'%('XYZ'[axis],amount));self.snap_note.setText(_fftr(text));self.status.setText(_fftr(text))
            else:self.snap_note.setText(_fftr(self.status.text()))
        except Exception as exc:message(exc)

    def coordinate_changed(self,index,value,relative):
        if self.closed: return
        self.drag=None
        if hasattr(self,'snap_axis'):self.snap_axis.setCurrentIndex(index)
        coords=list(tup(self.target)); coords[index]=value+(tup(self.origin)[index] if relative else 0.)
        self.set_target(vec(coords))

    def reset(self,*args):
        self.snap_pick.setChecked(False)
        self.drag=None; self.snap_marker=None; self.angles=(0.,0.,0.); self.factors=(1.,1.,1.)
        for f,v in zip(self.angle_fields,self.angles): self.write_field(f,v)
        for f,v in zip(self.scale_fields,self.factors): self.write_field(f,v)
        self.set_target(vec(tup(self.origin)))
        self.status.setText(_fftr('Transformación restablecida.'))

    def parameter(self,p,axis,origin):
        a,b=self.view.projectPointToLine(int(p[0]),int(p[1])); return axis_parameter(tup(origin),axis,tup(a),tup(b))

    def mouse(self,cb):
        if self.closed: return
        try:
            if self.tabs.currentIndex()!=0:
                from freeform_tools_gizmo import mouse
                mouse(self,cb); return
            event=cb.getEvent()
            if event.getButton()!=coin.SoMouseButtonEvent.BUTTON1: return
            if event.getState()==coin.SoButtonEvent.UP:
                if self.snap_pick_release:
                    self.snap_pick_release=False;cb.setHandled();return
                if self.drag is not None:
                    self.drag=None;cb.setHandled()
                    if not self.snap_feedback():self.status.setText(_fftr('Arrastra otra flecha o pulsa Aceptar.'))
                return
            if event.getState()!=coin.SoButtonEvent.DOWN: return
            p=event.getPosition().getValue()
            if self.snap_pick.isChecked():
                self.snap_pick_release=True;cb.setHandled();self.choose_snap_reference(p);return
            self.snap_pick_release=False
            origin=self.view.getPointOnScreen(self.target)
            hits=[]
            for i,axis in enumerate(AXES):
                end=self.view.getPointOnScreen(self.target+vec(axis)*self.scale)
                if math.hypot(end[0]-origin[0],end[1]-origin[1])<12: continue
                distance,t=segment_distance(p,origin,end)
                if distance<=11 and .16<=t<=1.18: hits.append((distance,i))
            if not hits: return
            _,i=min(hits); axis=AXES[i]; start=App.Vector(*tup(self.target)); param=self.parameter(p,axis,start)
            if param is None:
                self.status.setText(_fftr('Eje casi paralelo a la vista. Gira la vista o usa coordenadas.')); return
            self.snap_axis.setCurrentIndex(i); self.drag=(i,start,param); cb.setHandled(); self.status.setText(_fftr('Arrastrando eje '+('XYZ'[i])))
        except Exception as e:
            self.drag=None; report(e); self.status.setText(_fftr('Error de arrastre: usa los campos XYZ.'))

    def motion(self,cb):
        if self.closed or self.drag is None: return
        try:
            if self.tabs.currentIndex()!=0:
                from freeform_tools_gizmo import motion
                motion(self,cb); return
            i,start,initial=self.drag; axis=AXES[i]
            p=cb.getEvent().getPosition().getValue(); parameter=self.parameter(p,axis,start)
            if parameter is None: return
            amount=parameter-initial
            if self.snap.isChecked(): amount=round(amount/self.step.value())*self.step.value()
            target=start+vec(axis)*amount;lock=None
            if self.vertex_snap.isChecked() and self.radius<=0 and not getattr(getattr(self,'restrictions',None),'names',()):
                from freeform_tools_snap import align_axis,nearest_screen
                node=int(self.snap_anchor.currentData())
                try:anchor=tup(MovePanel.preview_points(self,target)[node])
                except ValueError:
                    self.set_target(target);cb.setHandled();return
                refs=self.snap_references()
                hit=nearest_screen(anchor,refs,lambda q:self.view.getPointOnScreen(vec(q)))
                if hit:
                    _,j,ref=hit;target=vec(align_axis(tup(target),anchor,ref,i));lock=j
            self.set_target(target,snap_lock=lock); cb.setHandled()
        except Exception as e:
            self.drag=None; report(e); self.status.setText(_fftr('Error de arrastre: usa los campos XYZ.'))

    def accept(self):
        try:
            # Commit any unsubmitted text in the coordinate spinboxes.
            for field in self.fields+self.relative_fields+self.angle_fields+self.scale_fields+[self.radius_field]: field.interpretText()
            o=self.doc.getObject(self.obj.Name)
            if o is None or App.ActiveDocument!=self.doc: raise ValueError('El documento original ya no está activo.')
            if len(o.Points)!=len(self.local) or any((a-b).Length>1e-7 for a,b in zip(o.Points,self.local)) or any((o.Placement.multVec(p)-q).Length>1e-7 for p,q in zip(self.local,self.world)):
                raise ValueError('La geometría original cambió durante la edición. Cancela y vuelve a seleccionar.')
            supported_wire(o)
            expected=self.preview_points()
            checked=[]
            for p in expected:
                check_new_point(checked,tup(p)); checked.append(tup(p))
            from freeform_tools_fillet_math import validate_rounds
            validate_rounds(o,[tup(p) for p in expected])
            from freeform_tools_interpolation_math import linked_interpolated
            if linked_interpolated(o):
                from freeform_tools_interpolation_object import validate_interpolated
                validate_interpolated(o,expected)
            points=list(self.local)
            inverse=self.placement.inverse()
            changed=[i for i,(p,q) in enumerate(zip(self.world,expected)) if (p-q).Length>1e-9]
            for i in changed: points[i]=inverse.multVec(expected[i])
            if changed:
                self.doc.openTransaction('FreeForm Tools 3D: transformar vértices')
                try:
                    o.Points=points; self.doc.recompute()
                    if o.Shape.isNull() or not o.Shape.isValid(): raise ValueError('La trayectoria resultante no es válida.')
                    if len(o.Shape.Edges)!=len(points)-1 or len(o.Points)!=len(points) or any((o.Placement.multVec(p)-q).Length>1e-4 for p,q in zip(o.Points,expected)):
                        raise ValueError('Draft no conservó todos los segmentos o posiciones XYZ.')
                    if any(not any((v.Point-expected[i]).Length<1e-4 for v in o.Shape.Vertexes) for i in changed):
                        raise ValueError('Draft no conservó todos los vértices desplazados.')
                    self.doc.commitTransaction()
                except Exception:
                    self.doc.abortTransaction(); self.doc.recompute(); raise
        except Exception as e:
            message(e); return False
        self.cleanup(); Gui.Control.closeDialog(); return True

    def reject(self):
        self.cleanup(); Gui.Control.closeDialog(); return True

    def cleanup(self):
        global SESSION
        if self.closed: return
        self.closed=True; self.drag=None
        from freeform_tools_panel_keys import uninstall as uninstall_keys
        uninstall_keys(self)
        from freeform_tools_drag_guard import uninstall
        uninstall(self)
        from freeform_tools_snap_input import uninstall as uninstall_snap
        uninstall_snap(self)
        for kind,token in self.callbacks:
            try: self.view.removeEventCallbackPivy(kind,token)
            except Exception: pass
        self.callbacks=[]
        if self.overlay is not None:
            try: self.root.removeChild(self.overlay)
            except Exception: pass
            self.overlay=None
        if SESSION is self: SESSION=None

def selected_move_nodes():
    sels=Gui.Selection.getSelectionEx()
    if not sels:
        raise ValueError('Selecciona uno o varios vértices con Ctrl + clic.')
    o=sels[0].Object
    if any(sel.Object!=o for sel in sels):
        raise ValueError('Selecciona vértices de una misma polilínea. La edición de varios objetos aún no está disponible.')
    supported_wire(o)
    world=[o.Placement.multVec(p) for p in o.Points]
    indices=set()
    for sel in sels:
        names=list(sel.SubElementNames)
        if not names or any(not n.startswith('Vertex') or not n[6:].isdigit() for n in names):
            raise ValueError('Selecciona únicamente vértices con Ctrl + clic, no aristas ni objetos completos.')
        for name in names:
            point=o.Shape.getElement(name).Point
            matches=[i for i,p in enumerate(world) if (p-point).Length<1e-5]
            if len(matches)!=1:
                raise ValueError('No se puede asociar el vértice a un nodo único de la polilínea.')
            indices.add(matches[0])
    return o,tuple(sorted(indices))

class MoveCommand:
    def __init__(self,mode=0): self.mode=mode
    def GetResources(self):
        icon,title,tip=(('vertex.svg','Mover vértices 3D','Desplaza los vértices con flechas XYZ o coordenadas.'),('rotate.svg','Girar vértices 3D','Gira con aros XYZ o valores numéricos alrededor del centro inicial de la selección.'),('scale.svg','Escalar vértices 3D','Escala con tiradores XYZ o factores numéricos respecto al centro inicial de la selección.'))[self.mode]
        return {'Pixmap':os.path.join(ICONS,icon),'MenuText':_fftr(title),'ToolTip':_fftr(tip+' También admite sólidos; edición proporcional para vértices.'),'Accel':('J, G','J, R','J, S')[self.mode]}
    def IsActive(self): return App.ActiveDocument is not None and SESSION is None
    def Activated(self):
        global SESSION
        panel=None
        try:
            if hasattr(Gui.Control, 'activeDialog') and Gui.Control.activeDialog():
                raise ValueError('Cierra primero el panel de tareas activo.')
            sels=Gui.Selection.getSelectionEx()
            from freeform_tools_tube_dispatch import dispatch
            if dispatch(sels,self.mode): return
            shape=getattr(sels[0].Object,'Shape',None) if sels else None
            kind=getattr(shape,'ShapeType',None)
            if kind in ('Face','Shell','Solid') or (kind in ('Compound','CompSolid') and (len(getattr(shape,'Solids',()))==1 or bool(getattr(shape,'Faces',())))):
                from freeform_tools_solid import SolidCommand
                SolidCommand(self.mode).Activated()
                return
            o,indices=selected_move_nodes()
            panel=MovePanel(o,indices,self.mode); SESSION=panel
            from freeform_tools_ui_help import compact_panel;compact_panel(panel);Gui.Control.showDialog(panel); panel.activate(); Gui.Selection.clearSelection()
        except Exception as e:
            if panel is not None:
                panel.cleanup()
                try: Gui.Control.closeDialog()
                except Exception: pass
            message(e); report(e)

class TestCommand:
    def GetResources(self): return {'Pixmap':os.path.join(ICONS,'test.svg'),'MenuText':_fftr('Crear trayectoria de prueba'),'ToolTip':_fftr('Crea una polilínea Draft abierta de cuatro nodos para ensayar el manipulador.')}
    def IsActive(self): return SESSION is None
    def Activated(self):
        try:
            doc=current_doc(); o=make_wire(doc,[App.Vector(0,0,0),App.Vector(35,0,0),App.Vector(65,30,0),App.Vector(100,30,0)],'FFT3D — Trayectoria de prueba')
            view=Gui.activeDocument().activeView(); view.viewIsometric(); view.fitAll(); Gui.Selection.clearSelection()
            App.Console.PrintMessage('FFT3D: selecciona uno de los cuatro nodos y pulsa Mover vértice 3D.\n')
        except Exception as e: message(e); report(e)

class ConvertCommand:
    def GetResources(self): return {'Pixmap':os.path.join(ICONS,'convert.svg'),'MenuText':_fftr('Convertir sketch a trayectoria 3D'),'ToolTip':_fftr('Copia una cadena abierta de líneas de un sketch a una polilínea Draft; conserva el original.')}
    def IsActive(self): return App.ActiveDocument is not None and SESSION is None
    def Activated(self):
        try:
            sel=selected_one(); o=sel.Object
            if not o.isDerivedFrom('Sketcher::SketchObject'): raise ValueError('Selecciona un sketch de líneas rectas.')
            if hasattr(o,'getGlobalPlacement'):
                global_pl=o.getGlobalPlacement()
                # Shape edges already carry the object's own placement, not the parent placement.
                parent_pl=global_pl.multiply(o.Placement.inverse())
            else: parent_pl=App.Placement()
            segments=[]
            for e in o.Shape.Edges:
                if type(e.Curve).__name__ not in ('Line','LineSegment') or len(e.Vertexes)!=2:
                    raise ValueError('solo segmentos rectos; no arcos, splines ni círculos.')
                a,b=[tup(parent_pl.multVec(v.Point)) for v in e.Vertexes]; segments.append((a,b))
            points=[vec(p) for p in chain_segments(segments)]
            result=make_wire(o.Document,points,o.Label+' — Trayectoria 3D')
            Gui.Selection.clearSelection(); Gui.Selection.addSelection(result)
            # Do not hide or alter the source sketch; the user controls visibility.
            App.Console.PrintMessage('FFT3D: copia creada. Oculta el sketch original con Espacio si se superpone.\n')
        except Exception as e: message(e); report(e)

Gui.addCommand('FFT3D_MoveVertex',MoveCommand())
Gui.addCommand('FFT3D_RotateVertex',MoveCommand(1))
Gui.addCommand('FFT3D_ScaleVertex',MoveCommand(2))
Gui.addCommand('FFT3D_TestWire',TestCommand())
Gui.addCommand('FFT3D_FromSketch',ConvertCommand())
