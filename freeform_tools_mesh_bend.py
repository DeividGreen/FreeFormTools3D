"""Mesh specialization of the shared interactive Bend panel."""
import numpy as np
import FreeCAD as App
import FreeCADGui as Gui
from freeform_tools_bend import BendPanel
from freeform_tools_commands import vec,message,report,QtCore
from freeform_tools_i18n import text as tr
from freeform_tools_mesh_cad import source_arrays,signature,verified_native,native_arrays
from freeform_tools_mesh_ffd import validate,edge_data,MAX_FACES
from freeform_tools_mesh_axial import mesh_frame,auto_tolerance
from freeform_tools_mesh_bend_recovery import verified_bend
from freeform_tools_mesh_bend_label import source_label


class MeshBendPanel(BendPanel):
    mesh_input=True
    title='Flexión de malla (Bend)'
    check_label='Calcular y validar malla'
    provisional='Vista provisional. Validación de malla pendiente.'

    def __init__(self,obj):
        super().__init__(obj)
        self.preview_timer=QtCore.QTimer(self.form);self.preview_timer.setSingleShot(True)
        self.preview_timer.setInterval(100);self.preview_timer.timeout.connect(self.draw_now)

    def draw_now(self):
        super().redraw()

    def redraw(self,*args):
        # Coalesce expensive updates on densely triangulated meshes; small
        # meshes still respond instantly to the shared manipulators.
        if self.closed or self.overlay is None:return
        if len(self.source[1])>45000 and self.live.isChecked():
            self.preview_timer.start()
        else:
            self.preview_timer.stop();self.draw_now()

    def cleanup(self):
        self.preview_timer.stop();super().cleanup()

    def init_source(self,obj):
        p,f=source_arrays(obj,.05)
        self.volume=validate(p,f)
        self.source=(p,f);self.signature=signature(obj);self.source_note=None
        self.frames=[mesh_frame(p,i) for i in range(3)]
        self.diag=float(np.linalg.norm(np.ptp(p,axis=0)))
        self.bounds=tuple(zip(p.min(0),p.max(0)))
        self.tri=(p,f)
        self.preview_limit=min(MAX_FACES,max(45000,len(f)*2))
        # A bounded wire preview when shading is unchecked or too expensive.
        _,edges,_,_=edge_data(f)
        ids=np.linspace(0,len(edges)-1,min(len(edges),500),dtype=int)
        self.samples=[p[e] for e in edges[ids]]
        self.tolerance=auto_tolerance(p)

    def guard(self):
        if self.closed or App.ActiveDocument!=self.doc or self.doc.getObject(self.obj.Name)!=self.obj:
            raise ValueError('El documento original no está activo.')
        if signature(self.obj)!=self.signature:
            raise ValueError('La geometría original cambió durante la edición.')

    def field_key(self,field):
        key=(tuple(field.base),tuple(field.axis),field.length,field.angle,tuple(field.direction),self.protected_mode())
        if self.free_mode():key+=('free',tuple(tuple(v) for pose in field.planes() for v in pose))
        return key

    def shaded_geometry(self,q,faces,field):
        if self.cache is not None and self.cache[0]==self.field_key(field):
            return native_arrays(self.cache[1])
        return q,faces

    def calculate(self):
        self.preview_timer.stop()
        self.guard()
        if self.free_mode():self.free.commit()
        elif self.protected_mode():self.sections.commit()
        for w in (self.angle,self.radius,self.azimuth):w.interpretText()
        field=self.field()
        key=self.field_key(field)
        self.preview_timer.stop()
        if self.cache is not None and self.cache[0]==key:return self.cache[1:]
        if not field.angle:return None,None
        if self.source_note is None:
            _,self.source_note=verified_native(*self.source,allow_exact=True,log=report)
        mesh,note,info=verified_bend(*self.source,field,tolerance=self.tolerance,log=report)
        p,g=native_arrays(mesh);volume=validate(p,g)
        info.update(volume=volume,volume_error_percent=100*(volume/self.volume-1),
                    note='; '.join(x for x in (self.source_note,note) if x))
        self.cache=key,mesh,info
        return mesh,info

    def check(self,*args):
        try:
            mesh,i=self.calculate()
            if mesh is None:self.status.setText(tr('Sin cambios: no es necesario reconstruir.'));return
            self.draw_now()
            self.status.setText(tr('Malla validada: %d → %d triángulos. Error muestreado %.4g mm. Variación de volumen %.3f %%.')%
                                (len(self.source[1]),mesh.CountFacets,i['error'],i['volume_error_percent'])+
                                ('\n'+'; '.join(tr(w) for w in i['warnings']) if i['warnings'] else '')+
                                ('\n'+i['note'] if i['note'] else ''))
        except Exception as exc:self.status.setText(tr(str(exc)));message(exc);report(exc)

    def accept(self):
        try:
            mesh,i=self.calculate()
            if mesh is not None:
                # Resolve metadata before opening a transaction, without
                # touching the imported label itself.
                label=source_label(self.obj,log=report)
                self.restore()
                self.doc.openTransaction('FreeForm Tools 3D: flexión de malla')
                try:
                    out=self.doc.addObject('Mesh::Feature','FFT3DMeshBend')
                    out.Mesh=mesh;out.Label=label+tr(' — Flexión localizada' if self.protected_mode() else ' — Flexión')
                    props=[('Float','FFT3DSampledError',i['error']),
                           ('Float','FFT3DVolumeDeviationPercent',i['volume_error_percent']),
                           ('Float','FFT3DBendAngle',self.angle.value()),
                           ('String','FFT3DMethod','Mesh Bend'),
                           ('String','FFT3DValidation','; '.join([*i['warnings'],i['note']]).strip('; '))]
                    if self.free_mode():
                        for j,(c,n) in enumerate(self.field().planes(),1):
                            props.extend([('Vector','FFT3DBendPlane%dCenter'%j,vec(c)),('Vector','FFT3DBendPlane%dNormal'%j,vec(n))])
                    elif self.protected_mode():
                        props.extend(('Float',name,v) for name,v in zip(('FFT3DBendStartPercent','FFT3DBendEndPercent'),self.sections.values()))
                    for typ,name,v in props:
                        out.addProperty('App::Property'+typ,name,'FreeForm Tools 3D');setattr(out,name,v);out.setEditorMode(name,1)
                    self.doc.recompute()
                    self.obj.ViewObject.Visibility=False;out.ViewObject.Visibility=True
                    self.doc.commitTransaction();self.saved=True
                except Exception:
                    self.doc.abortTransaction();self.doc.recompute();self.obj.ViewObject.Visibility=self.initial_visibility
                    # Recreate the validated preview after rollback, so the
                    # original and overlay are not drawn at the same time.
                    self.draw_now()
                    raise
                Gui.Selection.clearSelection();Gui.Selection.addSelection(out)
            self.cleanup();Gui.Control.closeDialog();return True
        except Exception as exc:
            import traceback
            report('Bend mesh accept: '+traceback.format_exc())
            self.status.setText(tr(str(exc)));message(exc);return False
