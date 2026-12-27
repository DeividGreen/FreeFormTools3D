"""Visible-surface smoothing strokes. Frozen screen coordinates per stroke."""
import numpy as np
from freeform_tools_mesh_smoothing import LocalSmoother


def stroke_weights(screen,a,b,radius,visibility=None):
    p=np.asarray(screen,float);a=np.asarray(a,float);b=np.asarray(b,float);r=float(radius)
    if not np.isfinite(r) or r<=0:raise ValueError('Invalid brush radius')
    ids=np.flatnonzero(np.all((p>=np.minimum(a,b)-r)&(p<=np.maximum(a,b)+r),axis=1))
    v=p[ids]-a;d=b-a;den=d@d
    if den:v-=np.clip(v@d/den,0,1)[:,None]*d
    t=np.maximum(0,1-np.linalg.norm(v,axis=1)/r);w=np.zeros(len(p));w[ids]=t*t*(3-2*t)
    if visibility is not None:
        active=np.flatnonzero(w>0);visible=visibility.visible(active);w[np.setdiff1d(active,visible)]=0
    return w


class BrushStroke:
    def __init__(self,points,faces,screen,visibility,radius,strength,protect=True):
        self.initial=np.asarray(points,float).copy();self.points=self.initial.copy();self.screen=np.asarray(screen,float);self.visibility=visibility
        self.radius=float(radius);self.strength=float(strength);self.smoother=LocalSmoother(points,faces,protect);self.last=None
        if not 0<=self.strength<=1:raise ValueError('Invalid brush strength')
    def move(self,p,final=False):
        p=np.asarray(p,float);a=p if self.last is None else self.last
        if self.last is not None and (np.array_equal(p,a) or (not final and np.linalg.norm(p-a)<max(2,self.radius*.25))):return False
        self.last=p.copy()
        if not self.strength:return False
        w=stroke_weights(self.screen,a,p,self.radius,self.visibility)
        if not np.any(w):return False
        # 100% increases passes, never an unstable Laplacian coefficient.
        q=self.smoother.smooth_local(self.points,w,min(.5,.12+.38*self.strength),max(1,int(np.ceil(5*self.strength))))
        if np.array_equal(q,self.points):return False
        self.points=q;return True
