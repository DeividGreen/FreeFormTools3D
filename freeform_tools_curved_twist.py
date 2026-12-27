"""Task panel for chained localized twists on an existing BRep."""
from freeform_tools_i18n import text as _fftr, texts as _fflist, add_choices as _ffchoices, choice as _ffchoice
import math, json
import FreeCAD as App
import FreeCADGui as Gui
from pivy import coin
import freeform_tools_commands as common
from freeform_tools_commands import MovePanel, QtWidgets, vec, message, report
from freeform_tools_solid_object import xyz, match
from freeform_tools_solid_math import dot, sub
from freeform_tools_curved_object import checked_shape
from freeform_tools_curved_edit_object import copy_local
from freeform_tools_curved_twist_object import source_data, build_curved_twist, CurvedLocalTwistProxy, is_curved_twist
from freeform_tools_curved_twist_math import axial_frame, limit, plan, basis, evaluate
from freeform_tools_local_twist_math import mapping
from freeform_tools_vertex_labels import draw_labels

class CurvedLocalPanel:
    color=MovePanel.color; line=MovePanel.line; sphere=MovePanel.sphere
    def __init__(self,o,name):
        self.obj=o; self.doc=o.Document; self.view=Gui.activeDocument().activeView(); self.root=self.view.getSceneGraph(); self.overlay=None; self.closed=False
        self.source=checked_shape(o); self.editable=is_curved_twist(o) and name is None
        self.base_shape=o.BaseBRep.copy() if self.editable else copy_local(self.source)
        self.name=str(o.TwistFace) if self.editable else name
        self.points,self.specs,self.ids,axis=source_data(self.base_shape,self.name)
        self.center,self.axis,self.depth=axial_frame(self.points,self.specs,self.ids,axis)
        self.loops=[f for f,_ in self.specs]; self.placement=o.Placement
        angle=float(o.TwistAngle) if self.editable else 0.
        reach=float(o.TwistReach) if self.editable else self.depth*.75
        locked=tuple(json.loads(o.LockedNodes)) if self.editable else ()
        self.initial=(angle,reach,locked); self.locked=set(locked)
        self.snapshot_placement=str(o.Placement)
        self.samples=[]
        for e in self.base_shape.Edges:
            a,b=e.FirstParameter,e.LastParameter; ps=[xyz(e.valueAt(a+(b-a)*t/48)) for t in range(49)]
            i,j=match(self.points,ps[0]),match(self.points,ps[-1]); self.samples.append((i,j,ps))
        self.form=QtWidgets.QWidget(); self.form.setWindowTitle(_fftr('Torsión suave localizada')); layout=QtWidgets.QVBoxLayout(self.form)
        note=QtWidgets.QLabel(_fftr('Giro respecto a la normal exterior de la cara, con transición suave según la profundidad axial. Alcance máximo: %.4f mm. Conserva las B-splines existentes. Las caras con giro variable deben tener cuatro nodos y continuidad C1. Crea una copia independiente.'%self.depth)); note.setWordWrap(True); layout.addWidget(note)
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
        percentage=100*limit(self.points,self.center,self.axis,self.depth,self.locked)/self.depth
        # Round down to the spin precision so the locked plane is never crossed.
        allowed=math.floor(percentage*1000+1e-9)/1000
        if allowed>=self.reach.minimum() and self.reach.value()>allowed: self.reach.setValue(allowed)
        self.redraw()
    def redraw(self,*args):
        if self.closed or self.overlay is None: return
        self.overlay.removeAllChildren(); pick=coin.SoPickStyle(); pick.style.setValue(coin.SoPickStyle.UNPICKABLE); self.overlay.addChild(pick)
        light=coin.SoLightModel(); light.model.setValue(coin.SoLightModel.BASE_COLOR); self.overlay.addChild(light)
        try:
            angle=self.angle.value(); r=self.reach_mm(); maximum=limit(self.points,self.center,self.axis,self.depth,self.locked)
            self.mm.setText(_fftr('Profundidad: %.4f mm · máximo por bloqueos: %.4f mm'%(r,maximum)))
            final,modes,grid,c,axis,a=plan(self.points,self.specs,self.ids,self.axis,angle,r,self.locked)
            for i,j,ps in self.samples:
                qs=[mapping(p,c,axis,r,a)[0] for p in ps]
                color=(1.,.78,.13) if i in self.ids and j in self.ids else (.25,.8,1.) if any(math.dist(p,q)>1e-8 for p,q in zip(ps,qs)) else (.65,.65,.65)
                self.line(self.overlay,[self.world(p) for p in qs],color,2)
            if self.sections.isChecked():
                for mode,data in modes:
                    if mode!='patch': continue
                    net,ku,kv,mu,mv,du,dv=data
                    for t in (.25,.5,.75):
                        for swap in (False,True):
                            line=[]
                            for k in range(25):
                                u,v=(k/24,t) if swap else (t,k/24)
                                p=evaluate(net,basis(ku,mu,du,u),basis(kv,mv,dv,v))[0]
                                line.append(self.world(mapping(p,c,axis,r,a)[0]))
                            self.line(self.overlay,line,(.25,.65,.9),1)
            for i in self.locked: self.sphere(self.overlay,self.world(final[i]),max(self.depth*.012,1e-5),(.65,.65,.65))
            if self.numbers.isChecked(): draw_labels(self.overlay,[self.world(p) for p in final],self.ids)
            self.status.setText(_fftr('Vista teórica: %d caras; %d nodos; %d tramos. Reconstrucción CAD y BOP al aceptar.'%(len(self.loops),len(final),len(grid)-1)))
        except Exception as exc: self.status.setText(_fftr(str(exc)))
    def accept(self):
        try:
            self.angle.interpretText(); self.reach.interpretText(); a=self.angle.value(); r=self.reach_mm(); o=self.doc.getObject(self.obj.Name)
            if o is None or App.ActiveDocument!=self.doc or str(o.Placement)!=self.snapshot_placement or not checked_shape(o).isEqual(self.source): raise ValueError('El sólido original cambió durante la edición.')
            if self.editable and (float(o.TwistAngle),float(o.TwistReach),tuple(json.loads(o.LockedNodes)))!=self.initial: raise ValueError('Los parámetros originales cambiaron.')
            build_curved_twist(self.base_shape,self.name,a,r,self.locked)
            self.doc.openTransaction('FreeForm Tools 3D: torsión localizada BRep')
            try:
                result=o if self.editable else self.doc.addObject('Part::FeaturePython','FFT3DCurvedLocalTwist')
                if not self.editable:
                    CurvedLocalTwistProxy(result,self.base_shape,self.name,a,r,self.locked); result.Placement=o.Placement; result.ViewObject.Proxy=0; result.Label=o.Label+' — Torsión localizada BRep'; result.ViewObject.ShapeColor=o.ViewObject.ShapeColor; result.ViewObject.DisplayMode='Flat Lines'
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

