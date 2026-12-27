"""Experimental C2 spatial displacement interpolant for conforming CAD patches.

Polyharmonic r^3 RBF with affine tail. All patches and edges use the same
map. Node positions are interpolated, not smoothed away. No mesh involved.
The fitted BRep still requires independent tangency and BOP checks.
"""
import numpy as np

def squared_distances(q,p):
    """Direct component differences, no (queries x nodes x 3) temporary.
    Avoid cancellation of the dot-product distance identity near exact nodes.
    """
    r=q[:,None,0]-p[None,:,0];np.square(r,out=r)
    for axis in (1,2):
        d=q[:,None,axis]-p[None,:,axis];np.square(d,out=d);r+=d
    return r


class SmoothField:
    def __init__(self,points,delta):
        p=np.asarray(points,float);d=np.asarray(delta,float)
        self.center=p.mean(0);self.scale=float(np.linalg.norm(np.ptp(p,axis=0)))
        if self.scale<=1e-10:raise ValueError('Retícula degenerada para edición suave.')
        self.p=(p-self.center)/self.scale
        _,s,v=np.linalg.svd(self.p,full_matrices=False)
        self.axes=v[s>max(s[0]*1e-10,1e-12)].T
        P=self.poly(self.p); K=self.kernel(self.p)
        A=np.block([[K,P],[P.T,np.zeros((P.shape[1],P.shape[1]))]])
        try:coef=np.linalg.solve(A,np.vstack((d,np.zeros((P.shape[1],3)))))
        except np.linalg.LinAlgError as e:raise ValueError('Retícula mal condicionada para edición suave.') from e
        self.w=coef[:len(p)];self.a=coef[len(p):]
        if not np.isfinite(coef).all() or np.max(np.abs(K@self.w+P@self.a-d))>1e-7:
            raise ValueError('No se pudieron interpolar exactamente los nodos de la edición suave.')
    def poly(self,q):return np.column_stack((np.ones(len(q)),q@self.axes))
    def kernel(self,q):
        # Direct differences avoid cancellation close to exact nodes.
        r2=squared_distances(q,self.p)
        return r2*np.sqrt(r2)
    def __call__(self,q):
        q=np.asarray(q,float); x=q.reshape(-1,3);out=np.empty_like(x)
        for i in range(0,len(x),1024):
            v=x[i:i+1024]; y=(v-self.center)/self.scale
            out[i:i+len(v)]=v+self.kernel(y)@self.w+self.poly(y)@self.a
        if not np.isfinite(out).all():raise ValueError('Deformación suave no finita.')
        return out.reshape(q.shape)


class LocalSmoothField(SmoothField):
    """Compact C2 Wendland interpolant, without a global affine tail.

    Use a support length based on the actual local node spacing, not the
    overall bounding box. Keep exactly affine edits affine when identifiable.
    A smooth magnitude limiter prevents extrapolation far beyond the largest
    requested node displacement; it is identity at every requested node.
    """
    def __init__(self,points,delta):
        p=np.asarray(points,float);d=np.asarray(delta,float)
        self.center=p.mean(0)
        distances=np.linalg.norm(p[:,None]-p[None,:],axis=-1)
        np.fill_diagonal(distances,np.inf)
        # Third-neighbour spacing is robust to near-duplicate cuts introduced
        # by conforming the UV grid (nearest-neighbour alone can be tiny).
        kth=min(2,len(p)-2)
        self.scale=float(6*np.median(np.partition(distances,kth,axis=1)[:,kth]))
        if not np.isfinite(self.scale) or self.scale<=1e-10:raise ValueError('Retícula degenerada para edición suave local.')
        self.p=(p-self.center)/self.scale
        _,s,v=np.linalg.svd(self.p,full_matrices=False)
        self.axes=v[s>max(s[0]*1e-10,1e-12)].T
        P=self.poly(self.p); a=np.linalg.lstsq(P,d,rcond=None)[0]
        self.limit=float(np.max(np.linalg.norm(d,axis=1)))
        self.affine=np.max(np.abs(P@a-d))<1e-9
        if self.affine:
            self.a=a;self.w=np.zeros_like(d);return
        self.a=np.zeros_like(a); K=self.kernel(self.p)
        try:self.w=np.linalg.solve(K,d)
        except np.linalg.LinAlgError as e:raise ValueError('Retícula mal condicionada para edición suave local.') from e
        if not np.isfinite(self.w).all() or np.max(np.abs(K@self.w-d))>1e-7:raise ValueError('No se pudieron interpolar los nodos de la edición suave local.')
    def kernel(self,q):
        r=np.sqrt(squared_distances(q,self.p))
        return np.maximum(1-r,0)**4*(4*r+1)
    def __call__(self,q):
        q=np.asarray(q,float); out=super().__call__(q)
        if self.affine or self.limit<=1e-12:return out
        d=out-q; mag=np.linalg.norm(d,axis=-1)
        # C2 at the onset; asymptotic limit 2x the largest nodal motion.
        t=np.maximum(mag/self.limit-1,0); capped=self.limit*(1+t/np.cbrt(1+t**3))
        factor=np.divide(capped,mag,out=np.ones_like(mag),where=mag>self.limit)
        return q+d*factor[...,None]


def smoothstep(x):
    x=np.clip(x,0.,1.);return x**3*(10+x*(-15+6*x))


class ProtectedField:
    """Freeze stationary planar regions with a common C2 spatial mask.

    Each mask is exactly zero on the protected plane near its boundary, and
    exactly one at all moved nodes. It is applied identically to all patches.
    """
    def __init__(self,field,points,delta,planes):
        self.field=field;self.masks=[]
        moved=points[np.linalg.norm(delta,axis=1)>1e-9]
        for boundary,normal in planes:
            if not len(moved):continue
            center=boundary.mean(0); radius=float(np.max(np.linalg.norm(boundary-center,axis=1)))
            if radius<1e-9:continue
            # Distance to a finite planar disk containing the boundary samples.
            def distance(q):
                v=q-center;h=v@normal;rad=np.linalg.norm(v-h[...,None]*normal,axis=-1)
                return np.maximum(np.abs(h),np.maximum(rad-radius*1.001,0.))
            width=float(np.min(distance(moved)))
            if width<1e-7:continue # incompatible with exact nodal motion
            self.masks.append((center,normal,radius*1.001,width))
    def __call__(self,q):
        q=np.asarray(q,float);d=self.field(q)-q
        for center,normal,radius,width in self.masks:
            v=q-center;h=v@normal;rad=np.linalg.norm(v-h[...,None]*normal,axis=-1)
            axial=smoothstep(np.abs(h)/width); lateral=smoothstep((rad-radius)/width)
            d*=(1-(1-axial)*(1-lateral))[...,None]
        return q+d


class UndefinedNormal(ValueError):
    """No reliable tangent samples, distinct from a measured discontinuity."""

def edge_angles(cad,edge,faces):
    """Angles between tangent planes at matched interior edge samples."""
    t=np.linspace(.05,.95,13); n=[]
    q=cad.edge_samples(edge,t)
    for f in faces:
        uv=np.asarray(cad.edge_uv(f,edge,t),float)
        p=np.array([cad.point(f,*x) for x in uv]);a=np.max(np.linalg.norm(p-q,axis=1));b=np.max(np.linalg.norm(p[::-1]-q,axis=1))
        if min(a,b)>2e-5:raise ValueError('No se pudo verificar la correspondencia de tangentes de una arista.')
        if b<a:uv=uv[::-1]
        normals=[]
        for x in uv:
            try:normals.append(cad.normal(f,*x))
            except Exception as exc:
                if 'normal' not in str(exc).lower():raise
                normals.append((np.nan,np.nan,np.nan))
        v=np.asarray(normals,float);length=np.linalg.norm(v,axis=1)
        good=np.isfinite(v).all(axis=1)&(length>=1e-12)
        n.append((v/np.where(good,length,1.)[:,None],good))
    good=n[0][1]&n[1][1]
    if not good.all():
        # Only isolated undefined normals; do not certify a singular interval.
        bad=np.flatnonzero(~good)
        if len(bad)>2 or np.any(np.diff(bad)==1):raise UndefinedNormal('Normal degenerada en una unión CAD: intervalo sin tangencia verificable.')
    return np.degrees(np.arccos(np.clip(np.abs(np.sum(n[0][0][good]*n[1][0][good],axis=1)),0,1)))


def continuity(cad,s,points,nearest,allow_undefined=False):
    """Return sampled max/min plane angles by endpoint identity."""
    edges=cad.edges(s);faces=cad.faces(s);adj=[[] for _ in edges]
    for f in faces:
        for e in cad.face_edges(f):
            hits=[i for i,x in enumerate(edges) if cad.same(e,x)]
            if len(hits)!=1:raise ValueError('Arista ambigua al verificar continuidad.')
            adj[hits[0]].append(f)
    result={}
    for e,fs in zip(edges,adj):
        if len(fs)==1 and getattr(cad,'allow_open',False):continue
        if len(fs)!=2:raise ValueError('La continuidad requiere dos caras por arista.')
        key=tuple(sorted(nearest(points,p,2e-6) for p in cad.edge_samples(e,np.array([0.,1.]))))
        if key in result:raise ValueError('Aristas con extremos idénticos: verificación suave ambigua.')
        try:a=edge_angles(cad,e,fs); result[key]=(float(a.max()),float(a.min()))
        except UndefinedNormal:
            if not allow_undefined:raise
            result[key]=None
    return result


def compare_continuity(before,after,advisory=False):
    if before.keys()!=after.keys():raise ValueError('Cambió la conectividad al verificar continuidad.')
    verified=[k for k in before if before[k] is not None and after[k] is not None]
    smooth=[k for k in verified if before[k][0]<=1.]
    sharp=[k for k in verified if before[k][1]>=15.]
    max_angle=max((after[k][0] for k in smooth),default=0.)
    lost=sum(after[k][1]<min(10.,before[k][1]*.5) for k in sharp)
    if (max_angle>2. or lost) and not advisory:
        raise ValueError('Continuidad suave no validada: ángulo máximo %.3f° (límite 2°); %d aristas pronunciadas debilitadas. Reduce la transformación o subdivide más.'%(max_angle,lost))
    return {'smooth_edges':len(smooth),'sharp_edges':len(sharp),'max_angle':max_angle,'unverified_edges':len(before)-len(verified),**({'continuity_warning':'Tangencia: %.3f°; %d crestas debilitadas.'%(max_angle,lost)} if advisory and (max_angle>2. or lost) else {})}
