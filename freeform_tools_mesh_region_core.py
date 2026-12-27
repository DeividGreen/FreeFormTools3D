"""Conforming axial cuts with no caps or geometry changes, then rigid ends."""
import numpy as np
from freeform_tools_mesh_ffd import arrays,validate,edge_data,_split_edges,MAX_FACES
from freeform_tools_mesh_axial import mesh_frame,auto_tolerance,deform_mesh
from freeform_tools_region_math import stations
from freeform_tools_local_axis_core import LocalAxisField


def region_field(points,axis,low,high,angle,reverse=False):
    bounds=tuple(zip(points.min(axis=0),points.max(axis=0)))
    stations(bounds,axis,low,high)
    if not np.isfinite(angle) or abs(angle)>180.:
        raise ValueError('Giro entre −180° y +180°.')
    base,direction,length=mesh_frame(points,axis,reverse)
    a,b=(100.-high,100.-low) if reverse else (low,high)
    return LocalAxisField(base,direction,length,angle,a/100.,b/100.)


def split_plane(p,f,axis,level,limit=MAX_FACES):
    """Split shared edges at their true intersection; preserve orientation.
    Existing vertices on the plane are reused, never duplicated or welded.
    Roundoff-scale near hits are treated as on-plane, without moving them.
    """
    _,e,inv,_=edge_data(f)
    z=p[:,axis]-level
    eps=8*np.finfo(float).eps*max(1.,abs(level),float(np.max(np.abs(p[:,axis]))))
    a,b=e.T
    mark=((z[a]<-eps)&(z[b]>eps))|((z[b]<-eps)&(z[a]>eps))
    if mark.any():
        i,j=e[mark].T
        u=(z[i]/(z[i]-z[j]))[:,None]
        new=p[i]+u*(p[j]-p[i])
        new[:,axis]=level
        p,f=_split_edges(p,f,e,inv,mark,limit,split_points=new)
    # No facet may straddle a cut, including when a vertex is already on it.
    zz=p[f,axis]-level
    if np.any((zz.min(axis=1)<-eps)&(zz.max(axis=1)>eps)):
        raise ValueError('No se pudo completar un corte de la malla.')
    return p,f


def cut_region(points,faces,field,limit=MAX_FACES):
    p,f=arrays(points,faces)
    before=validate(p,f)
    if len(f)>limit:raise ValueError('La malla supera el presupuesto de triángulos.')
    axis=int(np.argmax(np.abs(field.axis)))
    levels=sorted(float(field.base[axis]+field.axis[axis]*field.length*t)
                  for t in (field.start,field.end))
    for level in levels:p,f=split_plane(p,f,axis,level,limit)
    after=validate(p,f)
    if not np.isclose(before,after,rtol=2e-8,atol=1e-10):
        raise ValueError('Los cortes alteran el volumen de la malla original.')
    return p,f


def deform_region(points,faces,field,tolerance=None,limit=MAX_FACES):
    p,f=cut_region(points,faces,field,limit)
    tol=auto_tolerance(points) if tolerance is None else tolerance
    q,g,info=deform_mesh(p,f,field,tol,limit)
    return q,g,dict(info,cut_triangles=len(f))
