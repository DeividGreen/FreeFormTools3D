"""Conservative stationary-region masks, shared by UV and FFD editors.
The spatial envelopes contain the protected geometry; masks are zero throughout
those envelopes. Reconstruction is still subject to the CAD tolerance.
"""
import re
import numpy as np
from freeform_tools_smooth_field import smoothstep


def split_name(token):
    m=re.fullmatch(r'((?:Vertex|Edge|Face)[1-9][0-9]*)(?::([XYZxyz]+))?',token)
    if not m:raise ValueError('Usa Vertex1, Edge2, Face3 o Face3:XY para fijar solo esos ejes.')
    name,axes=m.groups();axes=axes.upper() if axes else 'XYZ'
    return name,''.join(a for a in 'XYZ' if a in axes)


def axis_name(name,axes):
    name,_=split_name(name)
    axes=tuple(axes)
    if set(axes)-set('XYZ'):raise ValueError('Ejes de restricción inválidos.')
    axes=''.join(a for a in 'XYZ' if a in axes)
    if not axes:raise ValueError('Selecciona al menos un eje fijo.')
    return name if axes=='XYZ' else name+':'+axes


def parse_names(text):
    tokens=re.split(r'[\s,;]+',text.strip()) if text.strip() else []
    merged={}
    for token in tokens:
        name,axes=split_name(token);merged.setdefault(name,set()).update(axes)
    return tuple(axis_name(name,axes) for name,axes in merged.items())


class Region:
    def __init__(self,lo,hi,plane=None,line=None):
        self.lo=np.asarray(lo,float);self.hi=np.asarray(hi,float)
        self.plane=plane;self.line=line
        if self.lo.shape!=(3,) or self.hi.shape!=(3,) or not np.isfinite([self.lo,self.hi]).all() or np.any(self.lo>self.hi):raise ValueError('Región fija inválida.')
    def distance(self,p):
        p=np.asarray(p,float)
        d=np.linalg.norm(np.maximum(np.maximum(self.lo-p,p-self.hi),0.),axis=-1)
        if self.plane is not None:
            a,n=self.plane;n=np.asarray(n,float);d=np.maximum(d,np.abs((p-a)@n)/np.linalg.norm(n))
        if self.line is not None:
            a,b=map(lambda x:np.asarray(x,float),self.line);v=b-a
            den=float(v@v)
            if den>1e-20:
                t=np.clip((p-a)@v/den,0.,1.);d=np.maximum(d,np.linalg.norm(p-a-t[...,None]*v,axis=-1))
        return d


class ConstraintMask:
    def __init__(self,regions,width,pad=1e-7,axes=None):
        self.regions=tuple(regions);self.width=float(width);self.pad=float(pad)
        self.axes=tuple(axes) if axes is not None else ('XYZ',)*len(self.regions)
        if len(self.axes)!=len(self.regions) or any(not a or set(a)-set('XYZ') for a in self.axes):raise ValueError('Ejes de restricción inválidos.')
        if not np.isfinite(self.width) or self.width<=0:raise ValueError('Radio de transición inválido.')
    def weights(self,p):
        p=np.asarray(p,float);w=np.ones(p.shape)
        for r,axes in zip(self.regions,self.axes):
            f=smoothstep((r.distance(p)-self.pad)/self.width)
            for i,a in enumerate('XYZ'):
                if a in axes:w[...,i]*=f
        return w
    def apply(self,p,q):
        p=np.asarray(p,float);q=np.asarray(q,float);return p+(q-p)*self.weights(p)
    def wrap(self,field):return lambda p:self.apply(p,field(p))
