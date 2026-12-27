"""Bounded local mesh repair candidates. No implicit global remeshing.

The native candidate adapter is deliberately separate from the NumPy kernel.
All candidates must pass native and independent topology checks in the caller.
"""
import numpy as np
from freeform_tools_mesh_exact import audit_facets


def _loops(edges):
    adj={}
    for a,b in edges:
        a,b=int(a),int(b);adj.setdefault(a,[]).append(b);adj.setdefault(b,[]).append(a)
    if any(len(v)!=2 for v in adj.values()):raise ValueError('Boundary branches or touches itself; simple hole repair deferred.')
    left=set(adj);loops=[]
    while left:
        a=min(left);prev=None;cur=a;loop=[]
        while cur in left:
            left.remove(cur);loop.append(cur)
            nxt=next(v for v in adj[cur] if v!=prev);prev,cur=cur,nxt
        if cur!=a or len(loop)<3:raise ValueError('Invalid boundary loop.')
        loops.append(np.asarray(loop,dtype=int))
    return loops


def _cross(a,b,c):
    u=b-a;v=c-a;return float(u[0]*v[1]-u[1]*v[0])


def _ear_clip(uv,ids):
    # Reject crossing/overlapping input via the exact audit on output later.
    area=float(np.sum(uv[:,0]*np.roll(uv[:,1],-1)-uv[:,1]*np.roll(uv[:,0],-1)))
    eps=max(1e-30,float(np.ptp(uv,axis=0).max())**2*1e-13)
    if abs(area)<=eps:raise ValueError('Degenerate planar boundary.')
    sign=1 if area>0 else -1;left=list(range(len(ids)));out=[]
    while len(left)>3:
        found=False
        for k,b in enumerate(left):
            a,c=left[k-1],left[(k+1)%len(left)]
            if sign*_cross(uv[a],uv[b],uv[c])<=eps:continue
            others=[j for j in left if j not in (a,b,c)]
            if any(min(sign*_cross(uv[a],uv[b],uv[j]),sign*_cross(uv[b],uv[c],uv[j]),sign*_cross(uv[c],uv[a],uv[j]))>=-eps for j in others):continue
            out.append((ids[a],ids[b],ids[c]));left.pop(k);found=True;break
        if not found:raise ValueError('No non-degenerate ear in planar boundary.')
    if sign*_cross(*(uv[j] for j in left))<=eps:raise ValueError('Degenerate final triangle.')
    out.append(tuple(ids[j] for j in left));return np.asarray(out,dtype=int)


def fill_small_planar_holes(p,f):
    """Fill simple, small, isolated, essentially planar holes without moving vertices.

    All loops must qualify. Limits are relative to the source scale, not a
    reconstruction tolerance. Existing faces are never removed here.
    """
    from freeform_tools_mesh_inspect import inspect, weld_tolerance
    r=inspect(p,f);edges=r.defects['open_edges'][1]
    if not len(edges):return f,0
    if r.components!=1 or len(r.defects['nonmanifold_edges'][1]):raise ValueError('Hole fill requires one edge-manifold component.')
    loops=_loops(edges);diag=float(np.linalg.norm(np.ptp(p,axis=0)))
    if len(loops)>32:raise ValueError('Too many holes for bounded local repair.')
    additions=[]
    for loop in loops:
        xyz=p[loop];diam=float(np.linalg.norm(np.ptp(xyz,axis=0)))
        if len(loop)>64 or diam>.08*diag:raise ValueError('Hole exceeds local size budget (64 edges / 8% bounding diagonal).')
        x=xyz-xyz.mean(axis=0);_,_,v=np.linalg.svd(x,full_matrices=False)
        if np.max(np.abs(x@v[2]))>max(weld_tolerance(p),diam*1e-6):raise ValueError('Hole is not planar; direct fill deferred.')
        additions.extend(_ear_clip(x@v[:2].T,loop))
    added=np.asarray(additions,dtype=int);tri=p[added]
    area=float(np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1).sum()*.5)
    if area>r.area*.01:raise ValueError('Added area exceeds 1% of the original surface.')
    out=np.vstack((f,added));return out,len(added)


def face_delta(p,f,q,g):
    """Exact unordered coordinate face comparison, in native float storage.
    Returns removed and added facet IDs (not dependent on reindexing/winding).
    """
    # Float32 is the native Mesh representation. Do not mask changes beyond
    # native precision. Normalize signed zero before forming byte keys.
    def keys(a,b):
        x=np.asarray(a[b],dtype='<f4').copy();x[x==0]=0
        order=np.lexsort((x[:,:,2],x[:,:,1],x[:,:,0]),axis=1)
        x=np.ascontiguousarray(np.take_along_axis(x,order[:,:,None],axis=1).reshape(-1,9))
        return x.view(np.dtype((np.void,x.dtype.itemsize*9))).ravel()
    a,b=keys(p,f),keys(q,g)
    # Stable multiset subtraction: duplicate faces must be counted individually.
    _, inv, counts=np.unique(np.r_[a,b],return_inverse=True,return_counts=True)
    inv=inv.ravel(); ia,ib=inv[:len(a)],inv[len(a):]
    ca=np.bincount(ia,minlength=len(counts)); cb=np.bincount(ib,minlength=len(counts))
    def excess(ids,other):
        order=np.argsort(ids,kind='stable'); group=ids[order]
        start=np.maximum.accumulate(np.where(np.r_[True,group[1:]!=group[:-1]],np.arange(len(group)),0)) if len(group) else np.empty(0,int)
        return np.sort(order[np.arange(len(group))-start>=other[group]])
    return excess(ia,cb),excess(ib,ca)


def allowed_faces(report):
    """Local defect neighbourhood: two vertex-adjacency rings, no global remesh."""
    p,f=report.points,report.faces;ids=[]
    for key in ('intersections','suspected_intersections','open_edges','nonmanifold_edges','vertex_fans','degenerate_faces','duplicate_faces'):
        kind,values=report.defects[key]
        if not len(values):continue
        if kind=='face':ids.extend(f[values].ravel())
        else:ids.extend(values.ravel())
    if not ids:return np.empty(0,dtype=int)
    verts=np.unique(ids);selected=np.zeros(len(f),bool)
    for _ in range(2):
        selected|=np.isin(f,verts).any(axis=1);verts=np.unique(f[selected])
    return np.flatnonzero(selected)


def validate_boundary_additions(report,q,g):
    """Certify a pure hole closure by rim provenance, not distance to a hole.

    Every original triangle survives. Each patch has a boundary composed
    exclusively of original open edges and is a single disk; an audit tests
    all new triangles against the whole mesh. No unrelated solid is added.
    """
    from freeform_tools_mesh_inspect import inspect, _incidence
    from freeform_tools_brep_regions import _components
    p,f=report.points,report.faces
    removed,added=face_delta(p,f,q,g)
    if len(removed) or not len(added):raise ValueError('Not a pure boundary addition.')
    a=inspect(q,g)
    if a.components!=report.components or a.counts['nonmanifold_edges'] or a.counts['degenerate_faces'] or a.counts['duplicate_faces']:
        raise ValueError('Boundary closure changed topology adversely.')
    if a.counts['open_edges']>=report.counts['open_edges']:raise ValueError('Boundary closure did not reduce open edges.')
    def key(x):return tuple(np.asarray(x,dtype=np.float32))
    rim={frozenset((key(p[u]),key(p[v]))) for u,v in report.defects['open_edges'][1]}
    patch=g[added]
    d,e,idx,c,order,first,*_=_incidence(patch)
    if (c>2).any():raise ValueError('Non-manifold added patch.')
    labels=_components(len(patch),order//3,np.repeat(first//3,c))
    for label in np.unique(labels):
        faces=patch[labels==label]
        _,edges,_,counts,*_=_incidence(faces)
        border=edges[counts==1]
        if not len(border) or any(frozenset((key(q[u]),key(q[v]))) not in rim for u,v in border):
            raise ValueError('Patch is not attached exclusively to original rim.')
        loops=_loops(border)
        if len(loops)!=1 or len(np.unique(faces))-len(edges)+len(faces)!=1:
            raise ValueError('Added patch is not a single disk.')
        # Native closure should interpolate the rim, not introduce distant
        # material. An interior Steiner point must remain in the rim bounds.
        xyz=q[loops[0]];v=q[np.unique(faces)];eps=max(1e-10,np.linalg.norm(np.ptp(xyz,axis=0))*1e-6)
        if np.any(v<xyz.min(0)-eps) or np.any(v>xyz.max(0)+eps):raise ValueError('Patch extends beyond rim bounds.')
    result=audit_facets(q,g,added,max_pairs=150000,max_seconds=20.,max_hits=8)
    if result['status']!='clear':raise ValueError('Boundary patch exact audit: '+str(result))
    return {'native_removed_faces':0,'native_added_faces':len(added),'native_boundary_provenance':True}


def validate_native_delta(report,q,g):
    """Reject aggressive native changes; compare changed surfaces in both directions.

    Only native defect neighbourhoods may be changed. All added faces receive
    a complete local exact audit. Distances are sampled, not certified bounds.
    """
    from freeform_tools_mesh_inspect import inspect
    from freeform_tools_brep_fallback import _distance_index
    p,f=report.points,report.faces;after=inspect(q,g)
    if not after.clean_topology:raise ValueError('Native candidate has invalid topology.')
    if report.clean_topology and after.euler!=report.euler:raise ValueError('Native candidate changed Euler topology.')
    removed,added=face_delta(p,f,q,g)
    if not len(removed) and not len(added):raise ValueError('Native repair made no geometric change.')
    if not len(removed) and report.counts['open_edges']:
        return validate_boundary_additions(report,q,g)
    allowed=allowed_faces(report)
    if np.setdiff1d(removed,allowed).size:raise ValueError('Native repair changed faces outside defect neighbourhood.')
    limit=min(10000,max(32,int(.05*len(f))))
    if max(len(removed),len(added))>limit:raise ValueError('Native repair exceeds local facet budget.')
    diag=float(np.linalg.norm(np.ptp(p,axis=0)))
    tolerance=min(.05,max(1e-6,diag*.001))
    if len(added):
        if not len(allowed):raise ValueError('No localized source defect for the new faces.')
        # Added faces must also lie in the defect neighbourhood, not just near
        # some arbitrary intact part of the original surface.
        t=q[g[added]];samples=np.vstack((t.reshape(-1,3),t.mean(1)))
        local=_distance_index(p,f[allowed])(samples)
        if not np.isfinite(local).all() or float(local.max())>tolerance:
            raise ValueError('Native repair added faces outside defect neighbourhood.')
    maxdev=0.
    for a,b,c,d,ids in ((p,f,q,g,removed),(q,g,p,f,added)):
        if not len(ids):continue
        tri=a[b[ids]];samples=np.vstack((tri.reshape(-1,3),tri.mean(1),((tri+np.roll(tri,1,axis=1))*.5).reshape(-1,3)))
        distances=_distance_index(c,d)(samples);err=float(np.max(distances))
        if not np.isfinite(err) or err>tolerance:raise ValueError('Native local sample deviation %.6g mm exceeds %.6g mm.'%(err,tolerance))
        maxdev=max(maxdev,err)
    if abs(after.area-report.area)>max(1e-10,report.area*.01):raise ValueError('Native repair changed surface area by more than 1%.')
    if report.clean_topology and abs(after.signed_volume-report.signed_volume)>max(1e-10,abs(report.signed_volume)*.01):raise ValueError('Native repair changed volume by more than 1%.')
    if len(added):
        result=audit_facets(q,g,added,max_pairs=150000,max_seconds=20.,max_hits=8)
        if result['status']!='clear':raise ValueError('Native local exact audit did not pass: '+str(result))
    return {'native_removed_faces':len(removed),'native_added_faces':len(added),'native_max_sample_deviation_mm':maxdev,'native_deviation_limit_mm':tolerance}


def candidates(report, mesh, native_arrays, log, ensure_openscad=None, progress=None):
    """Independent candidates in increasing order of intervention.
    Native methods are optional and always operate on separate copies.
    """
    from freeform_tools_mesh_inspect import repair_proposal
    progress=progress or (lambda _:None)
    progress("Limpieza numérica")
    # Clean mesh needs no repair. Skip the expensive cleanup copy when
    # only a hole is present and numerical hygiene has nothing to change.
    if report.clean_topology and not (report.counts['intersections'] or report.counts['suspected_intersections']):
        return
    if any(report.counts[k] for k in ('duplicate_faces','degenerate_faces','duplicate_vertices','unused_vertices','orientation_edges','inverted_shell','near_boundary_pairs')):
        try:
            q,g,changes=repair_proposal(report.points,report.faces,fill_holes=False)
            if any(changes.values()):yield 'numerical cleanup',q,g,changes
        except Exception as exc:log('numerical cleanup: '+str(exc))
    progress("Reparación progresiva")
    from freeform_tools_mesh_progressive import progressive_candidate
    try:
        result=progressive_candidate(report,mesh,native_arrays,log,progress)
        if result is not None:
            q,g,changes=result
            yield 'Progressive local repair',q,g,changes
    except InterruptedError:raise
    except Exception as exc:log('Progressive local repair: '+str(exc))
    progress('Reparación alternativa')
    if report.counts['open_edges']:
        try:
            q,g,changes=repair_proposal(report.points,report.faces,fill_holes=True)
            if any(changes.values()):yield 'local planar hole fill',q,g,changes
        except Exception as exc:log('local planar hole fill: '+str(exc))
    progress("Comprobación de envolventes")
    if report.components>1:
        from freeform_tools_mesh_component_repair import component_union_candidates
        yield from component_union_candidates(report,native_arrays,log,progress,ensure_openscad=ensure_openscad)
        from freeform_tools_mesh_union import union_candidates
        yield from union_candidates(report,native_arrays,log,ensure_openscad=ensure_openscad)
    if not (report.counts['open_edges'] or report.counts['intersections'] or report.counts['suspected_intersections'] or report.counts['nonmanifold_edges']):return
    progress("Reparación de pliegues")
    from freeform_tools_mesh_fold_repair import fold_candidates
    try:
        yield from fold_candidates(report,log)
    except Exception as exc:log("Local folded-edge repair: "+str(exc))
    progress("Reparación planar iterativa")
    from freeform_tools_mesh_iterative_repair import iterative_planar
    try:
        yield from iterative_planar(report,log)
    except Exception as exc:log("Iterative planar repair: "+str(exc))
    progress("Retriangulación planar")
    from freeform_tools_mesh_planar_repair import planar_candidates
    for q,g,changes in planar_candidates(report,log):
        yield "planar region retriangulation",q,g,changes
    # Native repair may remove triangles or fill holes. Try separate candidates
    # with a strict local acceptance gate; do not silently keep a partial result.
    operations=[]
    if report.counts['intersections'] or report.counts['suspected_intersections']:
        operations.extend([('fixSelfIntersections',),('fixSelfIntersections','fillupHoles')])
    if report.counts['open_edges']:operations.append(('fillupHoles',))
    if report.counts['nonmanifold_edges']:operations.append(('removeNonManifolds','fillupHoles'))
    for ops in operations:
        tag='FreeCAD '+ ' + '.join(ops)
        progress(tag)
        try:
            m=mesh.copy()
            for op in ops:
                if op=='fillupHoles':getattr(m,op)(64,0)
                else:getattr(m,op)()
            m.harmonizeNormals();q,g=native_arrays(m)
            changes=validate_native_delta(report,q,g)
            yield tag,q,g,changes
        except Exception as exc:log(tag+': '+str(exc))
