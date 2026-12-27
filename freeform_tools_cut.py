"""Interactive CAD through-cut task panel."""
import os,math
import FreeCAD as App
import FreeCADGui as Gui
from pivy import coin
from PySide import QtCore
import freeform_tools_commands as common
from freeform_tools_commands import QtWidgets,message,report,MovePanel
from freeform_tools_i18n import text as tr,texts
from freeform_tools_cut_core import Plane,outline,profile,build,KINDS,OPERATIONS
from freeform_tools_profile_object import root_coordinates
from freeform_tools_organic_policy import validate_basic,store_warnings
from freeform_tools_inset_object import save_result
from freeform_tools_paint_input import PaintInput

class CutInput(PaintInput):
    def eventFilter(self,watched,event):
        if event.type()==QtCore.QEvent.Wheel:
            if self.live() and self.over_viewport(watched):
                return self.owner is not None or bool(self.panel.vertices and not self.panel.complete)
            return False
        return super().eventFilter(watched,event)

class CutPanel:
    def __init__(self,obj):
        root_coordinates(obj)
        self.obj=obj;self.doc=obj.Document;self.source=obj.Shape.copy()
        validate_basic(self.source)
        self.signature=obj.Shape.exportBrepToString()
        self.view=Gui.activeDocument().activeView();self.root=self.view.getSceneGraph()
        self.overlay=None;self.callbacks=[];self.guard=None;self.closed=False
        self.plane=None;self.vertices=[];self.complete=False;self.drag=None;self.hover=None;self.cache=None
        self.form=QtWidgets.QWidget();self.form.setWindowTitle(tr('Corte interactivo (Cut)'))
        layout=QtWidgets.QVBoxLayout(self.form);row=QtWidgets.QFormLayout()
        self.kind=QtWidgets.QComboBox();self.kind.addItems(texts(['Rectángulo','Círculo','Polígono']))
        self.kind.setToolTip(tr('Rectángulo o círculo: arrastra. Polígono: clics sucesivos y clic derecho para cerrar.'))
        row.addRow(tr('Contorno de corte'),self.kind)
        self.operation=QtWidgets.QComboBox();self.operation.addItems(texts(['Eliminar interior','Conservar interior','Separar']))
        self.operation.setToolTip(tr('Elimina, conserva o separa el material contenido en la proyección.'))
        row.addRow(tr('Operación'),self.operation)
        layout.addLayout(row)
        self.live=QtWidgets.QCheckBox(tr('Vista previa en directo'));self.live.setChecked(True)
        self.live.setToolTip(tr('Dibuja el contorno mientras mueves el ratón; no recalcula la booleana.'));layout.addWidget(self.live)
        self.close_btn=QtWidgets.QPushButton(tr('Cerrar polígono'));self.close_btn.clicked.connect(self.close_polygon)
        self.close_btn.setToolTip(tr('Cierra el contorno poligonal con los puntos ya dibujados.'));layout.addWidget(self.close_btn)
        self.reset_btn=QtWidgets.QPushButton(tr('Restablecer contorno'));self.reset_btn.clicked.connect(self.reset)
        self.reset_btn.setToolTip(tr('Borra el dibujo y permite orientar la cámara de nuevo.'));layout.addWidget(self.reset_btn)
        self.check_btn=QtWidgets.QPushButton(tr('Calcular vista CAD y validar'));self.check_btn.clicked.connect(self.check)
        self.check_btn.setToolTip(tr('Calcula el corte pasante sin modificar el sólido original.'));layout.addWidget(self.check_btn)
        self.status=QtWidgets.QLabel();self.status.setWordWrap(True);layout.addWidget(self.status)
        self.kind.currentIndexChanged.connect(self.reset);self.operation.currentIndexChanged.connect(self.changed)
        self.live.toggled.connect(self.redraw);self.reset()
    def getStandardButtons(self):
        b=QtWidgets.QDialogButtonBox.Ok|QtWidgets.QDialogButtonBox.Cancel
        return int(getattr(b,'value',b))
    def kind_value(self):return KINDS[self.kind.currentIndex()]
    def plane_at(self,pos):
        if 'ortho' not in str(self.view.getCameraType()).lower():
            raise ValueError('El corte pasante requiere una vista ortográfica.')
        x,y=map(int,pos)
        o=self.view.getPoint(x,y)
        return Plane((x,y),o,(self.view.getPoint(x+100,y)-o)/100.,(self.view.getPoint(x,y+100)-o)/100.)
    def activate(self):
        if 'ortho' not in str(self.view.getCameraType()).lower():
            self.view.setCameraType('Orthographic')
            self.status.setText(tr('Vista cambiada a ortográfica. Dibuja el contorno de corte.'))
        self.overlay=coin.SoSeparator();self.root.addChild(self.overlay)
        for event,cb in ((coin.SoMouseButtonEvent,self.mouse),(coin.SoLocation2Event,self.motion)):
            k=event.getClassTypeId();self.callbacks.append((k,self.view.addEventCallbackPivy(k,cb)))
        app=QtWidgets.QApplication.instance()
        if app is not None:self.guard=CutInput(self,app)
        self.redraw()
    def reset(self,*args):
        self.drag=None;self.hover=None;self.vertices=[];self.plane=None;self.complete=False;self.cache=None
        self.close_btn.setVisible(self.kind_value()=='polygon');self.close_btn.setEnabled(False);self.check_btn.setEnabled(False)
        self.status.setText(tr('Clics sucesivos; clic derecho o Cerrar polígono para terminar.' if self.kind_value()=='polygon' else 'Pulsa y arrastra sobre el visor para dibujar el contorno.'))
        self.redraw()
    def changed(self,*args):
        self.cache=None
        if self.complete:self.status.setText(tr('Contorno listo. Calcula y valida el corte.'))
        self.redraw()
    def verify_view(self,p):
        if self.plane is not None and not self.plane.same_view(self.plane_at(p)):
            self.reset()
            raise ValueError('La vista cambió durante el dibujo. Traza el contorno de nuevo.')
    def begin_gesture(self,p):
        p=tuple(p)
        if self.complete:self.reset()
        if not self.vertices or self.plane is None:self.plane=self.plane_at(p)
        else:self.verify_view(p)
        self.drag=(p,p);self.hover=p;self.cache=None
        self.redraw()
    def move_pointer(self,p):
        p=tuple(p)
        if self.complete or self.plane is None:return
        self.hover=p
        if self.drag is not None:
            self.verify_view(p);self.drag=(self.drag[0],p)
        elif self.vertices and not self.complete:
            self.verify_view(p)
        self.redraw()
    def end_gesture(self,p):
        if self.drag is None:return
        a=self.drag[0];self.drag=None;p=tuple(p);self.verify_view(p)
        if self.kind_value()=='polygon':
            if not self.vertices or self.vertices[-1]!=p:self.vertices.append(p)
            self.close_btn.setEnabled(len(self.vertices)>=3);self.hover=p;self.redraw()
        else:
            if math.dist(a,p)<1:self.reset();return
            self.vertices=[a,p];self.finish_contour()
    def finish_contour(self):
        profile(self.plane,self.kind_value(),self.vertices)
        self.complete=True;self.drag=None;self.hover=None;self.cache=None
        self.close_btn.setEnabled(False);self.check_btn.setEnabled(True)
        self.status.setText(tr('Contorno listo. Calcula y valida el corte.'));self.redraw()
    def close_polygon(self,*args):
        if self.kind_value()!='polygon' or self.complete or len(self.vertices)<3:return
        try:self.verify_view(self.vertices[0]);self.finish_contour()
        except Exception as exc:self.status.setText(tr(str(exc)));report(exc)
    def cancel_drag(self):
        self.drag=None;self.hover=None
        if not self.vertices and not self.complete:self.plane=None
        self.redraw()
    def restore_native_selection(self):
        # PaintInput's right-click callback is the polygon finish gesture.
        if self.kind_value()=='polygon' and not self.complete:self.close_polygon()
        elif not self.complete:self.reset()
    def mouse(self,cb):
        if self.closed or App.ActiveDocument!=self.doc:return
        try:
            e=cb.getEvent();b=e.getButton()
            if b==coin.SoMouseButtonEvent.BUTTON3:
                cb.setHandled()
                if e.getState()==coin.SoButtonEvent.DOWN:
                    if self.guard:self.guard.cancel()
                    self.restore_native_selection()
                return
            if b!=coin.SoMouseButtonEvent.BUTTON1:return
            p=tuple(e.getPosition().getValue());down=e.getState()==coin.SoButtonEvent.DOWN;cb.setHandled()
            if self.guard:self.guard.coin_button(down,p)
            elif down:self.begin_gesture(p)
            else:self.end_gesture(p)
        except Exception as exc:self.cancel_drag();self.status.setText(tr(str(exc)));report(exc)
    def motion(self,cb):
        if self.closed or App.ActiveDocument!=self.doc:return
        try:
            p=tuple(cb.getEvent().getPosition().getValue())
            if self.guard:
                if self.guard.coin_motion(p):cb.setHandled()
            else:self.move_pointer(p)
        except Exception as exc:self.cancel_drag();self.status.setText(tr(str(exc)));report(exc)
    def redraw(self,*args):
        if self.closed or self.overlay is None:return
        self.overlay.removeAllChildren()
        if self.plane is None:return
        pts=list(self.vertices);closed=self.complete
        if self.kind_value()=='polygon' and not closed and self.live.isChecked() and self.hover is not None:
            pts.append(self.hover)
        if self.kind_value()!='polygon' and self.drag and self.live.isChecked():
            pts=list(self.drag);closed=True
        pick=coin.SoPickStyle();pick.style.setValue(coin.SoPickStyle.UNPICKABLE);self.overlay.addChild(pick)
        light=coin.SoLightModel();light.model.setValue(coin.SoLightModel.BASE_COLOR);self.overlay.addChild(light)
        node=coin.SoAnnotation();self.overlay.addChild(node)
        p=outline(self.plane,self.kind_value(),pts,closed)
        if len(p)>1:MovePanel.line(self,node,p,(1.,.72,.13),3)
        if self.kind_value()=='polygon' and self.vertices:
            mat=coin.SoBaseColor();mat.rgb.setValue(1.,.72,.13);node.addChild(mat)
            style=coin.SoDrawStyle();style.pointSize.setValue(6);node.addChild(style)
            coords=coin.SoCoordinate3();coords.point.setValues(0,len(self.vertices),[common.tup(self.plane.point(v)) for v in self.vertices]);node.addChild(coords)
            dots=coin.SoPointSet();dots.numPoints.setValue(len(self.vertices));node.addChild(dots)
        try:self.view.redraw()
        except Exception:pass
    color=MovePanel.color
    redraw_cursor=redraw
    def calculate(self):
        if not self.complete:raise ValueError('Dibuja primero un contorno cerrado.')
        if self.cache is None:self.cache=build(self.source,self.plane,self.kind_value(),self.vertices,OPERATIONS[self.operation.currentIndex()])
        return self.cache
    def check(self,*args):
        try:
            parts=self.calculate();warnings=list(dict.fromkeys(w for _,_,ws in parts for w in ws))
            self.status.setText(tr('Corte validado: %d sólido(s), %d caras en total.'%(len(parts),sum(len(s.Faces) for _,s,_ in parts)))+('\n'+tr('Avisos: ')+'; '.join(warnings) if warnings else ''))
        except Exception as exc:self.cache=None;self.status.setText(tr(str(exc)));message(exc);report(exc)
    def accept(self):
        try:
            obj=self.doc.getObject(self.obj.Name)
            if obj is None or App.ActiveDocument!=self.doc or obj.Shape.exportBrepToString()!=self.signature:raise ValueError('El sólido original cambió durante la edición.')
            root_coordinates(obj);parts=self.calculate()
            visibility=obj.ViewObject.Visibility;outputs=[]
            self.doc.openTransaction('FreeForm Tools 3D: corte interactivo')
            try:
                for i,(role,s,warnings) in enumerate(parts,1):
                    label=tr(' — Corte exterior' if role=='outside' else ' — Corte interior')
                    out=save_result(self.doc,obj,s,label+(' %d'%i if len(parts)>1 else ''))
                    store_warnings(out,warnings,merge=True);outputs.append(out)
                self.doc.recompute();self.doc.commitTransaction()
            except Exception:
                self.doc.abortTransaction();self.doc.recompute();obj.ViewObject.Visibility=visibility;raise
            self.cleanup()
            try:
                Gui.Selection.clearSelection()
                for o in outputs:Gui.Selection.addSelection(o)
            except Exception as exc:report(exc)
            try:Gui.Control.closeDialog()
            except Exception as exc:report(exc)
            return True
        except Exception as exc:message(exc);report(exc);return False
    def reject(self):
        self.cleanup();Gui.Control.closeDialog();return True
    def cleanup(self):
        self.closed=True;self.drag=None
        if self.guard:self.guard.detach();self.guard=None
        for k,t in self.callbacks:
            try:self.view.removeEventCallbackPivy(k,t)
            except Exception:pass
        self.callbacks=[]
        if self.overlay is not None:
            try:self.root.removeChild(self.overlay)
            except Exception:pass
            self.overlay=None
        if common.SESSION is self:common.SESSION=None

class CutCommand:
    def GetResources(self):
        return {'Accel':'J, X','Pixmap':os.path.join(common.ICONS,'cut.svg'),'MenuText':tr('Corte interactivo (Cut)'),'ToolTip':tr('Dibuja un contorno sobre el visor y corta o separa un sólido CAD.')}
    def IsActive(self):return App.ActiveDocument is not None and common.SESSION is None
    def Activated(self):
        panel=None
        try:
            if Gui.Control.activeDialog():raise ValueError('Cierra primero el panel de tareas activo.')
            sel=Gui.Selection.getSelectionEx()
            if len(sel)!=1 or sel[0].SubElementNames or not hasattr(sel[0].Object,'Shape'):
                raise ValueError('Selecciona un único sólido CAD completo.')
            panel=CutPanel(sel[0].Object);common.SESSION=panel
            from freeform_tools_ui_help import compact_panel
            compact_panel(panel);Gui.Control.showDialog(panel);panel.activate();Gui.Selection.clearSelection()
        except Exception as exc:
            if panel:
                panel.cleanup()
                try:Gui.Control.closeDialog()
                except Exception:pass
            message(exc);report(exc)

Gui.addCommand('FFT3D_Cut',CutCommand())
