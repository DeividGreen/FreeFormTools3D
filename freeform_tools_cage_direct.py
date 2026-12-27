"""Bounded FFD on original UV supports. No topology refinement or mesh.
Try a small number of tensor-product fits; reject rather than loosen sewing.
The native curve-on-surface trims are retained by the CAD adapter.
"""
import math
from collections import Counter
import numpy as np
from freeform_tools_smooth_local_core import degree_basis
from freeform_tools_budget import check_topology

class DirectUnavailable(ValueError):
    pass

MAX_FACE_POLES=4500
MAX_TOTAL_POLES=30000
MAX_FACES=100
FIT_LIMIT=2e-8
MAX_WORK=2_000_000

def _axis(k,m,p):
    k=np.asarray(k,float);m=np.asarray(m,int)
    if len(k)<2 or not np.isfinite(k).all() or k[-1]<=k[0] or np.any(np.diff(k)<=0):raise DirectUnavailable('Nudos no válidos.')
    k=(k-k[0])/(k[-1]-k[0]);k[0]=0.;k[-1]=1.
    if not 1<=p<=20 or m[0]!=p+1 or m[-1]!=p+1 or np.any(m[1:-1]>p):raise DirectUnavailable('Soporte no abierto o grado elevado.')
    return k,m,int(p)

def _basis(axis,t):return degree_basis(*axis[:2],t,axis[2])

def _space(axis,raise_by=0,split=False):
    k,m,p=axis;d=p+raise_by
    if d>20:return None
    entries={float(x):int(y)+raise_by for x,y in zip(k,m)}
    if split:
        for a,b in zip(k,k[1:]):entries[float((a+b)/2)]=1
    k=np.array(sorted(entries));m=np.array([entries[x] for x in k]);n=int(sum(m)-d-1)
    if n<d+1 or n>160:return None
    q=np.repeat(k,m);t=np.array([q[i+1:i+d+1].mean() for i in range(n)]);t[0]=0.;t[-1]=1.
    a=_basis((k,m,d),t)
    if not np.isfinite(a).all() or np.linalg.cond(a)>1e8:return None
    return (k,m,d),t,np.linalg.inv(a)

def _samples(axis,t):
    k=axis[0];return np.unique(np.concatenate([t,k,np.linspace(0,1,23)]+[a+(b-a)*np.array([.125,.375,.625,.875]) for a,b in zip(k,k[1:])]))

def _tensor(a,p,b):return np.einsum('ui,ijd,vj->uvd',a,p,b,optimize=True)

class Patch:
    def __init__(self,cad,f,limit=FIT_LIMIT):
        self.f=f;self.limit=limit;self.bounds=tuple(map(float,cad.bounds_uv(f)))
        a,b,c,d=self.bounds
        if min(b-a,d-c)<=1e-14:raise DirectUnavailable('Dominio UV degenerado.')
        if len(cad.wires(f))!=1:raise DirectUnavailable('Contorno con agujeros o varios hilos.')
        data=cad.direct_data(f,self.bounds)
        if data is None:raise DirectUnavailable('Soporte no compatible con FFD directa.')
        u,v,p,w=data;self.axes=(_axis(*u),_axis(*v));self.p=np.asarray(p,float)
        self.w=np.ones(self.p.shape[:2]) if w is None else np.asarray(w,float)
        if self.p.shape!=(*(int(sum(x[1])-x[2]-1) for x in self.axes),3) or self.w.shape!=self.p.shape[:2] or not np.isfinite(self.p).all() or not np.isfinite(self.w).all() or self.w.min()<=0:raise DirectUnavailable('Polos o pesos inválidos.')
        if self.w.size>MAX_FACE_POLES:raise DirectUnavailable('Superficie demasiado densa: %d polos (límite %d por cara).'%(self.w.size,MAX_FACE_POLES))
        self.w=self.w/self.w.max();self.h=np.concatenate((self.p*self.w[...,None],self.w[...,None]),axis=-1)
        # Cross-check the extracted native support, including placement and UV bounds.
        t=np.array([0.,.31,.73,1.]);q,_=self.source(t,t)
        actual=np.array([[cad.point(f,a+(b-a)*x,c+(d-c)*y) for y in t] for x in t])
        if np.max(np.linalg.norm(actual-q,axis=-1))>FIT_LIMIT:raise DirectUnavailable('El soporte no coincide con la cara original.')
        self.rect=bool(cad.direct_rectangular(f))
        # In a rectangle the native support can be used without constructing a new
        # trimming wire, unless there are segmented sides to be preserved explicitly.
        self.trim=not self.rect or len(cad.face_edges(f))!=4
    def source(self,u,v):
        q=_tensor(_basis(self.axes[0],u),self.h,_basis(self.axes[1],v))
        return q[...,:3]/q[...,3,None],q[...,3]
    def preview(self):
        a=np.linspace(0,1,9);q,_=self.source(a,a)
        # Nonrectangular face: bounding support lines would extend outside trim.
        return [q[4,:],q[:,4]] if self.rect else []
    def fit(self,field,budget):
        # Preserve native poles/weights for affine motion (exact up to floating
        # point), then try bounded native-knot fits for non-linear motion.
        rational=not np.allclose(self.w,1.,atol=1e-13,rtol=0.)
        candidates=[(0,0,False,1),(1,1,False,1),(0,2,False,1),(2,0,False,1),
                    (0,3,False,1),(3,0,False,1),(3,3,False,1),(2,2,True,1),
                    (4,4,False,1),(4,4,True,1),(4,4,False,2),(5,5,False,1),
                    (self.axes[0][2],self.axes[1][2],False,2)]
        # Polynomial FFD composition can require more degree than the previous
        # five-degree increment (e.g. cubic supports with a 2×2×2 cage).
        # Only add bounded exact-composition candidates for a plain CageField.
        dims=getattr(field,'dims',None)
        if dims is not None and not rational:
            degree=sum(int(n)-1 for n in dims)
            ru,rv=(int(ax[2])*(degree-1) for ax in self.axes)
            if ru>=0 and rv>=0:candidates.append((ru,rv,False,1))
        # Try the smallest representation first; avoid repeated equivalent spaces.
        def size(tag):
            ru,rv,split,_=tag
            return np.prod([sum(ax[1])-ax[2]-1+r*(len(ax[0])-1)+(len(ax[0])-1 if split else 0) for ax,r in zip(self.axes,(ru,rv))])
        for ru,rv,split,power in sorted(set(candidates),key=lambda q:(size(q),q)):
            if power==2 and not rational:continue
            x=_space(self.axes[0],ru,split);y=_space(self.axes[1],rv,split)
            if x is None or y is None or len(x[1])*len(y[1])>MAX_FACE_POLES:continue
            ax,u,iu=x;ay,v,iv=y
            su=_samples(ax,u);sv=_samples(ay,v)
            work=len(su)*len(sv)+len(u)*len(v)
            if work>90000:continue
            budget[0]-=work
            if budget[0]<0:raise DirectUnavailable('Presupuesto de ajuste directo agotado.')
            source,w=self.source(u,v);sample,_=self.source(su,sv)
            den=w**power;weights=iu@den@iv.T
            if not np.isfinite(weights).all() or weights.min()<=1e-12:continue
            target=np.asarray(field(source),float)
            p=_tensor(iu,target*den[...,None],iv)/weights[...,None]
            if not np.isfinite(p).all():continue
            bu=_basis(ax,su);bv=_basis(ay,sv)
            pred=_tensor(bu,p*weights[...,None],bv)/(bu@weights@bv.T)[...,None]
            err=float(np.linalg.norm(pred-field(sample),axis=-1).max())
            if math.isfinite(err) and err<=self.limit:
                w=None if np.allclose(weights,weights[0,0],atol=1e-12,rtol=1e-12) else weights/weights.max()
                return ax,ay,p,w,err
        raise DirectUnavailable('El ajuste directo no alcanza la precisión CAD.')


def should_try(cad,s):
    """Avoid an extra fit when the old engine already needs no refinement."""
    fs=cad.faces(s)
    return len(fs)<=MAX_FACES and any(len(cad.face_edges(f))!=4 or (cad.planar(f) and not cad.direct_rectangular(f)) for f in fs)


def _match(points,p,tol):
    d=np.linalg.norm(points-p,axis=1);i=int(np.argmin(d))
    if d[i]>tol or np.count_nonzero(d<=tol)!=1:raise DirectUnavailable('No se conserva la correspondencia de vértices.')
    return i

class DirectModel:
    def __init__(self,cad,s):
        self.cad=cad;self.source=s;self.faces=cad.faces(s);self.edges=cad.edges(s);self.points=np.asarray(cad.nodes(s),float)
        try:check_topology(len(self.faces),len(self.points),len(self.edges))
        except ValueError as exc:raise DirectUnavailable(str(exc)) from exc
        if len(self.faces)>MAX_FACES:raise DirectUnavailable('Demasiadas caras para el ajuste directo inicial.')
        self.margin=float(cad.direct_margin(s))
        if not math.isfinite(self.margin) or self.margin>2e-6 or self.margin<1e-7:raise DirectUnavailable('Ruta exacta opcional no disponible: tolerancia de origen %.6g mm (intervalo nominal 0.0000001–0.000002 mm). Se intentan ajustes orgánicos.'%self.margin)
        self.fit_limit=max(FIT_LIMIT,min(1e-7,.15*self.margin))
        self.patches=[];total=0
        for f in self.faces:
            patch=Patch(cad,f,self.fit_limit);total+=patch.w.size
            if total>MAX_TOTAL_POLES:raise DirectUnavailable('Demasiados polos para el ajuste directo.')
            self.patches.append(patch)
        self.poles=total
        # Check nondegenerate edges and store connectivity. Not just face count.
        self.ends=self._ends(self.edges,self.points)
        if any(n!=1 for n in self.ends.values()):raise DirectUnavailable('Aristas con extremos idénticos.')
        self.face_keys=self._face_keys(self.faces,self.points)
        self.lines=[cad.edge_samples(e,np.linspace(0,1,9)) for e in self.edges]
        for p in self.patches:self.lines.extend(p.preview())
        self.lines=self.lines[::max(1,math.ceil(len(self.lines)/160))]
    def _ends(self,edges,points):
        tol=max(1e-6,self.margin*2.)
        out=[]
        for e in edges:
            q=self.cad.edge_samples(e,[0.,1.]);key=tuple(sorted(_match(points,p,tol) for p in q))
            if key[0]==key[1]:raise DirectUnavailable('Arista cerrada o degenerada.')
            out.append(key)
        return Counter(out)
    def _face_keys(self,faces,points):return Counter(tuple(sorted(self._ends(self.cad.face_edges(f),points).items())) for f in faces)
    def build(self,field):
        cad=self.cad;out=[];total=0;err=0.;budget=[MAX_WORK]
        for patch in self.patches:
            ax,ay,p,w,e=patch.fit(field,budget);total+=p.shape[0]*p.shape[1];err=max(err,e)
            if total>MAX_TOTAL_POLES or total>max(1000,8*self.poles):raise DirectUnavailable('El ajuste directo aumentaría demasiado la densidad matemática: %d polos acumulados (límite %d).'%(total,min(MAX_TOTAL_POLES,max(1000,8*self.poles))))
            a,b,c,d=patch.bounds;ku=(a+(b-a)*ax[0]).tolist();kv=(c+(d-c)*ay[0]).tolist()
            ku[0]=a;ku[-1]=b;kv[0]=c;kv[-1]=d
            q=cad.direct_patch(patch.f,p,ku,ax[1].tolist(),kv,ay[1].tolist(),ax[2],ay[2],w,patch.trim)
            # Recheck the CAD surface, not only the NumPy representation.
            t=np.array([0.,.19,.47,.83,1.]);original,_=patch.source(t,t)
            actual=np.array([[cad.point(q,a+(b-a)*u,c+(d-c)*v) for v in t] for u in t])
            if np.linalg.norm(actual-field(original),axis=-1).max()>self.fit_limit*2:raise DirectUnavailable('El parche CAD no coincide con el ajuste FFD.')
            # Keep genuinely planar caps analytic (important for later edits).
            # This does not change the already checked target surface.
            if cad.planar(patch.f):
                poles=p.reshape(-1,3);_,_,vh=np.linalg.svd(poles-poles.mean(0),full_matrices=False)
                if np.max(np.abs((poles-poles.mean(0))@vh[-1]))<=self.fit_limit:
                    planar=cad.direct_plane(q)
                    if planar is not None:q=planar
            out.append(q)
        s=cad.direct_sew(out,self.margin);cad.basic(s)
        fs=cad.faces(s);es=cad.edges(s);ns=np.asarray(cad.nodes(s),float)
        if (len(fs),len(es),len(ns))!=(len(self.faces),len(self.edges),len(self.points)):raise DirectUnavailable('El cosido modifica la topología original.')
        target=field(self.points)
        mapping=[_match(target,p,max(2e-6,4*self.margin)) for p in ns]
        if len(set(mapping))!=len(target):raise DirectUnavailable('Correspondencia de vértices no biyectiva.')
        if self._ends(es,target)!=self.ends or self._face_keys(fs,target)!=self.face_keys:raise DirectUnavailable('El cosido modifica la conectividad original.')
        # Same continuity protection as the established FFD engine.
        from freeform_tools_smooth_field import continuity,compare_continuity
        from freeform_tools_general_edit_core import nearest
        if not hasattr(self,'_original_angles'):self._original_angles=continuity(cad,self.source,self.points,nearest,allow_undefined=True)
        angles=compare_continuity(self._original_angles,continuity(cad,s,target,nearest,allow_undefined=True))
        from freeform_tools_organic_policy import operation_bop
        try:warnings=operation_bop(cad,s)
        except ValueError as exc:raise DirectUnavailable(str(exc)) from exc
        return s,{'warnings':warnings,'method':'direct','error':err,'before':len(self.faces),'after':len(fs),'poles_before':self.poles,'poles_after':total,**angles}
