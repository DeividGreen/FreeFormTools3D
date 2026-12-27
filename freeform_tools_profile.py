"""Create and edit parametric sections perpendicular to a 3D path."""
from freeform_tools_i18n import text as _fftr, texts as _fflist, add_choices as _ffchoices, choice as _ffchoice
import os
import re
from pivy import coin
import FreeCAD as App
import FreeCADGui as Gui
import freeform_tools_commands as common
from freeform_tools_commands import QtWidgets, message, report
from freeform_tools_spline import ready
from freeform_tools_profile_math import MODES, REFERENCES, ANCHORS
from freeform_tools_profile_object import KINDS, ProfileProxy, is_profile, settings, calculate, ordered_path, section_anchor, sketch_vertices, ensure_anchor_properties, vec

class ProfileDialog:
    def __init__(self,path,source=None,obj=None,selected_vertex=None):
        self.path=path; self.source=source; self.obj=obj; self.result=None; self.root=None; self.overlay=None
        self.dialog=QtWidgets.QDialog(Gui.getMainWindow()); self.dialog.setWindowTitle(_fftr('Perfil perpendicular a trayectoria 3D'))
        outer=QtWidgets.QVBoxLayout(self.dialog)
        scroll=QtWidgets.QScrollArea(); scroll.setWidgetResizable(True); outer.addWidget(scroll)
        body=QtWidgets.QWidget(); scroll.setWidget(body); layout=QtWidgets.QVBoxLayout(body)
        self.dialog.resize(510,680)

        note=QtWidgets.QLabel(_fftr('Trayectoria: '+path.Label)); note.setWordWrap(True); layout.addWidget(note); body.setToolTip(_fftr('El anclaje elegido se sitúa sobre la trayectoria, con los desplazamientos locales indicados. El eje Z local sigue la tangente.'))
        form=QtWidgets.QFormLayout(); layout.addLayout(form)
        if obj: _,kind,_,mode,value,reverse,reference,roll,radius,width,height,anchor,ax,ay,vertex,dx,dy=settings(obj)
        else: kind,mode,value,reverse,reference,roll,radius,width,height=(KINDS[2] if source else KINDS[0],MODES[0],0.,False,REFERENCES[0],0.,5.,10.,6.)
        if not obj: anchor,ax,ay,vertex,dx,dy=(ANCHORS[4] if selected_vertex else ANCHORS[2] if source else ANCHORS[0],0.,0.,selected_vertex or 1,0.,0.)
        self.kind=QtWidgets.QComboBox(); _ffchoices(self.kind, [KINDS[2]] if source else list(KINDS[:2])); self.kind.setCurrentText(_fftr(kind)); self.kind.setEnabled(obj is None and source is None); form.addRow(_fftr('Perfil:'),self.kind)
        if source: form.addRow(_fftr('Sketch original:'),QtWidgets.QLabel(source.Label))
        self.mode=QtWidgets.QComboBox(); _ffchoices(self.mode, list(MODES)); self.mode.setCurrentText(_fftr(mode)); form.addRow(_fftr('Posición:'),self.mode)
        self.percent=self.spin(0,100,value if mode==MODES[0] else 0,' %'); form.addRow(_fftr('Porcentaje:'),self.percent)
        self.distance=self.spin(0,1e9,value if mode==MODES[1] else 0,' mm'); form.addRow(_fftr('Distancia recorrida:'),self.distance)
        self.reverse=QtWidgets.QCheckBox(_fftr('Invertir sentido de recorrido')); self.reverse.setChecked(reverse); form.addRow(_fftr(self.reverse))
        self.ref=QtWidgets.QComboBox(); _ffchoices(self.ref, list(REFERENCES)); self.ref.setCurrentText(_fftr(reference)); form.addRow(_fftr('Arriba del perfil:'),self.ref)
        self.roll=self.spin(-360,360,roll,'°'); form.addRow(_fftr('Giro sobre tangente:'),self.roll)
        self.radius=self.spin(.0001,1e9,radius,' mm'); form.addRow(_fftr('Radio:'),self.radius)
        self.width=self.spin(.0001,1e9,width,' mm'); form.addRow(_fftr('Anchura:'),self.width)
        self.height=self.spin(.0001,1e9,height,' mm'); form.addRow(_fftr('Altura:'),self.height)
        group=QtWidgets.QGroupBox(_fftr('Anclaje y desplazamiento local')); layout.addWidget(group); af=QtWidgets.QFormLayout(group)
        self.anchor=QtWidgets.QComboBox(); _ffchoices(self.anchor, list(ANCHORS if source else ANCHORS[:4])); self.anchor.setCurrentText(_fftr(anchor)); af.addRow(_fftr('Punto de anclaje:'),self.anchor)
        self.ax=self.spin(-1e9,1e9,ax,' mm'); af.addRow(_fftr('X local del anclaje:'),self.ax)
        self.ay=self.spin(-1e9,1e9,ay,' mm'); af.addRow(_fftr('Y local del anclaje:'),self.ay)
        self.vertex=QtWidgets.QComboBox()
        for i,p in enumerate(sketch_vertices(source),1): self.vertex.addItem(_fftr(f'Vertex{i}: ({p[0]:.4f}, {p[1]:.4f})'),i)
        if source and self.vertex.findData(vertex)<0: self.vertex.addItem(_fftr(f'Vertex{vertex} (no disponible)'),vertex)
        if source: self.vertex.setCurrentIndex(self.vertex.findData(vertex)); af.addRow(_fftr('Vértice original:'),self.vertex)
        self.dx=self.spin(-1e9,1e9,dx,' mm'); af.addRow(_fftr('Desplazamiento ΔX:'),self.dx)
        self.dy=self.spin(-1e9,1e9,dy,' mm'); af.addRow(_fftr('Desplazamiento ΔY:'),self.dy)
        self.preview=QtWidgets.QCheckBox(_fftr('Previsualizar perfil y anclaje en la vista 3D')); self.preview.setChecked(True); layout.addWidget(self.preview)
        self.summary=QtWidgets.QLabel(); self.summary.setWordWrap(True); layout.addWidget(self.summary)
        self.buttons=QtWidgets.QDialogButtonBox(QtWidgets.QDialogButtonBox.Ok|QtWidgets.QDialogButtonBox.Cancel); outer.addWidget(self.buttons)
        self.buttons.accepted.connect(self.accept); self.buttons.rejected.connect(self.dialog.reject)
        for control in (self.kind,self.mode,self.ref,self.anchor,self.vertex): control.currentIndexChanged.connect(self.refresh)
        for control in (self.percent,self.distance,self.roll,self.radius,self.width,self.height,self.ax,self.ay,self.dx,self.dy): control.valueChanged.connect(self.refresh)
        self.reverse.toggled.connect(self.refresh); self.preview.toggled.connect(self.refresh); self.refresh()
    def spin(self,lo,hi,value,suffix):
        s=QtWidgets.QDoubleSpinBox(); s.setDecimals(4); s.setRange(lo,hi); s.setValue(value); s.setSuffix(suffix); s.setKeyboardTracking(False); return s
    def values(self):
        mode=_ffchoice(self.mode); return (self.path,_ffchoice(self.kind),self.source,mode,self.percent.value() if mode==MODES[0] else self.distance.value(),self.reverse.isChecked(),_ffchoice(self.ref),self.roll.value(),self.radius.value(),self.width.value(),self.height.value(),_ffchoice(self.anchor),self.ax.value(),self.ay.value(),int(self.vertex.itemData(self.vertex.currentIndex()) or 1) if self.source else 1,self.dx.value(),self.dy.value())
    def refresh(self,*args):
        kind=_ffchoice(self.kind); pct=_ffchoice(self.mode)==MODES[0]
        self.percent.setEnabled(pct); self.distance.setEnabled(not pct); self.radius.setEnabled(kind==KINDS[0]); self.width.setEnabled(kind==KINDS[1]); self.height.setEnabled(kind==KINDS[1])
        custom=_ffchoice(self.anchor)==ANCHORS[3]; self.ax.setEnabled(custom); self.ay.setEnabled(custom); self.vertex.setEnabled(_ffchoice(self.anchor)==ANCHORS[4])
        self.clear_preview()
        try:
            vals=self.values(); shape,pl,d,total,z,fb=calculate(*vals)
            a=section_anchor(shape,self.source,*vals[11:15]); dx,dy=vals[15:17]
            p=pl.multVec(vec((a[0]-dx,a[1]-dy,0.))); actual=pl.multVec(vec((*a,0.)))
            self.summary.setText(_fftr(f'Longitud: {total:.4f} mm · Posición: {d:.4f} mm\nPunto de trayectoria XYZ: {p.x:.4f}, {p.y:.4f}, {p.z:.4f} mm\nAnclaje local XY: {a[0]:.4f}, {a[1]:.4f} mm\nAnclaje final XYZ: {actual.x:.4f}, {actual.y:.4f}, {actual.z:.4f} mm\nNormal XYZ: {z[0]:.4f}, {z[1]:.4f}, {z[2]:.4f}'+('\nAviso: se usa un eje alternativo porque la referencia es paralela a la tangente.' if fb else '')))
            self.summary.setText(_fftr(self.summary.text()+f'\nContornos: {len(shape.Wires)} · Agujeros: {max(0,len(shape.Wires)-1)}'))
            self.result=vals
            try: self.draw(shape,pl,p,actual)
            except Exception as exc:
                self.clear_preview(); self.summary.setText(_fftr(self.summary.text()+'\nPrevisualización no disponible: '+str(exc)))
        except Exception as exc: self.summary.setText(_fftr(str(exc))); self.result=None
        self.buttons.button(QtWidgets.QDialogButtonBox.Ok).setEnabled(self.result is not None)
    def clear_preview(self):
        if self.overlay is not None: self.overlay.removeAllChildren()
    def color(self,parent,c): common.MovePanel.color(self,parent,c)
    def draw(self,shape,pl,station,anchor):
        if self.overlay is None or not self.preview.isChecked(): return
        pick=coin.SoPickStyle(); pick.style.setValue(coin.SoPickStyle.UNPICKABLE); self.overlay.addChild(pick)
        lighting=coin.SoLightModel(); lighting.model.setValue(coin.SoLightModel.BASE_COLOR); self.overlay.addChild(lighting)
        for edge in shape.Edges:
            pts=[pl.multVec(p) for p in edge.discretize(Number=60)]
            common.MovePanel.line(self,self.overlay,pts,(1.,.78,.13),4)
        r=max(.15, min(5.,shape.BoundBox.DiagonalLength*.025))
        common.MovePanel.sphere(self,self.overlay,station,r,(.25,.8,1.))
        if (anchor-station).Length>1e-7:
            common.MovePanel.line(self,self.overlay,[station,anchor],(.18,.85,.35),2)
            common.MovePanel.sphere(self,self.overlay,anchor,r,(.18,.85,.35))
    def accept(self):
        for s in (self.percent,self.distance,self.roll,self.radius,self.width,self.height,self.ax,self.ay,self.dx,self.dy): s.interpretText()
        self.refresh()
        if self.result is not None: self.dialog.accept()
    def run(self):
        try:
            try:
                self.root=Gui.activeDocument().activeView().getSceneGraph(); self.overlay=coin.SoSeparator(); self.root.addChild(self.overlay)
            except Exception as exc: self.overlay=None; report(exc)
            self.refresh()
            from freeform_tools_ui_help import compact_panel
            compact_panel(self)
            execute=getattr(self.dialog,'exec',None) or self.dialog.exec_
            return self.result if execute()==QtWidgets.QDialog.Accepted else None
        finally:
            if self.root is not None and self.overlay is not None:
                try: self.root.removeChild(self.overlay)
                except Exception as exc: report(exc)
            self.root=None; self.overlay=None

def apply(obj,vals):
    _,_,_,mode,value,reverse,reference,roll,radius,width,height,anchor,ax,ay,vertex,dx,dy=vals
    ensure_anchor_properties(obj)
    obj.PositionMode=mode
    if mode==MODES[0]: obj.Percent=value
    else: obj.Distance=value
    obj.Reverse=reverse; obj.ReferenceAxis=reference; obj.Roll=roll; obj.Radius=radius; obj.Width=width; obj.Height=height
    obj.AnchorMode=anchor; obj.AnchorX=ax; obj.AnchorY=ay; obj.AnchorVertex=vertex; obj.OffsetX=dx; obj.OffsetY=dy

class ProfileCommand:
    def GetResources(self): return {'Pixmap':os.path.join(common.ICONS,'profile.svg'),'MenuText':_fftr('Perfil perpendicular a trayectoria 3D'),'ToolTip':_fftr('Selecciona una trayectoria (opcionalmente con un sketch cerrado) para crear una sección normal; selecciona una sección existente para editarla.')}
    def IsActive(self): return App.ActiveDocument is not None and common.SESSION is None
    def Activated(self):
        try:
            ready(); sel=Gui.Selection.getSelectionEx(); objs=[s.Object for s in sel]; obj=None; source=None; selected_vertex=None
            if len(objs)==1 and is_profile(objs[0]):
                obj=objs[0]; path=obj.Path; source=obj.SourceSketch
            elif len(objs)==1:
                path=objs[0]
            elif len(objs)==2:
                sketches=[o for o in objs if o.isDerivedFrom('Sketcher::SketchObject')]
                if len(sketches)!=1: raise ValueError('Selecciona una trayectoria y un sketch cerrado (Ctrl).')
                source=sketches[0]; path=next(o for o in objs if o!=source)
                names=[n for s in sel if s.Object==source for n in s.SubElementNames]
                matches=[re.fullmatch(r'Vertex(\d+)',n) for n in names]
                if len(matches)==1 and matches[0]: selected_vertex=int(matches[0].group(1))
            else: raise ValueError('Selecciona una trayectoria, o una trayectoria y un sketch cerrado (Ctrl), o un perfil ya creado.')
            doc=App.ActiveDocument
            if path is None or path.Document!=doc or (source and source.Document!=doc): raise ValueError('Los objetos deben estar en el documento activo.')
            ordered_path(path); vals=ProfileDialog(path,source,obj,selected_vertex).run()
            if vals is None: return
            if App.ActiveDocument!=doc: raise ValueError('Activa el documento original.')
            doc.openTransaction('FreeForm Tools 3D: perfil sobre trayectoria')
            try:
                if obj is None:
                    obj=doc.addObject('Part::FeaturePython','FFT3DPathProfile'); obj.Label='Perfil 3D — '+path.Label; ProfileProxy(obj,path,vals[1],source); obj.ViewObject.Proxy=0; obj.ViewObject.LineColor=(.95,.58,.18); obj.ViewObject.LineWidth=3.
                apply(obj,vals); doc.recompute()
                if obj.Shape.isNull() or not obj.Shape.isValid(): raise ValueError('No se pudo construir el perfil: '+str(obj.Status))
                doc.commitTransaction()
            except Exception:
                doc.abortTransaction(); doc.recompute(); raise
            Gui.Selection.clearSelection(); Gui.Selection.addSelection(obj); obj.ViewObject.Visibility=True
        except Exception as exc: message(exc); report(exc)

Gui.addCommand('FFT3D_PathProfile',ProfileCommand())
