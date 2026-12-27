"""CAD Bend panel, total and protected-end modes."""
import math,os
import numpy as np
import FreeCAD as App
import FreeCADGui as Gui
from pivy import coin
import freeform_tools_commands as common
from freeform_tools_commands import MovePanel,QtWidgets,vec,tup,message,report
from freeform_tools_i18n import text as tr,texts as trs
from freeform_tools_curved_object import checked_shape
from freeform_tools_global_twist_core import frame
from freeform_tools_bend_core import BendField,transverse_axes,minimum_jacobian,build_bend,preview_refine
from freeform_tools_bend_region import ProtectedBendField,build_protected_bend,preview_region
from freeform_tools_axial_controls import AxialControls
from freeform_tools_bend_free import FreePlaneField,build_free_bend,preview_free
from freeform_tools_bend_planes import FreePlaneControls
from freeform_tools_gizmo_math import radial,signed_increment
from freeform_tools_drag_guard import install,uninstall
from freeform_tools_inset_object import save_result


class BendSections(AxialControls):
    """Reuse the established axial manipulators without altering other panels."""
    def changed(self,i,value):
        if self.mm and self.length<=0:return
        p=value*100./self.length if self.mm else value
        low,high=self.limits
        gap=max(.00001,100.*2e-5/max(self.length,1e-8))
        if i==0:high=min(high,self.percent[1]-gap)
        else:low=max(low,self.percent[0]+gap)
        if high>=low:self.percent[i]=max(low,min(high,p))
        self.sync();self.panel.changed()

    def mouse(self,cb):
        if self.panel.drag is not None:return
        super().mouse(cb)


class BendPanel:
    line=MovePanel.line
    color=MovePanel.color
    sphere=MovePanel.sphere

    mesh_input=False
    title='Flexión CAD (Bend)'
    check_label='Calcular y validar CAD'
    provisional='Vista provisional. Validación CAD pendiente.'
    preview_limit=45000

    def init_source(self,obj):
        self.source=checked_shape(obj,organic=True);self.signature=self.source.exportBrepToString()
        self.frames=[frame(self.source,a) for a in np.eye(3)]
        self.diag=self.source.BoundBox.DiagonalLength
        b=self.source.BoundBox
        self.bounds=((b.XMin,b.XMax),(b.YMin,b.YMax),(b.ZMin,b.ZMax))
        from freeform_tools_general_edit_object import CAD
        cad=CAD()
        self.samples=[cad.edge_samples(e,np.linspace(0,1,65)) for e in self.source.Edges]
        self.tri=None
        try:
            p,f=self.source.copy().tessellate(max(.01,self.diag*.008))
            if len(f)<=self.preview_limit:self.tri=(np.asarray([tup(v) for v in p]),np.asarray(f,np.int64))
        except Exception:pass

    def __init__(self,obj):
        self.obj=obj;self.doc=obj.Document
        self.view=Gui.activeDocument().activeView();self.root=self.view.getSceneGraph()
        self.closed=False;self.overlay=None;self.cache=None;self.drag=None;self.callbacks=[]
        self.hidden=False;self.saved=False;self.initial_visibility=bool(obj.ViewObject.Visibility)
        self.preview_cache={};self.handles=[];self.region_preview=None
        self.init_source(obj)
        self.form=QtWidgets.QWidget();self.form.setWindowTitle(tr(self.title))
        layout=QtWidgets.QVBoxLayout(self.form);row=QtWidgets.QFormLayout();layout.addLayout(row)
        self.mode=QtWidgets.QComboBox();self.mode.addItems(trs(['Flexión total','Flexión con extremos protegidos']));row.addRow(tr('Modalidad'),self.mode)
        self.axis=QtWidgets.QComboBox();self.axis.addItems(trs(['X global','Y global','Z global']));self.axis.setCurrentIndex(2)
        row.addRow(tr('Eje longitudinal'),self.axis)
        self.azimuth=MovePanel.spin(-180,180,0,' °',2,5)
        row.addRow(tr('Dirección de flexión (azimut)'),self.azimuth)
        self.angle=MovePanel.spin(-360,360,0,' °',6,5);row.addRow(tr('Ángulo de flexión'),self.angle)
        self.radius=MovePanel.spin(0,1e15,0,' mm',6,1);self.radius.setSpecialValueText(tr('Recto (radio infinito)'))
        row.addRow(tr('Radio de flexión'),self.radius)
        self.reverse=QtWidgets.QCheckBox(tr('Invertir extremo fijo'));layout.addWidget(self.reverse)
        self.plane_type=QtWidgets.QComboBox();self.plane_type.addItems(trs(['Planos paralelos','Planos independientes']))
        self.plane_type.hide();layout.addWidget(self.plane_type)
        self.section_group=QtWidgets.QWidget();section_row=QtWidgets.QFormLayout(self.section_group);section_row.setContentsMargins(0,0,0,0)
        self.sections=BendSections(self,section_row,('Inicio del tramo','Final del tramo'),(20.,80.),self.section_frame,self.bounds,(.001,99.999))
        self.section_group.hide();layout.addWidget(self.section_group)
        self.free=FreePlaneControls(self,layout)
        self.plane_type.currentIndexChanged.connect(self.change_mode)
        self.live=QtWidgets.QCheckBox(tr('Vista previa sombreada'));self.live.setChecked(True);layout.addWidget(self.live)
        self.span=QtWidgets.QLabel();self.span.setWordWrap(True);layout.addWidget(self.span)
        reset=QtWidgets.QPushButton(tr('Restablecer flexión'));reset.clicked.connect(lambda:self.angle.setValue(0));layout.addWidget(reset)
        self.status=QtWidgets.QLabel();self.status.setWordWrap(True);layout.addWidget(self.status)
        button=QtWidgets.QPushButton(tr(self.check_label));button.clicked.connect(self.check);layout.addWidget(button)
        self.mode.currentIndexChanged.connect(self.change_mode)
        self.axis.currentIndexChanged.connect(self.change_axis)
        self.azimuth.valueChanged.connect(self.changed);self.angle.valueChanged.connect(self.changed)
        self.radius.valueChanged.connect(self.radius_changed);self.reverse.toggled.connect(self.change_reverse)
        self.live.toggled.connect(self.redraw)
        self.sync()

    def getStandardButtons(self):
        b=QtWidgets.QDialogButtonBox.Ok|QtWidgets.QDialogButtonBox.Cancel
        return int(getattr(b,'value',b))

    def section_frame(self):
        base,a,length=self.frames[self.axis.currentIndex()]
        if self.reverse.isChecked():base,a=base+length*a,-a
        return base,a,length

    def protected_mode(self):
        return self.mode.currentIndex()==1

    def free_mode(self):
        return self.protected_mode() and self.plane_type.currentIndex()==1

    def field(self):
        if self.free_mode():
            (c0,n0),(c1,n1)=self.free.ordered()
            _,u,v=self.free.basis();az=math.radians(self.azimuth.value())
            return FreePlaneField(c0,n0,c1,n1,self.angle.value(),u*math.cos(az)+v*math.sin(az))
        base,a,length=self.section_frame()
        u,v=transverse_axes(self.frames[self.axis.currentIndex()][1])
        az=math.radians(self.azimuth.value());direction=u*math.cos(az)+v*math.sin(az)
        if self.protected_mode():
            lo,hi=self.sections.values()
            return ProtectedBendField(base,a,length,self.angle.value(),direction,lo/100.,hi/100.)
        return BendField(base,a,length,self.angle.value(),direction)

    def change_mode(self,*args):
        self.drag=None;self.cache=None;self.region_preview=None
        self.free.drag=None
        self.update_section_mode()
        self.changed()

    def update_section_mode(self):
        protected=self.protected_mode();free=self.free_mode()
        self.plane_type.setVisible(protected);self.section_group.setVisible(protected and not free)
        self.free.group.setVisible(free);self.axis.setEnabled(not free)
        if free:
            self.free.initialize();self.free.sync()
            if self.overlay is not None:self.free.activate()
        else:self.free.cleanup()
        if protected and not free:
            self.sections.closed=False
            if self.overlay is not None and self.sections.layer is None:self.sections.activate()
        elif self.sections.layer is not None:self.sections.cleanup()

    def sync(self):
        f=self.field();old=self.radius.blockSignals(True)
        try:
            # Infinity is a special display value, not zero physical radius.
            self.radius.setValue(f.radius if f.angle else 0.)
        finally:self.radius.blockSignals(old)
        if self.free_mode():
            self.span.setText(tr('Longitud de referencia entre centros: %.4f mm.'%f.length));self.radius.setToolTip(tr('Radio de referencia (cuerda inicial); no es el radio local de toda la pieza.'))
            return
        u,v=transverse_axes(self.frames[self.axis.currentIndex()][1])
        def name(x):
            i=int(np.argmax(np.abs(x)));return ('+' if x[i]>=0 else '−')+'XYZ'[i]
        label=tr('Longitud del tramo de flexión: %.4f mm.'%f.length) if self.protected_mode() else tr('Longitud axial: %.4f mm.'%f.length)
        self.span.setText(label);self.azimuth.setToolTip(tr('Azimut: 0° hacia %s, 90° hacia %s.'%(name(u),name(v)))+' '+tr('Tirador verde: orienta la flexión.'));self.radius.setToolTip(tr('Radio de la línea neutra; modifica también el ángulo.'))
    
    def change_axis(self,*args):
        self.drag=None;self.sections.reset_drag();self.changed()
    
    def change_reverse(self,*args):
        # Reversing the fixed end should not move the physical cut planes.
        # The controls measure from the fixed end, so mirror their percentages.
        lo,hi=self.sections.values()
        self.sections.percent[:]=[100.-hi,100.-lo]
        self.free.drag=None;self.free.sync();self.change_axis()

    def changed(self,*args):
        self.cache=None
        try:self.sync()
        except ValueError as exc:
            self.redraw();self.status.setText(tr(str(exc)));return
        self.redraw()

    def radius_changed(self,value):
        try:f=self.field()
        except ValueError as exc:
            self.status.setText(tr(str(exc)));return
        angle=math.copysign(math.degrees(f.length/value),f.angle or 1.) if value>0 else 0.
        self.angle.setValue(max(-360.,min(360.,angle)))
        self.sync();self.redraw()
        if abs(angle)>360:self.status.setText(tr('El radio solicitado supera el rango de ±360°. Se muestra el límite angular.'))

    def activate(self):
        self.overlay=coin.SoSeparator();self.root.addChild(self.overlay)
        for event,callback in ((coin.SoMouseButtonEvent,self.mouse),(coin.SoLocation2Event,self.motion)):
            kind=event.getClassTypeId();self.callbacks.append((kind,self.view.addEventCallbackPivy(kind,callback)))
        install(self)
        self.update_section_mode()
        self.redraw()

    def restore(self):
        if self.hidden and not self.saved:
            try:self.obj.ViewObject.Visibility=self.initial_visibility
            except Exception:pass
        self.hidden=False

    def shaded_geometry(self,q,faces,field):
        return q,faces

    def shade(self,f):
        if self.tri is None:return False
        i=self.axis.currentIndex()
        if isinstance(f,FreePlaneField):
            key=('free',tuple(tuple(v) for pose in f.planes() for v in pose))
            if self.region_preview is None or self.region_preview[0]!=key:
                p0,faces0,contours=preview_free(*self.tri,f,limit=self.preview_limit)
                self.region_preview=(key,(p0,faces0),contours)
            data=self.region_preview[1]
        elif isinstance(f,ProtectedBendField):
            key=(i,*f.levels()[1])
            if self.region_preview is None or self.region_preview[0]!=key:
                data=preview_region(*self.tri,f,limit=self.preview_limit)
                from freeform_tools_mesh_ffd import edge_data
                p0,faces0=data;_,edges,inv,_=edge_data(faces0)
                contours=[]
                for level in key[1:]:
                    z=p0[:,i]-level;eps=1e-8*max(1.,self.diag)
                    on=np.all(np.abs(z[edges])<=eps,axis=1)
                    noncoplanar=np.any(np.abs(z[faces0])>eps,axis=1)
                    touch=np.bincount(inv.ravel(),weights=np.repeat(noncoplanar,3),minlength=len(edges))>0
                    contours.append(edges[on&touch])
                self.region_preview=(key,data,contours)
            data=self.region_preview[1]
        else:
            if i not in self.preview_cache:
                self.preview_cache[i]=preview_refine(*self.tri,f.axis,f.length,limit=self.preview_limit)
            data=self.preview_cache[i]
        if data is None:return False
        p,faces=data;q=f(p)
        displayed,display_faces=self.shaded_geometry(q,faces,f)
        group=coin.SoSeparator()
        material=coin.SoMaterial();material.diffuseColor.setValue(.65,.77,.82);group.addChild(material)
        light=coin.SoLightModel();light.model.setValue(coin.SoLightModel.PHONG);group.addChild(light)
        hints=coin.SoShapeHints();hints.vertexOrdering.setValue(coin.SoShapeHints.COUNTERCLOCKWISE);hints.creaseAngle.setValue(.45);group.addChild(hints)
        coords=coin.SoCoordinate3();coords.point.setValues(0,len(displayed),list(map(tuple,displayed.tolist())));group.addChild(coords)
        mesh=coin.SoIndexedFaceSet();ix=np.column_stack((display_faces,np.full(len(display_faces),-1,dtype=np.int64))).ravel().tolist()
        mesh.coordIndex.setValues(0,len(ix),ix);group.addChild(mesh);self.overlay.addChild(group)
        if isinstance(f,(ProtectedBendField,FreePlaneField)):
            contours=self.region_preview[2]
            if isinstance(f,ProtectedBendField) and f.axis[i]<0:contours=list(reversed(contours))
            colors=((.25,.8,1.),(1.,.72,.12))
            for lines,c in zip(contours,colors):
                if not len(lines):continue
                g=coin.SoSeparator();group.addChild(g)
                light=coin.SoLightModel();light.model.setValue(coin.SoLightModel.BASE_COLOR);g.addChild(light)
                self.color(g,c);style=coin.SoDrawStyle();style.lineWidth.setValue(2.5);g.addChild(style)
                if displayed is not q:
                    cut_coords=coin.SoCoordinate3();cut_coords.point.setValues(0,len(q),list(map(tuple,q.tolist())));g.addChild(cut_coords)
                node=coin.SoIndexedLineSet();ids=np.column_stack((lines,np.full(len(lines),-1,dtype=np.int64))).ravel().tolist()
                node.coordIndex.setValues(0,len(ids),ids);g.addChild(node)
        self.obj.ViewObject.Visibility=False;self.hidden=True
        return True

    def redraw(self,*args):
        if self.closed or self.overlay is None:return
        self.overlay.removeAllChildren();self.handles=[]
        pick=coin.SoPickStyle();pick.style.setValue(coin.SoPickStyle.UNPICKABLE);self.overlay.addChild(pick)
        try:
            if self.free_mode():
                planes=coin.SoAnnotation();self.overlay.addChild(planes)
                light=coin.SoLightModel();light.model.setValue(coin.SoLightModel.BASE_COLOR);planes.addChild(light)
                self.free.draw(planes)
            f=self.field()
            if self.protected_mode():
                self.sync()
                if self.sections.layer is not None:self.sections.draw()
            # Preview remains accessible even when the CAD fit is not possible.
            shaded=False
            if self.live.isChecked() and f.angle:
                try:shaded=self.shade(f)
                except Exception:shaded=False
            if not shaded:self.restore()
            guide=coin.SoAnnotation();self.overlay.addChild(guide)
            light=coin.SoLightModel();light.model.setValue(coin.SoLightModel.BASE_COLOR);guide.addChild(light)
            if not shaded and f.angle:
                for ps in self.samples:self.line(guide,[vec(p) for p in f(ps)],(1.,.78,.13),1)
            arc=f.centerline()
            self.line(guide,[vec(p) for p in arc],(.25,.8,1.),2)
            self.sphere(guide,vec(f.base),max(self.diag*.009,1e-4),(.25,.8,1.))
            # The angular handle follows the chord direction (half bend angle).
            # Its fixed-size guide stays usable when the endpoint returns near the base.
            a=f.axis;d=f.direction;h=math.radians(f.angle)*.5;size=f.length*.57
            center=f.base;handle=center+size*(math.cos(h)*a+math.sin(h)*d)
            self.line(guide,[vec(center),vec(handle)],(1.,.72,.12),2)
            self.sphere(guide,vec(handle),max(self.diag*.016,1e-4),(1.,.72,.12))
            self.handles.append(('angle',handle,center,np.cross(a,d),2.))
            # Transverse azimuth handle, independent of fixed-end reversal.
            pc=f.base+a*f.length*.16;normal=self.free.basis()[0] if self.free_mode() else self.frames[self.axis.currentIndex()][1]
            hd=pc+d*max(self.diag*.22,f.length*.12)
            self.line(guide,[vec(pc),vec(hd)],(.3,.9,.45),2)
            self.sphere(guide,vec(hd),max(self.diag*.016,1e-4),(.3,.9,.45))
            self.handles.append(('azimuth',hd,pc,normal,1.))
            # Cheap preview screen: use tessellated samples while dragging.
            # The exact native directional limits are evaluated on calculation.
            pts=self.tri[0] if self.tri is not None else np.concatenate(self.samples)
            if isinstance(f,ProtectedBendField):
                if self.region_preview is not None:
                    key=(self.axis.currentIndex(),*f.levels()[1])
                    if self.region_preview[0]==key:pts=self.region_preview[1][0]
                z=(pts-f.base)@f.axis;pts=pts[(z>=-1e-8)&(z<=f.length+1e-8)]
            if isinstance(f,FreePlaneField):
                d0,d1=f.distances(pts)
                self.status.setText(tr('Los extremos protegidos pueden solaparse. Reorienta o desplaza los planos.') if np.any((d0<-1e-7)&(d1<-1e-7)) else tr(self.provisional))
                return
            u=(pts-f.base)@f.direction
            if len(u) and minimum_jacobian(f,(u.min(),u.max()))<=0:
                self.status.setText(tr('Posible pliegue interior: aumenta el radio o reduce el ángulo.'))
            else:self.status.setText(tr(self.provisional))
        except Exception as exc:self.restore();self.status.setText(tr(str(exc)))

    def ray(self,p):
        a,b=self.view.projectPointToLine(int(p[0]),int(p[1]));return tup(a),tup(b)

    def mouse(self,cb):
        e=cb.getEvent()
        if e.getButton()!=coin.SoMouseButtonEvent.BUTTON1:return
        if self.free_mode() and self.drag is None and self.free.mouse(cb):return
        if e.getState()==coin.SoButtonEvent.UP:
            if self.drag is not None:self.drag=None;cb.setHandled()
            return
        if e.getState()!=coin.SoButtonEvent.DOWN:return
        if self.protected_mode() and self.sections.drag is not None:return
        try:
            p=e.getPosition().getValue();hits=[]
            for kind,pos,center,normal,factor in self.handles:
                dist=math.dist(p,self.view.getPointOnScreen(vec(pos)))
                if dist<=15:hits.append((dist,kind,center,normal,factor))
            if not hits:return
            _,kind,center,normal,factor=min(hits,key=lambda hit:hit[0])
            r=radial(*self.ray(p),tuple(center),tuple(normal))
            if r is not None:
                self.drag=(kind,center,normal,factor,r,float(getattr(self,kind).value()));cb.setHandled()
            else:self.status.setText(tr('Gira la vista para arrastrar este tirador, o usa el campo numérico.'))
        except Exception as exc:self.drag=None;report(exc)

    def motion(self,cb):
        if self.free_mode() and self.free.motion(cb):return
        if self.drag is None:return
        try:
            kind,center,normal,factor,previous,value=self.drag
            r=radial(*self.ray(cb.getEvent().getPosition().getValue()),tuple(center),tuple(normal))
            if r is None:return
            # Axis cross direction gives positive bend increment by right-hand rule.
            value+=factor*signed_increment(previous,r,tuple(normal))
            if kind=='azimuth':value=(value+180)%360-180
            else:value=max(-360.,min(360.,value))
            self.drag=(kind,center,normal,factor,r,value)
            getattr(self,kind).setValue(value);cb.setHandled()
        except Exception as exc:self.drag=None;report(exc)

    def calculate(self):
        if self.free_mode():self.free.commit()
        elif self.protected_mode():self.sections.commit()
        self.angle.interpretText();self.radius.interpretText();self.azimuth.interpretText()
        f=self.field()
        key=(tuple(f.base),tuple(f.axis),f.length,f.angle,tuple(f.direction),self.protected_mode())
        if self.free_mode():key+=('free',tuple(tuple(v) for pose in f.planes() for v in pose))
        if self.cache is None or self.cache[0]!=key:
            build=build_free_bend if self.free_mode() else build_protected_bend if self.protected_mode() else build_bend
            s,info=build(self.source,f);self.cache=(key,s,info)
        return self.cache[1:]

    def check(self,*args):
        try:
            s,i=self.calculate()
            if s is self.source:self.status.setText(tr('Sin cambios: no es necesario reconstruir.'));return
            status=tr('Sólido validado; %d caras; error muestreado %.6g mm.'%(len(s.Faces),i['error']))
            status+='\n'+tr('Variación de volumen CAD: %.4f %%.'%i['volume_error_percent'])
            if 'expected_volume_error_percent' in i:status+='\n'+tr('Desviación del volumen teórico: %.4f %% (informativa).'%i['expected_volume_error_percent'])
            if self.protected_mode():status+='\n'+tr('Caras protegidas: %d.'%i['protected_faces'])
            if i.get('warnings'):status+='\n'+tr('Avisos: ')+'; '.join(i['warnings'])
            self.status.setText(status)
        except Exception as exc:self.status.setText(tr(str(exc)));message(exc);report(exc)

    def accept(self):
        try:
            o=self.doc.getObject(self.obj.Name)
            if o is None or App.ActiveDocument!=self.doc or checked_shape(o,organic=True).exportBrepToString()!=self.signature:
                raise ValueError('El sólido original cambió durante la edición.')
            s,i=self.calculate()
            if s is not self.source:
                self.restore()
                self.doc.openTransaction('FreeForm Tools 3D: flexión CAD')
                try:
                    out=save_result(self.doc,o,s,tr(' — Flexión localizada') if self.protected_mode() else tr(' — Flexión'))
                    out.addProperty('App::PropertyBool','FFT3DUVEditable','FreeForm Tools 3D').FFT3DUVEditable=True
                    out.setEditorMode('FFT3DUVEditable',1)
                    props=[('FFT3DSampledError',i['error']),('FFT3DVolumeDeviationPercent',i['volume_error_percent']),('FFT3DBendAngle',self.angle.value())]
                    if 'expected_volume_error_percent' in i:props.append(('FFT3DExpectedVolumeDeviationPercent',i['expected_volume_error_percent']))
                    for name,v in props:
                        out.addProperty('App::PropertyFloat',name,'FreeForm Tools 3D');setattr(out,name,v);out.setEditorMode(name,1)
                    if self.free_mode():
                        for j,(c,n) in enumerate(self.field().planes(),1):
                            for name,v in [('FFT3DBendPlane%dCenter'%j,c),('FFT3DBendPlane%dNormal'%j,n)]:
                                out.addProperty('App::PropertyVector',name,'FreeForm Tools 3D');setattr(out,name,vec(v));out.setEditorMode(name,1)
                    elif self.protected_mode():
                        for name,v in zip(('FFT3DBendStartPercent','FFT3DBendEndPercent'),self.sections.values()):
                            out.addProperty('App::PropertyFloat',name,'FreeForm Tools 3D');setattr(out,name,v);out.setEditorMode(name,1)
                    warnings=list(i.get('warnings',[]))
                    if i.get('continuity_warning'):warnings.append(i['continuity_warning'])
                    if warnings:
                        from freeform_tools_organic_policy import store_warnings
                        store_warnings(out,warnings,merge=True)
                    self.doc.recompute();self.doc.commitTransaction();self.saved=True
                except Exception:
                    self.doc.abortTransaction();self.doc.recompute();o.ViewObject.Visibility=self.initial_visibility;raise
                Gui.Selection.clearSelection();Gui.Selection.addSelection(out)
            self.cleanup();Gui.Control.closeDialog();return True
        except Exception as exc:message(exc);report(exc);return False

    def reject(self):
        self.cleanup();Gui.Control.closeDialog();return True

    def cleanup(self):
        self.closed=True;self.drag=None;self.free.cleanup()
        if self.sections.layer is not None:self.sections.cleanup()
        uninstall(self);self.restore()
        for kind,token in self.callbacks:
            try:self.view.removeEventCallbackPivy(kind,token)
            except Exception:pass
        self.callbacks=[]
        if self.overlay is not None:
            try:self.root.removeChild(self.overlay)
            except Exception:pass
            self.overlay=None
        if common.SESSION is self:common.SESSION=None


class BendCommand:
    def GetResources(self):
        return {'Accel':'J, O','Pixmap':os.path.join(common.ICONS,'bend.svg'),'MenuText':tr('Flexión CAD / malla (Bend)'),'ToolTip':tr('Flexiona un sólido CAD o una malla, de forma total o con extremos protegidos.')}
    def IsActive(self):return App.ActiveDocument is not None and common.SESSION is None
    def Activated(self):
        panel=None
        try:
            if hasattr(Gui.Control,'activeDialog') and Gui.Control.activeDialog():raise ValueError('Cierra primero el panel de tareas activo.')
            sels=Gui.Selection.getSelectionEx()
            if not sels or any(x.Object!=sels[0].Object or x.SubElementNames for x in sels) :
                raise ValueError('Selecciona un único sólido CAD o malla completos para flexión.')
            obj=sels[0].Object
            from freeform_tools_mesh_cad import is_mesh
            if is_mesh(obj):
                from freeform_tools_mesh_bend import MeshBendPanel
                panel=MeshBendPanel(obj)
            elif hasattr(obj,'Shape'):panel=BendPanel(obj)
            else:raise ValueError('Selecciona un único sólido CAD o malla completos para flexión.')
            common.SESSION=panel
            from freeform_tools_ui_help import compact_panel;compact_panel(panel);Gui.Control.showDialog(panel);panel.activate();Gui.Selection.clearSelection()
        except Exception as exc:
            if panel is not None:
                panel.cleanup()
                try:Gui.Control.closeDialog()
                except Exception:pass
            message(exc);report(exc)

Gui.addCommand('FFT3D_Bend',BendCommand())
