"""Exact refinement of rectangular UV faces with segmented sides.
Propagate iso-parameter cuts by sewing, until every curved face has four edges.
No shape approximation is introduced by this preparation.
"""
import math
import numpy as np
from freeform_tools_budget import MAX_EDIT_FACES


def _unique(values,lo,hi):
    tol=(hi-lo)*1e-8
    out=[lo]
    for x in sorted(values):
        if lo+tol<x<hi-tol and x-out[-1]>tol:out.append(float(x))
    return out+[hi]


def _coalesce_cuts(cad,f,values,axis,bounds):
    """Coalesce redundant iso-cuts, not edges of the original solid.

    Opposite sides can have numerically distinct pcurve endpoints after
    sewing. Avoid producing sub-resolution strips between those endpoints.
    Require proximity in both UV and sampled 3D across the entire patch.
    Keep the original domain endpoints, and do not chain clusters.
    """
    a,b,c,d=bounds
    lo,hi=(a,b) if axis==0 else (c,d)
    other=np.linspace(c,d,17) if axis==0 else np.linspace(a,b,17)
    def close(x,y):
        if abs(x-y)>(hi-lo)*1e-5:return False
        def line(t):
            return np.asarray([cad.point(f,t,z) if axis==0 else cad.point(f,z,t) for z in other],float)
        q=np.linalg.norm(line(x)-line(y),axis=1)
        return np.isfinite(q).all() and float(q.max())<=1e-7
    out=[lo]
    for x in values[1:-1]:
        if not close(out[-1],x) and not close(x,hi):out.append(x)
    return out+[hi]


def cuts(cad,f):
    a,b,c,d=cad.bounds_uv(f); us=[];vs=[]
    for e in cad.face_edges(f):
        uv=np.asarray(cad.edge_uv(f,e,np.array([0.,.5,1.])),float)
        if uv.shape!=(3,2) or not np.isfinite(uv).all():raise ValueError('Parametrización de arista no válida.')
        if np.ptp(uv[:,1])<1e-7*(d-c) and min(abs(uv[0,1]-c),abs(uv[0,1]-d))<1e-7*(d-c):us.extend(uv[[0,-1],0])
        elif np.ptp(uv[:,0])<1e-7*(b-a) and min(abs(uv[0,0]-a),abs(uv[0,0]-b))<1e-7*(b-a):vs.extend(uv[[0,-1],1])
        else:raise ValueError('La arista no pertenece al límite rectangular UV.')
    return (_coalesce_cuts(cad,f,_unique(us,a,b),0,(a,b,c,d)),
            _coalesce_cuts(cad,f,_unique(vs,c,d),1,(a,b,c,d)))


def conform(cad,source,limit=MAX_EDIT_FACES):
    """Return same shape if no work; otherwise refine without modifying input."""
    cad.basic(source); shape=source
    initial=len(cad.faces(source))
    if initial>limit:raise ValueError('La retícula inicial tiene %d caras; máximo %d.'%(initial,limit))
    # Every successful round replaces at least one face with at least two.
    # Face growth gives a finite bound and allows long propagation chains
    # without imposing an unrelated fixed number of rounds.
    for step in range(limit-initial+1):
        faces=cad.faces(shape);out=[];changed=False
        for f in faces:
            es=cad.face_edges(f)
            if len(es)==4 or (cad.planar(f) and not cad.rectangular(f)):
                out.append(f);continue
            if len(es)<4 or not cad.rectangular(f):raise ValueError('La cara curva no tiene dominio UV rectangular; no se puede compatibilizar automáticamente.')
            u,v=cuts(cad,f)
            if len(u)*len(v)==4:raise ValueError('No se pudieron localizar las divisiones adicionales en el contorno UV.')
            count=(len(u)-1)*(len(v)-1)
            if count<=1:raise ValueError('No se pudieron localizar cortes UV adicionales.')
            if len(out)+count>limit:raise ValueError('Compatibilizar la retícula supera %d caras (ronda %d; %d caras de partida). Reduce las divisiones locales.'%(limit,step+1,initial))
            for a,b in zip(u,u[1:]):
                for c,d in zip(v,v[1:]):out.append(cad.full_patch(f,(a,b,c,d)))
            changed=True
            if len(out)>limit:raise ValueError('Compatibilizar la retícula supera %d caras; reduce las divisiones.'%limit)
        if not changed:
            if shape is source:return source
            if getattr(cad,'organic_policy',False):
                cad.verify_split(source,shape);cad.organic_bop(shape)
            else:
                cad.check_bounds(source,shape)
                if not math.isclose(cad.volume(source),cad.volume(shape),rel_tol=.002,abs_tol=1e-7):cad.equivalent(source,shape)
                from freeform_tools_organic_policy import operation_bop
                operation_bop(cad,shape)
            return shape
        if len(out)>limit:raise ValueError('Compatibilizar la retícula supera %d caras; reduce las divisiones.'%limit)
        if shape is source and not getattr(cad,'organic_policy',False):
            from freeform_tools_organic_policy import operation_bop
            operation_bop(cad,source)
        if len(out)<=len(faces):raise ValueError('La propagación UV no aumenta las regiones; se conserva el original.')
        shape=cad.sew(out);cad.basic(shape)
        if len(cad.faces(shape))!=len(out):raise ValueError('El cosido no conserva las regiones de compatibilización (%d previstas, %d obtenidas).'%(len(out),len(cad.faces(shape))))
    raise ValueError('La propagación UV agotó el presupuesto de %d caras. Se conserva el original.'%limit)


def open_periodic_cylinders(cad,source):
    """Split only full rectangular single-seam U-periodic walls, exactly.
    Typical through/blind cylindrical holes have three unique edges. Avoid
    poles, double periodicity and genuinely trimmed curved faces.
    """
    from freeform_tools_uv_core import partition
    ids=[]
    for i,f in enumerate(cad.faces(source)):
        if cad.planar(f) or len(cad.face_edges(f))!=3 or not cad.rectangular(f):continue
        a,b,c,d=cad.bounds_uv(f)
        q=np.array([cad.point(f,u,v) for u,v in ((a,c),(b,c),(a,d),(b,d),((a+b)/2,c),((a+b)/2,d))])
        if not np.isfinite(q).all():continue
        if max(np.linalg.norm(q[0]-q[1]),np.linalg.norm(q[2]-q[3]))>1e-7:continue
        if min(np.linalg.norm(q[0]-q[2]),np.linalg.norm(q[0]-q[4]),np.linalg.norm(q[2]-q[5]))<1e-7:continue
        ids.append(i)
    if not ids:return source
    if len(cad.faces(source))+3*len(ids)>MAX_EDIT_FACES:raise ValueError('Abrir las costuras periódicas supera el presupuesto de %d caras.'%MAX_EDIT_FACES)
    return partition(cad,source,ids,4,1)[0]
