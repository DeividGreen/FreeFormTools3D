"""Task panel for a non-destructive, re-editable twist of a straight prism."""
from freeform_tools_i18n import text as _fftr, texts as _fflist, add_choices as _ffchoices, choice as _ffchoice
import os, math
import FreeCAD as App
import FreeCADGui as Gui
from pivy import coin
import freeform_tools_commands as common
from freeform_tools_commands import MovePanel, QtWidgets, vec, tup, message, report
from freeform_tools_solid_object import extract, match
from freeform_tools_solid_twist_object import is_twisted, stored_twist, build_twist, TwistProxy
from freeform_tools_solid_twist_math import twist_data, bezier_value, prism
from freeform_tools_profile_object import root_coordinates
from freeform_tools_vertex_labels import draw_labels

def selection():
    sels=Gui.Selection.getSelectionEx()
    if not sels or any(s.Object!=sels[0].Object for s in sels): raise ValueError('Selecciona una cara extrema o sus vértices de un único prisma.')
    o=sels[0].Object; root_coordinates(o)
    if is_twisted(o):
        p,f,ids=stored_twist(o); return o,p,f,ids,float(o.TwistAngle)
    p,f=extract(o); ids=set()
    for s in sels:
        for name in s.SubElementNames:
            if name.startswith('Face') and name[4:].isdigit():
                ids.update(match(p,tup(v.Point)) for v in o.Shape.getElement(name).Vertexes)
            elif name.startswith('Vertex') and name[6:].isdigit(): ids.add(match(p,tup(o.Shape.getElement(name).Point)))
            else: raise ValueError('Selecciona una cara extrema o todos sus vértices.')
    prism(p,f,ids)
    return o,p,f,tuple(sorted(ids)),0.

class TwistPanel:
    color=MovePanel.color; line=MovePanel.line; sphere=MovePanel.sphere
    def __init__(self,o,p,f,ids,angle):
        self.obj=o; self.doc=o.Document; self.view=Gui.activeDocument().activeView(); self.root=self.view.getSceneGraph(); self.overlay=None; self.closed=False
        self.points=p; self.loops=f; self.ids=ids; self.initial=angle; self.editable=is_twisted(o); self.placement=o.Placement if self.editable else App.Placement()
        _,_,_,_,_,axis,h=prism(p,f,ids)
        self.form=QtWidgets.QWidget(); self.form.setWindowTitle(_fftr('Torsión suave de sólido')); layout=QtWidgets.QVBoxLayout(self.form)
        info=QtWidgets.QLabel(_fftr('Prisma recto · %d vértices por base · altura %.4f mm'%(len(ids),h))); info.setWordWrap(True); layout.addWidget(info); self.form.setToolTip(_fftr('Giro alrededor de la normal hacia la cara elegida. Conserva la sección mediante aristas curvas; crea una copia independiente.'))
        self.angle=MovePanel.spin(-720,720,angle,' °',3,5); row=QtWidgets.QFormLayout(); row.addRow(_fftr('Giro total'),self.angle); layout.addLayout(row)
        self.numbers=QtWidgets.QCheckBox(_fftr('Mostrar numeración de vértices')); layout.addWidget(self.numbers)
        self.sections=QtWidgets.QCheckBox(_fftr('Mostrar secciones intermedias')); self.sections.setChecked(True); layout.addWidget(self.sections)
        reset=QtWidgets.QPushButton(_fftr('Restablecer giro a 0°')); reset.clicked.connect(lambda:self.angle.setValue(0)); layout.addWidget(reset)
        self.status=QtWidgets.QLabel(); self.status.setWordWrap(True); layout.addWidget(self.status)
        self.angle.valueChanged.connect(self.redraw); self.numbers.toggled.connect(self.redraw); self.sections.toggled.connect(self.redraw)
    def getStandardButtons(self):
        buttons=QtWidgets.QDialogButtonBox.Ok|QtWidgets.QDialogButtonBox.Cancel; return int(getattr(buttons,'value',buttons))
    def activate(self):
        self.overlay=coin.SoSeparator(); self.root.addChild(self.overlay); self.redraw()
    def world(self,p): return self.placement.multVec(vec(p))
    def redraw(self,*args):
        if self.closed or self.overlay is None: return
        self.overlay.removeAllChildren(); pick=coin.SoPickStyle(); pick.style.setValue(coin.SoPickStyle.UNPICKABLE); self.overlay.addChild(pick)
        light=coin.SoLightModel(); light.model.setValue(coin.SoLightModel.BASE_COLOR); self.overlay.addChild(light)
        try:
            bottom,top,sides,curves,final,n=twist_data(self.points,self.loops,self.ids,self.angle.value()); c=(1.,.78,.13)
            steps=max(24,n*4)
            for i in bottom: self.line(self.overlay,[self.world(bezier_value(curves[i],k/steps)) for k in range(steps+1)],c,2)
            for f in (bottom,top): self.line(self.overlay,[self.world(final[i]) for i in f+f[:1]],c,3)
            if self.sections.isChecked():
                for k in range(1,12): self.line(self.overlay,[self.world(bezier_value(curves[i],k/12)) for i in bottom+bottom[:1]],(.25,.8,1.),1)
            if self.numbers.isChecked(): draw_labels(self.overlay,[self.world(p) for p in final],self.ids)
            self.status.setText(_fftr('Vista previa: %d caras, %d aristas, %d vértices. Validación CAD completa al aceptar.'%(len(self.loops),3*len(bottom),len(final))))
        except Exception as exc: self.status.setText(_fftr(str(exc)))
    def accept(self):
        try:
            self.angle.interpretText(); a=self.angle.value(); o=self.doc.getObject(self.obj.Name)
            if o is None or App.ActiveDocument!=self.doc: raise ValueError('El documento original ya no está activo.')
            if self.editable:
                if stored_twist(o)!=(self.points,self.loops,self.ids) or float(o.TwistAngle)!=self.initial: raise ValueError('El sólido cambió durante la edición.')
            elif extract(o)!=(self.points,self.loops): raise ValueError('El sólido original cambió durante la edición.')
            build_twist(self.points,self.loops,self.ids,a)
            self.doc.openTransaction('FreeForm Tools 3D: torsión suave')
            try:
                result=o if self.editable else self.doc.addObject('Part::FeaturePython','FFT3DTwistedSolid')
                if not self.editable:
                    TwistProxy(result,self.points,self.loops,self.ids,a); result.ViewObject.Proxy=0; result.Label=o.Label+' — Torsión suave'; result.ViewObject.ShapeColor=o.ViewObject.ShapeColor; result.ViewObject.DisplayMode='Flat Lines'
                else: result.TwistAngle=a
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

class TwistCommand:
    def GetResources(self): return {'Accel':'J, P','Pixmap':os.path.join(common.ICONS,'solidtwist.svg'),'MenuText':_fftr('Torsión total CAD y mallas'),'ToolTip':_fftr('Selecciona un sólido o una malla completa para torsión por eje X/Y/Z. En CAD también puedes seleccionar una cara extrema.')}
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
                    from freeform_tools_mesh_twist import MeshTwistPanel
                    panel=MeshTwistPanel(sels[0].Object)
                    common.SESSION=panel;from freeform_tools_ui_help import compact_panel;compact_panel(panel);Gui.Control.showDialog(panel);panel.activate();Gui.Selection.clearSelection()
                    return
            try:
                sels=Gui.Selection.getSelectionEx()
                if sels and all(x.Object==sels[0].Object and not x.SubElementNames for x in sels):
                    if not is_twisted(sels[0].Object):raise ValueError('Torsión por eje.')
                panel=TwistPanel(*selection())
            except ValueError as legacy_error:
                sels=Gui.Selection.getSelectionEx();names=[n for x in sels for n in x.SubElementNames]
                if not sels or any(x.Object!=sels[0].Object for x in sels):raise
                if not names:
                    from freeform_tools_global_twist import GlobalTwistPanel
                    panel=GlobalTwistPanel(sels[0].Object)
                elif len(names)==1 and names[0].startswith('Face'):
                    from freeform_tools_local_twist import general_modifier_panel
                    try:panel=general_modifier_panel()(sels[0].Object,names,full=True)
                    except ValueError:
                        from freeform_tools_global_twist import GlobalTwistPanel
                        panel=GlobalTwistPanel(sels[0].Object,names[0])
                else:raise
            common.SESSION=panel; from freeform_tools_ui_help import compact_panel;compact_panel(panel);Gui.Control.showDialog(panel); panel.activate(); Gui.Selection.clearSelection()
        except Exception as exc:
            if panel is not None:
                panel.cleanup()
                try: Gui.Control.closeDialog()
                except Exception: pass
            message(exc); report(exc)
Gui.addCommand('FFT3D_SolidTwist',TwistCommand())
