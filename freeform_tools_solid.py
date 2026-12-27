"""Direct vertex editor; shares the tested MovePanel/gizmos, not Draft commits."""
from freeform_tools_i18n import text as _fftr, texts as _fflist, add_choices as _ffchoices, choice as _ffchoice
import math, os
import FreeCAD as App
import FreeCADGui as Gui
import freeform_tools_commands as common
from freeform_tools_commands import MovePanel, vec, tup, message, report, QtWidgets
from freeform_tools_solid_object import extract, stored, build, match, is_editable, SolidProxy, reconstruction_mode, ensure_properties
from freeform_tools_solid_math import edges, MODES, reconstruction, bilinear_poles, bilinear_value, planar_convex
from freeform_tools_profile_object import root_coordinates
from freeform_tools_planarity import preserve_planarity
from freeform_tools_solid_selection import selection_nodes

def geometry(o):
    root_coordinates(o)
    if is_editable(o):
        base,loops,pts=stored(o)
        world=[tup(o.Placement.multVec(vec(p))) for p in pts]
        if o.Shape.isNull() or not o.Shape.isValid() or len(o.Shape.Vertexes)!=len(world): raise ValueError('El sólido editable no es válido.')
        for v in o.Shape.Vertexes: match(world,tup(v.Point))
        return base,loops,world
    base,loops=extract(o); return base,loops,base[:]

def selected():
    sels=Gui.Selection.getSelectionEx()
    if not sels or any(s.Object!=sels[0].Object for s in sels): raise ValueError('Selecciona vértices, aristas o caras de un mismo sólido con Ctrl + clic.')
    o=sels[0].Object
    if not hasattr(o,'Shape'): raise ValueError('Selecciona subelementos de un sólido Part.')
    base,loops,world=geometry(o)
    if any(not s.SubElementNames for s in sels): raise ValueError('Selecciona subelementos, no el objeto completo.')
    ids,entities=selection_nodes(o.Shape,[n for s in sels for n in s.SubElementNames],world,match,tup)
    return o,ids,base,loops,world,entities

class SolidPanel(MovePanel):
    def __init__(self,o,ids,base,loops,world,entities=()):
        self.entities=entities; self.selection_edges=set()
        for kind,name,_ in entities:
            if kind=='Vertex': continue
            item=o.Shape.getElement(name)
            for edge in ([item] if kind=='Edge' else item.Edges):
                self.selection_edges.add(tuple(sorted(match(world,tup(v.Point)) for v in edge.Vertexes)))
        self.base=base; self.loops=loops; self.initial=world; self.editable=is_editable(o)
        self.initial_mode=reconstruction_mode(o) if self.editable else MODES[1]
        self.planarity_enabled=False; self.planarity_policy=0 if all(planar_convex(world,f) for f in loops) else 1; self.planarity_scope='neighbors'; self.locked_nodes=set(); self._planarity_cache=None
        super().__init__(o,ids,0,world_points=world)
        self.form.setWindowTitle(_fftr('Editar vértices, aristas y caras de sólido'))
        info=QtWidgets.QLabel(_fftr('Copia CAD independiente. El modo reglado conserva las caras cuadrangulares; la triangulación es una alternativa. La validez completa se comprueba al aceptar.')); info.setWordWrap(True)
        self.form.layout().insertWidget(2,info);self.form.setToolTip(_fftr(info.text()));info.hide()
        counts=[sum(k==kind for k,_,_ in entities) for kind in ('Vertex','Edge','Face')]
        selection_info=QtWidgets.QLabel(_fftr('Selección: %d vértices, %d aristas, %d caras → %d nodos únicos.'%(*counts,len(ids)))); selection_info.setWordWrap(True)
        self.form.layout().insertWidget(2,selection_info)
        mode_row=QtWidgets.QFormLayout(); self.face_mode=QtWidgets.QComboBox()
        self.face_mode.addItems(_fflist(['Triangulación','Superficies regladas (conservar caras)'])); self.face_mode.setCurrentIndex(MODES.index(self.initial_mode))
        mode_row.addRow(_fftr('Reconstrucción de caras'),self.face_mode); self.form.layout().insertLayout(3,mode_row)
        self.face_mode.currentIndexChanged.connect(lambda *_:self.redraw())
        self.solid_status=QtWidgets.QLabel(); self.solid_status.setWordWrap(True); self.form.layout().addWidget(self.solid_status)
        group=QtWidgets.QGroupBox(_fftr('Preservación de planitud')); gl=QtWidgets.QVBoxLayout(group)
        self.planarity_check=QtWidgets.QCheckBox(_fftr('Preservar planitud (desplazamiento)')); gl.addWidget(self.planarity_check)
        policy_row=QtWidgets.QFormLayout(); self.policy_field=QtWidgets.QComboBox(); self.policy_field.addItems(_fflist(['Todas las caras (estricto)','Solo caras inicialmente planas'])); self.policy_field.setCurrentIndex(self.planarity_policy); policy_row.addRow(_fftr('Caras a conservar'),self.policy_field); gl.addLayout(policy_row)
        row=QtWidgets.QFormLayout(); self.scope_field=QtWidgets.QComboBox(); self.scope_field.addItems(_fflist(['Vecinos por arista','Todo el sólido'])); row.addRow(_fftr('Alcance del ajuste'),self.scope_field); gl.addLayout(row)
        self.lock_button=QtWidgets.QPushButton(_fftr('Bloquear vértices (0)…')); gl.addWidget(self.lock_button)
        note=QtWidgets.QLabel(_fftr('Verde: vértices ajustados. Gris: bloqueados. Los ajustes siguen la dirección del desplazamiento (pueden tener signo opuesto). En el modo parcial se conservan las caras que eran planas al abrir el editor; las regladas pueden variar. El bloqueo y la planitud son opciones de esta sesión.')); note.setWordWrap(True); gl.addWidget(note);group.setToolTip(_fftr(note.text()));note.hide()
        self.form.layout().insertWidget(4,group)
        self.scope_field.setEnabled(False); self.lock_button.setEnabled(False)
        self.planarity_check.toggled.connect(self.toggle_planarity)
        self.scope_field.currentIndexChanged.connect(self.change_planarity_scope)
        self.policy_field.currentIndexChanged.connect(self.change_planarity_policy)
        self.lock_button.clicked.connect(self.edit_locks)
    def _planarity_points(self, target=None, scope=None, locked=None, policy=None):
        target=self.target if target is None else target
        scope=self.planarity_scope if scope is None else scope
        locked=self.locked_nodes if locked is None else locked
        if getattr(self,'snap_lock',None) is not None:locked=set(locked)|{self.snap_lock}
        policy=self.planarity_policy if policy is None else policy
        delta=tup(target-self.origin); key=(delta,scope,tuple(sorted(locked)),policy)
        if self._planarity_cache is None or self._planarity_cache[0]!=key:
            self._planarity_cache=(key,preserve_planarity(self.world_coords,self.loops,self.indices,delta,locked,scope,only_initially_planar=bool(policy)))
        return self._planarity_cache[1]
    def preview_points(self,target=None):
        if self.planarity_enabled:
            if self.radius>0 or any(abs(a)>1e-10 for a in self.angles) or any(abs(f-1.)>1e-10 for f in self.factors):
                raise ValueError('La preservación de planitud solo admite desplazamiento sin edición proporcional.')
            return [vec(p) for p in self._planarity_points(target)]
        return super().preview_points(target)
    def toggle_planarity(self,checked):
        if self.closed: return
        self.drag=None
        if checked:
            try:
                if self.radius>0 or any(abs(a)>1e-10 for a in self.angles) or any(abs(f-1.)>1e-10 for f in self.factors):
                    raise ValueError('Restablece giro/escala y desactiva la edición proporcional antes de activar la planitud.')
                self._planarity_points()
            except ValueError as exc:
                old=self.planarity_check.blockSignals(True); self.planarity_check.setChecked(False); self.planarity_check.blockSignals(old)
                self.status.setText(_fftr(str(exc))); message(exc); return
        self.planarity_enabled=bool(checked)
        if checked: self.tabs.setCurrentIndex(0)
        for i in (1,2): self.tabs.setTabEnabled(i,not checked)
        self.proportional.setEnabled(not checked); self.radius_field.setEnabled(not checked); self.falloff_field.setEnabled(not checked)
        self.scope_field.setEnabled(checked); self.lock_button.setEnabled(checked); self.redraw()
        self.status.setText(_fftr('Planitud activa: desplaza los nodos seleccionados.' if checked else 'Planitud desactivada: edición libre.'))
    def change_planarity_policy(self,index):
        if self.planarity_enabled:
            try: self._planarity_points(policy=index)
            except ValueError as exc:
                old=self.policy_field.blockSignals(True); self.policy_field.setCurrentIndex(self.planarity_policy); self.policy_field.blockSignals(old)
                self.status.setText(_fftr(str(exc))); message(exc); return
        self.planarity_policy=index; self.redraw()
    def change_planarity_scope(self,index):
        new=('neighbors','all')[index]
        if self.planarity_enabled:
            try: self._planarity_points(scope=new)
            except ValueError as exc:
                old=self.scope_field.blockSignals(True); self.scope_field.setCurrentIndex(('neighbors','all').index(self.planarity_scope)); self.scope_field.blockSignals(old)
                self.status.setText(_fftr(str(exc))); message(exc); return
        self.planarity_scope=new; self.redraw()
    def edit_locks(self,*args):
        self.number_check.setChecked(True)
        dialog=QtWidgets.QDialog(self.form); dialog.setWindowTitle(_fftr('Bloquear vértices durante el ajuste')); layout=QtWidgets.QVBoxLayout(dialog)
        dialog.setToolTip(_fftr('Marca los nodos que deben permanecer fijos. Los seleccionados para mover no se pueden bloquear. Coordenadas globales iniciales, en mm.'))
        scroll=QtWidgets.QScrollArea(); scroll.setWidgetResizable(True); content=QtWidgets.QWidget(); rows=QtWidgets.QVBoxLayout(content); checks={}
        for i,p in enumerate(self.world_coords):
            c=QtWidgets.QCheckBox(_fftr('Nodo %d — (%.4f; %.4f; %.4f)%s'%((i+1,)+tuple(p)+(' — seleccionado' if i in self.indices else '',))))
            c.setChecked(i in self.locked_nodes); c.setEnabled(i not in self.indices); rows.addWidget(c); checks[i]=c
        rows.addStretch(); scroll.setWidget(content); layout.addWidget(scroll)
        buttons=QtWidgets.QDialogButtonBox(QtWidgets.QDialogButtonBox.Ok|QtWidgets.QDialogButtonBox.Cancel); buttons.accepted.connect(dialog.accept); buttons.rejected.connect(dialog.reject); layout.addWidget(buttons); dialog.resize(440,400)
        from freeform_tools_ui_help import compact_panel
        compact_panel(dialog)
        run=getattr(dialog,'exec',None) or dialog.exec_
        if not run(): return
        new={i for i,c in checks.items() if c.isChecked() and i not in self.indices}
        try: self._planarity_points(locked=new)
        except ValueError as exc: self.status.setText(_fftr(str(exc))); message(exc); return
        self.locked_nodes=new; self.lock_button.setText(_fftr('Bloquear vértices (%d)…'%len(new))); self.redraw()
    def mode(self): return MODES[self.face_mode.currentIndex()]
    def draw_geometry(self,pts):
        try:
            coords=[tup(p) for p in pts]; plan=reconstruction(coords,self.loops,self.mode())
            polys=[loop for loop,_ in plan]; n=len(polys)-len(self.loops); curved=sum(flag for _,flag in plan)
            status='Vista alámbrica: %d caras; %d regladas; %d adicionales por triangulación.'%(len(polys),curved,n)
            if self.planarity_enabled:
                adjusted=[i for i,p in enumerate(coords) if i not in self.indices and math.dist(p,self.initial[i])>1e-8]
                status+=' Planitud (%s): %d nodos ajustados; %d bloqueados.'%('caras inicialmente planas' if self.planarity_policy else 'todas las caras',len(adjusted),len(self.locked_nodes))
                for i in adjusted: self.sphere(self.overlay,pts[i],self.scale*.036,(.2,.95,.35))
                for i in self.locked_nodes: self.sphere(self.overlay,pts[i],self.scale*.028,(.65,.65,.65))
            self.solid_status.setText(_fftr(status))
            for loop,flag in plan:
                if flag:
                    poles=bilinear_poles(coords,loop)
                    for t in (.25,.5,.75):
                        self.line(self.overlay,[vec(bilinear_value(poles,t,j/8)) for j in range(9)],(.25,.8,1.),1)
                        self.line(self.overlay,[vec(bilinear_value(poles,j/8,t)) for j in range(9)],(.25,.8,1.),1)
            c=(1.,.78,.13)
        except ValueError as exc:
            polys=self.loops; c=(1.,.25,.25); self.solid_status.setText(_fftr(str(exc)))
        seen=set()
        for loop in polys:
            for i,j in edges(loop):
                k=tuple(sorted((i,j)))
                if k not in seen: self.line(self.overlay,[pts[i],pts[j]],c,2); seen.add(k)
        for i,j in sorted(self.selection_edges):
            self.line(self.overlay,[pts[i],pts[j]],(1.,.55,.12),4)
    def accept(self):
        try:
            for f in self.fields+self.relative_fields+self.angle_fields+self.scale_fields+[self.radius_field]: f.interpretText()
            o=self.doc.getObject(self.obj.Name)
            if o is None or App.ActiveDocument!=self.doc: raise ValueError('El documento original ya no está activo.')
            base,loops,world=geometry(o)
            if base!=self.base or loops!=self.loops or len(world)!=len(self.initial) or any(math.dist(a,b)>1e-7 for a,b in zip(world,self.initial)):
                raise ValueError('La geometría cambió durante la edición. Cancela y vuelve a seleccionar.')
            pts=self.preview_points(); target=[tup(p) for p in pts]
            mode=self.mode()
            if self.editable and reconstruction_mode(o)!=self.initial_mode: raise ValueError('El modo de reconstrucción cambió durante la edición.')
            if any(math.dist(a,b)>1e-9 for a,b in zip(target,self.initial)) or (self.editable and mode!=self.initial_mode):
                if self.editable:
                    inverse=o.Placement.inverse(); local=[tup(inverse.multVec(p)) for p in pts]
                else: local=target
                # Validate full reconstruction before touching the document.
                try:build(local,loops,mode=mode)
                except ValueError as exc:
                    if self.planarity_enabled or mode!=MODES[1]:raise
                    from freeform_tools_organic_surface import save_organic_edit
                    out=save_organic_edit(self.doc,o,o.Shape,self.initial,target,exc)
                    Gui.Selection.clearSelection();Gui.Selection.addSelection(out)
                    self.cleanup();Gui.Control.closeDialog();return True
                self.doc.openTransaction('FreeForm Tools 3D: editar sólido')
                try:
                    result=o if self.editable else self.doc.addObject('Part::FeaturePython','FFT3DEditableSolid')
                    if not self.editable:
                        SolidProxy(result,base,loops,mode); result.ViewObject.Proxy=0; result.Label=o.Label+' — Sólido editable'
                        result.ViewObject.ShapeColor=o.ViewObject.ShapeColor; result.ViewObject.DisplayMode='Flat Lines'
                    ensure_properties(result); result.ReconstructionMode=mode
                    result.VertexOffsets=[vec(tuple(a-b for a,b in zip(p,q))) for p,q in zip(local,base)]
                    self.doc.recompute()
                    if result.Status!='OK' or result.Shape.isNull() or not result.Shape.isValid(): raise ValueError('No se pudo recalcular el sólido: '+result.Status)
                    if not self.editable: o.ViewObject.Visibility=False
                    result.ViewObject.Visibility=True
                    self.doc.commitTransaction()
                except Exception:
                    self.doc.abortTransaction(); self.doc.recompute(); raise
                Gui.Selection.clearSelection()
            self.cleanup(); Gui.Control.closeDialog(); return True
        except Exception as exc: message(exc); report(exc); return False

def choose_solid_panel(sels,mode,is_curved_family):
    # Actual geometry wins for genuinely planar solids and open surfaces.
    if sels and getattr(sels[0].Object,'Shape',None) is not None:
        o=sels[0].Object;s=o.Shape
        from freeform_tools_geometry_kind import is_open_surface,planar_polygonal
        if is_open_surface(s) or planar_polygonal(s):
            if any(x.Object!=o or not x.SubElementNames for x in sels):raise ValueError('Selecciona subelementos de un mismo objeto CAD.')
            if not is_open_surface(s):
                # Convex analytic polyhedra use the original editor with its locks.
                try:data=selected()
                except ValueError:pass
                else:
                    panel=SolidPanel(*data);panel.tabs.setCurrentIndex(mode);return panel
            from freeform_tools_general_edit import GeneralPanel
            return GeneralPanel(o,[n for x in sels for n in x.SubElementNames],mode)
    # Keep UV provenance for genuinely curved or mixed shapes.
    if sels and getattr(sels[0].Object,'FFT3DUVEditable',False):
        if any(s.Object!=sels[0].Object or not s.SubElementNames for s in sels):
            raise ValueError('Selecciona subelementos de un mismo sólido UV.')
        from freeform_tools_general_edit import GeneralPanel
        return GeneralPanel(sels[0].Object,[n for s in sels for n in s.SubElementNames],mode)
    try:
        if sels and is_curved_family(sels[0].Object):
            if any(s.Object!=sels[0].Object or not s.SubElementNames for s in sels):
                raise ValueError('Selecciona subelementos de un mismo sólido.')
            from freeform_tools_curved_edit import CurvedPanel
            panel=CurvedPanel(sels[0].Object,[n for s in sels for n in s.SubElementNames])
        else:panel=SolidPanel(*selected())
        panel.tabs.setCurrentIndex(mode)
        return panel
    except ValueError as original_error:
        if not sels or any(s.Object!=sels[0].Object or not s.SubElementNames for s in sels):raise
        names=[n for s in sels for n in s.SubElementNames]
        try:
            from freeform_tools_general_edit import GeneralPanel
            return GeneralPanel(sels[0].Object,names,mode)
        except ValueError as general_error:
            if len(names)!=1 or not names[0].startswith('Face') or not names[0][4:].isdigit():raise general_error from original_error
            from freeform_tools_cap_panel import CapPanel
            try:return CapPanel(sels[0].Object,names[0],mode)
            except ValueError:raise general_error from original_error

class SolidCommand:
    def __init__(self,mode=0): self.mode=mode
    def GetResources(self):
        return {'Pixmap':os.path.join(common.ICONS,'solidvertex.svg'),'MenuText':_fftr('Editar vértices, aristas y caras CAD'),'ToolTip':_fftr('Mover, girar y escalar vértices, aristas y caras de un sólido; admite selección mixta y múltiple.'),'Accel':'J, M'}
    def IsActive(self): return App.ActiveDocument is not None and common.SESSION is None
    def Activated(self):
        panel=None
        try:
            if hasattr(Gui.Control,'activeDialog') and Gui.Control.activeDialog(): raise ValueError('Cierra primero el panel de tareas activo.')
            from freeform_tools_curved_object import is_curved_family
            sels=Gui.Selection.getSelectionEx()
            panel=choose_solid_panel(sels,self.mode,is_curved_family)
            common.SESSION=panel
            from freeform_tools_ui_help import compact_panel;compact_panel(panel);Gui.Control.showDialog(panel); panel.activate(); Gui.Selection.clearSelection()
        except Exception as exc:
            if panel is not None:
                panel.cleanup()
                try: Gui.Control.closeDialog()
                except Exception: pass
            message(exc); report(exc)

Gui.addCommand('FFT3D_SolidVertex',SolidCommand())
