"""Interactive endpoint tangents. The document changes only on acceptance."""
from freeform_tools_i18n import text as _fftr, texts as _fflist, add_choices as _ffchoices, choice as _ffchoice
import os
import math
import FreeCAD as App
import FreeCADGui as Gui
from pivy import coin
import freeform_tools_commands as common
from freeform_tools_commands import QtWidgets,MovePanel,vec,tup,message,report
from freeform_tools_gizmo import cube,ray
from freeform_tools_gizmo_math import tangent_handle,handle_setting,plane_intersection,AXES
from freeform_tools_math import axis_parameter
from freeform_tools_profile_math import add,sub,mul,unit
from freeform_tools_edit import WireEdit
from freeform_tools_spline import ready,reveal
from freeform_tools_spline_object import is_spline,linked_splines,build_edge as pole_edge
from freeform_tools_interpolation_math import is_interpolated,MODES
from freeform_tools_interpolation_object import build_edge as interp_edge,settings,validate_interpolated
from freeform_tools_pole_tangent_math import endpoint_data,adjust_poles
from freeform_tools_fillet_math import validate_rounds

COLORS=((.20,.85,.40),(.89,.38,.95))

class TangentPanel:
    color=MovePanel.color; line=MovePanel.line; sphere=MovePanel.sphere
    getStandardButtons=MovePanel.getStandardButtons
    def __init__(self,obj):
        self.obj=obj; self.edit=WireEdit(obj.ControlPolygon); self.doc=obj.Document
        self.original=[tup(p) for p in self.edit.world]; self.points=self.original[:]
        if len(self.points)<3: raise ValueError('Se necesitan al menos tres puntos para editar tangencias.')
        self.interpolated=is_interpolated(obj); self.initial_settings=settings(obj) if self.interpolated else None
        self.values=self.initial_settings; self.degree=None if self.interpolated else int(obj.Degree)
        self.view=Gui.activeDocument().activeView(); self.root=self.view.getSceneGraph()
        self.overlay=None; self.callbacks=[]; self.closed=False; self.drag=None
        self.lengths=[math.dist(self.points[0],self.points[1]),math.dist(self.points[-2],self.points[-1])]
        self.initial_lengths=self.lengths[:]
        self.edge=self.make_edge(self.points,self.values)
        self.form=QtWidgets.QWidget(); self.form.setWindowTitle(_fftr('Manejadores de tangencia 3D'))
        layout=QtWidgets.QVBoxLayout(self.form)
        title=QtWidgets.QLabel(); layout.addWidget(title); title.hide()
        note=QtWidgets.QLabel(_fftr(('Arrastra los manejadores de dirección. Los puntos de paso permanecen fijos; la longitud del manejador es solo visual.' if self.interpolated else 'Arrastra los polos adyacentes a los extremos. Los extremos no se mueven. La longitud del manejador es la distancia real entre polos.')+' Verde: inicio. Violeta: final. Aceptar aplica; Cancelar descarta.')); note.setWordWrap(True); layout.addWidget(note)
        self.form.setToolTip(_fftr((self.form.toolTip()+"\n\n"+note.text()).strip()));note.hide()
        if len(self.points)==3 and not self.interpolated:
            note=QtWidgets.QLabel(_fftr('Tres polos: ambos extremos comparten el polo central. Los dos manejadores se mueven juntos.')); note.setWordWrap(True); layout.addWidget(note)
        self.visible=QtWidgets.QCheckBox(_fftr('Mostrar manejadores de tangencia')); self.visible.setChecked(True); layout.addWidget(self.visible)
        self.number_check=QtWidgets.QCheckBox(_fftr('Mostrar numeración de vértices')); layout.addWidget(self.number_check); self.number_check.toggled.connect(self.redraw)
        f=QtWidgets.QFormLayout(); self.endpoint=QtWidgets.QComboBox(); self.endpoint.addItems(_fflist(['Inicial','Final'])); f.addRow(_fftr('Extremo (si coinciden)'),self.endpoint)
        self.constraint=QtWidgets.QComboBox(); self.constraint.addItems(_fflist(['Plano de pantalla','Eje X global','Eje Y global','Eje Z global'])); f.addRow(_fftr('Arrastre restringido'),self.constraint); layout.addLayout(f)
        self.details=QtWidgets.QLabel(); self.details.setWordWrap(True); layout.addWidget(self.details)
        reset=QtWidgets.QPushButton(_fftr('Restablecer tangencias')); reset.clicked.connect(self.reset); layout.addWidget(reset)
        self.status=QtWidgets.QLabel(''); self.status.setWordWrap(True); layout.addWidget(self.status)
        self.visible.toggled.connect(self.visibility_changed); self.endpoint.currentIndexChanged.connect(self.redraw); self.constraint.currentIndexChanged.connect(self.constraint_changed)
        self.refresh_details()

    def make_edge(self,points,values):
        if self.interpolated: return interp_edge([vec(p) for p in points],*values)
        return pole_edge([vec(p) for p in points],self.degree)[0]

    def data(self):
        if not self.interpolated: return endpoint_data(self.points)
        result=[]
        for i,u in enumerate((self.edge.FirstParameter,self.edge.LastParameter)):
            tangent=self.edge.tangentAt(u)
            result.append((unit(tup(tangent)),self.lengths[i]))
        return result

    def handles(self):
        return [tangent_handle(self.points[0 if i==0 else -1],u,L,bool(i)) for i,(u,L) in enumerate(self.data())]

    def refresh_details(self):
        self.details.setText(_fftr('\n'.join(f'{name}: ({u[0]:.4f}, {u[1]:.4f}, {u[2]:.4f}) · {L:.4f} mm' for name,(u,L) in zip(('Inicial','Final'),self.data()))))

    def activate(self):
        self.overlay=coin.SoSeparator(); self.root.addChild(self.overlay)
        for event,cb in ((coin.SoMouseButtonEvent,self.mouse),(coin.SoLocation2Event,self.motion)):
            kind=event.getClassTypeId(); self.callbacks.append((kind,self.view.addEventCallbackPivy(kind,cb)))
        from freeform_tools_drag_guard import install
        install(self)
        self.redraw()

    def visibility_changed(self,*args):
        self.drag=None; self.redraw()

    def constraint_changed(self,*args):
        self.drag=None

    def redraw(self,*args):
        if self.closed or self.overlay is None: return
        self.overlay.removeAllChildren()
        pick=coin.SoPickStyle(); pick.style.setValue(coin.SoPickStyle.UNPICKABLE); self.overlay.addChild(pick)
        lighting=coin.SoLightModel(); lighting.model.setValue(coin.SoLightModel.BASE_COLOR); self.overlay.addChild(lighting)
        self.line(self.overlay,self.edge.discretize(Number=100),(.25,.8,1.),3)
        if not self.interpolated: self.line(self.overlay,[vec(p) for p in self.points],(1.,.78,.13),2)
        if self.visible.isChecked():
            for i,p in enumerate(self.handles()):
                a=self.points[0 if i==0 else -1]; c=COLORS[i]
                self.line(self.overlay,[vec(a),vec(p)],c,3)
                # Approximately screen-sized handle, independent of tangent length.
                size=max(.01,self.edge.Length*.015)
                try:
                    q=self.view.getPointOnScreen(vec(p)); pixel_size=(self.view.getPoint(q[0]+10,q[1])-self.view.getPoint(q[0],q[1])).Length
                    if math.isfinite(pixel_size) and pixel_size>1e-8: size=pixel_size
                except Exception: pass
                cube(self,self.overlay,vec(p),size,c)
                self.sphere(self.overlay,vec(a),size*.4,(1.,.78,.13))
        if self.number_check.isChecked():
            from freeform_tools_vertex_labels import draw_labels
            draw_labels(self.overlay,[vec(p) for p in self.points])

    def mouse(self,cb):
        if self.closed or not self.visible.isChecked(): return
        try:
            e=cb.getEvent()
            if e.getButton()!=coin.SoMouseButtonEvent.BUTTON1: return
            if e.getState()==coin.SoButtonEvent.UP:
                if self.drag is not None: self.drag=None; cb.setHandled(); self.status.setText(_fftr('Arrastra otro manejador o pulsa Aceptar.'))
                return
            if e.getState()!=coin.SoButtonEvent.DOWN: return
            p=e.getPosition().getValue(); handles=self.handles()
            hits=[(math.dist(p,self.view.getPointOnScreen(vec(q))),i) for i,q in enumerate(handles)]
            hits=[(d,i) for d,i in hits if d<=14]
            if not hits: return
            minimum=min(d for d,i in hits); preferred=self.endpoint.currentIndex()
            i=preferred if any(j==preferred and d<=minimum+3 for d,j in hits) else min(hits)[1]
            handle=handles[i]; a,b=ray(self,p); mode=self.constraint.currentIndex()
            axis=AXES[mode-1] if mode else unit(sub(b,a))
            initial=axis_parameter(handle,axis,a,b) if mode else plane_intersection(a,b,handle,axis)
            if initial is None: self.status.setText(_fftr('Eje casi paralelo a la vista. Cambia la vista o la restricción.')); return
            self.endpoint.setCurrentIndex(i); self.drag=(i,handle,mode,axis,initial); cb.setHandled()
            self.status.setText(_fftr('Arrastrando tangente '+('inicial' if i==0 else 'final')))
        except Exception as e: self.drag=None; self.status.setText(_fftr(str(e))); report(e)

    def motion(self,cb):
        if self.closed or self.drag is None: return
        cb.setHandled()
        try:
            i,handle,mode,axis,initial=self.drag; a,b=ray(self,cb.getEvent().getPosition().getValue())
            current=axis_parameter(handle,axis,a,b) if mode else plane_intersection(a,b,handle,axis)
            if current is None: return
            p=add(handle,mul(axis,current-initial) if mode else sub(current,initial))
            anchor=self.points[0 if i==0 else -1]; direction,length=handle_setting(anchor,p,bool(i))
            if self.interpolated:
                values=list(self.values); values[i]=MODES[2]; values[2+i]=direction; values=tuple(values)
                edge=self.make_edge(self.points,values); self.values=values; self.lengths[i]=length
            else:
                points=adjust_poles(self.points,(direction,length) if i==0 else None,(direction,length) if i==1 else None)
                validate_rounds(self.edit.obj,points); validate_interpolated(self.edit.obj,[vec(q) for q in points])
                edge=self.make_edge(points,None); self.points=points
            self.edge=edge; self.refresh_details(); self.redraw()
            self.status.setText(_fftr('Vista previa válida. Aceptar aplica el cambio.'))
        except Exception as e: self.status.setText(_fftr(str(e)))

    def reset(self,*args):
        self.drag=None; self.points=self.original[:]; self.values=self.initial_settings; self.lengths=self.initial_lengths[:]
        self.edge=self.make_edge(self.points,self.values); self.refresh_details(); self.redraw(); self.status.setText(_fftr('Tangencias restablecidas.'))

    def accept(self):
        try:
            if App.ActiveDocument!=self.doc or self.doc.getObject(self.obj.Name)!=self.obj or self.obj.ControlPolygon!=self.edit.obj:
                raise ValueError('El objeto original ya no está disponible.')
            wire=self.edit.obj; common.supported_wire(wire)
            if len(wire.Points)!=len(self.edit.local) or any((a-b).Length>1e-7 for a,b in zip(wire.Points,self.edit.local)) or any((wire.Placement.multVec(p)-q).Length>1e-7 for p,q in zip(self.edit.local,self.edit.world)):
                raise ValueError('La polilínea original ha cambiado. Cancela y vuelve a seleccionar.')
            if self.interpolated:
                if settings(self.obj)!=self.initial_settings: raise ValueError('Las tangencias originales han cambiado.')
                if self.values!=self.initial_settings:
                    self.make_edge(self.points,self.values)
                    self.doc.openTransaction('FreeForm Tools 3D: tangencias gráficas')
                    try:
                        sm,em,s,e=self.values; self.obj.StartMode=sm; self.obj.EndMode=em; self.obj.StartVector=vec(s); self.obj.EndVector=vec(e)
                        self.doc.recompute()
                        if self.obj.Shape.isNull() or not self.obj.Shape.isValid(): raise ValueError('La curva resultante no es válida.')
                        self.doc.commitTransaction()
                    except Exception:
                        self.doc.abortTransaction(); self.doc.recompute(); raise
            else:
                if int(self.obj.Degree)!=self.degree: raise ValueError('El grado de la curva ha cambiado.')
                if self.points!=self.original: self.edit.commit(self.points,'FreeForm Tools 3D: tangencias gráficas por polos')
        except Exception as e: message(e); return False
        self.cleanup(); Gui.Control.closeDialog(); reveal(self.obj); return True

    def reject(self):
        self.cleanup(); Gui.Control.closeDialog(); return True

    def cleanup(self):
        if self.closed: return
        self.closed=True; self.drag=None
        from freeform_tools_drag_guard import uninstall
        uninstall(self)
        for kind,token in self.callbacks:
            try: self.view.removeEventCallbackPivy(kind,token)
            except Exception: pass
        self.callbacks=[]
        if self.overlay is not None:
            try: self.root.removeChild(self.overlay)
            except Exception: pass
            self.overlay=None
        if common.SESSION is self: common.SESSION=None

class TangentGizmoCommand:
    def GetResources(self): return {'Accel':'J, C','Pixmap':os.path.join(common.ICONS,'tangent_gizmo.svg'),'MenuText':_fftr('Manejadores gráficos de tangencia'),'ToolTip':_fftr('Muestra u oculta y edita los manejadores de tangencia de una B-spline.')}
    def IsActive(self): return App.ActiveDocument is not None and (common.SESSION is None or isinstance(common.SESSION,TangentPanel))
    def Activated(self):
        if isinstance(common.SESSION,TangentPanel):
            panel=common.SESSION; panel.visible.setChecked(not panel.visible.isChecked()); return
        panel=None
        try:
            ready(); obj=common.selected_one().Object
            if not is_spline(obj):
                curves=linked_splines(obj)
                if len(curves)!=1: raise ValueError('Selecciona una B-spline de FreeForm Tools 3D o su polígono de control.')
                obj=curves[0]
            panel=TangentPanel(obj); common.SESSION=panel
            from freeform_tools_ui_help import compact_panel;compact_panel(panel);Gui.Control.showDialog(panel); panel.activate(); Gui.Selection.clearSelection()
        except Exception as e:
            if panel is not None:
                panel.cleanup()
                try: Gui.Control.closeDialog()
                except Exception: pass
            message(e); report(e)

Gui.addCommand('FFT3D_TangentGizmo',TangentGizmoCommand())
