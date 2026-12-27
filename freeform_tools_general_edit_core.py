"""Conforming bicubic reconstruction of subdivided CAD surfaces.

The original (trimmed) BRep is never replaced by a polygon mesh. One shared
edge parameter per topological edge, rectangular UV patches, and planar
trimmed faces. Direct mode blends affine nodal transforms linearly/bilinearly. Optional smooth mode
uses a shared spatial field and sampled continuity validation.
Approximation is measured at independent intermediate samples, not a proof
of a global error bound. Reject unsupported topology and invalid results.
"""
import math
from functools import lru_cache
from collections import Counter, OrderedDict
from freeform_tools_budget import (check_topology, initial_resolution, SOURCE_CACHE_BYTES,
    MAX_DIRECT_SAMPLES, MAX_ADAPTIVE_SAMPLES, MAX_ADAPTIVE_WORK)
import numpy as np


def basis(knots, mults, t):
    k=np.repeat(knots,mults); t=np.asarray(t,dtype=float)
    x=t[:,None]; b=((x>=k[:-1])&(x<k[1:])).astype(float)
    for p in range(1,4):
        n=len(k)-p-1
        l=k[p:p+n]-k[:n]; r=k[p+1:p+1+n]-k[1:1+n]
        left=np.divide(x-k[:n],l,out=np.zeros((len(t),n)),where=l>0)
        right=np.divide(k[p+1:p+1+n]-x,r,out=np.zeros((len(t),n)),where=r>0)
        b=left*b[:,:n]+right*b[:,1:n+1]
    b[t==1]=0; b[t==1,-1]=1
    return b

@lru_cache(maxsize=8)
def interp(n):
    if n<4: raise ValueError('Se requieren al menos cuatro muestras.')
    t=np.linspace(0,1,n); knots=[0.]+[float(t[i:i+3].mean()) for i in range(1,n-3)]+[1.]
    mults=[4]+[1]*(len(knots)-2)+[4]
    a=basis(knots,mults,t); inv=np.linalg.inv(a)
    return knots,mults,inv,basis(knots,mults,np.linspace(0,1,2*n-1))


def fit_curve(samples,n):
    k,m,a,b=interp(n); p=a@samples[::2]; err=float(np.linalg.norm(b@p-samples,axis=-1).max())
    return p,err


def fit_surface_rect(samples,nu,nv):
    _,_,a,b=interp(nu); _,_,c,d=interp(nv)
    p=np.einsum('ia,abc,jb->ijc',a,samples[::2,::2],c,optimize=True)
    pred=np.einsum('ia,abc,jb->ijc',b,p,d,optimize=True)
    residual=np.linalg.norm(pred-samples,axis=-1)
    return p,float(residual.max()),float(residual[1::2,::2].max()),float(residual[::2,1::2].max())


def fit_surface(samples,n):
    p,e,_,_=fit_surface_rect(samples,n,n);return p,e


def bilinear(d,t,tv=None):
    u=t[:,None,None]; v=(t if tv is None else tv)[None,:,None]
    return (1-u)*(1-v)*d[0]+u*(1-v)*d[1]+u*v*d[2]+(1-u)*v*d[3]


def linear_parts(points,indices,angles,factors,radius=0.,falloff='smooth'):
    """Affine linear increments matching the existing node transform law."""
    from freeform_tools_math import influence_weights
    out=[];I=np.eye(3)
    if len(set(indices))==1 and not radius:return np.zeros((len(points),3,3))
    for w in influence_weights(points,indices,radius,falloff):
        a,b,c=np.radians(np.asarray(angles)*w);ca,cb,cc=np.cos([a,b,c]);sa,sb,sc=np.sin([a,b,c])
        rx=np.array([[1,0,0],[0,ca,-sa],[0,sa,ca]])
        ry=np.array([[cb,0,sb],[0,1,0],[-sb,0,cb]])
        rz=np.array([[cc,-sc,0],[sc,cc,0],[0,0,1]])
        out.append(rz@ry@rx@np.diag(1+w*(np.asarray(factors)-1))-I)
    return np.array(out)


def edge_deform(q,t,points,delta,linear,ids):
    i,j=ids
    a=delta[i]+(q-points[i])@linear[i].T;b=delta[j]+(q-points[j])@linear[j].T
    return q+(1-t[:,None])*a+t[:,None]*b


def patch_deform(q,t,points,delta,linear,ids):
    u=t[:,None,None];v=t[None,:,None];w=((1-u)*(1-v),u*(1-v),u*v,(1-u)*v)
    return q+sum(a*(delta[i]+(q-points[i])@linear[i].T) for a,i in zip(w,ids))


def coons_uv(sides,t,tv=None):
    """Four rectangular UV sides B,R,T,L, B/T increasing u, L/R increasing v."""
    u=t[:,None,None]; v=(t if tv is None else tv)[None,:,None]; B,R,T,L=sides
    c=np.array([B[0],B[-1],T[-1],T[0]])
    uv=(1-v)*B[:,None,:]+v*T[:,None,:]+(1-u)*L[None,:,:]+u*R[None,:,:]-bilinear(c,t,tv)
    # Do not silently allow a folded/degenerate parameterization.
    du=uv[1:,:-1]-uv[:-1,:-1]; dv=uv[:-1,1:]-uv[:-1,:-1]
    jac=du[...,0]*dv[...,1]-du[...,1]*dv[...,0]
    if not np.all(jac>1e-14):raise ValueError('La correspondencia UV se pliega; subdivide la cara de nuevo.')
    return uv


def planar_quad(cad,f,wires,ends,points):
    if len(wires)!=1 or len(wires[0])!=4:return None
    seq=[j for j,_ in wires[0]]
    if len(set(seq))!=4:return None
    # Follow the ordered wire by connectivity, not native orientation flags.
    a,b=ends[seq[0]]; nxt=ends[seq[1]]
    if b not in nxt:a,b=b,a
    corners=[a,b]
    for j in seq[1:3]:
        x,y=ends[j]
        if corners[-1] not in (x,y):return None
        corners.append(y if x==corners[-1] else x)
    if len(set(corners))!=4 or set(ends[seq[3]])!={corners[-1],corners[0]}:return None
    a,b,c,d=cad.bounds_uv(f);p=np.asarray(cad.point(f,a,c));normal=np.cross(np.asarray(cad.point(f,b,c))-p,np.asarray(cad.point(f,a,d))-p)
    norm=np.linalg.norm(normal)
    if norm<1e-12:return None
    normal/=norm; q=points[corners]; area=np.cross(q-q[0],np.roll(q,-1,axis=0)-q[0]).sum(0)
    if np.dot(area,normal)<0:corners=corners[::-1]
    sides=[]
    for x,y in ((corners[0],corners[1]),(corners[1],corners[2]),(corners[3],corners[2]),(corners[0],corners[3])):
        hits=[j for j in seq if set(ends[j])=={x,y}]
        if len(hits)!=1:return None
        j=hits[0];sides.append((j,ends[j]!=(x,y)))
    return tuple(corners),sides,normal


def plane_grid(E,t,spec,tv=None):
    corners,sides,normal=spec
    B,R,T,L=[E[j][::-1] if rev else E[j] for j,rev in sides]
    u=t[:,None,None];v=(t if tv is None else tv)[None,:,None];c=np.array([B[0],B[-1],T[-1],T[0]])
    q=(1-v)*B[:,None,:]+v*T[:,None,:]+(1-u)*L[None,:,:]+u*R[None,:,:]-bilinear(c,t,tv)
    jac=np.cross(q[1:,:-1]-q[:-1,:-1],q[:-1,1:]-q[:-1,:-1])@normal
    if np.min(jac)<-max(1e-12,np.max(np.abs(jac))*1e-7):return None
    # exact canonical samples at boundaries
    q[:,0]=B;q[-1,:]=R;q[:,-1]=T;q[0,:]=L
    return q


def remains_planar(wires,ep):
    allp=np.concatenate([ep[j] for w in wires for j,_ in w]);center=allp.mean(0);_,_,vh=np.linalg.svd(allp-center,full_matrices=False)
    return np.max(np.abs((allp-center)@vh[-1]))<=1e-7


def _index(seq,x,same):
    for i,y in enumerate(seq):
        if same(x,y):return i
    raise ValueError('No se pudo identificar una arista compartida.')


def nearest(points,p,tol=1e-6):
    d=np.linalg.norm(points-p,axis=1); i=int(np.argmin(d))
    if d[i]>tol or np.count_nonzero(d<=tol)!=1:raise ValueError('Nodos coincidentes o límite de precisión topológica.')
    return i

def curve_on_surface_only(error):
    """Accept only the native diagnostic for invalid edge p-curves.
    Unknown text and mixed BOP failures must never enter recovery.
    """
    lines=[line.strip() for line in str(error).splitlines() if line.strip()]
    allowed={'Error in Edge: BOPAlgo_InvalidCurveOnSurface',
             'Error in Face: BOPAlgo_InvalidCurveOnSurface'}
    problems=[line for line in lines if line!='BOP check found the following errors:']
    return bool(problems) and all(line in allowed for line in problems)


class Model:
    def __init__(self,cad,source):
        self.cad=cad; self.source=source; cad.basic(source)
        self.points=np.asarray(cad.nodes(source),float); self.edges=cad.edges(source); self.faces=cad.faces(source)
        check_topology(len(self.faces),len(self.points),len(self.edges))
        self.ends=[]; self.specs=[]; self.face_ids=[]; self.pole_edges=set()
        for e in self.edges:
            pole=getattr(cad,'degenerate_node',lambda e:None)(e)
            if pole is not None:
                i=nearest(self.points,pole);ids=(i,i);self.pole_edges.add(len(self.ends))
            else:
                p=cad.edge_samples(e,np.array([0.,1.])); ids=tuple(nearest(self.points,x) for x in p)
                if ids[0]==ids[1]:raise ValueError('Arista cerrada o degenerada: subdivide primero todas las caras curvas (U ≥ 3, V ≥ 2).')
            self.ends.append(ids)
        for i,f in enumerate(self.faces):
            es=cad.face_edges(f); ids=[_index(self.edges,e,cad.same) for e in es];self.face_ids.append(ids)
            # A rectangular patch has 4 different vertices and 4 edge uses.
            if len(ids)==4 and len(set(ids))==4 and cad.rectangular(f):
                a,b,c,d=cad.bounds_uv(f); uv=[(a,c),(b,c),(b,d),(a,d)]
                corners=tuple(nearest(self.points,cad.point(f,*p)) for p in uv)
                if len(set(corners))!=4 and not (len(set(corners))==3 and sum(j in self.pole_edges for j in ids)==1):raise ValueError('Parche con costura o polo degenerado: subdivide en regiones no degeneradas.')
                sides=[]
                for x,y in ((corners[0],corners[1]),(corners[1],corners[2]),(corners[3],corners[2]),(corners[0],corners[3])):
                    hits=[(j,e) for j,e in zip(ids,es) if set(self.ends[j])=={x,y}]
                    if len(hits)!=1:raise ValueError('Correspondencia de esquinas ambigua; aumenta las divisiones U.')
                    j,e=hits[0]; sides.append((j,e,self.ends[j]!=(x,y)))
                self.specs.append(('quad',corners,sides))
            elif cad.planar(f):
                wires=[]
                for wire in cad.wires(f):
                    uses=[]
                    for e in wire:
                        j=_index(self.edges,e,cad.same); uses.append((j,cad.reversed(e)))
                    wires.append(uses)
                self.specs.append(('plane',wires,planar_quad(cad,f,wires,self.ends,self.points)))
            elif len(ids)==4 and len(set(ids))==4 and len(cad.wires(f))==1:
                # A non-isoparametric, four-sided trim can still be mapped to
                # a tensor patch by a Coons map in the original UV domain.
                wire=cad.wires(f)[0];seq=[_index(self.edges,e,cad.same) for e in wire]
                from freeform_tools_solid_math import loop_from_edges
                corners=loop_from_edges([self.ends[j] for j in seq])
                def get_sides(corners):
                    out=[]
                    for x,y in ((corners[0],corners[1]),(corners[1],corners[2]),(corners[3],corners[2]),(corners[0],corners[3])):
                        j=next(j for j in seq if set(self.ends[j])=={x,y});e=next(e for e in wire if cad.same(e,self.edges[j]));out.append((j,e,self.ends[j]!=(x,y)))
                    return out
                sides=get_sides(corners)
                # Choose positive UV orientation independently of face orientation.
                poly=[]
                for k,(j,e,rev) in enumerate(sides):
                    t=np.linspace(0,1,17);q=cad.edge_samples(self.edges[j],t);q=q[::-1] if rev else q
                    uv=np.asarray(cad.edge_uv(f,e,t),float);p=np.array([cad.point(f,*x) for x in uv]);uv=uv[::-1] if np.linalg.norm(p[::-1]-q,axis=1).max()<np.linalg.norm(p-q,axis=1).max() else uv
                    poly.append(uv if k<2 else uv[::-1])
                poly=np.concatenate(poly);area=np.sum(poly[:,0]*np.roll(poly[:,1],-1)-poly[:,1]*np.roll(poly[:,0],-1))
                if area<0:corners=corners[::-1];sides=get_sides(corners)
                spec=('trim_quad',corners,sides)
                t=np.linspace(0,1,33);E={j:cad.edge_samples(self.edges[j],t) for j in seq}
                try:self._face_grid(f,spec,E,t,t)
                except ValueError as exc:raise ValueError('Face%d: contorno curvo recortado no compatible: %s'%(i+1,exc)) from exc
                self.specs.append(spec)
            else:raise ValueError('Face%d: se requieren parches curvos de cuatro aristas compatibles. Subdivide las caras curvas; evita polos, agujeros y contornos complejos.'%(i+1))
        if self.pole_edges and any(spec[0]!='quad' and any(j in self.pole_edges for j in ids) for spec,ids in zip(self.specs,self.face_ids)):
            raise ValueError('Polo degenerado fuera de un parche UV rectangular.')
        self.organic_policy=getattr(cad,'organic_policy',False)
        if self.organic_policy:
            from freeform_tools_organic_policy import fit_target
            self.tol=fit_target(float(np.linalg.norm(np.ptp(self.points,axis=0))))
        else:self.tol=max(1e-5,min(.005,float(np.linalg.norm(np.ptp(self.points,axis=0)))*1e-4))
        self._cache={}
        self._source_samples=OrderedDict();self._source_bytes=0
        self.sample_hits=0;self.sample_misses=0

    def _face_grid(self,f,spec,E,tu,tv):
        if spec[0]=='plane':
            return plane_grid(E,tu,spec[2],tv) if spec[2] is not None else None
        _,corners,sides=spec; a,b,c,d=self.cad.bounds_uv(f); origin=np.array([a,c]); span=np.array([b-a,d-c]); uvs=[]
        for k,(j,e,rev) in enumerate(sides):
            t=tu if k in (0,2) else tv
            q=E[j][::-1] if rev else E[j]
            if j in self.pole_edges and spec[0]=='quad':
                axis=1 if k in (0,2) else 0;value=0. if k in (0,3) else 1.
                uv=np.empty((len(t),2));uv[:,axis]=value;uv[:,1-axis]=t;uvs.append(uv);continue
            uv=np.asarray(self.cad.edge_uv(f,e,t),float)
            p=np.array([self.cad.point(f,*p) for p in uv]); direct=np.linalg.norm(p-q,axis=1).max(); reverse=np.linalg.norm(p[::-1]-q,axis=1).max()
            if min(direct,reverse)>1e-5:raise ValueError('La parametrización de una arista no coincide con su superficie. Prepara CAD (J, N).')
            if reverse<direct:uv=uv[::-1]
            uv=(uv-origin)/span
            if spec[0]=='quad':
                axis=1 if k in (0,2) else 0; value=0. if k in (0,3) else 1.
                if np.max(np.abs(uv[:,axis]-value))>1e-6:raise ValueError('Contorno UV no rectangular.')
                uv[:,axis]=value; uv[0,1-axis]=0.; uv[-1,1-axis]=1.
            uvs.append(uv)
        if spec[0]=='trim_quad':
            B,R,T,L=uvs
            if max(np.linalg.norm(x-y) for x,y in ((B[0],L[0]),(B[-1],R[0]),(T[0],L[-1]),(T[-1],R[-1])))>1e-6:raise ValueError('Esquinas UV incompatibles o costura periódica.')
        uv=coons_uv(uvs,tu,tv)*span+origin
        grid=np.array([self.cad.point(f,*p) for p in uv.reshape(-1,2)],float).reshape(len(tu),len(tv),3)
        for k,(j,e,rev) in enumerate(sides):
            q=E[j][::-1] if rev else E[j]
            if k==0:grid[:,0]=q
            elif k==1:grid[-1,:]=q
            elif k==2:grid[:,-1]=q
            else:grid[0,:]=q
        return grid

    def _source_sample(self,key,make):
        # Only original geometry, never deformation data. Model is scoped to
        # one reference BRep. Bound resident memory across resolution changes.
        cache=self._source_samples
        if key in cache:
            self.sample_hits+=1;cache.move_to_end(key);return cache[key]
        self.sample_misses+=1;q=make()
        if q is None:return None
        q=np.asarray(q,float);q.setflags(write=False)
        size=q.nbytes
        if size<=SOURCE_CACHE_BYTES:
            while cache and self._source_bytes+size>SOURCE_CACHE_BYTES:
                _,old=cache.popitem(last=False);self._source_bytes-=old.nbytes
            cache[key]=q;self._source_bytes+=size
        return q

    def _edge_grid(self,i,n):
        return self._source_sample(('edge',i,n),lambda:np.repeat(self.points[self.ends[i][0]][None,:],2*n-1,axis=0) if i in self.pole_edges else self.cad.edge_samples(self.edges[i],np.linspace(0,1,2*n-1)))

    def _patch_grid(self,i,E,nu,nv):
        return self._source_sample(('face',i,nu,nv),lambda:self._face_grid(self.faces[i],self.specs[i],E,np.linspace(0,1,2*nu-1),np.linspace(0,1,2*nv-1)))

    def samples(self,n):
        t=np.linspace(0,1,2*n-1);E=[self._edge_grid(i,n) for i in range(len(self.edges))]
        F=[self._patch_grid(i,E,n,n) for i in range(len(self.faces))]
        return t,E,F

    def _resolution_groups(self):
        """Opposite sides of each tensor patch share a resolution; adjacent
        faces already reference the same edge. Reversals are safe on uniform grids."""
        if hasattr(self,'_groups'):return self._groups
        parent=list(range(len(self.edges)))
        def root(i):
            while parent[i]!=i:
                parent[i]=parent[parent[i]];i=parent[i]
            return i
        def join(a,b):parent[root(b)]=root(a)
        sides=[]
        for spec in self.specs:
            seq=spec[2] if spec[0] in ('quad','trim_quad') else (spec[2][1] if spec[2] is not None else None)
            if seq is None:sides.append(None);continue
            j=[item[0] for item in seq];join(j[0],j[2]);join(j[1],j[3]);sides.append((j[0],j[1]))
        groups=[root(i) for i in range(len(parent))]
        self._groups=(groups,[None if pair is None else tuple(groups[j] for j in pair) for pair in sides])
        return self._groups

    def _adaptive_fit(self,field,levels=None,edge_cache=None,face_cache=None):
        """Refine internal U/V grids, not BRep topology. Keep one polynomial
        representation per shared edge. Check independent midpoint residuals.
        Budgets bound a single validation; caches retain only latest fit per face."""
        groups,dirs=self._resolution_groups()
        levels=dict.fromkeys(groups,initial_resolution(len(self.faces),len(self.edges))) if levels is None else levels.copy()
        edge_cache={} if edge_cache is None else edge_cache
        face_cache={} if face_cache is None else face_cache
        total_limit=MAX_ADAPTIVE_SAMPLES; work_limit=MAX_ADAPTIVE_WORK; max_n=129; work=0; last_error=None
        while True:
            ns=[levels[g] for g in groups];dims=[None if d is None else tuple(levels[g] for g in d) for d in dirs]
            estimate=sum((2*a-1)*(2*b-1) for a,b in (x for x in dims if x is not None))+sum(2*n-1 for n in ns)
            if estimate>total_limit:
                detail='' if last_error is None else ' Último error muestreado: %.6g mm; objetivo %.6g mm.'%(last_error,self.tol)
                raise ValueError('El ajuste adaptativo supera el presupuesto interno de muestreo (%d puntos).'%total_limit+detail+' Reduce la intensidad o utiliza edición proporcional; se conserva el original.')
            pending=sum(2*n-1 for i,n in enumerate(ns) if i not in edge_cache or edge_cache[i][0]!=n)
            pending+=sum((2*d[0]-1)*(2*d[1]-1) for i,d in enumerate(dims) if d is not None and (i not in face_cache or face_cache[i][0]!=d))
            if work+pending>work_limit:
                detail='' if last_error is None else ' Último error muestreado: %.6g mm; objetivo %.6g mm.'%(last_error,self.tol)
                raise ValueError('Se alcanzó el presupuesto acumulado de ajuste adaptativo.'+detail+' Reduce la transformación o prueba edición proporcional; se conserva el original.')
            E=[];ep=[];failed=set();err=0.
            for i,(e,n,g) in enumerate(zip(self.edges,ns,groups)):
                entry=edge_cache.get(i)
                if entry is None or entry[0]!=n:
                    q=self._edge_grid(i,n);p,r=fit_curve(field(q),n);entry=(n,q,p,r);edge_cache[i]=entry;work+=len(q)
                _,q,p,r=entry;E.append(q);ep.append(p);err=max(err,r)
                if r>self.tol:failed.add(g)
            fp=[]
            for i,(f,spec,dim,ds) in enumerate(zip(self.faces,self.specs,dims,dirs)):
                if spec[0]=='plane' and remains_planar(spec[1],ep):fp.append(None);continue
                if dim is None:raise ValueError('Una cara plana recortada dejaría de ser plana. Para deformarla necesita un contorno simple de cuatro aristas compatible; subdivide esa región.')
                nu,nv=dim;entry=face_cache.get(i)
                if entry is None or entry[0]!=dim:
                    tu=np.linspace(0,1,2*nu-1);tv=np.linspace(0,1,2*nv-1)
                    q=self._patch_grid(i,E,nu,nv)
                    if q is None:raise ValueError('No se puede parametrizar la cara plana sin plegarla.')
                    p,r,ru,rv=fit_surface_rect(field(q),nu,nv);entry=(dim,p,r,ru,rv);face_cache[i]=entry;work+=len(tu)*len(tv)
                _,p,r,ru,rv=entry;fp.append(p);err=max(err,r)
                if r>self.tol:
                    if ru>self.tol:failed.add(ds[0])
                    if rv>self.tol:failed.add(ds[1])
                    if max(ru,rv)<=self.tol:
                        # Mixed residual: try both directions when neither axis
                        # alone explains the error.
                        failed.update(ds)
            if err<=self.tol:
                return ep,fp,ns,dims,levels,err,estimate
            last_error=err
            possible={g for g in failed if levels[g]<max_n}
            if not possible or work>=work_limit:
                raise ValueError('Ajuste B-spline adaptativo insuficiente (%.6g mm; objetivo %.6g). Se alcanzó el límite interno; reduce la transformación o prueba edición proporcional. Se conserva el original.'%(err,self.tol))
            for g in possible:levels[g]=min(max_n,2*levels[g]-1)

    def smooth_field(self,delta):
        from freeform_tools_smooth_field import SmoothField,LocalSmoothField,ProtectedField
        delta=np.asarray(delta,float)
        # Keep the previously validated interpolant for ordinary edits, but
        # switch to local support if it magnifies the requested displacement.
        if not hasattr(self,'_field_probe'):
            _,E,F=self.samples(9)
            self._field_probe=np.concatenate([e[::2] for e in E]+[g[::4,::4].reshape(-1,3) for g in F if g is not None])
        q=self._field_probe; amplitude=float(np.max(np.linalg.norm(delta,axis=1)))
        try:
            field=SmoothField(self.points,delta)
            peak=float(np.max(np.linalg.norm(field(q)-q,axis=1)))
        except ValueError:
            peak=float('inf')
        if peak>2*amplitude+1e-8:
            field=LocalSmoothField(self.points,delta);mode='local'
        else:mode='global'
        # Protect stationary, non-rectangular trimmed planes. Their boundaries
        # must stay planar because the current engine cannot rebuild them curved.
        planes=[]
        _,E,F=self.samples(9)
        for f,spec,grid in zip(self.faces,self.specs,F):
            if spec[0]!='plane' or grid is not None:continue
            js=[j for w in spec[1] for j,_ in w];ids=list({i for j in js for i in self.ends[j]})
            if np.max(np.linalg.norm(delta[ids],axis=1))>1e-9:continue
            boundary=np.concatenate([E[j] for j in js]);center=boundary.mean(0)
            _,_,vh=np.linalg.svd(boundary-center,full_matrices=False)
            planes.append((boundary,vh[-1]))
        if planes:field=ProtectedField(field,self.points,delta,planes)
        return field,mode

    def build(self,target,linear=None,smooth=False):
        try:return self._build_compatible(target,linear,smooth)
        except ValueError as original:
            if not self.organic_policy:raise
            from freeform_tools_organic_surface import OrganicModel
            try:
                result,info=OrganicModel(self.cad,self.source).build(target,linear,smooth)
                info.setdefault('warnings',[]).append('Retícula compatible sustituida por ajuste orgánico de contornos.')
                return result,info
            except Exception as exc:raise ValueError(str(original)+'\nAlternativa orgánica: '+str(exc)) from exc

    def _build_compatible(self,target,linear=None,smooth=False):
        cad=self.cad; target=np.asarray(target,float)
        if target.shape!=self.points.shape or not np.isfinite(target).all() or np.max(np.abs(target))>1e8:raise ValueError('Coordenadas no válidas.')
        from freeform_tools_snap import coincidence_message
        for i,p in enumerate(target):
            hits=np.flatnonzero(np.linalg.norm(target[:i]-p,axis=1)<1e-6)
            if len(hits):raise ValueError(coincidence_message((int(hits[0]),i)))
        delta=target-self.points
        linear=np.zeros((len(target),3,3)) if linear is None else np.asarray(linear,float)
        if linear.shape!=(len(target),3,3) or not np.isfinite(linear).all():raise ValueError('Transformaciones no válidas.')
        if np.max(np.linalg.norm(delta,axis=1))<1e-10 and np.max(np.abs(linear))<1e-10:return self.source,{'error':0.,'samples':0,'tolerance':self.tol}
        recovery=None
        if self.organic_policy:
            self._source_warnings=cad.organic_bop(self.source);err=''
        else:err=cad.bop_error(self.source)
        if err:
            if smooth or not curve_on_surface_only(err):
                raise ValueError('El original no supera BOP. Prepara CAD con J, N.\n'+err)
            # Never operate on a mixed or unknown BOP failure. Establish an
            # independently valid zero-motion reconstruction before editing.
            # Keep source sampling/indexing unchanged, so the selected nodes
            # cannot silently change identity. No tolerance inflation.
            if not hasattr(self,'_pcurve_recovery'):
                try:
                    baseline,info=self._build_direct(self.points,np.zeros_like(delta),np.zeros_like(linear),recovery=True)
                    if not getattr(cad,'allow_open',False):
                        a,b=cad.volume(self.source),cad.volume(baseline)
                        if not all(math.isfinite(x) and x>0 for x in (a,b)) or not math.isclose(a,b,rel_tol=.001,abs_tol=1e-7):
                            raise ValueError('La reconstrucción sin movimiento no conserva el volumen de contraste.')
                    else:
                        a,b=cad.area(self.source),cad.area(baseline)
                        if not all(math.isfinite(x) and x>0 for x in (a,b)) or not math.isclose(a,b,rel_tol=.001,abs_tol=1e-7):
                            raise ValueError('La reconstrucción sin movimiento no conserva el área de contraste.')
                    if not getattr(cad,'allow_open',False):cad.check_bounds(self.source,baseline)
                    self._pcurve_recovery=info
                except Exception as exc:
                    raise ValueError('No se pudo recuperar el original sin deformarlo. Se conserva el original.\n'+str(exc)+'\n'+err) from exc
            recovery=self._pcurve_recovery
        field=None; original_angles=None
        if smooth:
            if self.pole_edges:raise ValueError('Los parches con polos solo admiten edición directa; desactiva preservar continuidad.')
            if np.max(np.linalg.norm(delta,axis=1))<1e-10:
                raise ValueError('El giro o escala no desplaza los nodos de la selección. Usa el modo directo o selecciona más nodos.')
            from freeform_tools_smooth_field import continuity
            field,field_mode=self.smooth_field(delta)
            if not hasattr(self,'_original_angles'):self._original_angles=continuity(cad,self.source,self.points,nearest)
            original_angles=self._original_angles
        if smooth:
            return self._build_field(target,field,field_mode,original_angles)
        result,info=self._build_direct(target,delta,linear)
        if self.organic_policy:info.setdefault('warnings',[]).extend(getattr(self,'_source_warnings',[]))
        if recovery is not None:info['source_recovery_error']=recovery['error']
        return result,info

    def _build_direct(self,target,delta,linear,recovery=False):
        """Fit and validate the candidate, including complete BOP and incidence.
        Used also for a zero-displacement recovery candidate (not the original)."""
        cad=self.cad;field=None
        err=float('inf');bounds_error=None
        for n in (9,17,33,65):
            # cap memory and runtime for very dense models
            if len(self.faces)*(2*n-1)**2>MAX_DIRECT_SAMPLES:break
            t,E,F=self.samples(n); ep=[]; fp=[]; err=0.
            for (i,j),q in zip(self.ends,E):
                q=field(q) if field is not None else edge_deform(q,t,self.points,delta,linear,(i,j)); poles,e=fit_curve(q,n);ep.append(poles);err=max(err,e)
            for spec,grid in zip(self.specs,F):
                if spec[0]=='plane':
                    if remains_planar(spec[1],ep):fp.append(None);continue
                    if grid is None:raise ValueError('Una cara plana recortada dejaría de ser plana. Para deformarla necesita un contorno simple de cuatro aristas compatible; subdivide esa región.')
                    ids=spec[2][0]
                else:ids=spec[1]
                q=field(grid) if field is not None else patch_deform(grid,t,self.points,delta,linear,ids); poles,e=fit_surface(q,n);fp.append(poles);err=max(err,e)
            if err>self.tol:continue
            try:result=self._assemble(target,ep,fp,n)
            except ValueError as exc:
                if not self.organic_policy:raise
                bounds_error=str(exc);continue
            if recovery and not getattr(cad,'allow_open',False):
                try:cad.check_bounds(self.source,result)
                except ValueError as exc:
                    bounds_error=str(exc)
                    # The baseline has a stricter exterior-bounds requirement
                    # than the regular sampled fit; refine instead of relaxing it.
                    continue
            info={'error':err,'samples':n,'tolerance':self.tol,'warnings':getattr(self,'_assembly_warnings',[])}
            return result,info
        if recovery and bounds_error is not None:raise ValueError('No se conservan las dimensiones exteriores dentro del presupuesto de ajuste: '+bounds_error)
        raise ValueError('Ajuste B-spline insuficiente (%.6g mm; objetivo %.6g). Aumenta las subdivisiones de la geometría.'%(err,self.tol))

    def protect_axial_caps(self,field,selected):
        from freeform_tools_modifier_field import PlanarAxialModifier
        if not hasattr(self,'_axial_cap_boundaries'):
            # Treat connected coplanar patches as a single physical cap, even
            # if its original planar region has also been subdivided in UV.
            # Independent masks on adjacent cap patches would conflict.
            t=np.linspace(0,1,129);samples={};planar={}
            for i,(face,spec,js) in enumerate(zip(self.faces,self.specs,self.face_ids)):
                if not self.cad.planar(face):continue
                for j in js:
                    if j not in samples:samples[j]=self.cad.edge_samples(self.edges[j],t)
                b=np.concatenate([samples[j] for j in js]);center=b.mean(0)
                _,_,vh=np.linalg.svd(b-center,full_matrices=False)
                planar[i]=(center,vh[-1],set(js),spec[0]=='plane' and spec[2] is None)
            remaining=set(planar);boundaries=[]
            while remaining:
                i=min(remaining);remaining.remove(i);c,n,edges,needed=planar[i];edges=set(edges)
                while True:
                    hits=[j for j in sorted(remaining) if edges.intersection(planar[j][2]) and abs(n@planar[j][1])>1-1e-10 and abs((planar[j][0]-c)@n)<1e-7]
                    if not hits:break
                    for j in hits:
                        remaining.remove(j);edges.update(planar[j][2]);needed=needed or planar[j][3]
                if needed:boundaries.append(np.concatenate([samples[j] for j in sorted(edges)]))
            self._axial_cap_boundaries=boundaries
        if not self._axial_cap_boundaries:return field
        protected=PlanarAxialModifier(field,self._axial_cap_boundaries,selected)
        return protected if protected.masks else field

    def build_modifier(self,field,mode='modifier'):
        try:return self._build_modifier_compatible(field,mode)
        except ValueError as original:
            if not self.organic_policy:raise
            from freeform_tools_organic_surface import deform_solid
            try:return deform_solid(self.cad,self.source,field)
            except Exception as exc:raise ValueError(str(original)+'\nAlternativa orgánica: '+str(exc)) from exc

    def _build_modifier_compatible(self,field,mode='modifier'):
        """Apply a common analytic deformation even when nodal motion alone
        would not describe the transformation (e.g. twist of a circular ring).
        All geometric and continuity checks are shared with smooth UV editing.
        """
        if self.pole_edges:raise ValueError('Los parches con polos solo admiten edición directa por ahora.')
        target=np.asarray(field(self.points),float)
        if target.shape!=self.points.shape or not np.isfinite(target).all() or np.max(np.abs(target))>1e8:
            raise ValueError('Coordenadas no válidas.')
        from freeform_tools_snap import coincidence_message
        for i,p in enumerate(target):
            hits=np.flatnonzero(np.linalg.norm(target[:i]-p,axis=1)<1e-6)
            if len(hits):raise ValueError(coincidence_message((int(hits[0]),i)))
        if self.organic_policy:self._source_warnings=self.cad.organic_bop(self.source)
        else:
            err=self.cad.bop_error(self.source)
            if err:raise ValueError('El original no supera BOP. Prepara CAD con J, N.\n'+err)
        from freeform_tools_smooth_field import continuity
        advisory=mode=='cage-ffd'
        if advisory:original_angles=continuity(self.cad,self.source,self.points,nearest,allow_undefined=True)
        else:
            if not hasattr(self,'_original_angles'):self._original_angles=continuity(self.cad,self.source,self.points,nearest)
            original_angles=self._original_angles
        return self._build_field(target,field,mode,original_angles,allow_undefined=advisory)

    def _build_field(self,target,field,field_mode,original_angles,allow_undefined=False):
        from freeform_tools_smooth_field import continuity,compare_continuity
        levels=None;ec={};fc={};last_continuity=None
        for attempt in range(3):
            ep,fp,ns,dims,levels,err,count=self._adaptive_fit(field,levels,ec,fc)
            result=self._assemble(target,ep,fp,ns,dims)
            info={'error':err,'samples':max(ns),'min_samples':min(ns),'sample_points':count,'tolerance':self.tol,'field_mode':field_mode}
            info['warnings']=list(dict.fromkeys(getattr(self,'_source_warnings',[])+getattr(self,'_assembly_warnings',[])))
            try:
                info.update(compare_continuity(original_angles,continuity(self.cad,result,target,nearest,allow_undefined=allow_undefined or self.organic_policy),advisory=self.organic_policy))
                return result,info
            except ValueError as exc:
                if self.organic_policy:
                    info['warnings'].append('Continuidad no comprobada: '+str(exc));return result,info
                last_continuity=exc
                next_levels={g:min(129,2*n-1) for g,n in levels.items()}
                if next_levels==levels:raise
                levels=next_levels
        raise last_continuity

    def _assemble(self,target,ep,fp,n,dims=None):
        cad=self.cad
        if dims is None:ns=[n]*len(ep);dims=[(n,n)]*len(fp)
        else:ns=n
        curves=[None if j in self.pole_edges else cad.make_edge(p,*interp(k)[:2]) for j,(p,k) in enumerate(zip(ep,ns))]; faces=[]
        for f,spec,poles,dim in zip(self.faces,self.specs,fp,dims):
            if poles is not None:
                nu,nv=dim;ku,mu=interp(nu)[:2];kv,mv=interp(nv)[:2]
                if nu==nv:faces.append(cad.make_patch(f,poles,ku,mu))
                else:faces.append(cad.make_patch(f,poles,ku,mu,kv,mv))
                continue
            rings=[]
            for w in spec[1]:
                rings.append([(curves[j],rev) for j,rev in w])
            faces.append(cad.make_planar(f,rings))
        result=cad.sew(faces);return self.validate_assembled(result,target)

    def validate_assembled(self,result,target):
        cad=self.cad;cad.basic(result)
        if len(cad.faces(result))!=len(self.faces) or len(cad.edges(result))!=len(self.edges) or len(cad.nodes(result))!=len(target):raise ValueError('El cosido ha cambiado la topología prevista.')
        # Match a unique node, bounded by local node separation. Do not merge
        # nearby vertices merely because the geometric fitting budget is larger.
        precision=2e-6
        if self.organic_policy:
            ds=np.linalg.norm(target[:,None,:]-target[None,:,:],axis=-1)
            np.fill_diagonal(ds,np.inf);precision=max(2e-6,min(.01,float(ds.min())*.2))
        for p in cad.nodes(result):nearest(target,p,precision)
        # Preserve incidence, not only entity counts; no hidden welding or rewiring.
        expected=[tuple(sorted(e)) for e in self.ends];actual=[];result_edges=cad.edges(result)
        for e in result_edges:
            pole=getattr(cad,'degenerate_node',lambda e:None)(e)
            if pole is not None:
                i=nearest(target,pole,precision);actual.append((i,i))
            else:actual.append(tuple(sorted(nearest(target,p,precision) for p in cad.edge_samples(e,np.array([0.,1.])))))
        if Counter(expected)!=Counter(actual):raise ValueError('La conectividad de aristas ha cambiado.')
        before=Counter(tuple(sorted(expected[j] for j in ids)) for ids in self.face_ids)
        after=Counter(tuple(sorted(actual[_index(result_edges,e,cad.same)] for e in cad.face_edges(f))) for f in cad.faces(result))
        if before!=after:raise ValueError('La conectividad de caras ha cambiado.')
        if self.organic_policy:self._assembly_warnings=cad.organic_bop(result)
        else:
            error=cad.bop_error(result)
            if error:raise ValueError('La edición no supera BOP. Se conserva el original.\n'+error)
        return result
