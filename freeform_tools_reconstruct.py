"""Task panel for selected face reconstruction."""
from freeform_tools_build import DEVELOPMENT
from freeform_tools_i18n import text as _fftr
import os
import FreeCAD as App
import FreeCADGui as Gui
import Part
from pivy import coin
import freeform_tools_commands as common
from freeform_tools_commands import QtWidgets,MovePanel,message,report
from freeform_tools_cap_panel import LocalPanel
from freeform_tools_curved_local import CAD as EditCAD
from freeform_tools_reconstruct_auto import automatic, basic, selection, DEFAULT_TOLERANCE
from freeform_tools_profile_object import root_coordinates
from freeform_tools_inset_object import save_result

class CAD(EditCAD):
    def orientation_sign(self,f):
        return {"Forward":1,"Reversed":-1}.get(str(f.Orientation))
    def topology_key(self,shape):
        return shape.hashCode() if hasattr(shape,"hashCode") else hash(shape)
    def equivalent(self,a,b):
        from freeform_tools_reconstruct_core import equivalent_refined
        equivalent_refined(a,b)
    def max_tolerance(self,s):
        return float(s.getTolerance(1))
    def boundary_matches(self,a,b,tol):
        for f,g in ((a,b),(b,a)):
            w=Part.Compound(g.Edges)
            for edge in f.Edges:
                for pt in edge.discretize(Number=17):
                    if Part.Vertex(pt).distToShape(w)[0]>tol:return False
        return True
    def sew(self,faces):
        self.sewing_method=None
        return super().sew(faces)
    def sew_organic(self,faces,tol):
        from freeform_tools_sewing import sew_solid
        return sew_solid(App,Part,faces,tol,report=lambda method:setattr(self,"sewing_method",method))
    def spline_support_signature(self,f):
        s=f.Surface
        if type(s).__name__!='BSplineSurface' or s.isUPeriodic() or s.isVPeriodic():return None
        # Full (untrimmed) native definition, including rational weights.
        return (s.UDegree,s.VDegree,tuple(s.getUKnots()),tuple(s.getVKnots()),tuple(s.getUMultiplicities()),tuple(s.getVMultiplicities()),tuple(tuple((p.x,p.y,p.z) for p in row) for row in s.getPoles()),tuple(tuple(row) for row in s.getWeights()))
    def remove_redundant_knots(self,f,bounds,tol):
        s=f.Surface.copy();s.segment(*bounds)
        # OCCT uses one-based knot indices; zero target multiplicity removes a knot.
        changed=False
        for axis in ('U','V'):
            getk=getattr(s,'get'+axis+'Knots');getm=getattr(s,'get'+axis+'Multiplicities');remove=getattr(s,'remove'+axis+'Knot')
            for i in range(len(getk())-1,1,-1):
                for target in range(getm()[i-1]):
                    try:
                        if remove(i,target,tol):changed=True;break
                    except Exception:continue
        if not changed:return None
        q=s.toShape()
        if str(q.Orientation)!=str(f.Orientation):q.reverse()
        return q
    def trim_region(self,support,loop):
        surf=support.Surface
        points=[App.Base.Vector2d(float(u),float(v)) for u,v in loop]
        es=[Part.Geom2d.Line2dSegment(a,b).toShape(surf) for a,b in zip(points,points[1:]+points[:1])]
        wire=Part.Wire(es)
        if not wire.isClosed():raise ValueError('Región irregular: contorno de recorte abierto.')
        face=Part.Face(surf,wire)
        if str(face.Orientation)!=str(support.Orientation):face.reverse()
        if not face.isValid() or face.Area<=1e-10:raise ValueError('Región irregular: cara recortada inválida.')
        return face
    def deviation_boundary(self,s):
        # Distance to a solid can report zero for interior points. Use only its faces.
        return Part.Compound(list(s.Faces))
    def deviation_distance(self,target,p):
        return Part.Vertex(App.Vector(*p)).distToShape(target)[0]
    def deviation_uv(self,f,p):return f.Surface.parameter(App.Vector(*p))
    def in_domain(self,f,u,v):return f.isPartOfDomain(float(u),float(v))
    def unify(self,s,keep):
        # OCCT safe-input mode; all non-internal edges protected.
        op=Part.ShapeUpgrade.UnifySameDomain(s,False,True,False)
        op.setSafeInputMode(True);op.setLinearTolerance(1e-7);op.setAngularTolerance(1e-7)
        op.keepShapes(keep);op.build();return op.shape()

    def unify_selected(self,s,keep,linear,angular):
        op=Part.ShapeUpgrade.UnifySameDomain(s,False,True,False)
        op.setSafeInputMode(True);op.setLinearTolerance(linear);op.setAngularTolerance(angular)
        op.keepShapes(keep);op.build();return op.shape()

def checked_reconstruct_shape(o):
    """Same solid/placement contract as the local editors, without their
    unrelated 500-face/vertex cap. Only this command uses this adapter."""
    root_coordinates(o)
    s=o.Shape
    if s.ShapeType!='Solid':
        if s.ShapeType not in ('Compound','CompSolid') or len(s.Solids)!=1:
            raise ValueError('Selecciona un único sólido BRep.')
        solid=s.Solids[0]
        for attr in ('Faces','Edges','Vertexes'):
            a,b=getattr(s,attr),getattr(solid,attr)
            if len(a)!=len(b) or any(not x.isSame(y) for x,y in zip(a,b)):
                raise ValueError('El contenedor incluye elementos adicionales o su numeración no coincide.')
        s=solid
    basic(s.copy())
    return s


class ReconstructPanel(LocalPanel):
    suffix=' — Caras unificadas'
    def __init__(self,o,names):
        self.obj=o; self.doc=o.Document; self.source=checked_reconstruct_shape(o)
        self.source_signature=self.source.exportBrepToString()
        self.names=tuple(dict.fromkeys(names)) if names else tuple('Face%d'%(i+1) for i in range(len(self.source.Faces)))
        from freeform_tools_cad_input_recovery import prepare_native,map_names
        self.original_source=self.source
        self.source,self.preparation_notes=prepare_native(self.source,preserve_other_routes=True)
        self.names=map_names(self.original_source,self.source,self.names,multiple=True)
        selection(self.source,self.names)
        self.cad=CAD();self.cache=None;self.info=None
        self.view=Gui.activeDocument().activeView();self.root=self.view.getSceneGraph();self.overlay=None;self.closed=False
        self.original_mode=None;self.original_visibility=None
        self.form=QtWidgets.QWidget();self.form.setWindowTitle(_fftr('Unificar caras'))
        layout=QtWidgets.QVBoxLayout(self.form)
        self.count=QtWidgets.QLabel(_fftr('%d caras seleccionadas de %d.'%(len(self.names),len(self.source.Faces))))
        self.count.setWordWrap(True);layout.addWidget(self.count)
        row=QtWidgets.QFormLayout()
        self.tol=MovePanel.spin(.001,5.,DEFAULT_TOLERANCE,' mm',3,.01)
        self.tol.setToolTip(_fftr('Desviación geométrica máxima muestreada. Se intenta primero la unificación sin modificar la geometría.'))
        row.addRow(_fftr('Tolerancia geométrica'),self.tol);layout.addLayout(row)
        self.button=QtWidgets.QPushButton(_fftr('Calcular unificación'));self.button.clicked.connect(self.check);layout.addWidget(self.button)
        self.status=QtWidgets.QLabel();self.status.setWordWrap(True);layout.addWidget(self.status)
        self.more=QtWidgets.QToolButton();self.more.setText(_fftr('Detalles y diagnóstico' if DEVELOPMENT else 'Detalles'));self.more.setCheckable(True)
        layout.addWidget(self.more)
        detail=QtWidgets.QWidget();dl=QtWidgets.QVBoxLayout(detail);dl.setContentsMargins(0,0,0,0)
        self.detail=QtWidgets.QPlainTextEdit();self.detail.setReadOnly(True);self.detail.setMaximumHeight(180);dl.addWidget(self.detail)
        if DEVELOPMENT:
            b=QtWidgets.QPushButton(_fftr('Exportar diagnóstico'));b.clicked.connect(self.export_case);dl.addWidget(b)
        layout.addWidget(detail);detail.hide();self.more.toggled.connect(detail.setVisible)
        self.fields=[self.tol];self.tol.valueChanged.connect(self.redraw)
        self.redraw()
    def values(self):return ('auto',self.tol.value(),5.)
    def restore_display(self):
        if self.original_visibility is not None:
            try:self.obj.ViewObject.Visibility=self.original_visibility
            except Exception:pass
            self.original_visibility=None
        if self.original_mode is not None:
            try:self.obj.ViewObject.DisplayMode=self.original_mode
            except Exception:pass
            self.original_mode=None
    def redraw(self,*args):
        self.cache=None;self.info=None;self.restore_display()
        if self.overlay is not None:
            self.overlay.removeAllChildren()
            pick=coin.SoPickStyle();pick.style.setValue(coin.SoPickStyle.UNPICKABLE);self.overlay.addChild(pick)
        self.status.setText(_fftr('Calcula la vista previa. Se conservarán las caras que no se puedan unificar.'))
        self.detail.clear()
    def calculate(self):
        out,self.info=automatic(self.cad,self.source,self.names,self.tol.value())
        return out
    def preview(self,out):
        if self.overlay is None:return
        # Tessellation is exclusively for the scene preview; the result
        # remains the native CAD BRep (no document preview object).
        try:
            sep=coin.SoSeparator()
            coords=coin.SoCoordinate3()
            points,faces=out.tessellate(max(.002,min(.05,self.tol.value()*.25)))
            if not points or not faces:raise ValueError('No preview tessellation')
            coords.point.setValues(0,len(points),[(p.x,p.y,p.z) for p in points]);sep.addChild(coords)
            mat=coin.SoMaterial();mat.diffuseColor.setValue(.50,.70,.74);sep.addChild(mat)
            hints=coin.SoShapeHints();hints.creaseAngle.setValue(.35);sep.addChild(hints)
            idx=[x for f in faces for x in (*f,-1)]
            node=coin.SoIndexedFaceSet();node.coordIndex.setValues(0,len(idx),idx);sep.addChild(node)
            self.overlay.addChild(sep)
            self.original_visibility=bool(self.obj.ViewObject.Visibility);self.obj.ViewObject.Visibility=False
        except Exception:
            # Fallback to the previous shaded-source / result-edge overlay.
            try:self.original_mode=self.obj.ViewObject.DisplayMode;self.obj.ViewObject.DisplayMode='Shaded'
            except Exception:pass
        for e in out.Edges:
            try:self.line(self.overlay,e.discretize(Number=25),(.25,.85,.95),2)
            except Exception:pass
    def check(self,*args):
        try:
            self.tol.interpretText()
            if self.cache is not None and self.cache[0]==self.values():return
            self.redraw();self.button.setEnabled(False);self.status.setText(_fftr('Calculando unificación…'))
            self.status.repaint()
            out=self.calculate();self.cache=(self.values(),out)
            self.preview(out)
            i=self.info
            lines=[_fftr('Caras del sólido: %d → %d.'%(i['before'],i['after'])),
                   _fftr('En la selección: %d → %d.'%(i['selected'],i['selected_after'])),
                   _fftr('Desviación máxima muestreada: %.4g mm.'%max(i['error_forward'],i['error_backward'])),
                   _fftr('Diferencia de volumen: %.4g mm³.'%i['volume_delta'])]
            if any(step['method']=='Ajuste B-spline' for step in i['steps']):
                lines.append(_fftr('Se han ajustado superficies B-spline.'))
            elif i['after']<i['before']:
                lines.append(_fftr('Unificación por dominio común.'))
            if i.get('analytic_replaced'):
                lines.append(_fftr('Algunas superficies analíticas no se han podido conservar; se han sustituido por B-splines.'))
            if i['simplified']:lines.append(_fftr('Superficies con menos polos: %d.'%i['simplified']))
            lines.append(_fftr('Sólido válido con advertencia BOP. Requiere confirmación.') if i['warnings'] else _fftr('Sólido cerrado y válido. BOP correcto.'))
            if i['effort_limited']:lines.append(_fftr('Límite de cálculo alcanzado; resultado parcial conservado.'))
            lines.append(_fftr('Revisa la vista en cian y pulsa Aceptar.'))
            self.status.setText('\n'.join(lines))
            detail=lines+[_fftr('Reconstrucción CAD directa (sin conversión a malla).'),
                _fftr('Original → resultado: %.6g mm; resultado → original: %.6g mm.'%(i['error_forward'],i['error_backward'])),
                _fftr('Referencia de volumen: %.6g mm³; tolerancia topológica: %.6g mm.'%(i['volume_reference'],i['topological_tolerance'])),
                _fftr('Tiempo: %.2f s.'%i['seconds'])]
            detail += [str(step['method'])+': %d → %d'%(step['before'],step['after']) for step in i['steps']]
            for step in i['steps']:
                if step.get('strategy'):
                    detail.append('%s | cresta %.3g° | tangencia %.3g° | perímetro %.6g mm'%(step['strategy'],step['crest_limit'],step['tangent_limit'],step['rim_limit']))
            if i.get('analytic_replaced'):
                detail.append(_fftr('Caras analíticas sustituidas: ')+', '.join('%s: %d'%kv for kv in sorted(i['analytic_replaced'].items())))
            detail += i['warnings']+i['details']
            self.detail.setPlainText('\n'.join(detail))
        except Exception as exc:
            self.cache=None;self.status.setText(_fftr(str(exc)));self.detail.setPlainText(str(exc));report(exc)
        finally:self.button.setEnabled(True)
    def export_case(self,*args):
        if not DEVELOPMENT:return
        try:
            from freeform_tools_reconstruct_diagnostic import export_case
            self.tol.interpretText()
            path,_=QtWidgets.QFileDialog.getSaveFileName(self.form,_fftr('Guardar caso de reconstrucción'),'FFT3D_reconstruccion.zip','ZIP (*.zip)')
            if not path:return
            if not path.lower().endswith('.zip'):path+='.zip'
            export_case(path,self.source,self.names,self.values(),self.detail.toPlainText() or self.status.text(),App.Version())
        except Exception as exc:message(exc);report(exc)
    def accept(self):
        try:
            self.tol.interpretText()
            if self.cache is None or self.cache[0]!=self.values():
                self.check();return False
            o=self.doc.getObject(self.obj.Name)
            if o is None or App.ActiveDocument!=self.doc:raise ValueError('El documento original ya no está activo.')
            now=checked_reconstruct_shape(o)
            if now.exportBrepToString()!=self.source_signature and not now.isEqual(self.original_source):
                raise ValueError('El sólido original cambió durante la edición.')
            if self.info['warnings']:
                msg=_fftr('El sólido es cerrado y válido, pero presenta avisos BOP clasificados. Las operaciones CAD posteriores pueden fallar. ¿Guardar de todas formas una copia independiente?')+'\n\n'+'\n'.join(self.info['warnings'][:8])
                if QtWidgets.QMessageBox.question(self.form,_fftr('Advertencia BOP'),msg,QtWidgets.QMessageBox.Yes|QtWidgets.QMessageBox.No,QtWidgets.QMessageBox.No)!=QtWidgets.QMessageBox.Yes:return False
            self.restore_display()
            self.doc.openTransaction('FreeForm Tools 3D: unificar caras')
            try:
                out=save_result(self.doc,o,self.cache[1],self.suffix)
                self.tag_result(out,self.cache[1])
                from freeform_tools_organic_policy import store_warnings
                store_warnings(out,self.preparation_notes,merge=True)
                self.doc.commitTransaction()
            except Exception:self.doc.abortTransaction();self.doc.recompute();raise
            Gui.Selection.clearSelection();self.cleanup();Gui.Control.closeDialog();return True
        except Exception as exc:message(exc);report(exc);return False
    def cleanup(self):
        self.restore_display();super().cleanup()
    def tag_result(self,out,s):
        i=self.info;group='FreeForm Tools 3D'
        for kind,name,value in (
            ('String','FFT3DUnificationStatus','BOP advisory' if i['warnings'] else 'BOP checked'),
            ('Length','FFT3DUnificationTolerance',i['tolerance']),
            ('Length','FFT3DUnificationDeviation',max(i['error_forward'],i['error_backward'])),
            ('Float','FFT3DUnificationVolumeDeltaMM3',i['volume_delta']),
            ('Integer','FFT3DUnificationFacesBefore',i['before']),
            ('Integer','FFT3DUnificationFacesAfter',i['after']),
            ('StringList','FFT3DUnificationWarnings',i['warnings']),
            ('StringList','FFT3DAnalyticSurfacesReplaced',['%s: %d'%kv for kv in sorted(i.get('analytic_replaced',{}).items())])):
            out.addProperty('App::Property'+kind,name,group)
            setattr(out,name,value);out.setEditorMode(name,1)
        # Re-enable UV routing only if compatible, do not force a complex trim.
        try:
            from freeform_tools_general_edit_object import model
            model(s)
        except Exception:return
        out.addProperty('App::PropertyBool','FFT3DUVEditable',group).FFT3DUVEditable=True;out.setEditorMode('FFT3DUVEditable',1)

class ReconstructCommand:
    def GetResources(self):return {'Accel':'J, W','Pixmap':os.path.join(common.ICONS,'reconstruct.svg'),'MenuText':_fftr('Unificar caras CAD'),'ToolTip':_fftr('Unifica automáticamente caras compatibles de un sólido, con una tolerancia geométrica. J, W.')}
    def IsActive(self):return App.ActiveDocument is not None and common.SESSION is None
    def Activated(self):
        p=None
        try:
            if hasattr(Gui.Control,'activeDialog') and Gui.Control.activeDialog():raise ValueError('Cierra primero el panel de tareas activo.')
            sel=common.selected_one();p=ReconstructPanel(sel.Object,sel.SubElementNames);common.SESSION=p;from freeform_tools_ui_help import compact_panel;compact_panel(p);Gui.Control.showDialog(p);p.activate()
        except Exception as exc:
            if p is not None:p.cleanup()
            message(exc);report(exc)
Gui.addCommand('FFT3D_ReconstructFaces',ReconstructCommand())
