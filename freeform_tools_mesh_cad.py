"""FreeCAD adapter for the experimental indexed mesh FFD backend."""
import numpy as np
import numbers
import json
import time
import FreeCAD as App
from freeform_tools_mesh_ffd import MeshField, MeshBudgetError, arrays, validate, refine_facets


def is_mesh(obj):
    return 'Mesh' in getattr(obj,'PropertiesList',()) and hasattr(obj.Mesh,'Topology')


def world_placement(obj):
    return obj.getGlobalPlacement() if hasattr(obj,'getGlobalPlacement') else obj.Placement


def topology(mesh,placement=None,inspection=False):
    # Bake placement explicitly: topology of an identity-placed copy is local.
    m=mesh.copy(); original=m.Placement; m.Placement=App.Placement()
    p,f=m.Topology; tr=original if placement is None else placement
    pts=[tr.multVec(App.Vector(*q)) if isinstance(q,(tuple,list)) else tr.multVec(q) for q in p]
    if inspection:
        from freeform_tools_mesh_inspect import arrays as inspection_arrays
        return inspection_arrays([(q.x,q.y,q.z) for q in pts],f)
    return arrays([(q.x,q.y,q.z) for q in pts],f)


def cad_shape(obj):
    s=obj.Shape.copy()
    if s.isNull() or not s.Solids or not s.isValid():
        raise ValueError('Selecciona un sólido CAD válido o una malla cerrada.')
    # Preserve any existing shape placement relative to the object.
    s.Placement=world_placement(obj).multiply(obj.Placement.inverse()).multiply(s.Placement)
    return s


def source_arrays(obj,deflection,angular=0.25):
    if is_mesh(obj): return topology(obj.Mesh,world_placement(obj))
    import MeshPart
    shape=cad_shape(obj)
    # Do not let an earlier display tessellation dictate the new mesh.
    if hasattr(shape,'cleaned'): shape=shape.cleaned()
    mesh=MeshPart.meshFromShape(Shape=shape,LinearDeflection=float(deflection),AngularDeflection=float(angular),Relative=False)
    return topology(mesh)


def recovery_cad_field(obj,deflection,angular,max_edge,log=None):
    """Keep the new CAD tessellation if only optional edge refinement exceeds budget.
    Called only from the explicitly enabled automatic recovery path.
    Never relax the budget for the original CAD tessellation itself.
    """
    log=log or (lambda msg:None)
    p,f=source_arrays(obj,deflection,angular)
    try:
        candidate=MeshField(p,f,max_edge)
    except MeshBudgetError:
        if not max_edge:raise
        candidate=MeshField(p,f,0.)
        log('FFD — Optional edge subdivision exceeded budget; retrying the original CAD tessellation without additional subdivision.')
    candidate.cad_deflection=deflection
    candidate.cad_angular=angular
    return candidate


def alternate_arrays(obj,deflection,max_edge,method):
    """Optional native surface mesher; a sampled fidelity guard is mandatory."""
    import MeshPart
    import Part
    shape=cad_shape(obj)
    if hasattr(shape,'cleaned'): shape=shape.cleaned()
    box=shape.BoundBox
    diagonal=float(box.DiagonalLength)
    target=min(max_edge or diagonal/24.,diagonal/32.)
    if method=='mefisto':
        mesh=MeshPart.meshFromShape(Shape=shape,MaxLength=float(target))
    elif method=='netgen':
        mesh=MeshPart.meshFromShape(Shape=shape,Fineness=3,SecondOrder=0,Optimize=1,AllowQuad=0,MaxLength=float(target))
    else: raise ValueError('Unknown mesh generator')
    p,f=topology(mesh)
    # Avoid accepting a fundamentally different surface just because it is closed.
    # Samples include the largest facets and a deterministic spread of the others.
    tri=p[f]; areas=np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)
    ids=np.unique(np.r_[np.linspace(0,len(f)-1,min(128,len(f)),dtype=int),np.argsort(areas)[-64:]])
    boundary=Part.makeCompound(shape.Faces)
    limit=max(2.*float(deflection),1e-5)
    for q in np.concatenate((tri[ids].mean(axis=1),p[np.linspace(0,len(p)-1,min(64,len(p)),dtype=int)])):
        distance=float(boundary.distToShape(Part.Vertex(App.Vector(*q.tolist())))[0])
        if not np.isfinite(distance) or distance>limit:
            raise ValueError('Alternative mesher: sampled CAD deviation %.6g mm > %.6g mm.'%(distance,limit))
    return p,f


def facet_ids(raw,count):
    """Flatten the native list/tuple of triangle indices or index pairs."""
    result=set()
    def visit(value):
        if isinstance(value,numbers.Integral) and not isinstance(value,bool):
            i=int(value)
            if 0<=i<count:result.add(i)
        elif isinstance(value,(tuple,list,np.ndarray)):
            for v in value:visit(v)
    visit(raw)
    return sorted(result)


def native_facet_map(mesh,p,f,ids):
    """Map native triangle IDs by coordinates, never assume constructor order."""
    if not ids:return []
    pts,faces=mesh.Topology
    native=np.asarray([tuple(q) if isinstance(q,(tuple,list)) else (q.x,q.y,q.z) for q in pts],dtype=np.float32)
    faces=np.asarray(faces,dtype=np.int64)
    original=np.asarray(p,dtype=np.float32)
    def key(t):return tuple(sorted(tuple(float(x) for x in q) for q in t))
    requested={key(native[faces[i]]) for i in ids if 0<=i<len(faces)}
    return [i for i,t in enumerate(f) if key(original[t]) in requested]


def intersection_details(mesh,p,f):
    try:
        ids=facet_ids(mesh.getSelfIntersections(),mesh.CountFacets)
        mapped=native_facet_map(mesh,p,f,ids)
        return {'native_ids':ids,'source_ids':mapped}
    except (AttributeError,TypeError,ValueError,RuntimeError,IndexError) as exc:
        return {'native_ids':[],'source_ids':[],'diagnostic_error':str(exc)}


def report_intersections(exc,p,f,log):
    info=getattr(exc,'details',{})
    ids=info.get('source_ids',[])
    log('FFD — '+ 'Native intersecting facets: %d; matched: %d.'%(len(info.get('native_ids',[])),len(ids)))
    if ids:
        tri=p[f[np.asarray(ids,dtype=int)]];lo=tri.min(axis=(0,1));hi=tri.max(axis=(0,1))
        log('FFD — Intersection region XYZ (mm): %s → %s; first facet indices: %s'%(np.round(lo,6).tolist(),np.round(hi,6).tolist(),ids[:16]))
    if info.get('diagnostic_error'):log('FFD — Native facet diagnostic: '+info['diagnostic_error'])
    return ids


def save_diagnostic(path,field,dims,controls,allow_exact=False,allow_retry=True,adaptive_tolerance=None,last_error="",adaptive_best_effort=False,automatic=False):
    """Explicit local export, no document changes and no invalid result accepted."""
    q=field.deform(dims,controls)
    data={}; native_data={}
    for name,p in (('reference',field.points),('deformed',q)):
        try:native_mesh(p,field.faces);data[name]={'status':'pass'}
        except NativeMeshError as exc:
            data[name]={'status':str(exc),**exc.details}
            if exc.mesh is not None:
                try:
                    np_,nf=native_arrays(exc.mesh)
                    native_data[name+'_native_points']=np_;native_data[name+'_native_faces']=nf
                    if exc.details.get('native_ids'):
                        from freeform_tools_mesh_exact import audit_facets
                        data[name]['exact_audit']=audit_facets(np_,nf,exc.details['native_ids'],max_pairs=50000,max_seconds=12.)
                except Exception as err:data[name]['exact_diagnostic_error']=str(err)
        except Exception as exc:data[name]={'status':str(exc)}
    with open(path,'wb') as out:
        np.savez_compressed(out,reference=field.points,deformed=q,faces=field.faces,controls=np.asarray(controls),dims=np.asarray(dims),bounds=np.asarray(field.bounds),deflection=np.asarray(getattr(field,'cad_deflection',.05)),max_edge=np.asarray(field.max_edge),angular=np.asarray(getattr(field,'cad_angular',.25)),diagnostic=np.asarray(json.dumps(data,ensure_ascii=False)),exact_enabled=np.asarray(allow_exact),retry_enabled=np.asarray(allow_retry),adaptive_tolerance=np.asarray(np.nan if adaptive_tolerance is None else adaptive_tolerance),last_error=np.asarray(str(last_error)),adaptive_best_effort=np.asarray(adaptive_best_effort),automatic=np.asarray(automatic),**native_data)
    return data


class NativeMeshError(ValueError):
    """Keep native check failures distinct for strict or secondary validation."""
    def __init__(self, failures, details=None, mesh=None):
        from freeform_tools_i18n import text
        self.failures=tuple(failures);self.details=details or {};self.mesh=mesh
        super().__init__('; '.join(text(x) for x in self.failures))


def _indexed_retry(p, f, mesh_module, inspection=False):
    """Retry split points only. Require exact native precision and ordered incidence."""
    stored = np.asarray(p, dtype=np.float32)
    if not np.isfinite(stored).all() or len(np.unique(stored, axis=0)) != len(p):
        raise ValueError('FreeCAD modificó la conectividad al construir la malla.')
    if inspection:
        from freeform_tools_mesh_inspect import inspect
        if not inspect(stored,f).clean_topology:raise ValueError("Invalid stored repair topology.")
    else:validate(stored, f)
    indexed = mesh_module.Mesh()
    indexed.addFacets(([App.Vector(*v) for v in stored.tolist()],
                       list(map(tuple, f.tolist()))), True)
    q, g = native_arrays(indexed)
    if not np.array_equal(q, stored) or not np.array_equal(g, f):
        raise ValueError('FreeCAD modificó la conectividad al construir la malla.')
    return indexed


def native_mesh(p,f,inspection=False):
    import Mesh
    coords=[tuple(q) for q in p.tolist()]
    m=Mesh.Mesh([coords[i] for i in f.ravel().tolist()])
    if m.CountFacets == len(f) and m.CountPoints > len(p):
        try:
            m = _indexed_retry(p, f, Mesh,inspection=True) if inspection else _indexed_retry(p, f, Mesh)
        except Exception as exc:
            raise NativeMeshError(('FreeCAD modificó la conectividad al construir la malla.',),
                                  {'indexed_error': str(exc)}) from exc
    if m.CountFacets != len(f) or m.CountPoints != len(p):
        raise NativeMeshError(('FreeCAD modificó la conectividad al construir la malla.',))
    failures=[]
    for check, bad, description in (
        (m.isSolid, lambda v:not v, 'Malla no cerrada según FreeCAD.'),
        (m.hasNonManifolds, bool, 'Elementos no manifold según FreeCAD.'),
        (m.countNonUniformOrientedFacets, bool, 'Orientación inconsistente según FreeCAD.'),
        (m.hasSelfIntersections, bool, 'Autointersecciones detectadas por FreeCAD.')):
        if bad(check()):failures.append(description)
    if failures:
        details=intersection_details(m,p,f) if 'Autointersecciones detectadas por FreeCAD.' in failures else {}
        raise NativeMeshError(failures,details,m)
    return m


def native_arrays(mesh):
    pts,faces=mesh.Topology
    return (np.asarray([tuple(x) if isinstance(x,(tuple,list)) else (x.x,x.y,x.z) for x in pts],dtype=np.float64),np.asarray(faces,dtype=np.int64))


def verified_native(p,f,allow_exact=False,log=None,inspection=False):
    """Strict native validation first; an explicit second opinion may resolve
    a native intersection alert only, on the actual stored native coordinates.
    Other native defects, incomplete reports, and inconclusive audits fail closed.
    """
    from freeform_tools_i18n import text
    log=log or (lambda msg:None)
    try:return (native_mesh(p,f,inspection=True) if inspection else native_mesh(p,f)),''
    except NativeMeshError as exc:
        if not allow_exact:
            exc.details['exact_reason']='Exact audit disabled.';log('FFD — '+exc.details['exact_reason']);raise
        if exc.failures!=('Autointersecciones detectadas por FreeCAD.',) or exc.mesh is None:
            exc.details['exact_reason']='Exact audit unavailable: other native defects or missing mesh.';log('FFD — '+exc.details['exact_reason']);raise
        ids=exc.details.get('native_ids',[]);mapped=exc.details.get('source_ids',[])
        if not ids or len(ids)!=len(mapped) or exc.details.get('diagnostic_error'):
            exc.details['exact_reason']='Exact audit unavailable: incomplete facet mapping.';log('FFD — '+exc.details['exact_reason']);raise
        from freeform_tools_mesh_exact import audit_facets
        m=exc.mesh
        pts,faces=native_arrays(m)
        # Do not rely on the pre-construction mesh after native float conversion.
        if inspection:
            from freeform_tools_mesh_inspect import inspect
            if not inspect(pts,faces).clean_topology:raise ValueError("Invalid stored repair topology.")
        else:validate(pts,faces)
        outcome=audit_facets(pts,faces,ids,max_pairs=50000,max_seconds=12.,max_hits=32)
        log('FFD — Exact audit: '+str(outcome))
        exc.details['exact_reason']='Exact audit: '+str(outcome)
        if outcome['status']!='clear':
            # Exact audit can identify an intersection with a triangle that
            # the native detector did not report. Include BOTH partners.
            if outcome.get('facets'):
                pair_ids=sorted({i for pair in outcome.get('intersections',[outcome['facets']]) for i in pair})
                partners=native_facet_map(m,p,f,pair_ids)
                if len(partners)==len(pair_ids):exc.details['repair_ids']=partners
                exc.details['source_ids']=sorted(set(mapped)|set(partners))
            raise
        note=text('Aviso nativo de autointersecciones no confirmado por auditoría exacta de las facetas señaladas.')
        log('FFD — '+note+' (%d pares)'%outcome['pairs'])
        return m,note


def validate_with_recovery(field,dims,controls,obj=None,deflection=.05,allow_retry=True,log=None,allow_exact=False,adaptive_tolerance=None,adaptive_best_effort=False,automatic=False):
    """Validate requested resolution first; retry only with independently valid meshes.

    Return (native mesh, volume, sampled Jacobian, field used, diagnostic).
    Keep the original FFD reference box even when a fresh CAD tessellation is used.
    Exact secondary validation is opt-in and is restricted to reported intersections.
    No healing by deleting faces or smoothing.
    """
    from freeform_tools_i18n import text
    log=log or (lambda msg:None)
    start=time.monotonic()
    def adapt(candidate):
        if adaptive_tolerance is None:return candidate,''
        from freeform_tools_mesh_adaptive import adaptive_field
        old_count=len(candidate.faces)
        new,error,steps=adaptive_field(candidate,dims,controls,adaptive_tolerance,best_effort=adaptive_best_effort)
        note=text('Refinamiento adaptativo: ')+('%d → %d; '%(old_count,len(new.faces)))+text('error máximo muestreado: ')+('%.6g mm (%d)'%(error,steps))
        if error>adaptive_tolerance:note+=' — '+text('Tolerancia objetivo no alcanzada; refinamiento limitado por presupuesto o iteraciones.')
        log('FFD — '+note)
        return new,note
    # In automatic mode do not spend the triangle budget before detecting
    # actual contacts. The requested initial resolution is tried first.
    field,adaptive_note=(field,'') if automatic else adapt(field)
    pts,volume,minimum=field.validated(dims,controls)
    try:
        m,note=verified_native(pts,field.faces,allow_exact,log)
        return m,volume,minimum,field,'\n'.join(x for x in (adaptive_note,note) if x)
    except NativeMeshError as initial:
        initial_error=str(initial)
        if initial.details.get('exact_reason'):initial_error+='\n'+initial.details['exact_reason']
        affected=report_intersections(initial,pts,field.faces,log) if initial.details else []
        if automatic and initial.details.get('repair_ids'):affected=initial.details['repair_ids']
    log('FFD — '+text('Resultado inicial: ')+initial_error)
    try:
        _,ref_note=verified_native(field.points,field.faces,allow_exact,log)
        reference=text('Malla de referencia: correcta según FreeCAD.') if not ref_note else text('Malla de referencia: ')+ref_note
        reference_ok=True
    except NativeMeshError as exc:
        reference=text('Malla de referencia: ')+str(exc)
        if exc.details.get('exact_reason'):reference+='\n'+exc.details['exact_reason']
        reference_ok=False
        if exc.details:report_intersections(exc,field.points,field.faces,log)
    log('FFD — '+reference)
    errors=[]
    # Budget recovery separately from the initial validation. A native call
    # cannot be interrupted; this is a soft budget between calls only.
    start=time.monotonic()
    attempts_used=0
    current=field
    if allow_retry and reference_ok and affected:
        current=field; ids=affected
        for stage in range(3):
            if time.monotonic()-start>25.:break
            attempts_used+=1
            try:
                p,f=refine_facets(current.points,current.faces,ids)
                candidate=MeshField(p,f,0.)
                candidate.bounds=field.bounds
                candidate.max_edge=field.max_edge;candidate.input_count=field.input_count
                for attr in ('cad_deflection','cad_angular'):
                    if hasattr(field,attr):setattr(candidate,attr,getattr(field,attr))
                candidate,adaptive_retry_note=(candidate,'') if automatic else adapt(candidate)
                log('FFD — local refinement pass %d: %d → %d triangles.'%(stage+1,len(current.faces),len(candidate.faces)))
                verified_native(candidate.points,candidate.faces,allow_exact,log)
                q,v,j=candidate.validated(dims,controls)
                try:
                    m,note=verified_native(q,candidate.faces,allow_exact,log)
                except NativeMeshError as exc:
                    if exc.failures!=('Autointersecciones detectadas por FreeCAD.',):raise
                    ids=report_intersections(exc,q,candidate.faces,log)
                    if automatic and exc.details.get('repair_ids'):ids=exc.details['repair_ids']
                    if not ids:raise
                    current=candidate
                    errors.append(str(exc))
                    continue
                diagnostic=text('Reintento automático correcto: %d → %d triángulos.'%(len(field.faces),len(candidate.faces)))+' — '+text('Refinamiento localizado: ')+str(stage+1)
                return m,v,j,candidate,'\n'.join(x for x in (adaptive_note,diagnostic,adaptive_retry_note,note) if x)
            except (ValueError,RuntimeError,TypeError,AttributeError,ImportError) as exc:
                errors.append(str(exc));log('FFD — Local refinement: '+str(exc));break
    def variants():
        # Avoid uninterruptible optional Mefisto/Netgen calls in the GUI thread.
        # For a dense CAD tessellation, retry a moderate deflection (explicitly
        # enabled by the retry checkbox). For a bad baseline, remesh first.
        cad_input=obj is not None and not is_mesh(obj)
        if cad_input and not reference_ok:
            # Tighten chordal approximation to separate adjacent curved
            # surfaces; angular tolerance is kept moderate to cap face count.
            # Moderate chordal refinement first; avoid the high face count
            # of the tighter mesh unless the first candidate fails.
            d=min(deflection,.02)
            if automatic:yield ('cad',d,.15)
            yield ('cad',d,.5)
            yield ('cad',d,.75)
            if d>.01:yield ('cad',.01,.5)
            yield ('cad',max(deflection,.05),.75)
        if cad_input and reference_ok and deflection<.05:
            yield ('cad',.05,.25)
        if automatic and reference_ok and adaptive_tolerance is not None:
            yield ('adaptive',0.,0.)
        if affected and reference_ok:
            yield ('quality',0.,0.)
        if cad_input and reference_ok:yield ('cad',deflection,.5)
        if reference_ok:
            tri=field.points[field.faces]
            longest=float(np.linalg.norm(tri-tri[:,[1,2,0]],axis=2).max())
            yield ('refine',longest*.5,0.)
    if allow_retry:
        for attempt,(kind,a,b) in enumerate(variants()):
            if attempt+attempts_used>=4 or time.monotonic()-start>25.:
                log('FFD — Recovery budget reached; no further retries.');break
            desc=('%s %.6g / %.6g'%(kind,a,b))
            try:
                log('FFD — Trying '+desc)
                if kind=='adaptive':
                    # Start with the last locally refined field if available.
                    candidate=current
                elif kind=='quality':
                    from freeform_tools_mesh_quality import improve_local
                    f,n=improve_local(field.points,field.faces,pts,affected,limit=min(.001,deflection))
                    if not n:continue
                    candidate=MeshField(field.points,f,0.)
                    candidate.max_edge=field.max_edge;candidate.input_count=field.input_count
                    log('FFD — Local diagonal flips: %d'%n)
                elif kind=='local':
                    p,f=refine_facets(field.points,field.faces,affected)
                    candidate=MeshField(p,f,0.)
                    candidate.max_edge=field.max_edge;candidate.input_count=field.input_count
                elif kind=='refine':
                    candidate=MeshField(field.points,field.faces,a)
                    candidate.input_count=field.input_count
                    if len(candidate.faces)==len(field.faces):continue
                elif kind=='cad':
                    candidate=recovery_cad_field(obj,a,b,field.max_edge,log)
                    tolerance=max(2.*a,1e-5)
                    if abs(candidate.volume-field.volume)>max(.01*field.volume,1e-9) or np.max(np.abs(np.asarray(candidate.bounds)-np.asarray(field.bounds)))>tolerance:
                        raise ValueError('Alternative tessellation: volume or bounds differ from reference.')
                    candidate.cad_deflection=a
                else:raise ValueError('Unknown recovery method')
                candidate.bounds=field.bounds
                candidate,adaptive_retry_note=adapt(candidate) if (not automatic or kind=='adaptive') else (candidate,'')
                # Explicit baseline versus output stages in report.
                try:verified_native(candidate.points,candidate.faces,allow_exact,log)
                except NativeMeshError as exc:raise ValueError('reference: '+str(exc)) from exc
                q,v,j=candidate.validated(dims,controls)
                try:m,note=verified_native(q,candidate.faces,allow_exact,log)
                except NativeMeshError as exc:raise ValueError('deformed: '+str(exc)) from exc
                diagnostic=text('Reintento automático correcto: %d → %d triángulos.'%(len(field.faces),len(candidate.faces)))
                if kind=='cad':
                    diagnostic+=' '+text('Deflexión CAD utilizada: ')+('%.6g mm / %.6g rad'%(a,b))
                    if field.max_edge and not candidate.max_edge:diagnostic+=' '+text('Sin subdivisión adicional por límite de triángulos.')
                if adaptive_retry_note:diagnostic+='\n'+adaptive_retry_note
                if note:diagnostic+='\n'+note
                log('FFD — '+desc+' — '+diagnostic)
                return m,v,j,candidate,diagnostic
            except (ValueError,RuntimeError,TypeError,AttributeError,ImportError) as exc:
                detail=desc+': '+str(exc)
                errors.append(detail);log('FFD — '+detail)
    if errors:log('FFD — '+text('Ningún reintento superó todas las comprobaciones.'))
    raise ValueError(text('Resultado inicial: ')+initial_error+'\n'+reference+'\n'+text('No se ha creado ninguna malla. Consulta la Vista de informe para más detalles.'))


def signature(obj,inspection=False):
    import hashlib
    if is_mesh(obj):
        p,f=topology(obj.Mesh,world_placement(obj),inspection=inspection)
        return hashlib.sha256(p.tobytes()+f.tobytes()).hexdigest()
    return cad_shape(obj).exportBrepToString()
