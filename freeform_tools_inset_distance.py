"""Approximate intrinsic distance field on a sampled CAD surface.

Multi-source shortest paths on a dense metric lattice, with primitive
directions up to three cells to reduce the usual 4/8-neighbour bias.
No mesh is output: contours are extracted in the original UV domain.
Optional SciPy accelerates the identical graph; heapq is the fallback.
"""
import math
import heapq
import numpy as np


def inside_polygon(x,y,poly):
    """Even/odd point-in-loop test, vectors or scalars in normalized UV."""
    inside=np.zeros(np.broadcast(x,y).shape,dtype=bool)
    for a,b in zip(poly,np.roll(poly,-1,axis=0)):
        if a[1]==b[1]:continue
        inside^=((a[1]>y)!=(b[1]>y)) & (x < (b[0]-a[0])*(y-a[1])/(b[1]-a[1])+a[0])
    return inside


def distances(n,rows,cols,weights,seeds,accelerate=True):
    """Shortest distance from a virtual zero source; seeds may be nonzero."""
    finite=np.flatnonzero(np.isfinite(seeds))
    rows=np.r_[rows,np.full(len(finite),n,dtype=int)]
    cols=np.r_[cols,finite];weights=np.r_[weights,seeds[finite]]
    if accelerate:
        try:
            from scipy.sparse import csr_matrix
            from scipy.sparse.csgraph import dijkstra
            g=csr_matrix((weights,(rows,cols)),shape=(n+1,n+1))
            return np.asarray(dijkstra(g,directed=True,indices=n)[:n])
        except (ImportError,RuntimeError,ValueError,TypeError,OSError,AttributeError):pass
    order=np.argsort(rows,kind='stable')
    cols=cols[order];weights=weights[order]
    offsets=np.r_[0,np.cumsum(np.bincount(rows,minlength=n+1))]
    out=np.full(n+1,np.inf);out[n]=0.
    heap=[(0.,n)]
    while heap:
        val,i=heapq.heappop(heap)
        if val!=out[i]:continue
        for k in range(offsets[i],offsets[i+1]):
            j=int(cols[k]);p=val+float(weights[k])
            if p<out[j]:out[j]=p;heapq.heappush(heap,(p,j))
    return out[:n]


def contour_paths(values,level):
    """Marching triangles; join by lattice edge identifiers, not rounding."""
    h,w=values.shape;paths={};coords={}
    # Avoid vertex-level coincidences that produce ambiguous zero segments;
    # shift the *comparison* by one float ulp, not the physical margin.
    level=float(np.nextafter(level,np.inf))
    active=(np.minimum.reduce([values[:-1,:-1],values[1:,:-1],values[:-1,1:],values[1:,1:]])<level)&(np.maximum.reduce([values[:-1,:-1],values[1:,:-1],values[:-1,1:],values[1:,1:]])>level)
    def segment(a):
        edges=[]
        for i,j in ((a[0],a[1]),(a[1],a[2]),(a[2],a[0])):
            vi=values[i//w,i%w];vj=values[j//w,j%w]
            if (vi<level)==(vj<level):continue
            key=(min(i,j),max(i,j));edges.append(key)
            if key not in coords:
                t=(level-vi)/(vj-vi)
                coords[key]=np.array([(i//w)*(1-t)+(j//w)*t,(i%w)*(1-t)+(j%w)*t])
        if len(edges)==2:
            x,y=edges;paths.setdefault(x,[]).append(y);paths.setdefault(y,[]).append(x)
    for i,j in zip(*np.where(active)):
        a=int(i*w+j);b=a+1;c=a+w;d=c+1
        segment((a,b,d));segment((a,d,c))
    out=[];seen=set()
    for start in paths:
        if start in seen:continue
        seq=[];cur=start;prev=None
        while cur not in seen:
            seq.append(coords[cur]);seen.add(cur)
            choices=[x for x in paths[cur] if x!=prev]
            if len(paths[cur])!=2 or not choices:break
            prev,cur=cur,choices[0]
        if cur==start and len(seq)>=3:
            p=np.asarray(seq);p/=np.array([h-1,w-1])
            out.append(p)
    return out


class MetricField:
    """Surface sampled in normalized UV.  The mask excludes trimmed material."""
    def __init__(self,point,loops=None,resolution=97,accelerate=True):
        self.point=point;self.loops=loops
        # The physical extent determines lattice aspect ratio, bounded for
        # interactive preview.  Both directions retain enough samples.
        spans=[]
        for axis in (0,1):
            lengths=[]
            for t in (0.,.25,.5,.75,1.):
                q=np.array([point(x,t) if axis==0 else point(t,x) for x in np.linspace(0,1,25)])
                lengths.append(np.linalg.norm(np.diff(q,axis=0),axis=1).sum())
            spans.append(max(lengths))
        if not np.isfinite(spans).all() or min(spans)<=0:raise ValueError('No se pudo medir el soporte curvo.')
        self.spans=np.asarray(spans)
        h,w=[max(25,int(round((resolution-1)*s/max(spans)))+1) for s in spans]
        x,y=np.meshgrid(np.linspace(0,1,h),np.linspace(0,1,w),indexing='ij')
        self.uv=np.stack((x,y),axis=-1);xyz=np.array([point(a,b) for a,b in self.uv.reshape(-1,2)],float).reshape(h,w,3)
        if not np.isfinite(xyz).all():raise ValueError('El soporte contiene puntos no finitos.')
        self.xyz=xyz;self.h=h;self.w=w;self.step=max(spans[0]/(h-1),spans[1]/(w-1))
        if loops is None:
            mask=np.ones((h,w),bool);seed=np.full((h,w),np.inf)
            seed[[0,-1],:]=0.;seed[:,[0,-1]]=0.
        else:
            mask=inside_polygon(x,y,loops[0])
            for loop in loops[1:]:mask&=~inside_polygon(x,y,loop)
            seed=np.full((h,w),np.inf)
            # Seed grid points in a narrow strip at the true boundary with
            # local distance to its sampled 3D segments.
            scale=np.array([h-1,w-1])
            for loop in loops:
                p=np.asarray([point(a,b) for a,b in loop])
                for a,b,pa,pb in zip(loop,np.roll(loop,-1,axis=0),p,np.roll(p,-1,axis=0)):
                    lo=np.maximum(0,np.floor(np.minimum(a,b)*scale-1.6).astype(int))
                    hi=np.minimum(np.array([h,w])-1,np.ceil(np.maximum(a,b)*scale+1.6).astype(int))
                    if np.any(hi<lo):continue
                    sl=(slice(lo[0],hi[0]+1),slice(lo[1],hi[1]+1))
                    delta=(b-a)*scale;den=float(delta@delta)
                    q=self.uv[sl]*scale-a*scale
                    t=np.clip((q@delta)/max(den,1e-20),0,1)
                    near=np.linalg.norm(q-t[...,None]*delta,axis=-1)<=1.6
                    d=pb-pa;v=xyz[sl]-pa
                    t3=np.clip((v@d)/max(float(d@d),1e-25),0,1)
                    dist=np.linalg.norm(v-t3[...,None]*d,axis=-1)
                    seed[sl]=np.minimum(seed[sl],np.where(mask[sl]&near,dist,np.inf))
        self.mask=mask
        ids=np.arange(h*w).reshape(h,w);rows=[];cols=[];weights=[]
        # primitive directions; connect metric neighbours in both directions
        dirs=[(i,j) for i in range(0,4) for j in range(-3,4) if (i>0 or j>0) and math.gcd(i,abs(j))==1]
        for di,dj in dirs:
            i0=max(0,-di);i1=min(h,h-di);j0=max(0,-dj);j1=min(w,w-dj)
            a=(slice(i0,i1),slice(j0,j1));b=(slice(i0+di,i1+di),slice(j0+dj,j1+dj))
            allowed=mask[a]&mask[b]
            # Do not let a long chord jump across a hole or a trim.
            if loops is not None:
                for t in np.linspace(0,1,2*max(abs(di),abs(dj))+1)[1:-1]:
                    uv=self.uv[a]*(1-t)+self.uv[b]*t
                    m=inside_polygon(uv[...,0],uv[...,1],loops[0])
                    for loop in loops[1:]:m&=~inside_polygon(uv[...,0],uv[...,1],loop)
                    allowed&=m
            if not np.any(allowed):continue
            u,v=ids[a][allowed],ids[b][allowed]
            d=np.linalg.norm(xyz[b]-xyz[a],axis=-1)[allowed]
            rows.extend((u,v));cols.extend((v,u));weights.extend((d,d))
        if not rows or not np.isfinite(seed).any():raise ValueError('No se pudo muestrear el contorno sobre el soporte.')
        self.values=distances(h*w,np.concatenate(rows),np.concatenate(cols),np.concatenate(weights),seed.ravel(),accelerate).reshape(h,w)
        self.values=np.where(mask&np.isfinite(self.values),self.values,0.)
        self.maximum=float(self.values.max())

    def evaluate(self,uv):
        p=np.clip(np.asarray(uv,float),0.,1.)*np.array([self.h-1,self.w-1])
        i=np.minimum(p[...,0].astype(int),self.h-2);j=np.minimum(p[...,1].astype(int),self.w-2)
        u=p[...,0]-i;v=p[...,1]-j;x=self.values
        val=x[i,j]*(1-u)*(1-v)+x[i+1,j]*u*(1-v)+x[i,j+1]*(1-u)*v+x[i+1,j+1]*u*v
        return val

    def contours(self,margin):
        if not math.isfinite(margin) or margin<=0:raise ValueError('Margen interior positivo en mm.')
        if margin>=self.maximum:raise ValueError('El margen consume la superficie disponible. Reduce la distancia.')
        paths=contour_paths(self.values,margin)
        if not paths:raise ValueError('No se obtuvo un contorno interior cerrado. Reduce la distancia.')
        return paths
