"""One-object brush/box selector, returning standard FreeCAD subelements."""
from freeform_tools_i18n import text as _fftr, texts as _fflist, add_choices as _ffchoices, choice as _ffchoice
import os, math
import FreeCAD as App
import FreeCADGui as Gui
from pivy import coin
import freeform_tools_commands as common
from freeform_tools_commands import QtWidgets, MovePanel, message, report
from freeform_tools_profile_object import root_coordinates
from freeform_tools_paint_math import (segment_distance, in_box, update_selection, pick_matches,
    bounds, overlap, rect_segment, lerp, clip_polygon, polygon_probes, triangle_brush_probes,
    closest_parameter, segment_intersection)
from freeform_tools_paint_input import install as install_input, uninstall as uninstall_input

KINDS=('Vertex','Edge','Face')

class PaintPanel:
    line=MovePanel.line; color=MovePanel.color
    def __init__(self,obj,original):
        root_coordinates(obj); self.obj=obj; self.doc=obj.Document; self.shape=obj.Shape  # Read-only reference: isEqual compares OCC TShape identity, not a deep copy.
        if self.shape.isNull(): raise ValueError('Selecciona un objeto con geometría Part.')
        if len(self.shape.Vertexes)>500 or len(self.shape.Faces)>500 or len(self.shape.Edges)>1500: raise ValueError('Límite del selector: 500 vértices, 500 caras y 1500 aristas.')
        self.original=tuple(original); self.view=Gui.activeDocument().activeView(); self.root=self.view.getSceneGraph(); self.overlay=None; self.cursor_overlay=None; self.hover=None; self.callbacks=[]; self.closed=False; self.drag=None; self.selected=set(); self.projected={}; self.samples={}; self.face_mesh={}; self.face_projection={}; self._projection_key=None; self._replace_pending=False
        self.form=QtWidgets.QWidget(); self.form.setWindowTitle(_fftr('Selección por arrastre 3D')); layout=QtWidgets.QVBoxLayout(self.form)
        note=QtWidgets.QLabel(_fftr('Selecciona sobre '+obj.Label+' manteniendo pulsado el botón izquierdo. Suelta para detener el pincel o aplicar el marco. Puedes encadenar tantos gestos como quieras. Aceptar deja la selección de FreeCAD lista para cualquier herramienta.'));note.setWordWrap(True);layout.addWidget(note)
        self.form.setToolTip(_fftr((self.form.toolTip()+"\n\n"+note.text()).strip()));note.hide()
        row=QtWidgets.QFormLayout();layout.addLayout(row)
        self.kind=QtWidgets.QComboBox();self.kind.addItems([_fftr(label)+' (⇧'+key+')' for label,key in zip(('Solo vértices','Solo aristas','Solo caras'),('V','E','F'))]);self.kind.setToolTip(_fftr('Atajos con el visor activo: Shift+V, Shift+E, Shift+F. Cambiar de tipo vacía la selección anterior.'));row.addRow(_fftr('Elementos'),self.kind)
        self.method=QtWidgets.QComboBox();self.method.addItems(_fflist(['Pincel (mantener pulsado)','Marco rectangular']));self.method.setCurrentIndex(1);row.addRow(_fftr('Método'),self.method)
        self.operation=QtWidgets.QComboBox();self.operation.addItems(_fflist(['Añadir a selección','Quitar de selección','Reemplazar si hay aciertos']));row.addRow(_fftr('Operación'),self.operation)
        self.box_rule=QtWidgets.QComboBox();self.box_rule.addItems(_fflist(['Intersectar (parcial)','Contener completamente']));row.addRow(_fftr('Criterio del marco'),self.box_rule)
        self.radius=QtWidgets.QSpinBox();self.radius.setRange(3,60);self.radius.setValue(14);self.radius.setSuffix(' px');row.addRow(_fftr('Radio del pincel'),self.radius)
        self.through=QtWidgets.QCheckBox(_fftr('Atravesar el sólido (incluye elementos ocultos)'));self.through.setChecked(True);layout.addWidget(self.through)
        note=QtWidgets.QLabel(_fftr('Marco parcial: basta con tocar el interior de una cara; no necesita su centro. Marco completo: engloba el elemento. Pincel: solo selecciona al mantener pulsado. Rueda: radio; Ctrl + rueda: zoom. Clic derecho cancela el gesto, no la selección. Sin atravesar, se comprueba la visibilidad. Vaciar selección borra los elementos elegidos.'));note.setWordWrap(True);layout.addWidget(note)
        self.form.setToolTip(_fftr((self.form.toolTip()+"\n\n"+note.text()).strip()));note.hide()
        self.clear=QtWidgets.QPushButton(_fftr('Vaciar selección'));layout.addWidget(self.clear);self.clear.clicked.connect(self.clear_selection)
        self.status=QtWidgets.QLabel();self.status.setWordWrap(True);layout.addWidget(self.status)
        initial='Vertex'; self.kind.setCurrentIndex(KINDS.index(initial)); self.selected={n for n in self.original if n.startswith(initial)}
        self.kind.currentIndexChanged.connect(self.change_kind); self.method.currentIndexChanged.connect(self.change_method); self.through.toggled.connect(lambda *_: self.redraw()); self.radius.valueChanged.connect(lambda *_: self.redraw_cursor()); self.change_method(); self.status_update()
    def getStandardButtons(self):
        b=QtWidgets.QDialogButtonBox.Ok|QtWidgets.QDialogButtonBox.Cancel;return int(getattr(b,'value',b))
    def activate(self):
        self.overlay=coin.SoSeparator(); self.root.addChild(self.overlay)
        self.cursor_overlay=coin.SoSeparator(); self.root.addChild(self.cursor_overlay)
        Gui.Selection.clearSelection(); self.sync(set(),self.selected)
        for event,cb in ((coin.SoMouseButtonEvent,self.mouse),(coin.SoLocation2Event,self.motion)):
            kind=event.getClassTypeId();self.callbacks.append((kind,self.view.addEventCallbackPivy(kind,cb)))
        install_input(self)
        from freeform_tools_panel_keys import install as install_keys
        install_keys(self,'selection')
        self.redraw()
    def status_update(self): self.status.setText(_fftr('%d elementos seleccionados. Mantén pulsado el botón izquierdo; suelta para finalizar el gesto. Aceptar conserva la selección.'%len(self.selected)))
    def ensure_unchanged(self):
        # The object property supplies a shallow TopoShape wrapper. Do not compare
        # against a geometric copy, which has a different TShape even at rest.
        if App.ActiveDocument!=self.doc or self.doc.getObject(self.obj.Name)!=self.obj or not self.obj.Shape.isEqual(self.shape):
            raise ValueError('El objeto cambió. Cancela y abre de nuevo el selector.')
    def sync(self,old,new):
        # GUI selection is not the authoritative state: a native navigation
        # event can clear it. Reconcile this object's subelements explicitly.
        try:
            records=Gui.Selection.getSelectionEx()
            old={n for r in records if r.Object==self.obj for n in r.SubElementNames}
            if any(r.Object==self.obj and not r.SubElementNames for r in records):
                Gui.Selection.removeSelection(self.doc.Name,self.obj.Name)
                old=set()
        except Exception:pass
        for n in sorted(old-new): Gui.Selection.removeSelection(self.doc.Name,self.obj.Name,n)
        for n in sorted(new-old): Gui.Selection.addSelection(self.doc.Name,self.obj.Name,n)
    def set_selection(self,new):
        new=set(new)
        changed=new!=self.selected
        self.sync(self.selected,new)
        self.selected=new
        if changed:self.status_update();self.redraw()
        else:self.redraw_cursor()
    def clear_selection(self,*args):
        guard=getattr(self,'_paint_input',None)
        if guard is not None:guard.cancel()
        else:self.cancel_drag()
        self.set_selection(set());self.status_update()
    def change_kind(self,*args): self.clear_selection();self.redraw()
    def change_method(self,*args):
        guard=getattr(self,"_paint_input",None)
        if guard is not None:guard.cancel()
        else:self.cancel_drag()
        self.box_rule.setEnabled(self.method.currentIndex()==1);self.radius.setEnabled(self.method.currentIndex()==0)
    def cancel_drag(self): self.drag=None;self.hover=None;self._replace_pending=False;self.redraw_cursor()
    def restore_native_selection(self):
        self.sync(self.selected,self.selected)
    def current(self): return KINDS[self.kind.currentIndex()]
    def refresh_projection(self):
        k=self.current()
        try:key=(k,self.view.getCamera(),tuple(self.view.getSize()))
        except Exception:key=None
        if key is not None and key==self._projection_key:return
        self._projection_key=None
        self.samples={}; self.projected={}; self.face_projection={}
        if k=='Vertex': items=[[v.Point] for v in self.shape.Vertexes]
        elif k=='Edge': items=[list(e.discretize(Number=33)) for e in self.shape.Edges]
        else:
            # Tessellation is a read-only screen hit-test proxy, never CAD output.
            # Cache 3-D meshes for the life of this unchanged object, project
            # anew at each gesture to follow camera rotation/zoom.
            if not self.face_mesh:
                for i,f in enumerate(self.shape.Faces,1):
                    local=max(float(f.BoundBox.DiagonalLength),1e-7)
                    points,triangles=f.tessellate(max(local*.002,1e-7))
                    if not points or not triangles:continue
                    self.face_mesh['Face%d'%i]=(list(points),list(triangles))
            for name,(points,triangles) in self.face_mesh.items():
                coords=[tuple(self.view.getPointOnScreen(p)) for p in points]
                records=[]
                for ids in triangles:
                    tri=tuple(coords[i] for i in ids)
                    records.append((bounds(tri),tri))
                self.face_projection[name]=(bounds(coords),records)
            self._projection_key=key
            return
        for i,points in enumerate(items,1):
            name=k+str(i);self.samples[name]=points;self.projected[name]=[tuple(self.view.getPointOnScreen(p)) for p in points]
        self._projection_key=key
    def visible(self,name,p,xy):
        if self.through.isChecked(): return True
        # Ray-pick near the projected sample; compare 3-D depth as well as object.
        try: tol=max(1e-6,(self.view.getPoint(int(xy[0])+4,int(xy[1]))-self.view.getPoint(int(xy[0]),int(xy[1]))).Length)
        except Exception: tol=max(1e-6,self.shape.BoundBox.DiagonalLength*.002)
        for dx,dy in ((0,0),(-1,0),(1,0),(0,-1),(0,1)):
            info=self.view.getObjectInfo((round(xy[0])+dx,round(xy[1])+dy))
            if not info or info.get('Document')!=self.doc.Name or info.get('Object')!=self.obj.Name: continue
            if info.get('Component')==name: return True
            if all(k in info for k in ('x','y','z')) and (p-App.Vector(info['x'],info['y'],info['z'])).Length<=tol: return True
        return False
    def face_visible(self,name,probes):
        if self.through.isChecked():return bool(probes)
        seen=set()
        for p in probes:
            xy=(round(p[0]),round(p[1]))
            if xy in seen:continue
            seen.add(xy)
            cache=getattr(self,'_face_pick_cache',None)
            if cache is not None and xy in cache:picked=cache[xy]
            else:
                try:info=self.view.getObjectInfo(xy,0.5)
                except TypeError:info=self.view.getObjectInfo(xy)
                picked=pick_matches(info,self.doc.Name,self.obj.Name,'Face')
                if cache is not None:cache[xy]=picked
            if picked==name:return True
        return False
    def face_hits(self,a,b,radius=None,complete=False):
        self._face_pick_cache={}
        hits=set();rect=bounds((a,b));r=radius or 0.
        region=(rect[0]-r,rect[1]-r,rect[2]+r,rect[3]+r)
        for name,(bb,records) in self.face_projection.items():
            if not overlap(bb,region):continue
            if complete and not (in_box(bb[:2],a,b) and in_box(bb[2:],a,b)):continue
            if self.operation.currentIndex()==0 and name in self.selected:continue
            for tb,tri in records:
                if not overlap(tb,region):continue
                probes=(polygon_probes(clip_polygon(tri,region)) if radius is None
                        else triangle_brush_probes(tri,a,b,radius))
                if self.face_visible(name,probes):hits.add(name);break
        return hits
    def brush(self,a,b):
        hits=set();r=self.radius.value();kind=self.current()
        if kind=='Face':return self.face_hits(a,b,r)
        for name,coords in self.projected.items():
            if self.operation.currentIndex()==0 and name in self.selected:continue
            for p,xy in zip(self.samples[name],coords):
                if segment_distance(xy,a,b)<=r and self.visible(name,p,xy): hits.add(name);break
            if kind=='Edge' and name not in hits:
                # Test between projected samples too (e.g. a long straight edge).
                rect=bounds((a,b));region=(rect[0]-r,rect[1]-r,rect[2]+r,rect[3]+r)
                points=self.samples[name]
                for i,(x,y) in enumerate(zip(coords,coords[1:])):
                    interval=rect_segment(x,y,region)
                    if interval is None:continue
                    ts=[interval[0],sum(interval)*.5,interval[1],closest_parameter(a,x,y),closest_parameter(b,x,y)]
                    hit=segment_intersection(a,b,x,y)
                    if hit is not None:ts.append(closest_parameter(hit,x,y))
                    for t in ts:
                        xy=lerp(x,y,t)
                        if segment_distance(xy,a,b)<=r and self.visible(name,points[i]+(points[i+1]-points[i])*t,xy):hits.add(name);break
                    if name in hits:break
        return hits
    def box(self,a,b):
        # A click in box mode is a small partial box, not an instruction to
        # clear the previous selection. Avoid a degenerate zero-area face box.
        complete=self.box_rule.currentIndex()==1
        if a==b:
            if complete:return set()
            a,b=(a[0]-2,a[1]-2),(b[0]+2,b[1]+2)
        kind=self.current();hits=set();rect=bounds((a,b))
        if kind=='Face':return self.face_hits(a,b,complete=complete)
        for name,coords in self.projected.items():
            if complete and not all(in_box(xy,a,b) for xy in coords):continue
            for p,xy in zip(self.samples[name],coords):
                if in_box(xy,a,b) and self.visible(name,p,xy):hits.add(name);break
            if kind=='Edge' and name not in hits:
                points=self.samples[name]
                for i,(x,y) in enumerate(zip(coords,coords[1:])):
                    interval=rect_segment(x,y,rect)
                    if interval is None:continue
                    for t in (sum(interval)*.5,interval[0],interval[1]):
                        xy=lerp(x,y,t);p=points[i]+(points[i+1]-points[i])*t
                        if self.visible(name,p,xy):hits.add(name);break
                    if name in hits:break
        return hits
    def apply_hits(self,hits):
        if hits and self._replace_pending:
            self._replace_pending=False;self.set_selection(hits)
        else:self.set_selection(update_selection(self.selected,hits,self.operation.currentIndex()==1))
    def begin_gesture(self,p):
        self.ensure_unchanged();self.hover=p;self.refresh_projection();self.drag=(p,p)
        self._replace_pending=self.operation.currentIndex()==2
        if self.method.currentIndex()==0:self.apply_hits(self.brush(p,p))
        else:self.redraw_cursor()
    def end_gesture(self,p):
        if self.drag is None:return
        a,b=self.drag;self.drag=None;self.hover=p
        try:
            self.ensure_unchanged()
            if self.method.currentIndex()==1:self.apply_hits(self.box(a,p))
            elif b!=p:self.apply_hits(self.brush(b,p))
        finally:self._replace_pending=False;self.redraw_cursor()
    def move_pointer(self,p):
        self.hover=p
        if self.drag is None:
            if self.method.currentIndex()==0:self.redraw_cursor()
            return
        a,b=self.drag
        if b==p:return
        self.drag=(a,p)
        if self.method.currentIndex()==0:self.apply_hits(self.brush(b,p))
        else:self.redraw_cursor()
    def mouse(self,cb):
        # Coin is a fallback route into the SAME gesture controller as Qt.
        if self.closed:return
        guard=getattr(self,'_paint_input',None)
        try:
            event=cb.getEvent();button=event.getButton()
            if button==coin.SoMouseButtonEvent.BUTTON3:
                cb.setHandled()
                if event.getState()==coin.SoButtonEvent.DOWN:
                    if guard is not None:guard.cancel()
                    else:self.cancel_drag()
                    self.restore_native_selection()
                return
            if button!=coin.SoMouseButtonEvent.BUTTON1:return
            p=tuple(event.getPosition().getValue());cb.setHandled()
            if event.getState()==coin.SoButtonEvent.DOWN:
                if guard is not None:guard.coin_button(True,p)
                else:self.begin_gesture(p)
            elif event.getState()==coin.SoButtonEvent.UP:
                if guard is not None:guard.coin_button(False,p)
                else:self.end_gesture(p)
        except Exception as exc:
            if guard is not None:guard.fail(exc)
            else:self.cancel_drag();report(exc);self.status.setText(_fftr(str(exc)))
    def motion(self,cb):
        if self.closed:return
        guard=getattr(self,'_paint_input',None)
        try:
            p=tuple(cb.getEvent().getPosition().getValue())
            if guard is not None:
                if guard.coin_motion(p):cb.setHandled()
            else:
                if self.drag is not None:cb.setHandled()
                self.move_pointer(p)
        except Exception as exc:
            if guard is not None:guard.fail(exc)
            else:self.cancel_drag();report(exc);self.status.setText(_fftr(str(exc)))
    def redraw(self):
        if self.closed or self.overlay is None:return
        try:
            self.overlay.removeAllChildren();pick=coin.SoPickStyle();pick.style.setValue(coin.SoPickStyle.UNPICKABLE);self.overlay.addChild(pick)
            light=coin.SoLightModel();light.model.setValue(coin.SoLightModel.BASE_COLOR);self.overlay.addChild(light)
            if self.current()=='Vertex':
                group=coin.SoAnnotation() if self.through.isChecked() else coin.SoSeparator(); self.overlay.addChild(group)
                for chosen in (False,True):
                    points=[v.Point for i,v in enumerate(self.shape.Vertexes,1) if ('Vertex%d'%i in self.selected)==chosen]
                    if not points:continue
                    sep=coin.SoSeparator();group.addChild(sep);self.color(sep,(1.,.8,.2) if chosen else (.3,.9,1.))
                    style=coin.SoDrawStyle();style.pointSize.setValue(7. if chosen else 4.);sep.addChild(style)
                    coords=coin.SoCoordinate3();coords.point.setValues(0,len(points),[(p.x,p.y,p.z) for p in points]);sep.addChild(coords);dots=coin.SoPointSet();dots.numPoints.setValue(len(points));sep.addChild(dots)
        except Exception as exc:report(exc)
        self.redraw_cursor()
    def redraw_cursor(self):
        # Separate scene branch: a cursor failure cannot suppress vertex dots,
        # and pointer motion need not reconstruct hundreds of vertex markers.
        if self.closed or self.cursor_overlay is None:return
        try:
            self.cursor_overlay.removeAllChildren()
            if self.method.currentIndex()==1:
                if self.drag is None:return
                a,b=self.drag;outline=(a,(b[0],a[1]),b,(a[0],b[1]),a)
            else:
                if self.hover is None:return
                b=self.hover;r=self.radius.value()
                outline=[(b[0]+r*math.cos(2*math.pi*i/40),b[1]+r*math.sin(2*math.pi*i/40)) for i in range(41)]
            pick=coin.SoPickStyle();pick.style.setValue(coin.SoPickStyle.UNPICKABLE);self.cursor_overlay.addChild(pick)
            light=coin.SoLightModel();light.model.setValue(coin.SoLightModel.BASE_COLOR);self.cursor_overlay.addChild(light)
            group=coin.SoAnnotation();self.cursor_overlay.addChild(group)
            self.line(group,[self.view.getPoint(round(x),round(y)) for x,y in outline],(1.,.8,.2) if self.drag is not None else (.3,.9,1.),2)
        except Exception as exc:report(exc)
        finally:
            try:self.view.redraw()
            except Exception:pass
    def cleanup(self):
        self.closed=True
        from freeform_tools_panel_keys import uninstall as uninstall_keys
        uninstall_keys(self)
        uninstall_input(self)
        for k,t in self.callbacks:
            try:self.view.removeEventCallbackPivy(k,t)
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
    def accept(self):
        if not self.selected:message('Selecciona al menos un elemento.');return False
        try:self.ensure_unchanged()
        except Exception as exc:message(exc);return False
        names=sorted(self.selected);self.cleanup();Gui.Control.closeDialog();Gui.Selection.clearSelection()
        for n in names:Gui.Selection.addSelection(self.doc.Name,self.obj.Name,n)
        return True
    def reject(self):
        self.cleanup();Gui.Control.closeDialog();Gui.Selection.clearSelection()
        if App.ActiveDocument==self.doc:
            if self.original:
                for n in self.original:Gui.Selection.addSelection(self.doc.Name,self.obj.Name,n)
            else:Gui.Selection.addSelection(self.doc.Name,self.obj.Name)
        return True

class PaintCommand:
    def GetResources(self):return {'Accel':'J, B','Pixmap':os.path.join(common.ICONS,'paint_select.svg'),'MenuText':_fftr('Selección por arrastre 3D'),'ToolTip':_fftr('Selecciona vértices, aristas o caras con pincel o marco rectangular.')}
    def IsActive(self):return App.ActiveDocument is not None and common.SESSION is None
    def Activated(self):
        panel=None
        try:
            if hasattr(Gui.Control,'activeDialog') and Gui.Control.activeDialog():raise ValueError('Cierra primero el panel de tareas activo.')
            sels=Gui.Selection.getSelectionEx()
            if not sels or any(s.Object!=sels[0].Object for s in sels) or not hasattr(sels[0].Object,'Shape'):raise ValueError('Selecciona primero un solo objeto en el árbol o en la vista 3D.')
            panel=PaintPanel(sels[0].Object,[n for s in sels for n in s.SubElementNames]);common.SESSION=panel;from freeform_tools_ui_help import compact_panel;compact_panel(panel);Gui.Control.showDialog(panel);panel.activate()
        except Exception as exc:
            if panel is not None:
                panel.cleanup()
                try:Gui.Control.closeDialog()
                except Exception:pass
            message(exc);report(exc)
Gui.addCommand('FFT3D_PaintSelect',PaintCommand())
