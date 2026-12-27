"""Read-only, vectorized preview of the same plane cut as insert_section.

Uses indexed edge identities, not coordinate welding; no topology is changed.
"""
from dataclasses import dataclass
import numpy as np

@dataclass(frozen=True)
class SectionPreview:
    segments: np.ndarray
    added_vertices: int
    triangles: int
    closed: bool
    near_vertex: bool


def preview_section(points, elements, axis, level):
    p=np.asarray(points,float);f=elements.faces;e=elements.edges;fe=elements.face_edges
    axis=int(axis);level=float(level)
    if axis not in (0,1,2) or not np.isfinite(level):raise ValueError('Plano de sección no válido.')
    d=p[:,axis]-level;s=np.sign(d).astype(np.int8);a,b=d[e].T
    cross=((a<0)&(b>0))|((a>0)&(b<0));cross_ids=np.flatnonzero(cross);ends=e[cross_ids]
    q=p[ends[:,0]]+(p[ends[:,1]]-p[ends[:,0]])*(a[cross]/(a[cross]-b[cross]))[:,None];q[:,axis]=level
    near=bool(np.any(np.all(q.astype(np.float32)[:,None,:]==p[ends].astype(np.float32),axis=2)))
    # Crossing faces have two intersection nodes, each an existing vertex or
    # an indexed edge crossing. One vertex may lie exactly in the plane.
    fs=s[f];hit=np.flatnonzero((fs.min(axis=1)<0)&(fs.max(axis=1)>0))
    lookup=np.full(len(e),-1,np.int64);lookup[cross_ids]=np.arange(len(q))+len(p)
    nodes=np.concatenate((np.where(fs[hit]==0,f[hit],-1),lookup[fe[hit]]),axis=1)
    pairs=nodes[nodes>=0].reshape(-1,2)
    # Existing planar edges: keep opposite-side crossings and perimeters of
    # coplanar caps, not internal cap diagonals or tangent contacts.
    on=(a==0)&(b==0);opp=fs[:,[2,0,1]].ravel();ids=fe.ravel()
    count=np.bincount(ids,minlength=len(e));pos=np.bincount(ids,weights=(opp>0),minlength=len(e));neg=np.bincount(ids,weights=(opp<0),minlength=len(e));zero=count-pos-neg
    on &= ((pos>0)&(neg>0))|((zero>0)&((pos+neg)>0))|(count==1)
    pairs=np.vstack((pairs,e[on]));allp=np.vstack((p,q));segments=allp[pairs]
    degree=np.unique(pairs.ravel(),return_counts=True)[1]
    return SectionPreview(segments,len(q),len(f)+int(cross[fe].sum()),bool(len(pairs)>0 and np.all(degree==2)),near)


def plane_frame(points,axis,level):
    """Four padded frame corners, with exact section coordinate."""
    p=np.asarray(points,float);lo=p.min(axis=0);hi=p.max(axis=0);pad=max(float(np.linalg.norm(hi-lo))*.025,1e-8)
    lo-=pad;hi+=pad;lo[axis]=hi[axis]=level
    u,v=[i for i in range(3) if i!=axis];out=np.tile(lo,(4,1));out[1:3,u]=hi[u];out[2:,v]=hi[v]
    return out


def slider_level(lo,hi,value,steps=10000):
    return float(lo+(hi-lo)*max(0,min(steps,int(value)))/steps)


def level_slider(lo,hi,level,steps=10000):
    return max(0,min(steps,int(round((level-lo)/(hi-lo)*steps)))) if hi>lo else 0
