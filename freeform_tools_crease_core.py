"""Selective CAD crease blends; independent of the GUI and kernel bindings."""
import math
import re
import numpy as np


def adjacent(cad, shape, edge):
    return [f for f in cad.faces(shape) if any(cad.same(edge, e) for e in cad.face_edges(f))]


def angle(cad, faces, edge):
    """Maximum sampled tangent-plane angle (orientation-independent)."""
    if len(faces) != 2:
        return None
    t = np.linspace(.08, .92, 9)
    normals = []
    for f in faces:
        uv = cad.edge_uv(f, edge, t)
        n = np.asarray([cad.normal(f, u, v) for u, v in uv], dtype=float)
        norms = np.linalg.norm(n, axis=1)
        if not np.all(np.isfinite(n)) or np.any(norms < 1e-14):
            raise ValueError('No se pudo evaluar la tangencia de una arista.')
        normals.append(n / norms[:, None])
    dots = np.abs(np.sum(normals[0] * normals[1], axis=1))
    return float(np.degrees(np.arccos(np.clip(dots, 0, 1))).max())


def selection(cad, shape, names, threshold=5.):
    if not math.isfinite(threshold) or not 0 < threshold <= 90:
        raise ValueError('Umbral angular no válido.')
    edges, faces = cad.edges(shape), cad.faces(shape)
    requested = set()
    for name in names:
        match = re.fullmatch(r'(Edge|Face)([1-9][0-9]*)', name)
        if not match:
            raise ValueError('Selecciona aristas o caras de un único sólido.')
        kind, idx = match.group(1), int(match.group(2))-1
        if idx >= len(edges if kind == 'Edge' else faces):
            raise ValueError('Selección de cresta no válida.')
        if kind == 'Edge': requested.add(idx)
        else:
            requested.update(i for i,e in enumerate(edges) if any(cad.same(e,fedge) for fedge in cad.face_edges(faces[idx])))
    if not requested:
        raise ValueError('Selecciona una o varias aristas o caras antes de abrir la herramienta.')
    selected, skipped = [], []
    for i in sorted(requested):
        try: a = angle(cad, adjacent(cad,shape,edges[i]),edges[i])
        except Exception as exc: raise ValueError('No se pudo medir Edge%d: %s'%(i+1,exc)) from exc
        if a is None or a < threshold: skipped.append(i)
        else: selected.append((i,a))
    if not selected:
        raise ValueError('No hay crestas compatibles por encima del umbral angular. Las uniones tangentes y las costuras se omiten.')
    return selected, skipped


def radii_factors(adaptive=False, extended=False):
    if not adaptive:return (1.,)
    factors=(1.,.75,.5,.25,.125)
    return factors+(.0625,.03125,.015625) if extended else factors


def variable_edge(cad, shape, ids):
    if len(ids)!=1:
        raise ValueError('Radio variable: selecciona una sola arista abierta (no una cara completa).')
    e=cad.edges(shape)[ids[0]]
    p=np.asarray(cad.edge_samples(e,[0.,.5,1.]),dtype=float)
    if p.shape!=(3,3) or not np.isfinite(p).all() or np.linalg.norm(p[0]-p[-1])<=1e-8:
        raise ValueError('Radio variable: se requiere una arista abierta con extremos distintos.')
    return e


def radius_candidates(radius, end, adaptive=False, extended=False, rebalance=False):
    """Default preserves ratio. Explicit opt-in may raise the smaller endpoint.
    Only three scales get up to two extra attempts, to bound kernel work.
    """
    for factor in radii_factors(adaptive,extended):
        a=radius*factor; b=None if end is None else end*factor
        yield a,b,factor,False
        if not (adaptive and rebalance and b is not None and factor in (1.,.5,.25)):continue
        hi=max(a,b);lo=min(a,b)
        for ratio in (.05,.10):
            target=hi*ratio
            if target<=lo:continue
            yield (target if a<b else a),(target if b<a else b),factor,True


def blend(cad, shape, names, radius, threshold=5., adaptive=False, end_radius=None, extended=False, rebalance=False):
    radius=float(radius)
    end=None if end_radius is None else float(end_radius)
    if not math.isfinite(radius) or radius <= 0 or (end is not None and (not math.isfinite(end) or end<=0)):
        raise ValueError('Los radios deben ser positivos y finitos.')
    names=tuple(names)
    if end is not None and (len(names)!=1 or not re.fullmatch(r'Edge[1-9][0-9]*',names[0])):
        raise ValueError('Radio variable: selecciona una sola arista abierta (no una cara completa).')
    cad.basic(shape)
    bad=cad.bop_error(shape)
    if bad: raise ValueError('El sólido original no supera BOP. Usa Preparar CAD (J, N).\n'+str(bad)[:1600])
    selected, skipped=selection(cad,shape,names,threshold)
    ids=[i for i,_ in selected]
    if end is not None:variable_edge(cad,shape,ids)
    failures=[]
    for r,r2,factor,rebalanced in radius_candidates(radius,end,adaptive,extended,rebalance):
        try:
            out=cad.fillet(shape,ids,r) if r2 is None else cad.fillet_variable(shape,ids[0],r,r2)
            cad.basic(out)
            bad=cad.bop_error(out)
            if bad: raise ValueError('BOP: '+str(bad)[:500])
            if len(cad.faces(out))<=len(cad.faces(shape)) and abs(cad.volume(out)-cad.volume(shape))<=max(1e-12,abs(cad.volume(shape))*1e-13):
                raise ValueError('El resultado no presenta un cambio geométrico comprobable.')
            return out,dict(requested_radius=radius,radius=r,requested_end_radius=end,end_radius=r2,factor=factor,rebalanced=rebalanced,selected=ids,skipped=skipped,angles=[a for _,a in selected],attempts=len(failures)+1,faces_before=len(cad.faces(shape)),faces_after=len(cad.faces(out)),volume_before=cad.volume(shape),volume_after=cad.volume(out))
        except Exception as exc: failures.append(('%.6g mm'%r if r2 is None else '%.6g → %.6g mm'%(r,r2))+': '+str(exc)[:300])
    hint=''
    if end is not None and min(radius,end)<.01*max(radius,end):
        hint=' Los radios son muy desiguales: un extremo casi nulo puede generar microaristas. Prueba aumentar el menor'+(' o reajustar manualmente ambos.' if rebalance else ' o activa Reajustar extremo menor (puede aumentarlo).')
    raise ValueError('No se pudo redondear las crestas con un resultado BOP válido. Reduce los radios o selecciona menos aristas. Se conserva el original.'+hint+'\n'+'\n'.join(failures))
