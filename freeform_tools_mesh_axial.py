"""Nonlinear axial deformation of an indexed closed mesh.

Refine on the original piecewise-linear surface, then apply the exact
continuous field to vertices. Shared edge splits avoid T-junctions.
No smoothing or CAD conversion. Error is sampled, not an exact Hausdorff bound.
"""
import numpy as np
from freeform_tools_mesh_ffd import arrays, validate, edge_data, _split_edges, MAX_FACES
from freeform_tools_local_axis_core import LocalAxisField


def mesh_frame(points, axis, reverse=False):
    p=np.asarray(points,float)
    a=np.eye(3)[int(axis)]
    lo,hi=p.min(axis=0),p.max(axis=0)
    base=(lo+hi)*.5
    base[axis]=lo[axis]
    length=float(hi[axis]-lo[axis])
    if reverse:
        base=base+length*a
        a=-a
    return base,a,length


def auto_tolerance(points):
    # A relative approximation target, not a weld or validity tolerance.
    return max(.005,float(np.linalg.norm(np.ptp(points,axis=0)))*.001)


def edge_angular_travel(p,e,field):
    """Total angular travel across each edge, including a peak inside it.

    For a localized peak, equal endpoint angles do not imply zero twist:
    the rotation may rise to the full requested angle and return between
    the two vertices. Test the exact normalized axial interval.
    """
    a,b=e.T
    if isinstance(field,LocalAxisField):
        z=(p-field.base)@field.axis/field.length
        w=field.weight(p)
        travel=np.abs(w[b]-w[a])
        if field.peak:
            mid=(field.start+field.end)*.5
            crosses=(np.minimum(z[a],z[b])<mid)&(np.maximum(z[a],z[b])>mid)
            travel[crosses]=2.-w[a[crosses]]-w[b[crosses]]
        return np.maximum(travel,0.)*abs(field.angle)
    return np.abs((p[b]-p[a])@field.axis)*abs(field.angle)/field.length


def deformation_marks(p,f,field,tol,angle_step=15.,angular_travel=None):
    """Sample edges and face interiors, and guard against whole-turn aliasing."""
    _,e,inv,_=edge_data(f)
    d=field(p)-p
    a,b=e.T
    scores=np.zeros(len(e),float)
    for t in (.25,.5,.75):
        x=(1.-t)*p[a]+t*p[b]
        err=np.linalg.norm((field(x)-x)-((1.-t)*d[a]+t*d[b]),axis=1)
        np.maximum(scores,err,out=scores)
    if isinstance(field,LocalAxisField):
        # A small-angle, very narrow peak may miss ordinary edge samples AND
        # stay below the angular guard. Explicitly sample its defining levels
        # wherever an edge crosses them, including the peak and transition.
        z=(p-field.base)@field.axis/field.length
        za,zb=z[a],z[b]
        for frac in (0.,.125,.25,.375,.5,.625,.75,.875,1.):
            level=field.start+frac*(field.end-field.start)
            ids=np.flatnonzero((np.minimum(za,zb)<level)&(level<np.maximum(za,zb)))
            if not len(ids):continue
            u=((level-za[ids])/(zb[ids]-za[ids]))[:,None]
            aa,bb=a[ids],b[ids]
            x=(1.-u)*p[aa]+u*p[bb]
            err=np.linalg.norm(field(x)-x-((1.-u)*d[aa]+u*d[bb]),axis=1)
            scores[ids]=np.maximum(scores[ids],err)
    for w in ((1/3,1/3,1/3),(.5,.25,.25),(.25,.5,.25),(.25,.25,.5)):
        for i in range(0,len(f),8192):
            tri=f[i:i+8192]
            x=np.einsum('j,ijk->ik',w,p[tri])
            lin=np.einsum('j,ijk->ik',w,d[tri])
            err=np.linalg.norm(field(x)-x-lin,axis=1)
            np.maximum.at(scores,inv[i:i+len(tri)].ravel(),np.repeat(err,3))
    # Reject angular aliasing even if all geometric samples miss a narrow
    # local peak, or the end of an edge returns to its original position.
    angular=edge_angular_travel(p,e,field) if angular_travel is None else angular_travel(p,e,field)
    marked=(scores>tol)|(angular>angle_step)
    return e,inv,marked,float(scores.max()),float(angular.max())


def deform_mesh(points,faces,field,tolerance=None,limit=MAX_FACES,max_passes=14):
    p,f=arrays(points,faces)
    if len(f)>limit:raise ValueError('La malla supera el presupuesto de triángulos.')
    before=validate(p,f)
    tol=auto_tolerance(p) if tolerance is None else float(tolerance)
    if not np.isfinite(tol) or tol<=0:raise ValueError('Tolerancia de refinamiento no válida.')
    if abs(field.angle)<1e-12:
        return p.copy(),f.copy(),dict(error=0.,tolerance=tol,passes=0,volume=before,volume_error_percent=0.)
    for step in range(max_passes+1):
        e,inv,mark,error,angular=deformation_marks(p,f,field,tol)
        if not mark.any():
            q=field(p)
            after=validate(q,f)
            return q,f,dict(error=error,tolerance=tol,passes=step,volume=after,
                            volume_error_percent=100*(after/before-1),angular_step=angular)
        if step==max_passes:
            raise ValueError('No se alcanzó la resolución necesaria para la torsión.')
        p,f=_split_edges(p,f,e,inv,mark,limit)
    raise AssertionError('unreachable')
