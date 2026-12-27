"""J,T on conforming CAD grids: axial twist and progressive radial taper."""
from freeform_tools_i18n import text as _fftr, texts as _fflist, add_choices as _ffchoices, choice as _ffchoice
import numpy as np
import FreeCAD as App
import FreeCADGui as Gui
from pivy import coin
import freeform_tools_commands as common
from freeform_tools_commands import MovePanel,QtWidgets,vec,tup,message,report
from freeform_tools_curved_object import checked_shape
from freeform_tools_general_edit_object import model,selection_on_refinement
from freeform_tools_modifier_field import AxialModifier,section_frame
from freeform_tools_inset_object import save_result


class GeneralModifierPanel:
    color=MovePanel.color;line=MovePanel.line;sphere=MovePanel.sphere
    def __init__(self,o,names,full=False):
        self.obj=o;self.doc=o.Document;self.view=Gui.activeDocument().activeView();self.root=self.view.getSceneGraph();self.overlay=None;self.closed=False
        self.source=checked_shape(o,organic=True);self.signature=self.source.exportBrepToString();self.full=bool(full);self.stack=None
        from freeform_tools_general_edit_object import TwistCAD
        from freeform_tools_geometry_kind import surface_planar
        from freeform_tools_twist_prepare import clean_planar,ColumnStack
        face=self.source.getElement(names[0]) if len(names)==1 and names[0].startswith('Face') else None
        planar=face is not None and surface_planar(face)
        if planar:
            self.center=np.asarray(tup(face.CenterOfMass));a,b,c,d=face.ParameterRange
            self.axis=np.asarray(tup(face.normalAt((a+b)/2,(c+d)/2)));self.axis/=np.linalg.norm(self.axis);both=False
            cad=TwistCAD()
            if any(cad.cylinder(f) for f in self.source.Faces):
                try:self.stack=ColumnStack(cad,self.source,self.center,self.axis)
                except ValueError:pass
        if self.stack is not None:
            self.axis=self.stack.axis.copy();self.depth_neg=self.stack.depth;self.depth_pos=0.;self.samples=[];self.ids=();self.selected_edges=set();self.model=None
        else:
            # Clean only a single selected planar face, so removed redundant
            # vertices never invalidate a vertex/edge selection.
            prepared=clean_planar(TwistCAD(),self.source) if planar else self.source
            self.model=model(prepared)
            if planar and prepared is not self.source:
                import Part
                self.ids=tuple(i for i,p in enumerate(self.model.points) if Part.Vertex(vec(tuple(p))).distToShape(face)[0]<=1e-6)
                self.selected_edges={i for i,e in enumerate(self.model.edges) if all(j in self.ids for j in self.model.ends[i]) and all(Part.Vertex(e.valueAt(e.FirstParameter+t*(e.LastParameter-e.FirstParameter))).distToShape(face)[0]<=1e-6 for t in (0.,.5,1.))}
                if len(self.ids)<3:raise ValueError('No se pudo identificar la cara tras la limpieza de aristas.')
            else:self.ids,self.selected_edges=selection_on_refinement(self.source,self.model,names)
            self.samples=[self.model.cad.edge_samples(e,np.linspace(0,1,65)) for e in self.model.edges]
            if not planar:
                if self.full or any(n.startswith('Face') and not surface_planar(self.source.getElement(n)) for n in names):
                    raise ValueError('Selecciona una cara plana o los vértices/aristas coplanares de una sección.')
                samples=[self.model.points[list(self.ids)]];samples.extend(self.samples[i][::8] for i in self.selected_edges)
                _,self.axis=section_frame(np.concatenate(samples));self.center=self.model.points[list(self.ids)].mean(0);both=True
            _,E,F=self.model.samples(9)
            probe=np.concatenate(E+[g.reshape(-1,3) for g in F if g is not None]);depth=(probe-self.center)@self.axis
            self.depth_neg=max(0.,float(-depth.min()));self.depth_pos=max(0.,float(depth.max()))
            if not both and self.depth_neg<1e-7 and self.depth_pos>1e-7:self.axis=-self.axis;self.depth_neg,self.depth_pos=self.depth_pos,self.depth_neg
            if self.full and (both or self.depth_pos>1e-6):raise ValueError('Para torsión total selecciona una cara plana extrema.')
        self.depth=max(self.depth_neg,self.depth_pos,1e-7);self.cache=None
        self.form=QtWidgets.QWidget();self.form.setWindowTitle(_fftr('Torsión de columnas' if self.stack else 'Torsión total CAD' if self.full else 'Modificadores CAD — torsión y escala radial'));layout=QtWidgets.QVBoxLayout(self.form)
        note=QtWidgets.QLabel(_fftr('Gira y/o escala radialmente una sección con transición suave C2 del campo espacial. El sólido BRep se reconstruye con ajuste adaptativo y validación de tangencias y BOP. Protege automáticamente tapas planas recortadas compatibles. La copia no es paramétrica.'));note.setWordWrap(True);layout.addWidget(note)
        self.form.setToolTip(_fftr((self.form.toolTip()+"\n\n"+note.text()).strip()));note.hide()
        self.axis_label=QtWidgets.QLabel();self.axis_label.setWordWrap(True);layout.addWidget(self.axis_label)
        self.mode=QtWidgets.QComboBox();self.mode.addItems(_fflist(['Desde la sección hacia el interior (un lado)','Local a ambos lados de la sección']));self.mode.setCurrentIndex(1 if both else 0)
        self.angle=MovePanel.spin(-180,180,0,' °',3,5);self.factor=MovePanel.spin(25,200,100,' %',3,5);self.reach=MovePanel.spin(.001,100,100 if self.full or self.stack else 75,' %',3,5)
        row=QtWidgets.QFormLayout()
        if not self.full and self.stack is None:row.addRow(_fftr('Influencia'),self.mode)
        row.addRow(_fftr('Giro total' if self.full else 'Giro'),self.angle)
        if not self.full and self.stack is None:row.addRow(_fftr('Escala radial'),self.factor)
        if not self.full:row.addRow(_fftr('Alcance axial'),self.reach)
        layout.addLayout(row)
        self.mm=QtWidgets.QLabel();layout.addWidget(self.mm)
        if not self.full and self.stack is None:
            flip=QtWidgets.QPushButton(_fftr('Invertir sentido del eje'));flip.clicked.connect(self.flip);layout.addWidget(flip)
        self.status=QtWidgets.QLabel();self.status.setWordWrap(True);layout.addWidget(self.status)
        check=QtWidgets.QPushButton(_fftr('Calcular y validar CAD'));check.clicked.connect(self.check);layout.addWidget(check)
        for w in (self.angle,self.factor,self.reach):w.valueChanged.connect(self.redraw)
        self.mode.currentIndexChanged.connect(self.redraw)
    def getStandardButtons(self):
        b=QtWidgets.QDialogButtonBox.Ok|QtWidgets.QDialogButtonBox.Cancel;return int(getattr(b,'value',b))
    def activate(self):
        self.overlay=coin.SoSeparator();self.root.addChild(self.overlay);self.redraw()
    def flip(self,*args):
        self.axis=-self.axis;self.depth_neg,self.depth_pos=self.depth_pos,self.depth_neg;self.redraw()
    def field(self):
        if self.stack is not None:
            self.mm.setText(_fftr('Separación entre discos: %.4f mm'%self.stack.depth))
            self.axis_label.setText(_fftr('%d columnas · discos rígidos'%len(self.stack.columns)))
            return self.stack.field(self.angle.value(),100 if self.full else self.reach.value(),self.full)
        both=self.mode.currentIndex()==1;d=max(self.depth_neg,self.depth_pos) if both else self.depth_neg
        if d<=1e-7:raise ValueError('No hay profundidad en el sentido elegido. Invierte el eje.')
        r=d*self.reach.value()/100
        self.mm.setText(_fftr('Alcance: %.4f mm (profundidad muestreada %.4f mm)'%(r,d)))
        self.axis_label.setText(_fftr('Eje (%.3f; %.3f; %.3f)'%tuple(self.axis)))
        return AxialModifier(self.center,self.axis,self.angle.value(),r,self.factor.value()/100,both,linear=self.full)
    def protected_field(self,field):
        if self.stack is not None or self.full or abs(field.angle)<1e-12 and abs(field.factor-1)<1e-12:return field
        selected=[self.model.points[list(self.ids)]]
        ids=set(self.ids)
        # A vertex-only rectangular selection can still describe a complete ring.
        # Protect the sampled geometry of any selected coplanar edge, not just
        # its endpoints, so the intended section keeps the full modifier.
        for i,ends in enumerate(self.model.ends):
            if i in self.selected_edges or (set(ends).issubset(ids) and np.max(np.abs((self.samples[i]-self.center)@self.axis))<1e-6):
                selected.append(self.samples[i])
        return self.model.protect_axial_caps(field,np.concatenate(selected))
    def redraw(self,*args):
        self.cache=None
        if self.closed or self.overlay is None:return
        self.overlay.removeAllChildren();pick=coin.SoPickStyle();pick.style.setValue(coin.SoPickStyle.UNPICKABLE);self.overlay.addChild(pick)
        light=coin.SoLightModel();light.model.setValue(coin.SoLightModel.BASE_COLOR);self.overlay.addChild(light)
        try:
            field=self.protected_field(self.field())
            if self.stack is not None:
                for ps in self.stack.preview(field):self.line(self.overlay,[vec(tuple(p)) for p in ps],(1.,.78,.13),2)
                self.status.setText(_fftr("Vista teórica · discos rígidos; BOP pendiente."));return
            for i,ps in enumerate(self.samples):
                q=field(ps);changed=np.max(np.linalg.norm(q-ps,axis=1))>1e-7
                self.line(self.overlay,[vec(tuple(p)) for p in q],(1.,.55,.12) if i in self.selected_edges else (1.,.78,.13) if changed else (.55,.55,.55),3 if i in self.selected_edges else 1)
            self.line(self.overlay,[vec(tuple(self.center-self.axis*self.depth_neg)),vec(tuple(self.center+self.axis*self.depth_pos))],(.25,.8,1.),2)
            for p in field(self.model.points[list(self.ids)]):self.sphere(self.overlay,vec(tuple(p)),max(self.depth*.006,1e-4),(1.,.78,.13))
            self.status.setText(_fftr('Vista teórica · %d caras · %d tapas protegidas. Usa Calcular y validar CAD antes de aceptar.'%(len(self.model.faces),len(getattr(field,'masks',[])))))
        except Exception as exc:self.status.setText(_fftr(str(exc)))
    def calculate(self):
        for w in (self.angle,self.factor,self.reach):w.interpretText()
        field=self.field();key=(tuple(self.axis),field.angle,field.reach,field.factor,field.both)
        if self.cache is None or self.cache[0]!=key:
            if abs(field.angle)<1e-12 and abs(field.factor-1)<1e-12:s,info=self.source,{'error':0.,'max_angle':0.}
            else:
                if self.stack is not None:s,info=self.stack.build(field)
                else:
                    protected=self.protected_field(field)
                    try:s,info=self.model.build_modifier(protected,'axial')
                    except ValueError as exc:
                        # Full torsion is a spatial field, independent of the
                        # prepared grid. Retry the original trims only if
                        # preparation actually changed them. Local modifiers
                        # retain their existing selection/cap contracts.
                        if not self.full or self.model.source.exportBrepToString()==self.signature:raise
                        from freeform_tools_general_edit_object import CAD
                        from freeform_tools_organic_surface import deform_solid
                        try:s,info=deform_solid(CAD(),self.source,protected)
                        except Exception as other:raise ValueError(str(exc)+'\nAlternativa sobre el CAD original: '+str(other)) from other
                    info['protected_caps']=len(getattr(protected,'masks',[]))
            self.cache=(key,s,info)
        return self.cache[1:]
    def check(self,*args):
        try:
            s,info=self.calculate()
            if s is self.source:self.status.setText(_fftr('Sin cambios: no es necesario reconstruir.'))
            elif self.stack is not None:
                t=_fftr('Sólido validado; %d columnas; error muestreado %.6g mm.'%(len(self.stack.columns),info['error']))
                if info.get('warnings'):t+=' '+_fftr('Avisos BOP del resultado:')+' '+'; '.join(dict.fromkeys(info['warnings']))
                self.status.setText(t)
            else:
                t='Sólido validado; %d caras; error muestreado %.6g mm.'%(len(s.Faces),info['error'])
                if 'max_angle' in info:t+=' Ángulo máximo %.3f°.'%info['max_angle']
                if info.get('warnings'):t+=' Avisos: '+'; '.join(info['warnings'])
                self.status.setText(_fftr(t))
        except Exception as exc:self.status.setText(_fftr(str(exc)));message(exc);report(exc)
    def accept(self):
        try:
            o=self.doc.getObject(self.obj.Name)
            if o is None or App.ActiveDocument!=self.doc or checked_shape(o,organic=True).exportBrepToString()!=self.signature:raise ValueError('El sólido original cambió durante la edición.')
            s,info=self.calculate()
            if s is not self.source:
                self.doc.openTransaction('FreeForm Tools 3D: modificador axial CAD')
                try:
                    out=save_result(self.doc,o,s,' — Torsión de columnas' if self.stack else ' — Torsión total' if self.full else ' — Modificador axial');out.addProperty('App::PropertyBool','FFT3DUVEditable','FreeForm Tools 3D').FFT3DUVEditable=True;out.setEditorMode('FFT3DUVEditable',1)
                    for name,value in [('FFT3DSampledError',info['error']),('FFT3DMaxTangentAngle',info.get('max_angle'))]:
                        if value is not None:
                            out.addProperty('App::PropertyFloat',name,'FreeForm Tools 3D');setattr(out,name,value);out.setEditorMode(name,1)
                    warnings=list(info.get('warnings',[]))+([info['continuity_warning']] if info.get('continuity_warning') else [])
                    if warnings:
                        from freeform_tools_organic_policy import store_warnings
                        store_warnings(out,warnings,merge=True)
                    self.doc.recompute();self.doc.commitTransaction()
                except Exception:self.doc.abortTransaction();self.doc.recompute();raise
                Gui.Selection.clearSelection();Gui.Selection.addSelection(out)
            self.cleanup();Gui.Control.closeDialog();return True
        except Exception as exc:message(exc);report(exc);return False
    def reject(self):self.cleanup();Gui.Control.closeDialog();return True
    def cleanup(self):
        self.closed=True
        if self.overlay is not None:
            try:self.root.removeChild(self.overlay)
            except Exception:pass
            self.overlay=None
        if common.SESSION is self:common.SESSION=None
