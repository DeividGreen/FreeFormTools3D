"""Conforming plane insertion in closed indexed triangle meshes.

This is a subdivision, not a cut into separate shells. Existing coordinates
are unchanged; each crossed indexed edge gets one shared intersection vertex.
"""
from dataclasses import dataclass
import numpy as np
from freeform_tools_mesh_ffd import arrays, validate, edge_data, MAX_FACES, MeshBudgetError
from freeform_tools_mesh_elements import Elements
from freeform_tools_mesh_contours import ContourIndex

@dataclass(frozen=True)
class InsertedSection:
    points: np.ndarray
    faces: np.ndarray
    edges: tuple
    loops: int
    added_vertices: int


def insert_section(points, faces, axis, level, limit=MAX_FACES):
    p,f=arrays(points,faces)
    axis=int(axis);level=float(level)
    if axis not in (0,1,2) or not np.isfinite(level):raise ValueError('Plano de sección no válido.')
    if not p[:,axis].min()<=level<=p[:,axis].max():raise ValueError('El plano no intersecta la malla.')
    before=validate(p,f)
    d=p[:,axis]-level
    _,e,inv,counts=edge_data(f)
    # Use exact equality for existing vertices: no snapping or moving the source.
    a,b=d[e].T;marked=((a<0)&(b>0))|((a>0)&(b<0))
    flags=marked[inv];n=flags.sum(axis=1);added=int(marked.sum())
    if len(f)+int(n.sum())>min(limit,MAX_FACES):raise MeshBudgetError('La sección supera el presupuesto de 300000 triángulos.')
    if added:
        crossed=e[marked];a,b=d[crossed].T;t=a/(a-b)
        q=p[crossed[:,0]]+(p[crossed[:,1]]-p[crossed[:,0]])*t[:,None];q[:,axis]=level
        # Very close cuts can make the native float32 mesh weld or collapse.
        # Reject instead of silently shifting old vertices or changing topology.
        ends=p[crossed].astype(np.float32);q32=q.astype(np.float32)
        if np.any(np.all(q32[:,None,:]==ends,axis=2)):
            raise ValueError('La sección pasa demasiado cerca de un vértice. Ajusta la coordenada del plano.')
        mid=np.full(len(e),-1,np.int64);mid[marked]=np.arange(len(p),len(p)+added)
        p2=np.vstack((p,q));m=mid[inv];out=[f[n==0]]
        for i in range(3):
            j,k=(i+1)%3,(i+2)%3
            sel=(n==1)&flags[:,i];a,b,c=f[sel][:,[i,j,k]].T;x=m[sel,i]
            out.extend((np.column_stack((a,x,c)),np.column_stack((x,b,c))))
            sel=(n==2)&flags[:,i]&flags[:,j];a,b,c=f[sel][:,[i,j,k]].T;x,y=m[sel][:,[i,j]].T
            out.extend((np.column_stack((x,b,y)),np.column_stack((a,x,y)),np.column_stack((a,y,c))))
        if np.any(n>2):raise ValueError('Plano de sección no válido.')
        f2=np.concatenate(out)
        if len(f2)!=len(f)+int(n.sum()):raise ValueError('Plano de sección no válido.')
    else:p2,f2=p,f
    after=validate(p2,f2)
    if not np.isclose(before,after,rtol=1e-10,atol=1e-10):raise ValueError('La subdivisión no conserva el volumen de la malla.')
    elem=Elements(f2,len(p2));idx=ContourIndex(p2,elem);z=p2[:,axis]-level
    on=np.all(z[elem.edges]==0,axis=1);mask=np.zeros(len(elem.edges),bool)
    a,b=z[idx.opposite].T
    # Crossings and perimeter of coplanar caps, not internal coplanar diagonals.
    mask[idx.two]=on[idx.two]&(((a<0)&(b>0))|((a>0)&(b<0))|((a==0)^(b==0)))
    mask |= on & idx.boundary
    ids=np.flatnonzero(mask)
    if not len(ids):raise ValueError('No se encontró un contorno en el plano indicado.')
    # Every selected component must be a closed loop; reject tangencies or
    # junctions rather than present an ambiguous ring as a usable section.
    rows=elem.edges[ids];verts,degree=np.unique(rows.ravel(),return_counts=True)
    if np.any(degree!=2):raise ValueError('La sección contiene bifurcaciones o contornos abiertos. Desplaza ligeramente el plano.')
    adj={}
    for a,b in rows:adj.setdefault(int(a),[]).append(int(b));adj.setdefault(int(b),[]).append(int(a))
    remaining=set(adj);loops=0
    while remaining:
        loops+=1;stack=[remaining.pop()]
        while stack:
            for v in adj[stack.pop()]:
                if v in remaining:remaining.remove(v);stack.append(v)
    return InsertedSection(p2,f2,tuple(ids.tolist()),loops,added)
