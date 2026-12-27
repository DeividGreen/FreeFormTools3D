"""Conforming local refinement of a frozen direct proportional transform."""
from dataclasses import dataclass
import numpy as np
from freeform_tools_mesh_ffd import MAX_FACES, edge_data, _split_edges, validate
from freeform_tools_mesh_elements import Elements
from freeform_tools_mesh_edit_core import influence
from freeform_tools_mesh_transform_stage import weighted_transform

@dataclass
class RefinedTransform:
    points: np.ndarray
    faces: np.ndarray
    weights: np.ndarray
    elements: list
    error: float
    passes: int
    limited: bool


def face_parents(flags):
    n=flags.sum(axis=1);out=[np.flatnonzero(n==0)]
    for i in range(3):
        j=(i+1)%3
        out.extend([np.flatnonzero((n==1)&flags[:,i])]*2)
        out.extend([np.flatnonzero((n==2)&flags[:,i]&flags[:,j])]*3)
    out.extend([np.flatnonzero(n==3)]*4)
    return np.concatenate(out)


def refine_transform(stage,faces,deformed,values,radius,falloff,tolerance,mode,element_ids,
                     distances=None,limit=MAX_FACES,max_passes=3):
    if stage.mirror is not None or not np.isfinite(radius) or radius<=0 or not np.isfinite(tolerance) or tolerance<=0:
        raise ValueError('Parámetros de refinamiento directo no válidos.')
    p=stage.points.copy();f=np.asarray(faces,np.int64);q=np.asarray(deformed,float).copy();w=stage.weights.copy()
    if q.shape!=p.shape or not np.isfinite(q).all() or len(f)>limit or max_passes<0 or falloff not in ('smooth','linear'):
        raise ValueError('Parámetros de refinamiento directo no válidos.')
    corr=q-weighted_transform(p,w,stage.pivot,stage.mode,values)
    d=None if distances is None else np.asarray(distances,float).copy()
    if d is not None and (d.shape!=w.shape or np.isnan(d).any() or np.any(d<0)):
        raise ValueError('Parámetros de refinamiento directo no válidos.')
    if d is not None:d=np.minimum(d,radius+float(np.linalg.norm(np.ptp(p,axis=0))))
    ids=list(element_ids);passes=0;worst=0.;limited=False
    def sample(a,b,t):
        x=p[a]*(1-t)+p[b]*t
        dd=None if d is None else d[a]*(1-t)+d[b]*t
        if dd is None:
            seeds=stage.points[stage.ids];n=len(seeds)
            ww=influence(np.vstack((seeds,x)),range(n),radius,falloff)[n:]
        else:
            u=np.clip(1-dd/radius,0,1);ww=u*u*(3-2*u) if falloff=='smooth' else u
        full=(w[a]==1)&(w[b]==1);ww[full]=1.
        if dd is not None:dd[full]=0.
        cc=corr[a]*(1-t)+corr[b]*t
        cc[ww==0]=0.
        y=weighted_transform(x,ww,stage.pivot,stage.mode,values)+cc
        return x,ww,dd,cc,y
    for step in range(max_passes+1):
        _,e,inv,counts=edge_data(f)
        if np.any(counts!=2):raise ValueError('El refinamiento directo requiere una malla cerrada.')
        a,b=e.T;active=np.flatnonzero(((w[a]>0)|(w[b]>0))&~((w[a]==1)&(w[b]==1)))
        scores=np.zeros(len(e))
        for t in (.25,.5,.75):
            if not len(active):break
            u,v=a[active],b[active];y=sample(u,v,t)[-1]
            scores[active]=np.maximum(scores[active],np.linalg.norm(y-(q[u]*(1-t)+q[v]*t),axis=1))
        worst=float(scores.max()) if len(scores) else 0.
        marks=np.flatnonzero(scores>tolerance)
        if not len(marks):break
        capacity=max(0,(limit-len(f))//2)
        if step==max_passes or capacity==0:limited=True;break
        if len(marks)>capacity:marks=marks[np.argsort(-scores[marks],kind='stable')[:capacity]]
        marked=np.zeros(len(e),bool);marked[marks]=True;marks=np.flatnonzero(marked)
        u,v=a[marks],b[marks];_,ww,dd,cc,y=sample(u,v,.5)
        prev_n=len(p);m=np.full(len(e),-1,np.int64);m[marks]=np.arange(prev_n,prev_n+len(marks))
        if mode==1:
            old=np.asarray(ids,dtype=np.int64);unchanged=old[~marked[old]];split=old[marked[old]]
            selected=np.vstack((e[unchanged],np.column_stack((e[split,0],m[split])),np.column_stack((m[split],e[split,1]))))
        elif mode==2:
            parent=face_parents(marked[inv]);ids=np.flatnonzero(np.isin(parent,ids)).tolist()
        p,f=_split_edges(p,f,e,inv,marked,limit)
        q=np.vstack((q,y));w=np.r_[w,ww];corr=np.vstack((corr,cc))
        if d is not None:d=np.r_[d,dd]
        if mode==1:
            new=Elements(f,len(p));lookup=new.lookup(1);ids=sorted(lookup[tuple(sorted(row))] for row in selected.tolist())
        passes+=1
    if passes:
        validate(p,f);validate(q,f)
    return RefinedTransform(q,f,w,ids,worst,passes,limited)
