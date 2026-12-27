"""GUI for localized twist. Existing prismatic twist is left unchanged."""
from freeform_tools_i18n import text as _fftr, texts as _fflist, add_choices as _ffchoices, choice as _ffchoice
import os, math, json
import sys, importlib
import FreeCAD as App
import FreeCADGui as Gui
from pivy import coin
import freeform_tools_commands as common
from freeform_tools_commands import MovePanel, QtWidgets, vec, message, report
from freeform_tools_solid import geometry, selected
from freeform_tools_solid_object import is_editable, reconstruction_mode
from freeform_tools_solid_math import MODES, dot, sub, bilinear_poles, bilinear_value
from freeform_tools_local_twist_math import frame, edge_samples, setup, mapping, reach_limit
from freeform_tools_local_twist_object import is_local, stored_local, build_local, LocalTwistProxy
from freeform_tools_profile_object import root_coordinates
from freeform_tools_vertex_labels import draw_labels


def general_modifier_panel():
    """Resolve the new panel from this installed workbench, not an old copy."""
    folder=os.path.realpath(os.path.dirname(__file__))
    required=('freeform_tools_general_modifier','freeform_tools_modifier_field')
    for name in required:
        expected=os.path.join(folder,name+'.py')
        if not os.path.isfile(expected):
            raise ImportError('Instalación incompleta de FreeForm Tools 3D.\nFalta: '+expected+'\nCierra FreeCAD e instala la carpeta FreeFormTools3D completa del ZIP.')
        loaded=sys.modules.get(name)
        if loaded is not None:
            origin=getattr(loaded,'__file__','') or ''
            if not origin or os.path.normcase(os.path.realpath(origin))!=os.path.normcase(expected):
                raise ImportError('Hay otra versión de FreeForm Tools 3D cargada.\nMódulo: '+name+'\nOrigen: '+str(origin)+'\nEsperado: '+expected+'\nCierra FreeCAD y conserva una sola instalación activa.')
    # FreeCAD can reorder sys.path as other workbenches are loaded.
    if not sys.path or os.path.normcase(os.path.realpath(sys.path[0]))!=os.path.normcase(folder):
        sys.path.insert(0,folder)
    importlib.invalidate_caches()
    try:
        module=importlib.import_module(required[0])
    except ImportError as exc:
        raise ImportError('No se pudo cargar el modificador CAD desde:\n'+folder+'\nDetalle: '+str(exc)) from exc
    origin=getattr(module,'__file__','') or ''
    if not origin or os.path.normcase(os.path.realpath(origin))!=os.path.normcase(os.path.join(folder,required[0]+'.py')):
        raise ImportError('El modificador CAD se cargó desde otra carpeta: '+str(origin)+'\nReinicia FreeCAD con una sola instalación activa.')
    return module.GeneralModifierPanel


def selection():
    sels=Gui.Selection.getSelectionEx()
    if not sels or any(s.Object!=sels[0].Object for s in sels): raise ValueError('Selecciona una sola cara plana de un sólido.')
    o=sels[0].Object; root_coordinates(o)
    if is_local(o):
        p,f,ids=stored_local(o); return o,p,f,ids,float(o.TwistAngle),float(o.TwistReach),tuple(json.loads(o.LockedNodes))
    o,ids,base,f,p,entities=selected()
    if len(entities)!=1 or entities[0][0]!='Face': raise ValueError('Selecciona exactamente una cara plana completa.')
    if is_editable(o) and reconstruction_mode(o)==MODES[0] and len(o.Shape.Faces)!=len(f): raise ValueError('Primero convierte el sólido triangulado al modo reglado.')
    f,cap,c,axis,d=frame(p,f,ids)
    return o,p,f,ids,0.,d*.75,()


class LocalPanel:
    color=MovePanel.color; line=MovePanel.line; sphere=MovePanel.sphere
    def __init__(self,o,p,f,ids,angle,reach,locked):
        self.obj=o; self.doc=o.Document; self.view=Gui.activeDocument().activeView(); self.root=self.view.getSceneGraph(); self.overlay=None; self.closed=False
        self.points=p; self.loops=f; self.ids=ids; self.initial=(angle,reach,tuple(locked)); self.locked=set(locked); self.editable=is_local(o); self.placement=o.Placement if self.editable else App.Placement()
        self.snapshot_placement=str(o.Placement)
        _,_,self.center,self.axis,self.depth=frame(p,f,ids)
        self.form=QtWidgets.QWidget(); self.form.setWindowTitle(_fftr('Torsión suave localizada')); layout=QtWidgets.QVBoxLayout(self.form)
        note=QtWidgets.QLabel(_fftr('Giro respecto a la normal exterior de la cara, con transición suave según la profundidad axial. Alcance máximo: %.4f mm. Admite caras planas y regladas; las caras con giro variable deben tener cuatro nodos. Crea una copia independiente.'%self.depth)); note.setWordWrap(True); layout.addWidget(note)
        self.form.setToolTip(_fftr((self.form.toolTip()+"\n\n"+note.text()).strip()));note.hide()
        row=QtWidgets.QFormLayout(); self.angle=MovePanel.spin(-180,180,angle,' °',3,5); self.reach=MovePanel.spin(.001,100,100*reach/self.depth,' %',3,5); row.addRow(_fftr('Giro total'),self.angle); row.addRow(_fftr('Alcance axial'),self.reach); layout.addLayout(row)
        self.mm=QtWidgets.QLabel(); layout.addWidget(self.mm)
        self.numbers=QtWidgets.QCheckBox(_fftr('Mostrar numeración de vértices')); layout.addWidget(self.numbers)
        self.lock_button=QtWidgets.QPushButton(_fftr('Bloquear vértices (%d)…'%len(self.locked))); layout.addWidget(self.lock_button)
        self.sections=QtWidgets.QCheckBox(_fftr('Mostrar isolíneas de influencia')); self.sections.setChecked(True); layout.addWidget(self.sections)
        reset=QtWidgets.QPushButton(_fftr('Restablecer giro a 0°')); reset.clicked.connect(lambda:self.angle.setValue(0)); layout.addWidget(reset)
        self.status=QtWidgets.QLabel(); self.status.setWordWrap(True); layout.addWidget(self.status)
        self.angle.valueChanged.connect(self.redraw); self.reach.valueChanged.connect(self.redraw); self.numbers.toggled.connect(self.redraw); self.sections.toggled.connect(self.redraw); self.lock_button.clicked.connect(self.edit_locks)
    def getStandardButtons(self):
        buttons=QtWidgets.QDialogButtonBox.Ok|QtWidgets.QDialogButtonBox.Cancel; return int(getattr(buttons,'value',buttons))
    def activate(self):
        self.overlay=coin.SoSeparator(); self.root.addChild(self.overlay); self.redraw()
    def world(self,p): return self.placement.multVec(vec(p))
    def reach_mm(self): return self.depth*self.reach.value()/100
    def edit_locks(self,*args):
        self.numbers.setChecked(True)
        d=QtWidgets.QDialog(self.form); d.setWindowTitle(_fftr('Bloquear vértices')); layout=QtWidgets.QVBoxLayout(d)
        note=QtWidgets.QLabel(_fftr('Los bloqueos limitan la profundidad del giro para dejar fijos esos nodos y todo lo que esté más allá. No se pueden bloquear nodos de la cara ni del semiespacio exterior.')); note.setWordWrap(True); layout.addWidget(note)
        d.setToolTip(_fftr((d.toolTip()+"\n\n"+note.text()).strip()));note.hide()
        scroll=QtWidgets.QScrollArea(); scroll.setWidgetResizable(True); content=QtWidgets.QWidget(); rows=QtWidgets.QVBoxLayout(content); checks={}
        for i,p in enumerate(self.points):
            depth=dot(sub(self.center,p),self.axis); q=self.world(p)
            c=QtWidgets.QCheckBox(_fftr('Nodo %d — (%.3f; %.3f; %.3f) — profundidad %.3f mm'%(i+1,q.x,q.y,q.z,depth))); c.setEnabled(depth>1e-7); c.setChecked(i in self.locked); rows.addWidget(c); checks[i]=c
        rows.addStretch(); scroll.setWidget(content); layout.addWidget(scroll)
        buttons=QtWidgets.QDialogButtonBox(QtWidgets.QDialogButtonBox.Ok|QtWidgets.QDialogButtonBox.Cancel); buttons.accepted.connect(d.accept); buttons.rejected.connect(d.reject); layout.addWidget(buttons); d.resize(530,420)
        from freeform_tools_ui_help import compact_panel
        compact_panel(d)
        run=getattr(d,'exec',None) or d.exec_
        if not run(): return
        self.locked={i for i,c in checks.items() if c.isChecked() and c.isEnabled()}; self.lock_button.setText(_fftr('Bloquear vértices (%d)…'%len(self.locked)))
        limit=100*reach_limit(self.points,self.loops,self.ids,self.locked)/self.depth
        # Round down to the spin precision so the locked plane is never crossed.
        allowed=math.floor(limit*1000+1e-9)/1000
        if allowed>=self.reach.minimum() and self.reach.value()>allowed: self.reach.setValue(allowed)
        self.redraw()
    def redraw(self,*args):
        if self.closed or self.overlay is None: return
        self.overlay.removeAllChildren(); pick=coin.SoPickStyle(); pick.style.setValue(coin.SoPickStyle.UNPICKABLE); self.overlay.addChild(pick)
        light=coin.SoLightModel(); light.model.setValue(coin.SoLightModel.BASE_COLOR); self.overlay.addChild(light)
        try:
            a=self.angle.value(); r=self.reach_mm(); limit=reach_limit(self.points,self.loops,self.ids,self.locked); self.mm.setText(_fftr('Profundidad: %.4f mm · máximo por bloqueos: %.4f mm'%(r,limit)))
            if r>limit+1e-8: raise ValueError('Reduce el alcance para respetar los vértices bloqueados.')
            final,lines,n=edge_samples(self.points,self.loops,self.ids,a,r)
            for i,j,ps in lines:
                c=(1.,.78,.13) if i in self.ids and j in self.ids else (.25,.8,1.) if any(math.dist(q,p)>1e-8 for q,p in zip(ps,[tuple(x+(y-x)*k/(len(ps)-1) for x,y in zip(self.points[i],self.points[j])) for k in range(len(ps))])) else (.65,.65,.65)
                self.line(self.overlay,[self.world(p) for p in ps],c,2)
            if self.sections.isChecked():
                f,cap,c,axis,depth,ar,_,modes,_=setup(self.points,self.loops,self.ids,a,r)
                for loop,active in zip(f,modes):
                    if not active: continue
                    poles=bilinear_poles(self.points,loop)
                    for t in (.25,.5,.75):
                        for swap in (False,True):
                            self.line(self.overlay,[self.world(mapping(bilinear_value(poles,k/24,t) if swap else bilinear_value(poles,t,k/24),c,axis,r,ar)[0]) for k in range(25)],(.25,.65,.9),1)
            for i in self.locked: self.sphere(self.overlay,self.world(final[i]),max(self.depth*.012,1e-5),(.65,.65,.65))
            if self.numbers.isChecked(): draw_labels(self.overlay,[self.world(p) for p in final],self.ids)
            self.status.setText(_fftr('Vista teórica: %d caras; %d nodos; resolución %d tramos por dirección. Reconstrucción CAD y BOP al aceptar.'%(len(self.loops),len(final),n)))
        except Exception as exc: self.status.setText(_fftr(str(exc)))
    def accept(self):
        try:
            self.angle.interpretText(); self.reach.interpretText(); a=self.angle.value(); r=self.reach_mm(); o=self.doc.getObject(self.obj.Name)
            if o is None or App.ActiveDocument!=self.doc or str(o.Placement)!=self.snapshot_placement: raise ValueError('El documento o la colocación original cambió.')
            if self.editable:
                if stored_local(o)!=(self.points,self.loops,self.ids) or (float(o.TwistAngle),float(o.TwistReach),tuple(json.loads(o.LockedNodes)))!=self.initial: raise ValueError('El sólido cambió durante la edición.')
            else:
                _,f,p=geometry(o)
                if p!=self.points or frame(p,f,self.ids)[0]!=self.loops: raise ValueError('El sólido original cambió durante la edición.')
            build_local(self.points,self.loops,self.ids,a,r,self.locked)
            self.doc.openTransaction('FreeForm Tools 3D: torsión localizada')
            try:
                result=o if self.editable else self.doc.addObject('Part::FeaturePython','FFT3DLocalTwist')
                if not self.editable:
                    LocalTwistProxy(result,self.points,self.loops,self.ids,a,r,self.locked); result.ViewObject.Proxy=0; result.Label=o.Label+' — Torsión localizada'; result.ViewObject.ShapeColor=o.ViewObject.ShapeColor; result.ViewObject.DisplayMode='Flat Lines'
                else:
                    result.TwistAngle=a; result.TwistReach=r; result.LockedNodes=json.dumps(sorted(self.locked))
                self.doc.recompute()
                if result.Status!='OK' or result.Shape.isNull() or not result.Shape.isValid(): raise ValueError('No se pudo recalcular el sólido: '+result.Status)
                if not self.editable: o.ViewObject.Visibility=False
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


class LocalCommand:
    def GetResources(self): return {'Accel':'J, T','Pixmap':os.path.join(common.ICONS,'solidlocaltwist.svg'),'MenuText':_fftr('Torsión suave localizada'),'ToolTip':_fftr('Selecciona un sólido o una malla para torsión localizada por eje X/Y/Z. En CAD también puedes seleccionar una sección.')}
    def IsActive(self): return App.ActiveDocument is not None and common.SESSION is None
    def Activated(self):
        panel=None
        try:
            if hasattr(Gui.Control,'activeDialog') and Gui.Control.activeDialog(): raise ValueError('Cierra primero el panel de tareas activo.')
            sels=Gui.Selection.getSelectionEx()
            if sels and any("Mesh" in getattr(x.Object,"PropertiesList",()) for x in sels):
                from freeform_tools_mesh_cad import is_mesh
                if any(is_mesh(x.Object) for x in sels):
                    if any(x.Object!=sels[0].Object for x in sels) or not is_mesh(sels[0].Object):
                        raise ValueError('Selecciona una única malla.')
                    from freeform_tools_mesh_local_twist import MeshLocalTwistPanel
                    panel=MeshLocalTwistPanel(sels[0].Object)
                    common.SESSION=panel; from freeform_tools_ui_help import compact_panel;compact_panel(panel);Gui.Control.showDialog(panel); panel.activate(); Gui.Selection.clearSelection()
                    return
            from freeform_tools_curved_object import is_curved_family
            from freeform_tools_curved_twist_object import is_curved_twist
            same=bool(sels) and all(x.Object==sels[0].Object for x in sels)
            names=[n for x in sels for n in x.SubElementNames] if same else []
            o=sels[0].Object if same else None
            single_face=len(names)==1 and names[0].startswith('Face')
            if same and not names and not is_local(o) and not is_curved_twist(o):
                from freeform_tools_local_axis import LocalAxisPanel
                panel=LocalAxisPanel(o)
            elif same and names and (getattr(o,'FFT3DUVEditable',False) or not single_face):
                GeneralModifierPanel=general_modifier_panel()
                panel=GeneralModifierPanel(o,names)
            elif same and is_curved_family(o):
                if not names and is_local(o): panel=LocalPanel(*selection())
                elif not names and is_curved_twist(o):
                    from freeform_tools_curved_twist import CurvedLocalPanel
                    panel=CurvedLocalPanel(o,None)
                elif single_face:
                    from freeform_tools_curved_twist import CurvedLocalPanel
                    try:panel=CurvedLocalPanel(o,names[0])
                    except ValueError:
                        GeneralModifierPanel=general_modifier_panel()
                        panel=GeneralModifierPanel(o,names)
                else: raise ValueError('Selecciona una cara plana o una sección coplanar; para reeditar una torsión, selecciona el objeto en el árbol.')
            else:
                try: panel=LocalPanel(*selection())
                except ValueError as exc:
                    if same and single_face:
                        GeneralModifierPanel=general_modifier_panel()
                        try:panel=GeneralModifierPanel(o,names)
                        except ValueError as general_error:raise general_error from exc
                    else:raise
            common.SESSION=panel; from freeform_tools_ui_help import compact_panel;compact_panel(panel);Gui.Control.showDialog(panel); panel.activate(); Gui.Selection.clearSelection()
        except Exception as exc:
            if panel is not None:
                panel.cleanup()
                try: Gui.Control.closeDialog()
                except Exception: pass
            message(exc); report(exc)
Gui.addCommand('FFT3D_LocalTwist',LocalCommand())
