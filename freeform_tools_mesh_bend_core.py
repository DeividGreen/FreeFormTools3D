"""Indexed Bend; shared CAD field, conforming mesh cuts and adaptive refinement.

Only mesh geometry is emitted. No exact volume/perimeter target; the sampled
error is a preferred resolution, not a validity gate.
"""
import numpy as np
from freeform_tools_bend_core import minimum_jacobian
from freeform_tools_bend_region import ProtectedBendField
from freeform_tools_bend_free import FreePlaneField,split_display_plane
from freeform_tools_mesh_ffd import arrays,validate,edge_data,_split_edges,MAX_FACES,MeshBudgetError
from freeform_tools_mesh_axial import auto_tolerance,deformation_marks
from freeform_tools_mesh_region_core import split_plane


def progress(p,field):
    if isinstance(field,FreePlaneField):return field.progress(p)
    t=(p-field.base)@field.axis/field.length
    return np.clip(t,0.,1.) if isinstance(field,ProtectedBendField) else t


def angular_travel(p,e,field):
    t=progress(p,field)
    return np.abs(t[e[:,1]]-t[e[:,0]])*abs(field.angle)


def partition(p,f,field,limit=MAX_FACES):
    """Split at the actual boundaries; never bridge an end and the arc."""
    if isinstance(field,FreePlaneField):
        for c,n in field.planes():
            d=(p-c)@n
            eps=32*np.finfo(float).eps*max(1.,np.max(np.abs(p)),np.max(np.abs(c)))
            if not (d.min()<-eps and d.max()>eps):
                raise ValueError('Los dos planos deben cortar la malla.')
            p,f=split_display_plane(p,f,c,n,limit)
            d=((p-c)@n)[f]
            if np.any((d.min(1)<-eps)&(d.max(1)>eps)):
                raise ValueError('No se pudo completar un corte de la malla.')
        # Every facet belongs to one rigid end or the central region.
        d0,d1=field.distances(p[f].mean(axis=1))
        eps=32*np.finfo(float).eps*max(1.,np.max(np.abs(p)),np.max(np.abs(field.base)),np.max(np.abs(field.end)))
        if np.any((d0<-eps)&(d1<-eps)):
            raise ValueError('Los extremos protegidos se solapan. Reorienta o desplaza los planos.')
        if not (np.any(d0<-eps) and np.any(d1<-eps) and np.any((d0>eps)&(d1>eps))):
            raise ValueError('Región vacía o inválida.')
    elif isinstance(field,ProtectedBendField):
        i,levels=field.levels()
        for level in levels:p,f=split_plane(p,f,i,level,limit)
    return p,f


def deform_bend_mesh(points,faces,field,tolerance=None,limit=MAX_FACES,max_passes=14,return_reference=False):
    p,f=arrays(points,faces)
    before=validate(p,f)
    if len(f)>limit:raise MeshBudgetError('La malla supera el presupuesto de triángulos.')
    tol=auto_tolerance(p) if tolerance is None else float(tolerance)
    if not np.isfinite(tol) or tol<=0:raise ValueError('Tolerancia de refinamiento no válida.')
    if not field.angle:
        result=p.copy(),f.copy(),dict(error=0.,tolerance=tol,passes=0,volume=before,volume_error_percent=0.,warnings=[])
        return (*result,p.copy()) if return_reference else result
    p,f=partition(p,f,field,limit)
    validate(p,f)
    cut_count=len(f)
    if not isinstance(field,FreePlaneField):
        pts=p
        if isinstance(field,ProtectedBendField):
            z=(p-field.base)@field.axis
            eps=32*np.finfo(float).eps*max(1.,np.max(np.abs(p)),np.max(np.abs(field.base)),field.length)
            pts=p[(z>=-eps)&(z<=field.length+eps)]
        u=(pts-field.base)@field.direction
        if not len(u):raise ValueError('Región vacía o inválida.')
        if minimum_jacobian(field,(u.min(),u.max()))<=0:
            raise ValueError('Radio demasiado pequeño: la flexión pliega el material interior. Aumenta el radio o reduce el ángulo.')
    warnings=[]
    for step in range(max_passes+1):
        e,inv,mark,error,angular=deformation_marks(p,f,field,tol,angular_travel=angular_travel)
        if not mark.any():break
        if step==max_passes or len(f)+int(mark[inv].sum())>limit:
            # Prefer angular splits when all desired splits exceed budget.
            # The 15-degree target is not a validity gate. Only a sampled
            # half-turn or more across one chord would alias the deformation.
            severe=angular_travel(p,e,field)>15.
            if severe.any() and step<max_passes and len(f)+int(severe[inv].sum())<=limit:
                p,f=_split_edges(p,f,e,inv,severe,limit);continue
            if angular>=180.:
                raise MeshBudgetError('No hay resolución disponible para representar el giro de la flexión sin aliasing.')
            warnings.append('Refinamiento limitado: tolerancia de aproximación no alcanzada.')
            break
        p,f=_split_edges(p,f,e,inv,mark,limit)
    q=field(p);after=validate(q,f)
    result=q,f,dict(error=error,tolerance=tol,passes=step,volume=after,volume_error_percent=100*(after/before-1),
                    angular_step=angular,cut_triangles=cut_count,warnings=warnings)
    return (*result,p) if return_reference else result
