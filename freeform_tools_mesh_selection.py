"""Mesh area selection and reciprocal geometric reflection, without GUI dependencies."""
import numpy as np
from collections import defaultdict
from itertools import product


def box_hits(screen,a,b):
    p=np.asarray(screen,float);lo=np.minimum(a,b);hi=np.maximum(a,b)
    return np.flatnonzero(np.all((p>=lo)&(p<=hi),axis=1))


def brush_hits(screen,path,radius):
    """Union of circular brush sweeps, including between sampled cursor positions."""
    p=np.asarray(screen,float);path=np.asarray(path,float);r=float(radius)
    if not len(path) or r<=0:return np.empty(0,dtype=np.int64)
    found=np.zeros(len(p),bool)
    for a,b in zip(path,np.vstack((path[1:],path[-1:]))):
        lo=np.minimum(a,b)-r;hi=np.maximum(a,b)+r
        ids=np.flatnonzero(~found & np.all((p>=lo)&(p<=hi),axis=1))
        if not len(ids):continue
        d=b-a;v=p[ids]-a;dd=d@d
        if dd:v-=np.clip(v@d/dd,0.,1.)[:,None]*d
        found[ids[np.einsum('ij,ij->i',v,v)<=r*r]]=True
    return np.flatnonzero(found)


def camera_coordinates(points,forward,up,eye=None):
    """Use a world-space view direction, not a camera-position offset in orthographic views.
    Only perspective projection needs the true optical centre.
    """
    p=np.asarray(points,float);f=np.array(forward,float,copy=True);u=np.array(up,float,copy=True)
    if f.shape!=(3,) or u.shape!=(3,) or not np.isfinite([f,u]).all() or np.linalg.norm(f)<1e-12:
        raise ValueError('No se pudo determinar la dirección de la cámara.')
    f/=np.linalg.norm(f);right=np.cross(f,u);norm=np.linalg.norm(right)
    if norm<1e-12:raise ValueError('No se pudo determinar la dirección de la cámara.')
    right/=norm;u=np.cross(right,f)
    origin=(p.min(axis=0)+p.max(axis=0))/2 if eye is None else np.asarray(eye,float)
    if origin.shape!=(3,) or not np.isfinite(origin).all():raise ValueError('No se pudo determinar la dirección de la cámara.')
    return (p-origin)@np.stack((right,u,f)).T


def mirror_tolerance(points,faces):
    """Default matching distance based on actual tessellation spacing, not model size alone."""
    p=np.asarray(points,float);f=np.asarray(faces,np.int64)
    # Median edge length is robust against a small number of long or tiny edges.
    t=p[f];lengths=np.linalg.norm(t-np.roll(t,1,axis=1),axis=2).ravel()
    lengths=lengths[np.isfinite(lengths)&(lengths>0)]
    diagonal=float(np.linalg.norm(np.ptp(p,axis=0)))
    return max(.00001,diagonal*1e-4,.75*float(np.median(lengths)) if len(lengths) else 0.)


class Visibility:
    """Test projected vertices against the whole edited mesh (not other objects).
    Camera coordinates use increasing depth into the scene (signed in orthographic views). Perspective-correct
    depth interpolation, including occluders with no vertex inside the selection.
    Tile bounds are conservative; no screen-resolution depth raster is used.
    """
    def __init__(self,camera_points,faces,perspective=False):
        p=np.asarray(camera_points,float);self.f=np.asarray(faces,np.int64);self.z=p[:,2]
        if not np.isfinite(p).all() or (perspective and np.any(self.z<=0)):
            raise ValueError('Aleja la cámara para seleccionar solo los vértices visibles.')
        self.xy=p[:,:2]/self.z[:,None] if perspective else p[:,:2].copy()
        self.perspective=perspective;self.t=self.xy[self.f];self.tz=self.z[self.f]
        self.lo=self.t.min(axis=1);self.hi=self.t.max(axis=1)
        self.origin=self.xy.min(axis=0);self.span=np.maximum(np.ptp(self.xy,axis=0),1e-15)
        # A small relative epsilon for roundoff on shared vertices / edges.
        self.eps=max(1e-10,float(np.ptp(p,axis=0).max())*1e-8,float(np.abs(self.z).max())*1e-13)
        self.cache=np.full(len(p),-1,dtype=np.int8)
    def visible(self,ids):
        ids=np.asarray(sorted(set(ids)),np.int64)
        todo=ids[self.cache[ids]<0]
        if not len(todo):return ids[self.cache[ids]==1]
        n=32;cells=np.clip(np.floor((self.xy[todo]-self.origin)/self.span*n).astype(int),0,n-1)
        keys=cells[:,0]+n*cells[:,1];order=np.argsort(keys);keys=keys[order];todo=todo[order]
        for group in np.split(np.arange(len(todo)),np.flatnonzero(np.diff(keys))+1):
            qids=todo[group];qxy=self.xy[qids];lo=qxy.min(axis=0);hi=qxy.max(axis=0)
            pad=self.span*1e-10
            fs=np.flatnonzero((self.lo[:,0]<=hi[0]+pad[0])&(self.lo[:,1]<=hi[1]+pad[1])&(self.hi[:,0]>=lo[0]-pad[0])&(self.hi[:,1]>=lo[1]-pad[1]))
            self.cache[qids]=1
            for j in range(0,len(fs),512):
                fi=fs[j:j+512];t=self.t[fi];a=t[:,0];u=t[:,1]-a;v=t[:,2]-a
                det=u[:,0]*v[:,1]-u[:,1]*v[:,0]
                good=np.abs(det)>1e-14*np.maximum(np.linalg.norm(u,axis=1)*np.linalg.norm(v,axis=1),1e-300)
                if not np.any(good):continue
                fi=fi[good];a=a[good];u=u[good];v=v[good];det=det[good];z=self.tz[fi];f=self.f[fi]
                for k in range(0,len(qids),128):
                    qi=qids[k:k+128];qi=qi[self.cache[qi]==1]
                    if not len(qi):continue
                    w=self.xy[qi,None,:]-a[None,:,:]
                    b=(w[:,:,0]*v[:,1]-w[:,:,1]*v[:,0])/det;c=(u[:,0]*w[:,:,1]-u[:,1]*w[:,:,0])/det;aa=1-b-c
                    inside=(aa>=-1e-10)&(b>=-1e-10)&(c>=-1e-10)
                    incident=np.any(qi[:,None,None]==f[None,:,:],axis=2)
                    if self.perspective:
                        iz=aa/z[:,0]+b/z[:,1]+c/z[:,2];depth=np.divide(1.,iz,out=np.full_like(iz,np.inf),where=iz>0)
                    else:depth=aa*z[:,0]+b*z[:,1]+c*z[:,2]
                    hidden=np.any(inside & ~incident & (depth<self.z[qi,None]-self.eps),axis=1)
                    self.cache[qi[hidden]]=0
        return ids[self.cache[ids]==1]


class MirrorIndex:
    """Reciprocal nearest neighbors across an axis-aligned plane.
    No vertex is invented or snapped. Unmatched vertices remain selectable.
    """
    def __init__(self,points,axis,offset,tolerance):
        self.p=np.asarray(points,float);self.axis=int(axis);self.offset=float(offset);self.tol=float(tolerance)
        if self.axis not in (0,1,2) or not np.isfinite([offset,tolerance]).all() or self.tol<=0:raise ValueError('Plano o tolerancia de simetría no válido.')
        self.cache=np.full(len(self.p),-2,dtype=np.int64)
        try:from scipy.spatial import cKDTree
        except ImportError:cKDTree=None
        self.tree=cKDTree(self.p) if cKDTree is not None else None
        if self.tree is None:
            self.origin=self.p.min(axis=0);self.groups=defaultdict(list)
            for i,k in enumerate(np.floor((self.p-self.origin)/self.tol).astype(np.int64)):self.groups[tuple(k)].append(i)
            self.neighbors=list(product((-1,0,1),repeat=3))
    def nearest(self,ids):
        ids=np.asarray(sorted(set(ids)),np.int64);todo=ids[self.cache[ids]==-2]
        if len(todo):
            q=self.p[todo].copy();q[:,self.axis]=2*self.offset-q[:,self.axis]
            if self.tree is not None:
                dist,hit=self.tree.query(q,distance_upper_bound=np.nextafter(self.tol,np.inf));self.cache[todo]=np.where(np.isfinite(dist),hit,-1)
            else:
                for i,x in zip(todo,q):
                    k=np.floor((x-self.origin)/self.tol).astype(np.int64);cand=[j for a,b,c in self.neighbors for j in self.groups.get((k[0]+a,k[1]+b,k[2]+c),())]
                    self.cache[i]=-1
                    if cand:
                        cand=np.asarray(sorted(cand));d=self.p[cand]-x;d2=np.einsum('ij,ij->i',d,d);m=np.argmin(d2)
                        if d2[m]<=self.tol**2:self.cache[i]=cand[m]
        return self.cache[ids]
    def expand(self,ids):
        ids=np.asarray(sorted(set(ids)),np.int64);hits=self.nearest(ids);valid=hits>=0
        self.nearest(hits[valid]);paired=valid.copy();paired[valid]=self.cache[hits[valid]]==ids[valid]
        return set(ids.tolist())|set(hits[paired].tolist()),int(np.count_nonzero(~paired))
