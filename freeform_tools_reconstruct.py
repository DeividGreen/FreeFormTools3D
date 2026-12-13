"""Task panel for selected face reconstruction."""
from freeform_tools_i18n import text as _fftr, texts as _fflist, add_choices as _ffchoices, choice as _ffchoice
import os
import FreeCAD as App
import FreeCADGui as Gui
import Part
from pivy import coin
import freeform_tools_commands as common
from freeform_tools_commands import QtWidgets,MovePanel,message,report
from freeform_tools_cap_panel import LocalPanel
from freeform_tools_curved_local import CAD as EditCAD
from freeform_tools_reconstruct_core import reconstruct,selected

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
            w=Part.makeCompound(g.Edges)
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
        return Part.makeCompound(list(s.Faces))
    def deviation_distance(self,target,p):
        return Part.Vertex(App.Vector(*p)).distToShape(target)[0]
    def deviation_uv(self,f,p):return f.Surface.parameter(App.Vector(*p))
    def in_domain(self,f,u,v):return f.isPartOfDomain(float(u),float(v))
    def unify(self,s,keep):
        # OCCT safe-input mode; all non-internal edges protected.
        op=Part.ShapeUpgrade.UnifySameDomain(s,False,True,False)
        op.setSafeInputMode(True);op.setLinearTolerance(1e-7);op.setAngularTolerance(1e-7)
        op.keepShapes(keep);op.build();return op.shape()

class ReconstructPanel(LocalPanel):
    suffix=' — Caras unificadas'
    def __init__(self,o,names):
        layout=self.setup(o,tuple(names),'Reconstrucción y unificación de caras',
            'Unificación exacta, reconstrucción B-spline, orgánica o simplificación matemática. Consulta GUIA_RAPIDA.md para requisitos y tolerancias. BOP obligatorio.')
        self.names=tuple(names);self.cad=CAD();self.selection=selected(self.cad,self.source,self.names,allow_single=True,allow_disconnected=True)
        row=QtWidgets.QFormLayout();self.mode=QtWidgets.QComboBox();self.mode.addItems(_fflist(['Unificación exacta','Reconstrucción B-spline (pareja o retícula)','Reconstrucción orgánica (experimental)','Simplificación matemática (1–12 caras)']));row.addRow(_fftr('Modo'),self.mode);self.mode.setToolTip(_fftr('Exacta: misma superficie. B-spline: pareja o retícula UV. Orgánica: aproximación con tolerancias. Simplificación: reduce polos y nudos sin cambiar topología.'))
        self.tol=MovePanel.spin(.000001,.1,.001,' mm',6,.001);row.addRow(_fftr('Error interior máximo muestreado'),self.tol)
        self.allow_crease=QtWidgets.QCheckBox(_fftr('Permitir suavizar crestas leves (experimental)'));row.addRow(_fftr(self.allow_crease))
        self.crest_limit=MovePanel.spin(1.,5.,3.,' °',2,.5);row.addRow(_fftr('Ángulo interno máximo autorizado'),self.crest_limit)
        self.org_tol=MovePanel.spin(.000001,.1,.02,' mm',6,.005);row.addRow(_fftr('Desviación interior orgánica'),self.org_tol)
        self.vol=MovePanel.spin(.01,5.,.5,' %',2,.1);row.addRow(_fftr('Variación máxima de volumen total'),self.vol)
        self.rim=MovePanel.spin(.00000004,.000002,.000001,' mm',8,.0000001);row.addRow(_fftr('Margen geométrico del perímetro CAD'),self.rim)
        self.adaptive=QtWidgets.QCheckBox(_fftr('Margen adaptativo hasta 0,000002 mm'));self.adaptive.setChecked(True);row.addRow(_fftr(self.adaptive))
        self.adapt_neighbors=QtWidgets.QCheckBox(_fftr('Adaptar una banda vecina (experimental)'));row.addRow(_fftr(self.adapt_neighbors))
        self.adapt_neighbors.setToolTip(_fftr('Autoriza modificar hasta cuatro caras vecinas UV compatibles, sin unificarlas. El límite de desviación interior también se aplica a ellas. Si falla, se intenta sin adaptación.'))
        self.org_tol.setToolTip(_fftr('Error máximo muestreado respecto a la parametrización original; no es una cota certificada.'))
        self.rim.setToolTip(_fftr('Margen nanométrico explícito para el ajuste y cosido. 0,00000004 mm conserva el margen de precisión. BOP y envolvente cerrada obligatorios; no se fuerza tolerancia en las aristas.'))
        layout.addLayout(row);self.fields=[self.tol,self.crest_limit,self.org_tol,self.vol,self.rim];self.finish(layout)
        export=QtWidgets.QPushButton(_fftr('Exportar caso de diagnóstico (BRep + selección)'));export.clicked.connect(self.export_case);layout.addWidget(export)
        # Read-only map, calculated only on demand after a validated preview.
        self.map_data=None;self.map_layer=None;self.map_visible=False
        map_box=QtWidgets.QGroupBox(_fftr('Mapa de desviaciones (experimental)'));map_layout=QtWidgets.QVBoxLayout(map_box)
        map_form=QtWidgets.QFormLayout();self.map_density=QtWidgets.QComboBox();self.map_density.addItems(_fflist(['Rápida (7 × 7)','Normal (11 × 11)','Detallada (19 × 19)']));self.map_density.setCurrentIndex(1);map_form.addRow(_fftr('Muestreo por cara'),self.map_density)
        self.map_scale=QtWidgets.QComboBox();self.map_scale.addItems(_fflist(['Automática (máximo muestreado)','Tolerancia interior','Margen CAD']));map_form.addRow(_fftr('Escala de color'),self.map_scale);map_layout.addLayout(map_form)
        self.map_through=QtWidgets.QCheckBox(_fftr('Mostrar puntos también a través del sólido'));map_layout.addWidget(self.map_through)
        buttons=QtWidgets.QHBoxLayout();b=QtWidgets.QPushButton(_fftr('Calcular mapa'));b.clicked.connect(self.calculate_map);buttons.addWidget(b);b=QtWidgets.QPushButton(_fftr('Ocultar mapa'));b.clicked.connect(self.hide_map);buttons.addWidget(b);map_layout.addLayout(buttons)
        self.map_legend=QtWidgets.QLabel();self.map_legend.setWordWrap(True);map_layout.addWidget(self.map_legend)
        self.map_status=QtWidgets.QLabel(_fftr('Primero calcula y valida la vista CAD.'));self.map_status.setWordWrap(True);map_layout.addWidget(self.map_status);layout.addWidget(map_box)
        self.map_density.currentIndexChanged.connect(self.invalidate_map);self.map_scale.currentIndexChanged.connect(self.refresh_map);self.map_through.toggled.connect(self.refresh_map)
        self.mode.currentIndexChanged.connect(self.change_mode);self.allow_crease.toggled.connect(self.redraw);self.adaptive.toggled.connect(self.redraw);self.adapt_neighbors.toggled.connect(self.redraw)
        for field in self.fields:field.valueChanged.connect(self.redraw)
        if len(self.selection[1])==1:self.mode.setCurrentIndex(3)
        self.change_mode()
    def export_case(self,*args):
        try:
            from freeform_tools_reconstruct_diagnostic import export_case
            for w in self.fields:w.interpretText()
            path,_=QtWidgets.QFileDialog.getSaveFileName(self.form,'Guardar caso de reconstrucción','FFT3D_reconstruccion.zip','ZIP (*.zip)')
            if not path:return
            if not path.lower().endswith('.zip'):path+='.zip'
            export_case(path,self.source,self.names,self.values(),self.status.text(),App.Version())
            self.status.setText(_fftr('Caso guardado localmente: BRep original, caras seleccionadas, parámetros y diagnóstico. No se ha modificado el sólido.'))
        except Exception as exc:message(exc);report(exc)
    def values(self):
        mode=self.mode.currentIndex();crest=self.crest_limit.value() if self.allow_crease.isChecked() and mode in (1,2) else 1.
        if mode==2:return ('organic',self.org_tol.value(),crest,self.vol.value(),self.rim.value(),self.adaptive.isChecked(),self.adapt_neighbors.isChecked())
        if mode==3:return ('simplify',self.org_tol.value(),crest,self.vol.value(),self.rim.value())
        return ('fit' if mode else 'exact',self.tol.value(),crest)
    def change_mode(self,*args):
        # Organic mode permits mild creases by default; the precision mode
        # retains its previous default and the user may override either.
        mode=self.mode.currentIndex()
        if not hasattr(self,'_last_mode'):self._last_mode=0;self._crease_by_mode={1:False,2:True}
        if self._last_mode in (1,2):self._crease_by_mode[self._last_mode]=self.allow_crease.isChecked()
        if mode in (1,2):
            prev=self.allow_crease.blockSignals(True);self.allow_crease.setChecked(self._crease_by_mode[mode]);self.allow_crease.blockSignals(prev)
        self._last_mode=mode;self.redraw()
    def redraw(self,*args):
        self.cache=None;self.invalidate_map();mode=self.mode.currentIndex();fit=mode in (1,2);organic=mode in (2,3)
        self.tol.setEnabled(mode==1);self.allow_crease.setEnabled(fit);self.crest_limit.setEnabled(fit and self.allow_crease.isChecked())
        for w in (self.org_tol,self.vol,self.rim):w.setEnabled(organic)
        self.adaptive.setEnabled(mode==2);self.adapt_neighbors.setEnabled(mode==2)
        if self.closed or self.overlay is None:return
        self.overlay.removeAllChildren();pick=coin.SoPickStyle();pick.style.setValue(coin.SoPickStyle.UNPICKABLE);self.overlay.addChild(pick)
        layer=coin.SoAnnotation();self.overlay.addChild(layer)
        fs,ids,edges,internal=self.selection
        for i in ids:
            for e in self.cad.face_edges(fs[i]):self.line(layer,e.discretize(Number=33),(1.,.62,.12),2)
        if mode==3:
            self.status.setText(_fftr('Simplificación: %d caras seleccionadas. Calcula y valida.'%len(ids)));self.status.setToolTip(_fftr('De 1 a 12 caras B-spline rectangulares UV; las incompatibles se omiten en modo múltiple. Conserva topología, perímetro y BOP.'));return
        self.status.setText(_fftr('%d caras · %d aristas internas. Calcula y valida.'%(len(ids),len(internal))));self.status.setToolTip(_fftr('Orgánica: retículas o regiones sin agujeros con soporte compatible. Intenta simplificar primero; máximo angular de ajuste 1°.' if organic else ''))
    def remove_map_layer(self):
        if self.map_layer is not None and self.overlay is not None:
            try:self.overlay.removeChild(self.map_layer)
            except Exception:pass
        self.map_layer=None
    def invalidate_map(self,*args):
        self.remove_map_layer();self.map_data=None;self.map_visible=False
        self.map_legend.clear();self.map_status.setText(_fftr('Mapa pendiente. Calcula la vista CAD y después el mapa.'))
    def hide_map(self,*args):
        self.remove_map_layer();self.map_visible=False;self.map_status.setText(_fftr('Mapa oculto. Calcular mapa recupera las muestras si siguen vigentes.'))
    def calculate_map(self,*args):
        try:
            for w in self.fields:w.interpretText()
            if self.closed or self.overlay is None:return
            if self.cache is None or self.cache[0]!=self.values():
                self.map_status.setText(_fftr('Primero calcula y valida la vista CAD con los parámetros actuales.'));return
            if self.map_data is None:
                from freeform_tools_deviation import measure,face_names
                from time import perf_counter
                start=perf_counter();names=face_names(self.names,self.info)
                samples,stats=measure(self.cad,self.source,self.cache[1],names,(7,11,19)[self.map_density.currentIndex()])
                self.map_data=(samples,stats,perf_counter()-start)
            self.map_visible=True;self.refresh_map()
        except Exception as exc:
            self.remove_map_layer();self.map_status.setText(_fftr('No se pudo calcular el mapa: '+str(exc)));report(exc)
    def refresh_map(self,*args):
        if self.closed or self.overlay is None or self.map_data is None or not self.map_visible:return
        from freeform_tools_deviation import COLORS,LIMITS,band
        self.remove_map_layer();samples,stats,seconds=self.map_data
        mode=self.mode.currentIndex();choice=self.map_scale.currentIndex()
        scale=max(stats['maximum'],1e-9) if choice==0 else ((self.org_tol.value() if mode in (2,3) else self.tol.value() if mode==1 else 1e-7) if choice==1 else self.info.get('rim_limit',self.rim.value() if mode in (2,3) else 4e-8 if mode==1 else 1e-7))
        try:
            layer=coin.SoSeparator();light=coin.SoLightModel();light.model.setValue(coin.SoLightModel.BASE_COLOR);layer.addChild(light)
            parent=layer
            if self.map_through.isChecked():parent=coin.SoAnnotation();layer.addChild(parent)
            # A tiny DISPLAY-only offset reduces depth fighting with the original.
            offset=max(1e-9,self.source.BoundBox.DiagonalLength*.001)
            groups=[[] for _ in COLORS]
            for s in samples:
                groups[band(s.distance,scale)].append(tuple(p+offset*n for p,n in zip(s.point,s.normal)))
            for color,points in zip(COLORS,groups):
                if not points:continue
                sep=coin.SoSeparator();self.color(sep,color);style=coin.SoDrawStyle();style.pointSize.setValue(5.);sep.addChild(style)
                coords=coin.SoCoordinate3();coords.point.setValues(0,len(points),points);sep.addChild(coords);dots=coin.SoPointSet();dots.numPoints.setValue(len(points));sep.addChild(dots);parent.addChild(sep)
            self.overlay.addChild(layer);self.map_layer=layer
            bounds=[0.]+[scale*x for x in LIMITS];parts=[]
            for j,color in enumerate(COLORS):
                rgb='#%02x%02x%02x'%tuple(round(255*x) for x in color);txt=('%.3g–%.3g'%(bounds[j],bounds[j+1])) if j<5 else ('&gt; %.3g'%scale)
                parts.append('<span style="color:%s">■</span> %s'%(rgb,txt))
            self.map_legend.setText(_fftr('Distancia en mm: '+' | '.join(parts)))
            self.map_status.setText(_fftr('%d puntos en %d caras originales (incluye banda adaptada si existe). Máx. %.6g mm; media %.6g mm; RMS %.6g mm. %.2f s. %d distancias refinadas por búsqueda local. Estimación de distancia a la envolvente resultante, no error certificado ni simétrico. Colores sobre el original; desplazamiento visual de los puntos sin cambio CAD.'%(stats['count'],stats['faces'],stats['maximum'],stats['mean'],stats['rms'],seconds,stats['refined'])))
        except Exception as exc:
            self.remove_map_layer();self.map_status.setText(_fftr('No se pudo representar el mapa: '+str(exc)));report(exc)
    def calculate(self):
        self.cad.sewing_method=None
        if self.mode.currentIndex()==3:
            from freeform_tools_simplify_core import simplify,simplify_many
            _,tol,_,vol,rim=self.values();fn=simplify if len(self.names)==1 else simplify_many
            out,self.info=fn(self.cad,self.source,self.names,tol,vol,rim);return out
        out,self.info=reconstruct(self.cad,self.source,self.names,*self.values());return out
    def check(self):
        try:
            for w in self.fields:w.interpretText()
            if self.cache is not None and self.cache[0]==self.values():
                return
            self.redraw();out=self.calculate();self.cache=(self.values(),out)
            for e in out.Edges:self.line(self.overlay,e.discretize(Number=41),(.25,.85,.95),2)
            i=self.info
            if self.mode.currentIndex()==3:
                if i.get('batch'):
                    a,b=i['before_total'],i['after_total'];text='BOP correcto; %d caras conservadas. Simplificadas %d/%d; polos de las caras modificadas %d → %d (−%.2f %%). Interior máximo %.6g mm; perímetro %.6g mm; volumen %.6g %%; %.2f s.'%(i['faces'],i['changed'],i['requested'],a,b,100*(1-b/a),i['error'],i['rim'],i['volume_percent'],i['seconds'])
                    for name,d in i['details'].items():text+='\n%s: %d → %d polos.'%(name,d['before'][0]*d['before'][1],d['after'][0]*d['after'][1])
                    for name,reason in i['skipped'].items():text+='\n%s conservada: %s'%(name,reason)
                    self.status.setText(_fftr(text));return
                a,b=i['before'],i['after'];da,db=i['degree_before'],i['degree_after'];reduction=100*(1-b[0]*b[1]/(a[0]*a[1]))
                self.status.setText(_fftr('BOP correcto; %d caras conservadas. Polos %d × %d → %d × %d (−%.2f %%); grados %d/%d → %d/%d. Interior %.6g mm; perímetro %.6g mm; tangencia %.6g°; volumen %.6g %%; %d muestras; %.2f s. %s. Nudos U/V %d/%d → %d/%d.'%(i['faces'],*a,*b,reduction,*da,*db,i['error'],i['rim'],i['angle'],i['volume_percent'],i['samples'],i['seconds'],i['method'],*i['knots_before'],*i['knots_after'])));return
            text='BOP correcto; caras %d → %d; volumen ordinario del núcleo %.8g → %.8g mm³.'%(i['before'],i['after'],i['volume_before'],i['volume_after'])
            text+=(' Equivalencia booleana y volumen común comprobados.' if i['mode']=='exact' else ' Error interior %.6g mm; perímetro %.6g mm; desviación tangencial %.6g°; resolución de hasta %d polos por dirección.'%(i['error'],i['rim'],i['perimeter_angle'],i['samples']))
            if i['mode'] in ('fit','organic'):text+=' Cresta original %.6g°; transición interna %.6g°; %d muestras originales reutilizadas.'%(i['crease_before'],i['crease_after'],i['sample_hits'])
            v=i.get('volume_check')
            if v and v['method']!='núcleo CAD':text+='\nVolumen ordinario: diferencia aparente %.6g mm³. Integración local por nudos: diferencia %.6g mm³ (incertidumbre estimada %.3g; límite %.6g).'%(v['raw_delta'],v['delta'],v['uncertainty'],v['limit'])
            if i.get('organic'):
                delta=v['delta'] if v else abs(i['volume_before']-i['volume_after'])
                text+='\nOrgánica: variación estimada de volumen %.6g %% (máximo %.6g %%); margen de perímetro %.8g mm; tolerancia topológica máxima %.8g mm.'%(100*delta/abs(i['volume_before']),i['volume_percent'],i['rim_limit'],i['topological_tolerance'])
                if 'control_poles' in i and i['control_poles'] is not None:text+=' Polos del parche: %d × %d.'%tuple(i['control_poles'])
            if i.get('organic'):
                text+='\nMárgenes intentados: '+', '.join('%.8g mm'%x for x in i.get('rim_attempts',[]))+'.'
                ad=i.get('adaptation')
                if ad:
                    text+=' Banda vecina adaptada: %d caras; desplazamiento muestreado de la unión %.6g mm.'%(len(ad['details']),ad['join'])
                    for name,d in ad['details'].items():text+='\n%s: desviación %.6g mm; ángulo %.6g°.'%(name,d['error'],d['angle'])
                elif i.get('adaptation_note'):text+='\nSin adaptación; alternativa convencional válida. Motivo: '+i['adaptation_note']
            if getattr(self.cad,'sewing_method',None):text+=' Cosido: '+self.cad.sewing_method+'.'
            t=i['times'];text+='\nTiempo %.2f s (BOP original %.2f; selección %.2f; construcción/cosido %.2f; comprobaciones %.2f; BOP final %.2f).'%(t['total'],t['source'],t['selection'],t['build'],t['geometry'],t['bop'])
            self.status.setText(_fftr(text+' Método: '+i['method']+'. Cian: resultado CAD.'))
        except Exception as exc:self.status.setText(_fftr(str(exc)));message(exc);report(exc)
    def accept(self):
        for w in self.fields:w.interpretText()
        if self.cache is None or self.cache[0]!=self.values():self.check();return False
        self.suffix=' — Superficie simplificada' if self.mode.currentIndex()==3 else ' — Caras unificadas'
        return super().accept()
    def tag_result(self,out,s):
        # Re-enable UV routing only if compatible, do not force a complex trim.
        try:
            from freeform_tools_general_edit_object import model
            model(s)
        except Exception:return
        out.addProperty('App::PropertyBool','FFT3DUVEditable','FreeForm Tools 3D').FFT3DUVEditable=True;out.setEditorMode('FFT3DUVEditable',1)

class ReconstructCommand:
    def GetResources(self):return {'Accel':'J, W','Pixmap':os.path.join(common.ICONS,'reconstruct.svg'),'MenuText':_fftr('Unificar / reconstruir caras CAD'),'ToolTip':_fftr('Unifica caras contiguas, reconstruye retículas B-spline y regiones irregulares; simplifica hasta 12 superficies B-spline. J, W.')}
    def IsActive(self):return App.ActiveDocument is not None and common.SESSION is None
    def Activated(self):
        p=None
        try:
            if hasattr(Gui.Control,'activeDialog') and Gui.Control.activeDialog():raise ValueError('Cierra primero el panel de tareas activo.')
            sel=common.selected_one();p=ReconstructPanel(sel.Object,sel.SubElementNames);common.SESSION=p;Gui.Control.showDialog(p);p.activate()
        except Exception as exc:
            if p is not None:p.cleanup()
            message(exc);report(exc)
Gui.addCommand('FFT3D_ReconstructFaces',ReconstructCommand())
