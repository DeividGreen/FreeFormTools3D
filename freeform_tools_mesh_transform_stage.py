"""Frozen-reference live transforms and reflection, independent of FreeCAD."""
import numpy as np
from freeform_tools_mesh_edit_core import selection_ids, influence


def neutral(mode):
    return np.ones(3) if mode==2 else np.zeros(3)


def reference_ids(points, ids, axis, offset, side):
    p=np.asarray(points,float); ids=selection_ids(p,ids)
    eps=max(5.1e-6,float(np.ptp(p[:,axis]))*1e-8)
    return ids[(p[ids,axis]-offset)*side>=-eps],eps


def verify_pairs(points,ids,index,side):
    """Require reciprocal selected partners off the plane, never silently move unselected partners."""
    p=np.asarray(index.p,float); ids=selection_ids(points,ids)
    if len(p)!=len(points):raise ValueError('Conectividad de malla no válida.')
    ref,eps=reference_ids(p,ids,index.axis,index.offset,side)
    if not len(ref):raise ValueError('Selecciona elementos en el lado de referencia.')
    off=ids[np.abs(p[ids,index.axis]-index.offset)>eps]
    hits=index.nearest(off);good=hits>=0
    index.nearest(hits[good]);good[good]=(index.cache[hits[good]]==off[good]) & np.isin(hits[good],ids) & ((p[hits[good],index.axis]-index.offset)*(p[off[good],index.axis]-index.offset)<0)
    if not np.all(good):raise ValueError('Transformación especular: %d vértices sin pareja seleccionada al otro lado. Ajusta la simetría o desactiva la transformación especular.'%np.count_nonzero(~good))
    return ref,eps


def mirror_weights(weights,index):
    """Use a common weight for reciprocal partners, without snapping geometry.

    Max preserves the influence requested on either side. Unmatched vertices
    keep their original weight; pairs are identities from the symmetry reference.
    """
    w=np.asarray(weights,float).copy();active=np.flatnonzero(w>0)
    hits=index.nearest(active);good=hits>=0
    index.nearest(hits[good]);d=index.p[:,index.axis]-index.offset
    good[good]=(index.cache[hits[good]]==active[good]) & ((d[hits[good]]*d[active[good]]<0)|(hits[good]==active[good]))
    a,b=active[good],hits[good];shared=np.maximum(w[a],w[b]);w[a]=shared;w[b]=shared
    return w


def weighted_transform(p, w, pivot, mode, values):
    v=w[:,None];values=np.asarray(values,float)
    if mode==0:return p+v*values
    q=p-pivot
    if mode==2:return q*(1+v*(values-1))+pivot
    if mode!=1:raise ValueError('Modo de transformación no válido.')
    x,y,z=q.T;alpha,beta,gamma=np.deg2rad(v*values).T
    y,z=y*np.cos(alpha)-z*np.sin(alpha),y*np.sin(alpha)+z*np.cos(alpha)
    x,z=x*np.cos(beta)+z*np.sin(beta),-x*np.sin(beta)+z*np.cos(beta)
    x,y=x*np.cos(gamma)-y*np.sin(gamma),x*np.sin(gamma)+y*np.cos(gamma)
    return np.column_stack((x,y,z))+pivot


class TransformStage:
    """An immutable baseline: each preview is absolute relative to this stage."""
    def __init__(self,points,ids,mode,weights=None,mirror=None,side=1):
        self.points=np.asarray(points,float).copy();self.ids=selection_ids(self.points,ids);self.mode=int(mode)
        if self.mode not in (0,1,2):raise ValueError('Modo de transformación no válido.')
        self.weights=influence(self.points,self.ids) if weights is None else np.asarray(weights,float).copy()
        if self.weights.shape!=(len(self.points),) or not np.isfinite(self.weights).all() or np.any((self.weights<0)|(self.weights>1)) or np.any(self.weights[self.ids]!=1):raise ValueError('Radio o tipo de influencia no válido.')
        self.reference=self.ids;self.mirror=None;self.mirror_labels=None
        if mirror is not None:
            if side not in (-1,1):raise ValueError('Lado de referencia no válido.')
            self.reference,eps=verify_pairs(self.points,self.ids,mirror,side)
            self.mirror=(mirror.axis,mirror.offset,side,eps)
            self.mirror_labels=mirror.p[:,mirror.axis]-mirror.offset
            self.weights=mirror_weights(self.weights,mirror)
        self.active=np.flatnonzero(self.weights>0)
        self.pivot=self.points[self.reference].mean(axis=0)
        self.values=neutral(mode);self.recorded=False

    def preview(self,values):
        values=np.asarray(values,float)
        if values.shape!=(3,) or not np.isfinite(values).all() or (self.mode==2 and np.any(values<=0)):raise ValueError('Transformación no válida; los factores deben ser positivos.')
        result=self.points.copy()
        if np.array_equal(values,neutral(self.mode)):return result
        i=self.active;p=self.points[i].copy();w=self.weights[i]
        if self.mirror is None:
            result[i]=weighted_transform(p,w,self.pivot,self.mode,values)
        else:
            axis,offset,side,eps=self.mirror
            d=self.mirror_labels[i];opposite=d*side < -eps;center=np.abs(d)<=eps
            p[opposite,axis]=2*offset-p[opposite,axis]
            q=weighted_transform(p,w,self.pivot,self.mode,values)
            q[opposite,axis]=2*offset-q[opposite,axis]
            # Vertices on the symmetry plane may move tangentially, not tear off it.
            q[center,axis]=self.points[i[center],axis]
            result[i]=q
        if not np.isfinite(result).all() or np.max(np.abs(result))>1e8:raise ValueError('Coordenadas fuera de rango.')
        return result
