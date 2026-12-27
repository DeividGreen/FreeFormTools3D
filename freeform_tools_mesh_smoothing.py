"""Local geometric smoothing and conservative displacement regularization.

No topology edits. All distances use the frozen reference during an automatic
transform. Pure NumPy, shared indexed edges, no optional dependencies.
"""
import numpy as np
from freeform_tools_mesh_ffd import edge_data


class LocalSmoother:
    def __init__(self, points, faces, protect=True, crease_angle=45.):
        p=np.asarray(points,float);f=np.asarray(faces,np.int64)
        self.faces=f
        _,e,inv,counts=edge_data(f)
        self.edges=e;self.n=len(p)
        a,b=e.T
        self.lengths=np.linalg.norm(p[b]-p[a],axis=1)
        if np.any(self.lengths<=0) or not np.isfinite(self.lengths).all():
            raise ValueError('La malla contiene aristas de longitud nula.')
        self.src=np.concatenate((a,b));self.dst=np.concatenate((b,a))
        # Bounded inverse-length weights reduce bias from irregular tessellation.
        med=float(np.median(self.lengths))
        ew=1./np.clip(self.lengths,med*.25,med*4.)
        self.ew=np.tile(ew,2)
        self.total=np.bincount(self.src,weights=self.ew,minlength=self.n)
        self.local=np.divide(np.bincount(self.src,weights=np.tile(self.lengths,2),minlength=self.n),np.bincount(self.src,minlength=self.n),out=np.zeros(self.n),where=self.total>0)
        self.protected=np.zeros(self.n,bool)
        if protect:
            # Boundary/nonmanifold edges and sharp original edges are pinned.
            mark=counts!=2
            t=p[f];normal=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);norm=np.linalg.norm(normal,axis=1)
            normal=np.divide(normal,norm[:,None],out=np.zeros_like(normal),where=norm[:,None]>0)
            flat=inv.ravel();order=np.argsort(flat,kind='stable');starts=np.cumsum(counts)-counts
            two=np.flatnonzero(counts==2);i=order[starts[two]]//3;j=order[starts[two]+1]//3
            mark[two]=np.einsum('ij,ij->i',normal[i],normal[j])<np.cos(np.deg2rad(crease_angle))
            self.protected[e[mark].ravel()]=True

    def average(self,q):
        result=np.column_stack([np.bincount(self.src,weights=self.ew*q[self.dst,k],minlength=self.n) for k in range(3)])
        return np.divide(result,self.total[:,None],out=q.copy(),where=self.total[:,None]>0)

    def bounded(self,original,candidate,cap=.35):
        # Limit the movement to a fraction of local edge scale. Reject a local
        # normal reversal or a new degenerate triangle (not a collision test).
        d=candidate-original;length=np.linalg.norm(d,axis=1)
        d*=np.minimum(1.,np.divide(cap*self.local,length,out=np.ones_like(length),where=length>0))[:,None]
        if not np.any(d):return original.copy()
        moved=np.any(d!=0,axis=1);f=self.faces[np.any(moved[self.faces],axis=1)]
        t=original[f];n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);n2=np.einsum('ij,ij->i',n,n)
        for k in range(5):
            q=original+d*(.5**k);t=q[f];m=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);m2=np.einsum('ij,ij->i',m,m)
            if np.all(m2>1e-28) and np.all(np.einsum('ij,ij->i',n,m)>n2*1e-6):return q
        return original.copy()

    def smooth(self,points,weights,strength=.35,iterations=3):
        """Taubin-style bounded smoothing of selected/influenced geometry."""
        p=np.asarray(points,float);w=np.asarray(weights,float).copy()
        if w.shape!=(self.n,) or not np.isfinite(w).all() or np.any((w<0)|(w>1)) or not 0<strength<=.5 or not 1<=iterations<=10:
            raise ValueError('Parámetros de suavizado no válidos.')
        w[self.protected]=0.;q=p.copy()
        # Alternating contraction/expansion mitigates, but cannot eliminate,
        # shrinkage. Non-selected and protected vertices remain exact.
        for _ in range(iterations):
            for k in (strength,-strength*1.04):
                q=self.bounded(q,q+k*w[:,None]*(self.average(q)-q))
        return q

    def smooth_local(self,points,weights,strength=.35,iterations=3):
        """Equivalent bounded smoothing on the active region only, for brush dabs."""
        p=np.asarray(points,float);w=np.asarray(weights,float).copy()
        if w.shape!=(self.n,) or not np.isfinite(w).all() or np.any((w<0)|(w>1)) or not 0<strength<=.5 or not 1<=iterations<=10:
            raise ValueError('Parámetros de suavizado no válidos.')
        w[self.protected]=0.;ids=np.flatnonzero(w>0);q=p.copy()
        if not len(ids):return q
        index=np.full(self.n,-1,np.int64);index[ids]=np.arange(len(ids))
        mask=w[self.src]>0;src=index[self.src[mask]];dst=self.dst[mask];ew=self.ew[mask];total=self.total[ids]
        f=self.faces[np.any(w[self.faces]>0,axis=1)];fi=index[f];active=fi>=0
        for _ in range(iterations):
            for k in (strength,-strength*1.04):
                avg=np.column_stack([np.bincount(src,weights=ew*q[dst,j],minlength=len(ids)) for j in range(3)])
                avg=np.divide(avg,total[:,None],out=q[ids].copy(),where=total[:,None]>0)
                d=k*w[ids,None]*(avg-q[ids]);length=np.linalg.norm(d,axis=1)
                d*=np.minimum(1.,np.divide(.35*self.local[ids],length,out=np.ones_like(length),where=length>0))[:,None]
                if not np.any(d):continue
                t=q[f];n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);n2=np.einsum('ij,ij->i',n,n)
                delta=np.zeros_like(t);delta[active]=d[fi[active]]
                for j in range(5):
                    factor=.5**j;v=t+factor*delta;m=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0]);m2=np.einsum('ij,ij->i',m,m)
                    if np.all(m2>1e-28) and np.all(np.einsum('ij,ij->i',n,m)>n2*1e-6):
                        q[ids]+=factor*d;break
        return q

    def regularize(self,reference,deformed,weights,strength=.35,threshold=.35,expand_binary=False):
        """Smooth only the displacement of high-strain transition vertices.

        Preserve fully selected vertices, zero-weight vertices, and creases.
        No absolute surface smoothing. Optional two-ring transition for a binary
        selection; otherwise no movement outside proportional influence.
        """
        p=np.asarray(reference,float);q=np.asarray(deformed,float);w=np.asarray(weights,float)
        if not 0<strength<=1. or not 0<threshold:raise ValueError('Parámetros de suavizado no válidos.')
        d=q-p;a,b=self.edges.T
        if expand_binary and not np.any((w>0)&(w<1)):
            # Explicit automatic mode may relax two adjacent rings even without
            # proportional editing. Keep the fully selected vertices exact.
            w=w.copy();front=w==1
            for value in (.65,.25):
                neighbors=np.zeros(self.n,bool);neighbors[self.dst[front[self.src]]]=True
                front=neighbors&(w==0);w[front]=value
        score=np.linalg.norm(d[b]-d[a],axis=1)/self.lengths
        high=score>threshold
        hot=np.zeros(self.n,bool);hot[self.edges[high].ravel()]=True
        # Include one neighbour ring, but not any zero/fully weighted vertices.
        hot[self.dst[hot[self.src]]]=True
        mask=hot&(w>0)&(w<1)&~self.protected
        if not np.any(mask):return q.copy()
        s=np.where(mask,min(strength,.5)*4*w*(1-w),0.)[:,None]
        out=d.copy()
        for _ in range(max(2,int(np.ceil(10*strength)))):out=out+s*(self.average(out)-out)
        candidate=q.copy();candidate[mask]=p[mask]+out[mask]
        return self.bounded(q,candidate,cap=.25+.75*strength)
