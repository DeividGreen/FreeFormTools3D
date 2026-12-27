"""Conforming refinement of a mesh before a non-linear FFD.

Sample the difference between the continuous field and the linear triangle
interpolant. This is a sampled approximation criterion, not a rigorous bound.
The reference surface is unchanged, and shared edges are always split together.
"""
import math
import numpy as np
from freeform_tools_mesh_ffd import (MAX_FACES, MeshField, MeshBudgetError,
    edge_data, _split_edges, weight_matrix, validate)
from freeform_tools_cage_math import lattice, offsets, check_field


def _displacement(points, box, dims, delta, chunk=8192):
    out=np.empty_like(points,dtype=np.float64)
    for i in range(0,len(points),chunk):
        out[i:i+chunk]=weight_matrix(points[i:i+chunk],box,dims)@delta
    return out


def deviation_marks(p,f,box,dims,delta,tolerance,return_scores=False):
    """Return shared edge marks and worst sampled chord error in mm."""
    _,e,inv,_=edge_data(f)
    d=_displacement(p,box,dims,delta)
    scores=np.zeros(len(e),dtype=float)
    worst=0.
    # Compare displacement rather than world coordinates to avoid cancellation.
    for t in (.25,.5,.75):
        a,b=e.T
        x=(1-t)*p[a]+t*p[b]
        err=np.linalg.norm(_displacement(x,box,dims,delta)-((1-t)*d[a]+t*d[b]),axis=1)
        np.maximum(scores,err,out=scores)
        worst=max(worst,float(err.max()))
    # An interior sample also detects distortions not visible at the edges.
    # Mark all three edges of affected triangles, including their neighbours.
    for bary in ((1/3,1/3,1/3),(.5,.25,.25),(.25,.5,.25),(.25,.25,.5)):
        w=np.asarray(bary)
        for i in range(0,len(f),8192):
            tri=f[i:i+8192]
            x=np.einsum('j,ijk->ik',w,p[tri])
            lin=np.einsum('j,ijk->ik',w,d[tri])
            err=np.linalg.norm(_displacement(x,box,dims,delta)-lin,axis=1)
            worst=max(worst,float(err.max()))
            np.maximum.at(scores,inv[i:i+len(tri)].ravel(),np.repeat(err,3))
    result=(e,inv,scores>tolerance,worst)
    return (*result,scores) if return_scores else result


def adaptive_field(field,dims,controls,tolerance,limit=MAX_FACES,max_passes=8,best_effort=False):
    """Return (new field or same field, sampled error, subdivision passes).

    Never mutate the input on failure or exceed budget. Only explicit
    best_effort allows an unmet target, returning the actual sampled error. The original FFD reference box remains fixed.
    """
    tolerance=float(tolerance)
    if not math.isfinite(tolerance) or tolerance<=0:
        raise ValueError('La tolerancia adaptativa debe ser positiva.')
    delta=np.asarray(offsets(lattice(field.bounds,dims),controls))
    if check_field(field.bounds,dims,delta,strict=False)<=0:
        raise ValueError('El campo FFD presenta pliegues en la caja. Reduce la deformación.')
    p,f=field.points,field.faces
    def finish(p,f,worst,step):
        if step==0:return field,worst,step
        validate(p,f)
        result=MeshField(p,f,0.)
        result.bounds=field.bounds
        result.input_count=field.input_count
        result.max_edge=field.max_edge
        for attr in ('cad_deflection','cad_angular'):
            if hasattr(field,attr):setattr(result,attr,getattr(field,attr))
        return result,worst,step
    for step in range(max_passes+1):
        e,inv,marked,worst,scores=deviation_marks(p,f,field.bounds,dims,delta,tolerance,True)
        if not marked.any():return finish(p,f,worst,step)
        if step==max_passes:
            if best_effort:return finish(p,f,worst,step)
            raise ValueError('El refinamiento adaptativo no alcanzó la tolerancia muestreada. Aumenta la tolerancia.')
        try:p,f=_split_edges(p,f,e,inv,marked,limit)
        except MeshBudgetError as exc:
            if not best_effort:
                raise MeshBudgetError('El refinamiento adaptativo supera el límite de triángulos. Aumenta la tolerancia adaptativa o reduce la resolución inicial.') from exc
            # A closed manifold adds exactly two triangles per split edge.
            # Prioritize the largest sampled deviations; no smoothing or decimation.
            capacity=max(0,(limit-len(f))//2)
            if not capacity:return finish(p,f,worst,step)
            ranked=np.flatnonzero(marked)
            ranked=ranked[np.argsort(-scores[ranked],kind='stable')[:capacity]]
            selected=np.zeros(len(e),dtype=bool);selected[ranked]=True
            p,f=_split_edges(p,f,e,inv,selected,limit)
            _,_,_,worst=deviation_marks(p,f,field.bounds,dims,delta,tolerance)
            return finish(p,f,worst,step+1)
    raise AssertionError('unreachable')
