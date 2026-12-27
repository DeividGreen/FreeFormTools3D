"""Direct indexed mesh editing, independent of FreeCAD and Coin.
Fixed topology. Spatial proportional influence measured in the starting geometry.
"""
import numpy as np
import math


def selection_ids(points, ids):
    ids=np.asarray(sorted(set(ids)),dtype=np.int64)
    if not len(ids) or ids[0]<0 or ids[-1]>=len(points):
        raise ValueError('Selecciona uno o varios vértices de malla.')
    return ids


def influence(points, ids, radius=0., falloff='smooth'):
    p=np.asarray(points,dtype=np.float64);ids=selection_ids(p,ids)
    if not math.isfinite(radius) or radius<0 or falloff not in ('smooth','linear'):
        raise ValueError('Radio o tipo de influencia no válido.')
    w=np.zeros(len(p));w[ids]=1.
    if radius==0 or len(ids)==len(p):return w
    # scipy is an optional acceleration only; the bundled NumPy path is exact
    # up to ordinary floating point precision and uses bounded memory.
    other=np.flatnonzero(w==0);s=p[ids]
    try:
        from scipy.spatial import cKDTree
    except ImportError:
        cKDTree=None
    if cKDTree is not None:
        dist=cKDTree(s).query(p[other],distance_upper_bound=radius)[0]
    else:
        # Partition selected points spatially; examine only nearby cells.
        from collections import defaultdict
        origin=p.min(axis=0)
        cells=np.floor((s-origin)/radius).astype(np.int64)
        groups=defaultdict(list)
        for i,k in enumerate(cells):groups[tuple(k)].append(i)
        query=defaultdict(list)
        for i,k in zip(other,np.floor((p[other]-origin)/radius).astype(np.int64)):
            query[tuple(k)].append(i)
        from itertools import product
        neighbors=list(product((-1,0,1),repeat=3));d2=np.full(len(p),radius*radius)
        for k,inds in query.items():
            nearby=[j for a,b,c in neighbors for j in groups.get((k[0]+a,k[1]+b,k[2]+c),())]
            if not nearby:continue
            # Bound temporary matrix to ~1e6 point pairs, even for large cells.
            q=np.asarray(inds,dtype=np.int64)
            for i in range(0,len(q),512):
                qi=q[i:i+512];best=d2[qi]
                for j in range(0,len(nearby),1024):
                    diff=p[qi,None,:]-s[np.asarray(nearby[j:j+1024])][None,:,:]
                    best=np.minimum(best,np.einsum('ijk,ijk->ij',diff,diff).min(axis=1))
                d2[qi]=best
        dist=np.sqrt(d2[other])
    t=np.clip(1.-dist/radius,0.,1.);w[other]=t*t*(3.-2.*t) if falloff=='smooth' else t
    return w


def transform(points, ids, delta=(0.,0.,0.), angles=(0.,0.,0.), factors=(1.,1.,1.), radius=0., falloff='smooth', weights=None):
    p=np.asarray(points,dtype=np.float64);ids=selection_ids(p,ids)
    d,a,s=map(lambda x:np.asarray(x,dtype=float),(delta,angles,factors))
    if any(v.shape!=(3,) or not np.isfinite(v).all() for v in (d,a,s)) or np.any(s<=0):
        raise ValueError('Transformación no válida; los factores deben ser positivos.')
    w=influence(p,ids,radius,falloff) if weights is None else np.asarray(weights,dtype=float)
    if w.shape!=(len(p),) or not np.isfinite(w).all() or np.any((w<0)|(w>1)) or np.any(w[ids]!=1):raise ValueError('Radio o tipo de influencia no válido.')
    result=p.copy();active=np.flatnonzero(w>0);v=w[active,None]
    if not np.any(a) and np.all(s==1):result[active]=p[active]+v*d
    else:
        pivot=p[ids].mean(axis=0);q=(p[active]-pivot)*(1.+v*(s-1.))
        x,y,z=q.T;alpha,beta,gamma=np.deg2rad(v*a).T
        y,z=y*np.cos(alpha)-z*np.sin(alpha),y*np.sin(alpha)+z*np.cos(alpha)
        x,z=x*np.cos(beta)+z*np.sin(beta),-x*np.sin(beta)+z*np.cos(beta)
        x,y=x*np.cos(gamma)-y*np.sin(gamma),x*np.sin(gamma)+y*np.cos(gamma)
        result[active]=np.column_stack((x,y,z))+pivot+v*d
    if not np.isfinite(result).all() or np.max(np.abs(result))>1e8:raise ValueError('Coordenadas fuera de rango.')
    return result


def front_facet(points, faces, origin, direction):
    """Nearest two-sided ray/triangle hit. Direction must point into the view.
    The origin may lie anywhere along the view line: smallest depth is frontmost.
    """
    p=np.asarray(points,float);f=np.asarray(faces,int);o=np.asarray(origin,float);d=np.asarray(direction,float)
    length=np.linalg.norm(d)
    if length<=1e-15:return None
    d=d/length;t=p[f];e1=t[:,1]-t[:,0];e2=t[:,2]-t[:,0]
    h=np.cross(d,e2);det=np.einsum('ij,ij->i',e1,h)
    ok=np.abs(det)>1e-14*np.maximum(np.linalg.norm(e1,axis=1)*np.linalg.norm(e2,axis=1),1e-20)
    inv=np.divide(1.,det,out=np.zeros_like(det),where=ok);r=o-t[:,0]
    u=np.einsum('ij,ij->i',r,h)*inv;q=np.cross(r,e1);v=q@d*inv;depth=np.einsum('ij,ij->i',e2,q)*inv
    hits=np.flatnonzero(ok&(u>=-1e-9)&(v>=-1e-9)&(u+v<=1.+1e-9))
    if not len(hits):return None
    i=int(hits[np.argmin(depth[hits])]);return i,o+d*depth[i]
