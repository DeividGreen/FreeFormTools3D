"""Private 0.29.31 face-unification parameterisation.

Normalised boundary arc length gives corresponding points on geometrically
shared sides even when their original UV speeds differ. The interpolated map
is checked for foldovers before it is used. It evaluates the ORIGINAL face,
not a new approximation. All final CAD validation remains in the caller.
"""
import numpy as np
from functools import lru_cache


def side_uv(side,t):return ((0.,t),(1.,t),(t,0.),(t,1.))[side]


def arc_mapping(base,resolution=513):
    t=np.linspace(0.,1.,resolution)
    inverse=[]
    for side in range(4):
        pts=np.asarray([base(*side_uv(side,float(x))) for x in t],float)
        lengths=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(pts,axis=0),axis=1))]
        if not np.isfinite(lengths).all() or lengths[-1]<=1e-12:
            raise ValueError('Reparametrización: borde degenerado.')
        lengths/=lengths[-1]
        # Degenerate sampled intervals are not invertible; do not hide poles.
        if np.min(np.diff(lengths))<=1e-15:
            raise ValueError('Reparametrización: borde no monótono.')
        inverse.append(lengths)
    def uv(u,v):
        x=(1-v)*np.interp(u,inverse[2],t)+v*np.interp(u,inverse[3],t)
        y=(1-u)*np.interp(v,inverse[0],t)+u*np.interp(v,inverse[1],t)
        return float(x),float(y)
    # A transfinite blend of the four arc maps can fold with very different
    # opposite-side speeds. Reject the chart instead of clamping its Jacobian.
    vals=np.linspace(0,1,25)
    m=np.asarray([[uv(x,y) for y in vals] for x in vals])
    du=m[1:,:-1]-m[:-1,:-1];dv=m[:-1,1:]-m[:-1,:-1]
    det=du[...,0]*dv[...,1]-du[...,1]*dv[...,0]
    if not np.isfinite(det).all() or det.min()<=1e-10:
        raise ValueError('Reparametrización: mapa UV con pliegues.')
    @lru_cache(maxsize=32768)
    def at(u,v):return base(*uv(float(u),float(v)))
    at.rotation=base.rotation;at.flip=base.flip;at.warped=True
    return at


def mapped(cad,f,rotation,flip=False,policy=None):
    from freeform_tools_reconstruct_core import _mapping
    b=_mapping(f,cad,rotation,flip)
    return arc_mapping(b,policy.get('arc_resolution',513)) if policy and policy.get('reparam') else b
