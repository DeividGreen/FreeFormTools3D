"""Mesh inspection and repair tasks. Source objects are never edited."""
from freeform_tools_object_label import source_label
import os
import traceback
import numpy as np
import FreeCAD as App
import FreeCADGui as Gui
from pivy import coin
import freeform_tools_commands as common
from freeform_tools_commands import QtWidgets, QtCore
from freeform_tools_build import DEVELOPMENT
from freeform_tools_i18n import text as tr
from freeform_tools_mesh_cad import is_mesh, native_arrays, world_placement, signature, facet_ids, verified_native
from freeform_tools_mesh_inspect import inspect, weld_tolerance
from freeform_tools_mesh_repair import candidates, face_delta
from freeform_tools_mesh_exact import audit_facets

CATEGORIES = {
    'open_edges': ('Aristas abiertas', (1.,.72,.05)),
    'nonmanifold_edges': ('Aristas no manifold', (1.,.12,.15)),
    'orientation_edges': ('Orientación incoherente', (.15,.65,1.)),
    'duplicate_faces': ('Facetas duplicadas', (.96,.45,.16)),
    'degenerate_faces': ('Facetas degeneradas', (1.,.48,.15)),
    'duplicate_vertices': ('Vértices duplicados', (.1,.9,.65)),
    'unused_vertices': ('Vértices sin usar', (.7,.7,.7)),
    'vertex_fans': ('Abanicos de vértices desconectados', (1.,.15,.42)),
    'near_boundary_pairs': ('Uniones de frontera casi coincidentes', (.1,1.,.85)),
    'inverted_shell': ('Envolvente invertida', (.15,.45,1.)),
    'intersections': ('Autointersecciones confirmadas', (.85,.2,1.)),
    'suspected_intersections': ('Facetas sospechosas (aviso nativo)', (.6,.4,1.)),
}


def native_inspect(mesh,p,f):
    r=inspect(p,f)
    labels=None
    if r.components>1:
        from freeform_tools_mesh_union import face_components
        labels=face_components(f)
        _,counts=np.unique(labels,return_counts=True)
        sizes=sorted(counts.tolist(),reverse=True)
        r.component_note='Component facet counts: '+', '.join(map(str,sizes[:32]))+(' …' if len(sizes)>32 else '')
    try:
        bad=bool(mesh.hasSelfIntersections())
        if not bad:
            r.intersection_status='native_clear'
        else:
            ids=facet_ids(mesh.getSelfIntersections(),len(f))
            r.defects['suspected_intersections']=('face',np.asarray(ids,dtype=int))
            if not ids:
                r.intersection_status='inconclusive';r.intersection_note='Native warning without facet indices.'
            else:
                audit=audit_facets(p,f,ids,max_pairs=50000,max_seconds=12.,max_hits=32)
                pairs=np.asarray(audit.get('intersections',[]),dtype=int).reshape(-1,2)
                if labels is not None and len(pairs):
                    cross=int(np.count_nonzero(labels[pairs[:,0]]!=labels[pairs[:,1]]))
                    r.component_note+='\nConfirmed pairs (possibly partial): %d between components, %d within components.'%(cross,len(pairs)-cross)
                hits=pairs.ravel()
                r.defects['intersections']=('face',np.unique(hits))
                r.intersection_status=audit['status'];r.intersection_note=str(audit)
                if audit['status']=='clear':r.defects['suspected_intersections']=('face',np.empty(0,dtype=int))
    except Exception as exc:
        r.intersection_status='inconclusive';r.intersection_note=str(exc)
    try:
        r.native_note='FreeCAD: isSolid=%s · nonManifold=%s · inconsistent normals=%s' % (mesh.isSolid(),mesh.hasNonManifolds(),mesh.countNonUniformOrientedFacets())
    except Exception as exc:r.native_note='FreeCAD: '+str(exc)
    return r


def summary(r):
    status={'global_clear':'Auditoría exacta global completa: sin contactos indebidos.', 'native_clear':'Sin intersecciones detectadas por FreeCAD.', 'clear':'Aviso nativo no confirmado por auditoría exacta de las facetas señaladas.', 'intersection':'Autointersecciones confirmadas (lista posiblemente parcial).', 'inconclusive':'Comprobación de intersecciones no concluyente.', 'not_checked':'Intersecciones no comprobadas.'}
    lines=[tr('%d vértices · %d triángulos')%(len(r.points),len(r.faces)),
           tr('Componentes conectados')+': '+str(r.components),tr('Contornos abiertos conectados')+': '+str(r.boundary_groups),
           'Euler: %d'%r.euler, tr('Área de malla')+': %.9g mm²'%r.area,
           tr('Volumen orientado (solo fiable si la malla está cerrada)')+': %.9g mm³'%r.signed_volume]
    lines.extend(tr(CATEGORIES[k][0])+': '+str(n) for k,n in r.counts.items())
    lines.extend((tr(status[r.intersection_status]),r.intersection_note,r.native_note,r.component_note))
    if r.clean_topology and r.intersection_status in ('clear','native_clear','global_clear'):
        lines.append(tr('Topología cerrada y orientada; no se detectaron intersecciones en las comprobaciones realizadas.'))
    elif r.components != 1:lines.append(tr('La reconstrucción BRep actual requiere un único componente.'))
    elif r.signed_volume<=0:lines.append(tr('Volumen orientado no positivo.'))
    return '\n'.join(x for x in lines if x)


def _wire_group(points,faces,report,enabled):
    group=coin.SoSeparator();pick=coin.SoPickStyle();pick.style.setValue(coin.SoPickStyle.UNPICKABLE);group.addChild(pick)
    for key in enabled:
        kind,ids=report.defects[key]
        if not len(ids):continue
        # All marked elements are retained in report. For very large defect sets
        # display a deterministic sample to keep Coin3D responsive.
        ids=ids[::max(1,(len(ids)+19999)//20000)]
        sub=coin.SoSeparator();mat=coin.SoBaseColor();mat.rgb.setValue(*({'repaired_added':(.15,1.,.45),'repaired_removed':(1.,.45,.15)}[key] if key in ('repaired_added','repaired_removed') else CATEGORIES[key][1]));sub.addChild(mat)
        light=coin.SoLightModel();light.model.setValue(coin.SoLightModel.BASE_COLOR);sub.addChild(light)
        style=coin.SoDrawStyle();style.lineWidth.setValue(3.);style.pointSize.setValue(9.);sub.addChild(style)
        if kind=='face':
            tris=faces[ids]; edges=np.stack((tris[:,[0,1]],tris[:,[1,2]],tris[:,[2,0]]),axis=1).reshape(-1,2)
            markers=np.unique(tris)
        elif kind=='edge':edges=ids;markers=np.unique(ids)
        else:edges=np.empty((0,2),dtype=int);markers=ids
        # Use local arrays of marked coordinates, not full source meshes per category.
        if len(edges):
            lines=coin.SoSeparator();coords=coin.SoCoordinate3();xyz=points[edges].reshape(-1,3)
            coords.point.setValues(0,len(xyz),list(map(tuple,xyz.tolist())));lines.addChild(coords)
            wire=coin.SoLineSet();wire.numVertices.setValues(0,len(edges),[2]*len(edges));lines.addChild(wire);sub.addChild(lines)
        if len(markers):
            dots=coin.SoSeparator();coords=coin.SoCoordinate3();xyz=points[markers]
            coords.point.setValues(0,len(xyz),list(map(tuple,xyz.tolist())));dots.addChild(coords)
            node=coin.SoPointSet();node.numPoints.setValue(len(xyz));dots.addChild(node);sub.addChild(dots)
        group.addChild(sub)
    return group


class MeshInspectionPanel:
    def __init__(self,obj,repair=False):
        self.obj=obj;self.doc=obj.Document;self.name=obj.Name;self.repair_mode=True
        self.root=Gui.activeDocument().activeView().getSceneGraph();self.overlay=None
        self.closed=False;self.busy=False;self.report=None;self.digest=None;self.output=None
        self.form=QtWidgets.QWidget();self.form.setWindowTitle(tr('Inspeccionar y reparar malla'))
        layout=QtWidgets.QVBoxLayout(self.form)
        label=QtWidgets.QLabel(tr('Malla de origen')+' · '+source_label(obj));label.setWordWrap(True);layout.addWidget(label)
        self.scan=QtWidgets.QPushButton(tr('Analizar malla'));self.scan.clicked.connect(self.run_inspection);layout.addWidget(self.scan)
        self.status=QtWidgets.QLabel(tr('Listo para analizar.'));self.status.setWordWrap(True);layout.addWidget(self.status)
        self.checks={}
        for k,(name,color) in CATEGORIES.items():
            cb=QtWidgets.QCheckBox(tr(name));cb.setChecked(True);cb.setEnabled(False);cb.toggled.connect(self.redraw)
            # Color of label matches the defect overlay (color visible also in dark UI).
            rgb=tuple(round(c*255) for c in color);cb.setStyleSheet('QCheckBox { color: rgb(%d,%d,%d); }'%rgb)
            layout.addWidget(cb);self.checks[k]=cb
        self.info=QtWidgets.QPlainTextEdit();self.info.setReadOnly(True);self.info.setMinimumHeight(155);layout.addWidget(self.info)
        self.repair=QtWidgets.QPushButton(tr('Reparar una copia'));self.repair.clicked.connect(self.run_repair);self.repair.setEnabled(False)
        layout.addWidget(self.repair)
        self.cancel_repair=QtWidgets.QPushButton(tr("Cancelar reparación"));self.cancel_repair.setVisible(False)
        self.cancel_repair.clicked.connect(self.request_cancel);layout.addWidget(self.cancel_repair)
        self.focus=QtWidgets.QPushButton(tr('Centrar defectos visibles'));self.focus.clicked.connect(self.focus_defects);self.focus.setEnabled(False);layout.addWidget(self.focus)
        self.show_changes=QtWidgets.QCheckBox(tr('Mostrar regiones reparadas'));self.show_changes.setEnabled(False);self.show_changes.setToolTip(tr('Verde: facetas añadidas o modificadas. Naranja: facetas originales retiradas.'));self.show_changes.toggled.connect(self.redraw);layout.addWidget(self.show_changes)
        self.change_report=None;self.change_removed=None
        self.export=None
        if DEVELOPMENT:
            self.export=QtWidgets.QPushButton(tr('Guardar informe de inspección'));self.export.clicked.connect(self.save_report);self.export.setEnabled(False);layout.addWidget(self.export)

    def getStandardButtons(self):
        b=QtWidgets.QDialogButtonBox.Close
        return int(getattr(b,'value',b))

    def guard(self):
        if self.closed or App.ActiveDocument!=self.doc or self.doc.getObject(self.name)!=self.obj:
            raise ValueError(tr('El documento original no está activo.'))
        if self.digest is not None and signature(self.obj,inspection=True)!=self.digest:
            raise ValueError(tr('La malla ha cambiado. Repite el análisis.'))

    def local_mesh(self):
        mesh=self.obj.Mesh.copy();mesh.Placement=App.Placement();return mesh

    def clear_overlay(self):
        if self.overlay is not None:
            try:self.root.removeChild(self.overlay)
            finally:self.overlay=None

    def redraw(self,*args):
        if self.closed or self.busy or self.report is None:return
        try:
            self.clear_overlay();self.guard()
            if self.output is not None:
                if not self.show_changes.isChecked() or self.change_report is None:return
                placement=world_placement(self.obj)
                root=coin.SoSeparator()
                for report,key in ((self.change_report,'repaired_added'),(self.change_removed,'repaired_removed')):
                    if report is None:continue
                    vectors=[placement.multVec(App.Vector(*v)) for v in report.points.tolist()]
                    world=np.asarray([(v.x,v.y,v.z) for v in vectors])
                    root.addChild(_wire_group(world,report.faces,report,[key]))
                self.overlay=root;self.root.addChild(root);return
            enabled=[k for k,cb in self.checks.items() if cb.isChecked() and len(self.report.defects[k][1])]
            if not enabled:return
            placement=world_placement(self.obj)
            vectors=[placement.multVec(App.Vector(*v)) for v in self.report.points.tolist()]
            world=np.asarray([(v.x,v.y,v.z) for v in vectors])
            self.overlay=_wire_group(world,self.report.faces,self.report,enabled);self.root.addChild(self.overlay)
        except Exception as exc: self.status.setText(tr('No se pudo mostrar la previsualización.')+' '+str(exc))

    def focus_defects(self,*args):
        if self.busy or self.report is None:return
        try:
            self.guard();ids=[]
            for k,cb in self.checks.items():
                if not cb.isChecked():continue
                kind,v=self.report.defects[k]
                if len(v):ids.extend((self.report.faces[v] if kind=='face' else v).ravel())
            if not ids:return
            p=self.report.points[np.unique(ids)];placement=world_placement(self.obj)
            vectors=[placement.multVec(App.Vector(*xyz)) for xyz in p.tolist()]
            corners=np.array([(v.x,v.y,v.z) for v in vectors])
            center=(corners.min(0)+corners.max(0))*.5
            size=max(float(np.linalg.norm(np.ptp(corners,axis=0)))*1.5,float(np.linalg.norm(np.ptp(self.report.points,axis=0)))*.025,1e-6)
            view=Gui.activeDocument().activeView();cam=view.getCameraNode();forward=view.getCameraOrientation().multVec(App.Vector(0,0,-1))
            distance=float(cam.focalDistance.getValue())
            if hasattr(cam,'height'):cam.height.setValue(size)
            elif hasattr(cam,'heightAngle'):
                import math
                distance=max(size/(2*math.tan(float(cam.heightAngle.getValue())/2)),1e-6)
                cam.focalDistance.setValue(distance)
            target=App.Vector(*center)-forward*distance
            cam.position.setValue(target.x,target.y,target.z)
        except Exception as exc:self.status.setText(tr('No se pudo centrar la vista.')+' '+str(exc))

    def set_busy(self,value):
        self.busy=value;self.scan.setEnabled(not value and self.output is None);self.focus.setEnabled(not value and self.report is not None and self.output is None);self.repair.setEnabled(not value and self.report is not None and self.output is None)
        if self.export is not None:self.export.setEnabled(not value and self.report is not None)

    def run_inspection(self,*args):
        if self.busy or self.closed:return
        self.set_busy(True);self.report=None;self.digest=None;self.clear_overlay();self.status.setText(tr('Analizando malla'))
        try:
            self.guard();self.digest=signature(self.obj,inspection=True);mesh=self.local_mesh();p,f=native_arrays(mesh)
            self.report=native_inspect(mesh,p,f);self.guard();self.info.setPlainText(summary(self.report))
            for k,cb in self.checks.items():
                count=len(self.report.defects[k][1]);cb.setText(tr(CATEGORIES[k][0])+' · '+str(count));cb.setEnabled(bool(count))
                cb.setToolTip(tr('Visualización muestreada si hay más de 20000 elementos.'))
            self.status.setText(tr('Inspección finalizada. Gira la vista para localizar los defectos.'))
        except Exception as exc:
            self.report=None;self.status.setText(str(exc));common.report(traceback.format_exc())
        finally:self.set_busy(False)
        self.redraw()

    def offer_openscad(self):
        # Called lazily only for an admissible multi-shell union after the other engines fail.
        from freeform_tools_openscad import supported, install_portable, cache_root, install_dir, portable_executable, VERSION
        if not supported():
            raise RuntimeError(tr('La integración automática está disponible en Windows x64. Instale OpenSCAD desde https://openscad.org/downloads.html'))
        root=cache_root()
        existing=portable_executable(root)
        if existing:return existing
        parent=Gui.getMainWindow()
        answer=QtWidgets.QMessageBox.question(parent,'FreeForm Tools 3D',
            tr('Para continuar con la unión de envolventes puede utilizarse OpenSCAD. ¿Desea descargar e integrar la versión portátil oficial?')+
            '\n\nOpenSCAD '+VERSION+' · 21 MB · https://files.openscad.org/\n'+
            tr('Se comprobará SHA-256 antes de ejecutarlo. No requiere permisos de administrador ni modifica la seguridad de Windows. La malla no se envía a Internet.')+
            '\n\n'+tr('Directorio de integración:')+'\n'+str(install_dir(root)),
            QtWidgets.QMessageBox.Yes|QtWidgets.QMessageBox.No,QtWidgets.QMessageBox.No)
        if answer!=QtWidgets.QMessageBox.Yes:
            raise InterruptedError(tr('Descarga de OpenSCAD no autorizada.'))
        dialog=QtWidgets.QProgressDialog(tr('Integrando OpenSCAD…'),tr('Cancelar'),0,100,parent)
        dialog.setWindowTitle('FreeForm Tools 3D');dialog.setWindowModality(QtCore.Qt.WindowModal)
        dialog.setMinimumDuration(0);dialog.setAutoClose(False);dialog.setAutoReset(False);dialog.show()
        def progress(phase,done,total):
            labels={'download':'Descargando OpenSCAD…','extract':'Extrayendo OpenSCAD…','probe':'Comprobando OpenSCAD…'}
            dialog.setLabelText(tr(labels[phase]));dialog.setValue(int(100*done/max(1,total)))
            QtWidgets.QApplication.processEvents()
            return not dialog.wasCanceled()
        try:
            exe=install_portable(root,progress=progress)
        except InterruptedError:
            dialog.close()
            self.status.setText(tr('Integración de OpenSCAD cancelada.'))
            raise
        except Exception as exc:
            dialog.close()
            detail=tr('No se pudo integrar OpenSCAD.')+'\n'+str(exc)+'\n\n'+tr('Directorio de integración:')+' '+str(root)
            common.report(detail+'\n'+traceback.format_exc())
            self.status.setText(detail)
            QtWidgets.QMessageBox.warning(parent,'FreeForm Tools 3D',detail)
            raise
        finally:dialog.close()
        self.guard()
        App.Console.PrintMessage('FreeForm Tools 3D: OpenSCAD portable ready: '+str(exe)+'\n')
        QtWidgets.QMessageBox.information(parent,'FreeForm Tools 3D',
            tr('OpenSCAD portátil instalado correctamente.')+'\n\n'+
            tr('Directorio de integración:')+'\n'+str(install_dir(root)))
        self.guard()
        if getattr(self,'cancel_requested',False):raise InterruptedError(tr('Reparación cancelada.'))
        self.status.setText(tr('OpenSCAD integrado. Continuando reparación…'))
        QtWidgets.QApplication.processEvents()
        return exe

    def request_cancel(self,*args):
        self.cancel_requested=True;self.status.setText(tr("Cancelando al terminar la operación actual…"))

    def run_repair(self,*args):
        if self.busy or self.closed or self.report is None or self.output is not None:return
        self.set_busy(True);self.cancel_requested=False;self.cancel_repair.setVisible(True);self.status.setText(tr('Buscando reparación localizada…'))
        try:
            self.guard();p,f=self.report.points,self.report.faces
            failures=[];accepted=None
            def progress(stage):
                self.status.setText(tr("Reparación en curso")+" · "+tr(stage))
                QtWidgets.QApplication.processEvents()
                if self.cancel_requested:raise InterruptedError(tr("Reparación cancelada."))
                if self.closed or App.ActiveDocument!=self.doc:raise InterruptedError(tr("Documento original no activo."))
            def canonical(points,faces):
                x,inv=np.unique(np.asarray(points,dtype=np.float32),axis=0,return_inverse=True)
                y=inv.ravel()[faces]; y=np.sort(y,axis=1); y=y[np.lexsort(y.T[::-1])];return x,y
            def log_attempt(message):
                if message.startswith('OpenSCAD executable: '):
                    App.Console.PrintMessage('FreeForm Tools 3D: '+message+'\n')
                    failures.append(tr('OpenSCAD localizado.'))
                else:failures.append(message)
            for tag,q,g,changes in candidates(self.report,self.local_mesh(),native_arrays,log_attempt,ensure_openscad=self.offer_openscad,progress=progress):
                progress(tr('Validando candidato de reparación')+' · '+tag)
                try:
                    global_proof=changes.get('global_exact_audit',{})
                    iterative=global_proof.get('status')=='clear' and global_proof.get('complete') is True
                    if iterative:
                        # Native topology remains mandatory. Only an intersection-only
                        # alert may be adjudicated by an exhaustive exact audit.
                        from freeform_tools_mesh_cad import native_mesh, NativeMeshError
                        try:native,note=native_mesh(q,g,inspection=True),''
                        except NativeMeshError as exc:
                            if exc.failures!=('Autointersecciones detectadas por FreeCAD.',) or exc.mesh is None:raise
                            native=exc.mesh;note='Native intersection warning adjudicated by complete exact global audit.'
                    else:native,note=verified_native(q,g,allow_exact=True,inspection=True)
                    a,b=native_arrays(native)
                    x,y=canonical(q,g);u,v=canonical(a,b)
                    if not np.array_equal(x,u) or not np.array_equal(y,v):raise ValueError('Native storage changed the repaired geometry or connectivity.')
                    after=inspect(a,b)
                    if not after.clean_topology:raise ValueError('Native repaired mesh failed independent topology check.')
                    if iterative:
                        # The canonical comparison above is at native precision.
                        # If rounding changed coordinates, audit actual stored geometry.
                        if not np.array_equal(q,q.astype(np.float32).astype(np.float64)) or not np.array_equal(a,a.astype(np.float32).astype(np.float64)):
                            from freeform_tools_mesh_global_audit import audit_global
                            global_proof=audit_global(a,b)
                            if global_proof['status']!='clear' or not global_proof['complete']:raise ValueError('Stored global audit failed: '+str(global_proof))
                            changes=dict(changes,stored_global_exact_audit=global_proof)
                        after.intersection_status='global_clear';after.intersection_note=str(global_proof)
                    else:after.intersection_status='clear' if note else 'native_clear'
                    after.native_note=note or 'FreeCAD native validation passed.' 
                    # Confirm the changed stored facets as well as the candidate before native conversion.
                    removed,added=face_delta(p,f,a,b)
                    if len(added) and not iterative:
                        audit=audit_facets(a,b,added,max_pairs=150000,max_seconds=20.,max_hits=8)
                        if audit['status']!='clear':raise ValueError('Stored changed facets failed exact audit: '+str(audit))
                    changes=dict(changes,method=tag,removed_geometry_faces=len(removed),added_geometry_faces=len(added))
                    accepted=(native,after,changes,removed,added);break
                except Exception as exc:failures.append(tag+' [validation]: '+str(exc)+ (' | '+str(exc.details) if getattr(exc,'details',None) else ''))
            if accepted is None and self.report.clean_topology and self.report.intersection_status in ("clear","native_clear","global_clear"):
                self.status.setText(tr("No se han detectado defectos que reparar."));return
            if accepted is None:raise ValueError('\n'.join(failures) or 'No admissible repair candidate.')
            native,after,changes,removed,added=accepted
            progress("Creando copia reparada");self.guard();out=None;self.doc.openTransaction('FFT3D Repair Mesh')
            try:
                out=self.doc.addObject('Mesh::Feature','FFT3DRepairedMesh');out.Label=source_label(self.obj, log=common.report)+' · '+tr('Malla reparada')
                out.Mesh=native;out.Placement=world_placement(self.obj)
                out.addProperty('App::PropertyLink','SourceMesh','FreeForm Tools 3D');out.SourceMesh=self.obj
                out.addProperty('App::PropertyString','RepairReport','FreeForm Tools 3D')
                out.RepairReport='\n'.join('%s: %s'%(k,v) for k,v in changes.items())+('\nPrevious attempts: '+ ' | '.join(failures) if failures else '')+'\n'+('Area change: %.9g mm² · signed volume change: %.9g mm³'%(after.area-self.report.area,after.signed_volume-self.report.signed_volume))+'\n'+summary(after)
                self.doc.recompute();self.doc.commitTransaction()
            except Exception:
                self.doc.abortTransaction();raise
            self.output=out;self.clear_overlay();self.obj.ViewObject.Visibility=False;out.ViewObject.Visibility=True
            before_text=summary(self.report);self.info.setPlainText(tr('Antes')+'\n'+before_text+'\n\n'+tr('Después')+'\n'+summary(after)+'\n\n'+out.RepairReport.split('\n'+summary(after))[0]+'\n'+tr('Malla original conservada.'))
            self.status.setText(tr('Copia reparada creada. La malla original se conserva oculta.'))
            from dataclasses import replace
            self.change_report=replace(after,defects={'repaired_added':('face',added)})
            self.change_removed=replace(self.report,defects={'repaired_removed':('face',removed)})
            for cb in self.checks.values():cb.setChecked(False);cb.setEnabled(False)
            self.show_changes.setEnabled(bool(len(added) or len(removed)));self.show_changes.setChecked(bool(len(added) or len(removed)))
        except InterruptedError:
            self.status.setText(tr('Reparación cancelada; malla original intacta.'))
        except Exception as exc:
            self.status.setText(tr('Reparación no aceptada; malla original intacta.'));self.info.appendPlainText('\n'+str(exc));common.report(traceback.format_exc())
        finally:self.cancel_repair.setVisible(False);self.set_busy(False);self.redraw()

    def save_report(self,*args):
        if not DEVELOPMENT:return
        try:
            path,_=QtWidgets.QFileDialog.getSaveFileName(self.form,tr('Guardar informe de inspección'),'FFT3D_mesh_inspection.txt','Text (*.txt)')
            if path:
                if not path.lower().endswith('.txt'):path+='.txt'
                with open(path,'w',encoding='utf-8') as fp:fp.write(self.info.toPlainText())
        except Exception as exc:common.message(exc)

    def cleanup(self):
        if self.closed:return
        self.closed=True
        try:self.clear_overlay()
        finally:
            if common.SESSION is self:common.SESSION=None

    def reject(self):
        if self.busy:return False
        self.cleanup();Gui.Control.closeDialog();return True

    def accept(self):return self.reject()


def open_panel(obj,repair=True):
    panel=None
    try:
        if common.SESSION is not None or (hasattr(Gui.Control,'activeDialog') and Gui.Control.activeDialog()):raise ValueError(tr('Cierra primero el panel de tareas activo.'))
        if not is_mesh(obj):raise ValueError(tr('Selecciona una única malla.'))
        panel=MeshInspectionPanel(obj,repair);common.SESSION=panel;from freeform_tools_ui_help import compact_panel;compact_panel(panel);Gui.Control.showDialog(panel);Gui.Selection.clearSelection()
        panel.run_inspection()
    except Exception as exc:
        if panel is not None:panel.cleanup()
        common.message(exc)


class MeshInspectionCommand:
    def __init__(self,repair=False):self.repair=repair
    def GetResources(self):
        return {'Pixmap':os.path.join(common.ICONS,'mesh_repair.svg'),
                'MenuText':tr('Inspeccionar y reparar malla'),
                'ToolTip':tr('Analiza y resalta defectos; repara una copia sin modificar la malla de origen.')}
    def IsActive(self):return App.ActiveDocument is not None and common.SESSION is None
    def Activated(self):
        objects=Gui.Selection.getSelection()
        if len(objects)!=1:common.message(tr('Selecciona una única malla.'));return
        open_panel(objects[0],self.repair)

