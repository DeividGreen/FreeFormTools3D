"""Indexed mesh FFD kernel, independent of FreeCAD and the GUI."""
import math
import numpy as np
from freeform_tools_cage_math import indices, offsets, lattice, check_field

MAX_FACES = 300000


class MeshBudgetError(ValueError):
    """The requested tessellation or refinement exceeds the face budget."""



def arrays(points, faces):
    p = np.asarray(points, dtype=np.float64)
    f = np.asarray(faces, dtype=np.int64)
    if p.ndim != 2 or p.shape[1:] != (3,) or not len(p) or not np.isfinite(p).all():
        raise ValueError('Malla sin coordenadas válidas.')
    if f.ndim != 2 or f.shape[1:] != (3,) or not len(f) or f.min() < 0 or f.max() >= len(p):
        raise ValueError('Malla sin triángulos válidos.')
    if len(f) > MAX_FACES:
        raise MeshBudgetError('La malla supera el límite experimental de 300000 triángulos.')
    return p, f


def clean_zero_facets(points, faces):
    """Discard only numerically zero-area facets (e.g. welded sphere poles).
    The remaining mesh must pass all closed/orientation checks; no hole filling.
    """
    p,f=arrays(points,faces)
    t=p[f]; area=np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1)
    keep=area>1e-14
    f=f[keep]; used,inv=np.unique(f,return_inverse=True)
    if not len(f):raise ValueError('Malla sin triángulos válidos.')
    return p[used],inv.reshape(-1,3)


def bounds(p):
    lo, hi = p.min(axis=0), p.max(axis=0)
    if np.any(hi-lo <= 1e-7):
        raise ValueError('La caja de referencia no tiene tres dimensiones válidas.')
    return tuple(zip(lo.tolist(), hi.tolist()))


def edge_data(f):
    directed = np.stack((f[:, [0,1]], f[:, [1,2]], f[:, [2,0]]), axis=1).reshape(-1,2)
    edges, inverse, counts = np.unique(np.sort(directed, axis=1), axis=0, return_inverse=True, return_counts=True)
    return directed, edges, inverse.reshape(-1,3), counts


def validate(points, faces):
    p, f = arrays(points, faces)
    t = p[f]
    cross = np.cross(t[:,1]-t[:,0], t[:,2]-t[:,0])
    if np.any(np.linalg.norm(cross, axis=1) <= 1e-14):
        raise ValueError('La malla contiene triángulos degenerados.')
    if len(np.unique(np.sort(f, axis=1), axis=0)) != len(f):
        raise ValueError('La malla contiene triángulos duplicados.')
    directed, edges, inv, counts = edge_data(f)
    if np.any(counts != 2):
        raise ValueError('La malla no es cerrada o tiene aristas no manifold.')
    signs = np.where(directed[:,0] < directed[:,1], 1, -1)
    if np.any(np.bincount(inv.ravel(), weights=signs, minlength=len(edges)) != 0):
        raise ValueError('La malla tiene orientaciones de caras inconsistentes.')
    q = t - p.mean(axis=0)
    volume = float(np.einsum('ij,ij->i', q[:,0], np.cross(q[:,1],q[:,2])).sum()/6)
    if not math.isfinite(volume) or volume <= 1e-12:
        raise ValueError('La malla no tiene volumen orientado positivo.')
    return volume


def _split_edges(p, f, e, inv, marked, limit, split_points=None):
    flags = marked[inv]
    # A triangle with k split edges produces k+1 triangles.
    if len(f)+int(flags.sum()) > limit:
        raise MeshBudgetError('La subdivisión supera el límite experimental de 300000 triángulos. Aumenta la longitud objetivo.')
    mid = np.full(len(e), -1, dtype=np.int64)
    mid[marked] = np.arange(len(p),len(p)+int(marked.sum()))
    p = np.vstack((p,(p[e[marked,0]]+p[e[marked,1]])*.5 if split_points is None else split_points))
    m = mid[inv]; n = flags.sum(axis=1); out = [f[n==0]]
    for i in range(3):
        j,k=(i+1)%3,(i+2)%3
        sel=(n==1)&flags[:,i]
        a,b,c=f[sel][:,[i,j,k]].T; x=m[sel,i]
        out.extend((np.column_stack((a,x,c)),np.column_stack((x,b,c))))
        sel=(n==2)&flags[:,i]&flags[:,j]
        a,b,c=f[sel][:,[i,j,k]].T; x,y=m[sel][:,[i,j]].T
        out.extend((np.column_stack((x,b,y)),np.column_stack((a,x,y)),np.column_stack((a,y,c))))
    sel=n==3; a,b,c=f[sel].T; x,y,z=m[sel].T
    out.extend((np.column_stack((a,x,z)),np.column_stack((x,b,y)),np.column_stack((z,y,c)),np.column_stack((x,y,z))))
    f=np.concatenate(out)
    return p,f


def refine_facets(points, faces, selected, limit=MAX_FACES):
    """Split every edge of selected faces, conformingly across neighbours."""
    p,f=arrays(points,faces)
    ids=np.asarray(selected,dtype=np.int64).ravel()
    if not len(ids) or ids.min()<0 or ids.max()>=len(f):
        raise ValueError("No se pudieron localizar las facetas para subdividir.")
    _,e,inv,_=edge_data(f)
    marked=np.zeros(len(e),dtype=bool);marked[inv[ids].ravel()]=True
    return _split_edges(p,f,e,inv,marked,limit)


def refine(points, faces, max_edge, limit=MAX_FACES):
    """Split long edges conformingly; every midpoint is shared by adjacent faces.
    No smoothing, projection or geometry movement; preserves input facets exactly.
    """
    p, f = arrays(points, faces)
    if not math.isfinite(max_edge) or max_edge <= 0:
        raise ValueError('Longitud de arista no válida.')
    for _ in range(24):
        _, e, inv, _ = edge_data(f)
        marked = np.linalg.norm(p[e[:,1]]-p[e[:,0]], axis=1) > max_edge*(1+1e-10)
        if not marked.any(): return p, f
        p,f=_split_edges(p,f,e,inv,marked,limit)
    raise ValueError('No se pudo completar la subdivisión de la malla.')


def weight_matrix(p, box, dims):
    indices(dims)
    b = np.asarray(box); t=(p-b[:,0])/(b[:,1]-b[:,0]); basis=[]
    for a,n in enumerate(dims):
        u=t[:,a]; basis.append(np.stack([math.comb(n-1,i)*u**i*(1-u)**(n-1-i) for i in range(n)],axis=1))
    return np.einsum('ni,nj,nk->nijk',*basis).reshape(len(p),-1)


class MeshField:
    def __init__(self, points, faces, max_edge):
        p,f=arrays(points,faces)
        self.input_count=len(f); self.max_edge=max_edge; p,f=clean_zero_facets(p,f); self.volume=validate(p,f)
        self.points,self.faces=refine(p,f,max_edge) if max_edge else (p,f)
        self.bounds=bounds(self.points); self.dims=None; self.w=None
        validate(self.points,self.faces)

    def prepare(self,dims):
        if tuple(dims)!=self.dims:
            self.w=weight_matrix(self.points,self.bounds,dims); self.dims=tuple(dims)

    def deform(self,dims,controls):
        self.prepare(dims)
        d=np.asarray(offsets(lattice(self.bounds,dims),controls))
        return self.points+self.w@d

    def validated(self,dims,controls):
        delta=offsets(lattice(self.bounds,dims),controls)
        minimum=check_field(self.bounds,dims,delta,strict=False)
        if minimum<=0:
            raise ValueError('El campo FFD presenta pliegues en la caja. Reduce la deformación.')
        p=self.deform(dims,controls)
        return p,validate(p,self.faces),minimum
