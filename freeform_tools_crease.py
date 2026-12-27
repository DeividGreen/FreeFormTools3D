"""FreeCAD task panel for selective constant- and variable-radius CAD crease blends."""
from freeform_tools_i18n import text as _fftr, texts as _fflist, add_choices as _ffchoices, choice as _ffchoice
import os,time
from PySide import QtCore
from freeform_tools_crease_limit import search_limit,search_extremes,search_face_limits
from freeform_tools_crease_preview import LiveFilletPreview
from freeform_tools_crease_handles import RadiusHandles
import FreeCAD as App
import FreeCADGui as Gui
from pivy import coin
import freeform_tools_commands as common
from freeform_tools_commands import QtWidgets, MovePanel, message, report
from freeform_tools_cap_panel import LocalPanel
from freeform_tools_general_edit_object import CAD as EditCAD
from freeform_tools_crease_core import selection, blend, variable_edge, checked_blend
from freeform_tools_crease_joint import combine
from freeform_tools_crease_edges import search_edges,combine_edges

class CAD(EditCAD):
    def fillet_warnings(self,s):
        return self.solid_bop(s)

    def fillet(self,s,ids,r):
        # Work on an independent copy; preserve the original document object.
        copy=s.copy()
        return copy.makeFillet(float(r),[copy.Edges[i] for i in ids])

    def fillet_variable(self,s,index,r1,r2):
        copy=s.copy()
        # FreeCAD 26.3 TopoShape.makeFillet(radius1, radius2, edgeList).
        # Do not silently fall back to a constant radius on older builds.
        try:return copy.makeFillet(float(r1),float(r2),[copy.Edges[index]])
        except TypeError as exc:raise ValueError('Esta versión de FreeCAD no admite makeFillet con dos radios: '+str(exc)) from exc

    def fillet_mixed(self,s,radii):
        # Part::Fillet supports a distinct pair per edge. A fresh, hidden,
        # unsavable document avoids mutating or recomputing the source.
        active=App.ActiveDocument
        doc=App.newDocument('FFT3D_FilletTrial','FFT3D Fillet Trial',True,True)
        try:
            if active is not None:App.setActiveDocument(active.Name)
            source=doc.addObject('Part::Feature','Source');source.Shape=s.copy()
            f=doc.addObject('Part::Fillet','Blend');f.Base=source
            f.Edges=[(i+1,float(r),float(r)) for i,r in sorted(radii.items())]
            doc.recompute()
            if f.Shape.isNull() or 'Invalid' in f.State or 'Error' in f.State:
                raise ValueError('No se pudo combinar el redondeo.')
            return f.Shape.copy()
        finally:
            App.closeDocument(doc.Name)
            if active is not None:App.setActiveDocument(active.Name)

class CreasePanel(LocalPanel):
    suffix=' — Suavizado de aristas'
    def __init__(self,o,names):
        layout=self.setup(o,tuple(names),'Suavizado de aristas','')
        self.whole=not names;self.names=tuple(names) if names else tuple("Edge%d"%(i+1) for i in range(len(self.source.Edges)));self.cad=CAD();self.selection_cache=None;self.limit=None;self.searching=False
        from freeform_tools_cad_input_recovery import prepare_native,map_names
        self.source,self.preparation_notes=prepare_native(self.original_source)
        if self.source is not self.original_source:
            requested=[]
            for name in self.names:
                item=self.original_source.getElement(name)
                if item.ShapeType=='Edge':requested.append(name)
                elif item.ShapeType=='Face':
                    requested.extend('Edge%d'%(i+1) for i,e in enumerate(self.original_source.Edges) if any(e.isSame(x) for x in item.Edges))
                else:raise ValueError('Selecciona caras o aristas.')
            # Pole edges have no physical crease to round.
            requested=tuple(n for n in dict.fromkeys(requested) if self.original_source.getElement(n).Length>1e-10)
            self.names=map_names(self.original_source,self.source,requested,multiple=True)
        row=QtWidgets.QFormLayout()
        initial=max(.00001,min(5.,self.source.BoundBox.DiagonalLength*.025))
        self.radius=MovePanel.spin(.00001,1e6,initial,' mm',5,.1)
        self.mode=QtWidgets.QComboBox();self.mode.addItems(_fflist(['Radio constante','Radio variable']));row.addRow(_fftr('Modo'),self.mode)
        self.mode.setToolTip(_fftr('Un radio para todas las aristas o dos radios en una sola arista abierta.'))
        self.end_radius=MovePanel.spin(.00001,1e6,max(.00001,initial*.5),' mm',5,.1)
        row.addRow(_fftr('Radio'),self.radius);row.addRow(_fftr('Radio final'),self.end_radius)
        self.radius_label=row.labelForField(self.radius);self.end_label=row.labelForField(self.end_radius)
        self.radius.setToolTip(_fftr('Tamaño del redondeo en milímetros. Arrastra una flecha azul para cambiarlo.'))
        self.end_radius.setToolTip(_fftr('Tamaño del redondeo en el otro extremo. Arrastra la flecha naranja.'))
        for w in (self.mode,self.radius,self.end_radius):row.labelForField(w).setToolTip(w.toolTip())
        layout.addLayout(row)
        self.swap=QtWidgets.QPushButton(_fftr('Intercambiar radios'));layout.addWidget(self.swap);self.swap.clicked.connect(self.swap_radii)
        self.swap.setToolTip(_fftr('Invierte los radios si el redondeo queda orientado al revés.'))
        self.maximum=QtWidgets.QPushButton(_fftr('Buscar radio máximo'));layout.addWidget(self.maximum);self.maximum.clicked.connect(self.find_limit)
        self.maximum.setToolTip(_fftr('Prueba radios reales hasta encontrar el mayor que funciona en la selección. Puede tardar.'))
        self.minimum_final=QtWidgets.QCheckBox(_fftr('Buscar el mínimo en el extremo final'));layout.addWidget(self.minimum_final)
        self.minimum_final.setToolTip(_fftr('Invierte qué extremo tendrá el radio menor y cuál el mayor.'))
        self.maximum_faces=QtWidgets.QPushButton(_fftr('Buscar máximos por cara'));layout.addWidget(self.maximum_faces);self.maximum_faces.clicked.connect(self.find_face_limits)
        self.maximum_faces.setToolTip(_fftr('Calcula cada cara por separado. Después puedes combinar sus radios.'))
        self.face_report=QtWidgets.QPlainTextEdit();self.face_report.setReadOnly(True);self.face_report.setMaximumHeight(125);layout.addWidget(self.face_report);self.face_report.hide()
        self.combine_faces=QtWidgets.QPushButton(_fftr('Combinar radios por cara'));layout.addWidget(self.combine_faces);self.combine_faces.clicked.connect(self.combine_limits);self.combine_faces.hide()
        self.combine_faces.setToolTip(_fftr('Busca un conjunto de radios distintos que funcione a la vez.'))
        self.face_report_key=None;self.face_records=None
        self.edge_records=None;self.edge_key=None
        self.maximum_edges=QtWidgets.QPushButton(_fftr('Buscar máximos por arista'));layout.addWidget(self.maximum_edges);self.maximum_edges.clicked.connect(self.find_edges)
        self.maximum_edges.setToolTip(_fftr('Comprueba cada arista por separado, incluso al seleccionar el sólido completo.'))
        self.edge_report=QtWidgets.QPlainTextEdit();self.edge_report.setReadOnly(True);self.edge_report.setMaximumHeight(145);layout.addWidget(self.edge_report);self.edge_report.hide()
        self.combine_edges_button=QtWidgets.QPushButton(_fftr('Optimizar redondeos por arista'));layout.addWidget(self.combine_edges_button);self.combine_edges_button.clicked.connect(self.apply_edges);self.combine_edges_button.hide()
        self.combine_edges_button.setToolTip(_fftr('Busca radios distintos compatibles simultáneamente.'))

        self.live_preview=QtWidgets.QCheckBox(_fftr('Vista previa en directo'));self.live_preview.setChecked(True);layout.addWidget(self.live_preview)
        self.live_preview.setToolTip(_fftr('Muestra los contornos y comprueba el radio provisional; rojo si el cálculo falla.'))
        self.limit_text=QtWidgets.QLabel();self.limit_text.setWordWrap(True);layout.addWidget(self.limit_text);self.limit_text.hide()
        self.use_max=QtWidgets.QPushButton(_fftr('Usar máximo comprobado'));layout.addWidget(self.use_max);self.use_max.clicked.connect(self.use_limit);self.use_max.hide();self.use_max.setToolTip(_fftr('Aplica los radios encontrados y muestra el resultado ya comprobado.'))
        advanced=QtWidgets.QToolButton();advanced.setText(_fftr('Opciones avanzadas'));advanced.setCheckable(True);advanced.setToolButtonStyle(QtCore.Qt.ToolButtonTextBesideIcon);advanced.setArrowType(QtCore.Qt.RightArrow);layout.addWidget(advanced)
        self.advanced_panel=QtWidgets.QWidget();opts=QtWidgets.QVBoxLayout(self.advanced_panel);opts.setContentsMargins(0,0,0,0)
        advanced_row=QtWidgets.QFormLayout();self.threshold=MovePanel.spin(.1,90.,5.,' °',2,1.);advanced_row.addRow(_fftr('Ignorar uniones casi lisas'),self.threshold);opts.addLayout(advanced_row)
        self.threshold.setToolTip(_fftr('Omite aristas entre caras que ya son casi lisas. Baja el ángulo para incluir más aristas.'))
        advanced_row.labelForField(self.threshold).setToolTip(self.threshold.toolTip())
        layout.addWidget(self.advanced_panel);self.advanced_panel.hide()
        advanced.toggled.connect(self.advanced_panel.setVisible);advanced.toggled.connect(lambda v:advanced.setArrowType(QtCore.Qt.DownArrow if v else QtCore.Qt.RightArrow))
        self.fields=[self.radius,self.end_radius,self.threshold];self.finish(layout)
        self.handles=RadiusHandles(self);self.live=LiveFilletPreview(self)
        self.live_preview.toggled.connect(self.toggle_live)
        self.minimum_final.toggled.connect(self.redraw)
        self.mode.currentIndexChanged.connect(self.change_mode)
        for w in self.fields:w.valueChanged.connect(self.redraw)
        self.threshold.valueChanged.connect(lambda *_:setattr(self.handles,"drag",None))
        self.change_mode()
        # If only the default angular filter excludes the edges, let the
        # user open Advanced and lower it rather than block the entire panel.
        try:self.selected()
        except ValueError as exc:
            if not str(exc).startswith('No hay crestas compatibles'):raise
    def activate(self):
        self.live.activate();self.handles.activate();super().activate()
    def cleanup(self):
        self.live.cleanup();self.handles.cleanup();super().cleanup()
    def toggle_live(self,enabled):
        if enabled:
            if self.cache is not None and self.cache[0]==self.values():self.live.show(self.cache[1]);self.live.key=None
            else:self.live.requested()
        else:self.live.clear()
    def selected(self):
        key=self.threshold.value()
        if self.selection_cache is None or self.selection_cache[0]!=key:
            self.selection_cache=(key,selection(self.cad,self.source,self.names,key))
        return self.selection_cache[1]
    def change_mode(self,*args):
        variable=self.mode.currentIndex()==1
        self.radius_label.setText(_fftr('Radio inicial' if variable else 'Radio'))
        for w in (self.end_label,self.end_radius,self.swap,self.minimum_final):w.setVisible(variable)
        self.maximum.setText(_fftr('Buscar radios mínimo y máximo' if variable else 'Buscar radio máximo'))
        self.maximum.setToolTip(_fftr('Busca el menor radio de un extremo y el mayor compatible del otro.' if variable else 'Prueba radios reales hasta encontrar el mayor que funciona en la selección. Puede tardar.'))
        self.maximum_faces.setVisible(not variable and sum(n.startswith('Face') for n in self.names)>1)
        self.face_report.setVisible(not variable and self.face_report_key==self.threshold.value())
        self.combine_faces.setVisible(not variable and self.can_combine())
        self.maximum_edges.setVisible(not variable)
        self.edge_report.setVisible(not variable and self.edge_key==self.threshold.value())
        self.combine_edges_button.setVisible(not variable and self.can_edges())
        self.handles.drag=None;self.redraw()
    def swap_radii(self):
        a,b=self.radius.value(),self.end_radius.value();self.radius.setValue(b);self.end_radius.setValue(a)
    def values(self):
        return self.radius.value(),self.threshold.value(),False,self.end_radius.value() if self.mode.currentIndex()==1 else None,False,False
    def limit_key(self):
        a,threshold,_,b,_,_=self.values()
        return (threshold,None if b is None else bool(self.minimum_final.isChecked()))
    def redraw(self,*args):
        if self.cache is not None and 'mixed_radii' in getattr(self,'info',{}) and self.face_records:
            self.face_report.setPlainText('\n'.join([_fftr('Máximos independientes:')]+['%s: %.5f mm'%(n,r) for n,r,_ in self.face_records if r is not None]))
        if self.cache is not None and getattr(self,"info",{}).get("edge_optimized") and self.edge_records:self.write_edges()
        self.cache=None
        if self.live.hidden:self.live.clear()
        if self.limit is not None and self.limit[0]!=self.limit_key():
            self.limit=None;self.limit_text.hide();self.use_max.hide()
        if self.face_report_key!=self.threshold.value():self.face_report_key=None;self.face_records=None;self.face_report.hide();self.combine_faces.hide()
        if self.edge_key!=self.threshold.value():self.edge_records=None;self.edge_key=None;self.edge_report.hide();self.combine_edges_button.hide();self.maximum_edges.setText(_fftr("Buscar máximos por arista"))
        if self.closed or self.overlay is None:return
        self.overlay.removeAllChildren();pick=coin.SoPickStyle();pick.style.setValue(coin.SoPickStyle.UNPICKABLE);self.overlay.addChild(pick)
        light=coin.SoLightModel();light.model.setValue(coin.SoLightModel.BASE_COLOR);self.overlay.addChild(light)
        layer=coin.SoAnnotation();self.overlay.addChild(layer)
        try:
            selected,skipped=self.selected()
            for i,a in selected:self.line(layer,self.source.Edges[i].discretize(Number=65),(1.,.62,.12),3)
            text=_fftr('Aristas seleccionadas: %d. Uniones lisas omitidas: %d.')%(len(selected),len(skipped))
            if self.mode.currentIndex()==1:
                if len(self.names)!=1 or not self.names[0].startswith('Edge'):raise ValueError('Radio variable: selecciona una sola arista abierta.')
                variable_edge(self.cad,self.source,[i for i,_ in selected])
                text+=' '+_fftr('Azul: radio inicial. Naranja: radio final.')
            else:text+=' '+_fftr('Arrastra una flecha azul para cambiar el radio.')
            if self.live_preview.isChecked():
                self.status.setText(text+' '+_fftr('Guía aproximada del redondeo. Calcula el CAD para comprobarlo.'))
            else:self.status.setText(text+' '+_fftr('Calcula la vista CAD para comprobar el redondeo.'))
        except Exception as exc:self.status.setText(_fftr(str(exc)))
        self.handles.draw();self.live.requested()
    def calculate(self):
        s,self.info=blend(self.cad,self.source,self.names,*self.values());return s
    def show_validated(self,s):
        self.live.timer.stop();self.live.probe_timer.stop();self.live.key=None
        self.live.show(s)
        for e in s.Edges:
            try:self.line(self.overlay,e.discretize(Number=41),(.25,.85,.95),2)
            except Exception:continue # degenerate CAD edges have no drawable curve
        i=self.info
        notices=''
        if i.get('source_warnings'):
            notices+='\n'+_fftr('Avisos BOP del original:')+' '+ '; '.join(dict.fromkeys(i['source_warnings']))
        if i.get('warnings'):
            notices+='\n'+_fftr('Avisos BOP del resultado:')+' '+ '; '.join(dict.fromkeys(i['warnings']))
        if 'mixed_radii' in i:
            self.status.setText(_fftr('Redondeo combinado válido. Cian: resultado CAD.')+notices);return
        rad=(_fftr('Radio aplicado: %.6g mm.')%i['radius']) if i['end_radius'] is None else (_fftr('Radios aplicados: %.6g / %.6g mm.')%(i['radius'],i['end_radius']))
        if i['radius']!=i['requested_radius'] or i['end_radius']!=i['requested_end_radius']:
            rad+=' '+_fftr('Se han ajustado los radios solicitados.')
        self.status.setText(_fftr('Redondeo válido. ')+rad+' '+_fftr('Cian: resultado CAD.')+notices)
    def check(self):
        try:
            for w in self.fields:w.interpretText()
            cached=self.cache;self.cache=None;self.redraw();self.cache=cached
            s=cached[1] if cached is not None and cached[0]==self.values() else self.calculate()
            self.cache=(self.values(),s);self.show_validated(s)
        except Exception as exc:
            self.cache=None;self.live.clear();msg=self.failure_message(error=exc);self.status.setText(msg);report(exc);message(msg)
    def find_limit(self):
        if self.searching:return
        for w in self.fields:w.interpretText()
        key=self.limit_key();a,t,_,b,_,_=self.values()
        self.searching=True;self.handles.drag=None;self.live.timer.stop();self.limit=None;self.use_max.hide()
        self.limit_text.setText(_fftr('Buscando un radio válido…'));self.limit_text.show()
        dialog=QtWidgets.QProgressDialog(_fftr('Comprobando radios…'),_fftr('Detener'),0,36 if b is not None else 24,self.form)
        dialog.setWindowModality(QtCore.Qt.WindowModal);dialog.setMinimumDuration(0);dialog.setAutoClose(False);dialog.setAutoReset(False);dialog.show()
        def progress(n):
            dialog.setValue(n);QtWidgets.QApplication.processEvents()
            return not dialog.wasCanceled() and not self.closed
        try:
            if b is None:result=search_limit(self.cad,self.source,self.names,a,t,progress=progress)
            else:result=search_extremes(self.cad,self.source,self.names,a,t,b,minimum_end=int(self.minimum_final.isChecked()),progress=progress)
            if self.closed or key!=self.limit_key():return
            i=result['info']
            if i is None:
                self.limit_text.setText(self.failure_message(search=True,probe=not result['stopped']));return
            self.limit=(key,result)
            text=(_fftr('Mayor radio comprobado: %.5f mm.')%i['radius']) if i['end_radius'] is None else (_fftr('Radios comprobados (inicio / final): %.5f / %.5f mm.')%(i['radius'],i['end_radius']))
            if b is not None:text+=' '+_fftr('Mínimo buscado en un extremo; máximo compatible en el otro.')
            if result['stopped'] or (b is None and result['failed_at'] is None):text+=' '+_fftr('Búsqueda limitada; podría admitir otros radios.')
            self.limit_text.setText(text);self.use_max.setText(_fftr('Usar radios comprobados' if b is not None else 'Usar máximo comprobado'));self.use_max.show()
        except Exception as exc:
            msg=self.failure_message(search=True,probe=False,error=exc);self.limit_text.setText(msg);report(exc);message(msg)
        finally:dialog.close();dialog.deleteLater();self.searching=False
    def find_face_limits(self):
        if self.searching or self.mode.currentIndex()!=0:return
        for w in self.fields:w.interpretText()
        a,t,*_=self.values();self.searching=True;self.live.timer.stop();self.handles.drag=None
        dialog=QtWidgets.QProgressDialog(_fftr('Comprobando cada cara…'),_fftr('Detener'),0,96,self.form)
        dialog.setWindowModality(QtCore.Qt.WindowModal);dialog.setMinimumDuration(0);dialog.setAutoClose(False);dialog.setAutoReset(False);dialog.show()
        def progress(n):
            dialog.setValue(n);QtWidgets.QApplication.processEvents()
            return not dialog.wasCanceled() and not self.closed
        try:
            records=search_face_limits(self.cad,self.source,self.names,a,t,progress=progress)
            if self.closed or self.threshold.value()!=t or self.mode.currentIndex()!=0:return
            lines=[_fftr('Máximos independientes:')]
            for name,r,status in records:
                if status=='pending':value=_fftr('Pendiente')
                elif r is None:value=_fftr('Sin radio comprobado')
                else:value='%.5f mm'%r+(' '+_fftr('(búsqueda limitada)') if status=='limited' else '')
                lines.append(name+': '+value)
            self.face_report_key=t;self.face_records=records
            if not self.can_combine():lines.append(_fftr('Para combinar, selecciona solo caras con radio comprobado.'))
            self.face_report.setPlainText('\n'.join(lines));self.face_report.show();self.combine_faces.setVisible(self.can_combine())
        except Exception as exc:report(exc);message(exc)
        finally:dialog.close();dialog.deleteLater();self.searching=False
    def can_combine(self):
        return bool(self.face_records and self.face_report_key==self.threshold.value()
                    and all(n.startswith('Face') for n in self.names)
                    and all(r is not None for _,r,_ in self.face_records))
    def combine_limits(self):
        if self.searching or self.mode.currentIndex()!=0 or not self.can_combine():return
        t=self.threshold.value();self.redraw();self.searching=True;self.handles.drag=None;self.live.clear()
        dialog=QtWidgets.QProgressDialog(_fftr('Combinando radios…'),_fftr('Detener'),0,48,self.form)
        dialog.setWindowModality(QtCore.Qt.WindowModal);dialog.setMinimumDuration(0);dialog.setAutoClose(False);dialog.setAutoReset(False);dialog.show()
        def progress(n):
            dialog.setValue(n);QtWidgets.QApplication.processEvents()
            return not dialog.wasCanceled() and not self.closed
        try:
            result=combine(self.cad,self.source,self.names,self.face_records,t,progress=progress)
            if self.closed or t!=self.threshold.value() or self.mode.currentIndex()!=0:return
            if result['shape'] is None:
                self.status.setText(_fftr('No se encontró una combinación válida para todas las caras.'));return
            m=result['radii'];shape=result['shape']
            self.info=dict(mixed_radii=m,mixed_caps=result['caps'],end_radius=None,warnings=result['warnings'],source_warnings=result['source_warnings'])
            self.cache=(self.values(),shape)
            self.show_validated(shape)
            lines=[_fftr('Máximos independientes:')]
            lines.extend('%s: %.5f mm'%(n,r) for n,r,_ in self.face_records)
            lines.append(_fftr('Radios de la combinación comprobada:'))
            for n,ids in result['groups'].items():
                values=[m[i] for i in ids];lo,hi=min(values),max(values)
                lines.append('%s: %.5f mm'%(n,lo) if lo==hi else '%s: %.5f–%.5f mm'%(n,lo,hi))
            lines.extend('Edge%d: %.5f mm'%(i+1,r) for i,r in sorted(m.items()))
            if result['stopped']:lines.append(_fftr('Búsqueda limitada; podría admitir otros radios.'))
            self.face_report.setPlainText('\n'.join(lines))
        except Exception as exc:report(exc);message(exc)
        finally:dialog.close();dialog.deleteLater();self.searching=False
    def can_edges(self):
        return bool(self.edge_records and self.edge_key==self.threshold.value() and all(r is not None for _,r,_ in self.edge_records))
    def write_edges(self,mapping=None,stopped=False):
        lines=[_fftr('Máximos independientes:')]
        for name,r,status in self.edge_records:
            value=(_fftr('Pendiente') if status=='pending' else _fftr('Sin radio comprobado')) if r is None else '%.5f mm'%r
            if status=='limited' and r is not None:value+=' '+_fftr('(búsqueda limitada)')
            if mapping is not None:
                i=int(name[4:])-1
                if i in mapping:value+=' → %.5f mm'%mapping[i]
            lines.append(name+': '+value)
        if mapping is None and not self.can_edges():lines.append(_fftr('Faltan radios comprobados; no se omitirán aristas automáticamente.'))
        if stopped:lines.append(_fftr('Búsqueda limitada; podría admitir otros radios.'))
        self.edge_report.setPlainText('\n'.join(lines));self.edge_report.show()
        self.maximum_edges.setText(_fftr('Continuar búsqueda por arista' if any(status=='pending' for _,_,status in self.edge_records) else 'Buscar máximos por arista'))
    def edge_job(self,combining):
        if self.searching or self.mode.currentIndex()!=0 or (combining and not self.can_edges()):return
        a,t,*_=self.values();self.redraw();self.searching=True;self.handles.drag=None;self.live.clear()
        dialog=QtWidgets.QProgressDialog(_fftr('Optimizando redondeos…' if combining else 'Comprobando cada arista…'),_fftr('Detener'),0,64 if combining else 192,self.form)
        dialog.setWindowModality(QtCore.Qt.WindowModal);dialog.setMinimumDuration(0);dialog.setAutoClose(False);dialog.setAutoReset(False);dialog.show()
        def progress(n):
            dialog.setValue(n);QtWidgets.QApplication.processEvents()
            return not dialog.wasCanceled() and not self.closed
        try:
            if combining:
                result=combine_edges(self.cad,self.source,self.names,self.edge_records,t,progress=progress)
                if self.closed or t!=self.threshold.value():return
                if result['shape'] is None:
                    self.status.setText(_fftr('No se encontró una combinación válida para todas las aristas.'));return
                m=result['radii'];shape=result['shape'];self.info=dict(mixed_radii=m,mixed_caps=result['caps'],end_radius=None,edge_optimized=True,warnings=result['warnings'],source_warnings=result['source_warnings'])
                self.cache=(self.values(),shape);self.show_validated(shape);self.write_edges(m,result['stopped'])
            else:
                previous=self.edge_records if self.edge_key==t and self.edge_records and any(status=='pending' for _,_,status in self.edge_records) else None
                records=search_edges(self.cad,self.source,self.names,a,t,progress=progress,previous=previous)
                if self.closed or t!=self.threshold.value():return
                self.edge_records=records;self.edge_key=t;self.write_edges();self.combine_edges_button.setVisible(self.can_edges())
        except Exception as exc:report(exc);self.status.setText(_fftr(str(exc).split('\n')[0]))
        finally:dialog.close();dialog.deleteLater();self.searching=False
    def find_edges(self):self.edge_job(False)
    def apply_edges(self):self.edge_job(True)
    def failure_message(self,search=False,probe=True,error=None):
        prefix=_fftr('No se encontró un radio válido en esta búsqueda.' if search else 'No se pudo redondear con el radio solicitado.')
        names=', '.join(self.names[:5])+('…' if len(self.names)>5 else '')
        detail=str(error or '')
        if detail.startswith('El sólido original no supera BOP'):
            return _fftr('El sólido original no supera la validación BOP.')+'\n'+detail.partition('BOP validation: ')[2][:500]
        if detail.startswith(('Radio variable:','No hay crestas compatibles','No se pudo medir')):
            return _fftr(detail.split('\n')[0])
        if len(self.names)==1 and self.names[0].startswith('Edge'):
            return prefix+' '+self.names[0]+'.'
        # Bounded diagnostic probes. A failed isolated edge is evidence at
        # this tested radius, never proof that every radius is impossible.
        if probe:
            try:
                a,t,_,b,_,_=self.values();ids=[i for i,_ in self.selected()[0]]
                if b is None and len(ids)>1:
                    radius=min(a,.01) if search else a
                    start=time.monotonic();failed=[];tested=0
                    for i in ids[:4]:
                        if time.monotonic()-start>3.:break
                        tested+=1
                        try:checked_blend(self.cad,self.source,[i],radius,None)
                        except Exception:failed.append('Edge%d'%(i+1))
                    if failed:
                        return prefix+' '+(_fftr('Tampoco funciona por separado a %.5g mm:')%radius)+' '+', '.join(failed)+'.'
                    if tested==len(ids):
                        return prefix+' '+(_fftr('Las aristas funcionan por separado a %.5g mm.')%radius)
            except Exception:pass
        return prefix+' '+_fftr('Selección:')+' '+names+'.'
    def use_limit(self):
        if self.limit is None or self.limit[0]!=self.limit_key():return
        result=self.limit[1];i=result['info']
        for field,value in ((self.radius,i['radius']),(self.end_radius,i['end_radius'])):
            if value is not None:
                old=field.blockSignals(True);field.setValue(value);field.blockSignals(old)
        self.redraw();self.info=i;self.cache=(self.values(),result['shape']);self.show_validated(result['shape'])
    def accept(self):
        if self.searching:return False
        # Always show the actual applied radii before acceptance in variable mode.
        try:
            for w in self.fields:w.interpretText()
            if self.cache is None or self.cache[0]!=self.values():
                self.check()
                if self.cache is None or self.mode.currentIndex()==1:return False
        except Exception as exc:message(exc);report(exc);return False
        self.live.clear()
        return super().accept()
    def tag_result(self,out,s):
        i=self.info
        if i.get('warnings'):
            from freeform_tools_organic_policy import store_warnings
            store_warnings(out,i['warnings'],merge=True)
        if 'mixed_radii' in i:
            out.addProperty('App::PropertyStringList','FFT3DEdgeRadii','FreeForm Tools 3D');out.FFT3DEdgeRadii=['Edge%d: %.5f mm'%(k+1,v) for k,v in sorted(i['mixed_radii'].items())];out.setEditorMode('FFT3DEdgeRadii',1)
            props=[]
        else:props=[('FFT3DRequestedRadius',i['requested_radius']),('FFT3DAppliedRadius',i['radius'])]
        if i['end_radius'] is not None:props.extend([('FFT3DRequestedEndRadius',i['requested_end_radius']),('FFT3DAppliedEndRadius',i['end_radius'])])
        for name,value in props:
            out.addProperty('App::PropertyLength',name,'FreeForm Tools 3D');setattr(out,name,value);out.setEditorMode(name,1)
        # Only tag as UV-editable if the reconstructed topology is compatible.
        # A rolling-ball blend can introduce nonrectangular trimmed surfaces.
        try:
            from freeform_tools_general_edit_object import model
            model(s)
        except Exception:return
        out.addProperty('App::PropertyBool','FFT3DUVEditable','FreeForm Tools 3D').FFT3DUVEditable=True;out.setEditorMode('FFT3DUVEditable',1)

class CreaseCommand:
    def GetResources(self):return {'Accel':'J, Q','Pixmap':os.path.join(common.ICONS,'crease.svg'),'MenuText':_fftr('Suavizado de aristas'),'ToolTip':_fftr('Redondea aristas rectas o curvas. Selecciona aristas, caras o el sólido completo. J, Q.')}
    def IsActive(self):return App.ActiveDocument is not None and common.SESSION is None
    def Activated(self):
        p=None
        try:
            if hasattr(Gui.Control,'activeDialog') and Gui.Control.activeDialog():raise ValueError('Cierra primero el panel de tareas activo.')
            sel=common.selected_one();p=CreasePanel(sel.Object,sel.SubElementNames);common.SESSION=p;from freeform_tools_ui_help import compact_panel;compact_panel(p);Gui.Control.showDialog(p);p.activate()
        except Exception as exc:
            if p is not None:p.cleanup()
            message(exc);report(exc)

Gui.addCommand('FFT3D_CreaseSmooth',CreaseCommand())
