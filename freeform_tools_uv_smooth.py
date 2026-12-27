"""Experimental quadrilateral subdivision smoothing; BRep output, not mesh.
Catmull-Clark control stencils on the conforming UV control network. Fixed
creases retain their reference boundary. Reconstruction uses shared cubic
B-spline curves and tensor patches with independent sample checks.
"""
from collections import defaultdict
import numpy as np
from freeform_tools_general_edit_core import Model, bilinear, fit_curve, fit_surface, nearest
from freeform_tools_smooth_field import continuity


def key(a,b):return (min(int(a),int(b)),max(int(a),int(b)))


def topology(faces):
    edges={};adj=defaultdict(list);vf=defaultdict(list);ve=defaultdict(set)
    for i,f in enumerate(faces):
        for a,b in zip(f,np.roll(f,-1)):
            k=key(a,b)
            if k not in edges:edges[k]=len(edges)
            adj[k].append(i);ve[a].add(b);ve[b].add(a);vf[a].append(i)
    if any(len(x)>2 for x in adj.values()):raise ValueError('Retícula no manifold para suavizado.')
    return edges,adj,vf,ve


def step(p,faces,grids,fixed):
    edges,adj,vf,ve=topology(faces)
    centers=p[faces].mean(1);out=p.copy();locked={v for e in fixed for v in e}
    for v,fs in vf.items():
        if v in locked:continue
        ns=list(ve[v]);n=len(ns)
        if n!=len(fs):raise ValueError('Contorno abierto sin protección.')
        out[v]=(centers[fs].mean(0)+(p[ns].mean(0)+p[v])+(n-3)*p[v])/n
    mids=[];offset=len(p);next_fixed=set()
    for (a,b),i in edges.items():
        k=(a,b);fs=adj[k];m=(p[a]+p[b])/2
        if k not in fixed and len(fs)==2:m=(p[a]+p[b]+centers[fs[0]]+centers[fs[1]])/4
        mids.append(m)
        if k in fixed:next_fixed.update((key(a,offset+i),key(offset+i,b)))
    start=offset+len(edges);new=[]
    for i,(a,b,c,d) in enumerate(faces):
        ab,bc,cd,da=[offset+edges[key(x,y)] for x,y in ((a,b),(b,c),(c,d),(d,a))];f=start+i
        new.extend(((a,ab,f,da),(ab,b,bc,f),(f,bc,c,cd),(da,f,cd,d)))
    # Each original patch has its own UV grid with canonical shared node IDs.
    newgrids=[];face_index={tuple(sorted(f)):i for i,f in enumerate(faces)}
    for g in grids:
        m=len(g);h=np.empty((2*m-1,2*m-1),dtype=int);h[::2,::2]=g
        for i in range(m-1):
            for j in range(m):h[2*i+1,2*j]=offset+edges[key(g[i,j],g[i+1,j])]
        for i in range(m):
            for j in range(m-1):h[2*i,2*j+1]=offset+edges[key(g[i,j],g[i,j+1])]
        for i in range(m-1):
            for j in range(m-1):h[2*i+1,2*j+1]=start+face_index[tuple(sorted(g[i:i+2,j:j+2].ravel()))]
        newgrids.append(h)
    return np.vstack((out,mids,centers)),np.asarray(new,dtype=int),newgrids,next_fixed


def limit(p,faces,fixed):
    _,_,vf,ve=topology(faces);out=p.copy();locked={v for e in fixed for v in e}
    for v,fs in vf.items():
        if v in locked:continue
        ns=list(ve[v]);n=len(ns)
        opposite=[f[(list(f).index(v)+2)%4] for f in faces[fs]]
        out[v]=(n*n*p[v]+4*p[ns].sum(0)+p[opposite].sum(0))/(n*(n+5))
    return out


def _net(p,f,fixed):
    n=len(p); pairs=np.stack((f,np.roll(f,-1,axis=1)),axis=-1)
    lo=pairs.min(axis=-1);hi=pairs.max(axis=-1)
    codes,inv,counts=np.unique((lo*n+hi).ravel(),return_inverse=True,return_counts=True)
    if np.any(counts>2):raise ValueError('Retícula no manifold para suavizado.')
    a,b=codes//n,codes%n;ids=inv.reshape(-1,4)
    lock=np.isin(codes,np.array([i*n+j for i,j in fixed],dtype=np.int64))
    locked=np.zeros(n,dtype=bool);locked[a[lock]]=True;locked[b[lock]]=True
    degree=np.bincount(np.concatenate((a,b)),minlength=n)
    nf=np.bincount(f.ravel(),minlength=n)
    if np.any((degree!=nf)&~locked):raise ValueError('Contorno abierto sin protección.')
    nei=np.zeros_like(p);np.add.at(nei,a,p[b]);np.add.at(nei,b,p[a])
    return codes,ids,counts,a,b,lock,locked,degree,nei


def control_grids(points,loops,fixed,depth):
    """Vectorised equivalent of step/limit; virtual refinement only."""
    p=np.asarray(points,float);f=np.asarray(loops,dtype=np.int64)
    g=f[:,[0,3,1,2]].reshape(-1,2,2).copy()
    fg=np.arange(len(f),dtype=np.int64).reshape(-1,1,1)
    fixed=set(fixed)
    for _ in range(depth):
        n=len(p);codes,ids,counts,a,b,lock,locked,degree,nei=_net(p,f,fixed)
        center=p[f].mean(axis=1);fs=np.zeros_like(p)
        np.add.at(fs,f.ravel(),np.repeat(center,4,axis=0))
        out=p.copy();active=(degree>0)&~locked;d=degree[active,None]
        out[active]=(fs[active]/d+nei[active]/d+(d-2)*p[active])/d
        mids=(p[a]+p[b])/2;es=np.zeros_like(mids)
        np.add.at(es,ids.ravel(),np.repeat(center,4,axis=0));free=(~lock)&(counts==2)
        mids[free]=(p[a[free]]+p[b[free]]+es[free])/4
        mid=n+np.arange(len(codes));fixed=set(zip(a[lock].tolist(),mid[lock].tolist()))|set(zip(b[lock].tolist(),mid[lock].tolist()))
        ab,bc,cd,da=(ids+n).T;A,B,C,D=f.T;F=n+len(codes)+np.arange(len(f))
        f=np.stack((np.stack((A,ab,F,da),axis=1),np.stack((ab,B,bc,F),axis=1),np.stack((F,bc,C,cd),axis=1),np.stack((da,F,cd,D),axis=1)),axis=1).reshape(-1,4)
        def midids(x,y):return n+np.searchsorted(codes,np.minimum(x,y)*n+np.maximum(x,y))
        size=g.shape[1];h=np.empty((len(g),2*size-1,2*size-1),dtype=np.int64);h[:,::2,::2]=g
        h[:,1::2,::2]=midids(g[:,:-1,:],g[:,1:,:]);h[:,::2,1::2]=midids(g[:,:,:-1],g[:,:,1:]);h[:,1::2,1::2]=n+len(codes)+fg
        sub=np.empty((len(fg),2*(size-1),2*(size-1)),dtype=np.int64)
        for i,j,k in ((0,0,0),(1,0,1),(1,1,2),(0,1,3)):sub[:,i::2,j::2]=fg*4+k
        g,fg=h,sub;p=np.vstack((out,mids,center))
    _,_,_,_,_,_,locked,degree,nei=_net(p,f,fixed)
    opposite=np.zeros_like(p);np.add.at(opposite,f.ravel(),p[np.roll(f,-2,axis=1)].reshape(-1,3))
    active=(degree>0)&~locked;d=degree[active,None]
    p[active]=(d*d*p[active]+4*nei[active]+opposite[active])/(d*(d+5))
    return [p[x] for x in g]


def orthogonal_base(cad,shape):
    """Split rectilinear planar trims at their real corners before uniform UV
    cuts. Only use this for solids made entirely of orthogonal UV polygons.
    Exact trims, no approximations or filling concave missing regions.
    """
    import math
    from freeform_tools_conform import conform,_unique
    faces=cad.faces(shape)
    if not all(cad.planar(f) for f in faces):return None
    if all(cad.rectangular(f) for f in faces):return None
    cad.basic(shape)
    from freeform_tools_organic_policy import operation_bop
    operation_bop(cad,shape)
    out=[]
    for f in faces:
        if cad.rectangular(f):out.append(f);continue
        if len(cad.wires(f))!=1:return None
        a,b,c,d=cad.bounds_uv(f);eps=max(b-a,d-c)*1e-8;u=[];v=[]
        for edge in cad.face_edges(f):
            uv=np.asarray(cad.edge_uv(f,edge,np.linspace(0,1,9)))
            if np.ptp(uv[:,0])>eps and np.ptp(uv[:,1])>eps:return None
            u.extend(uv[[0,-1],0]);v.extend(uv[[0,-1],1])
        u=_unique(u,a,b);v=_unique(v,c,d)
        if (len(u)-1)*(len(v)-1)>25:return None
        parts=[]
        for x,y in zip(u,u[1:]):
            for z,t in zip(v,v[1:]):parts.extend(cad.patch(f,(x,y,z,t),False))
        if not parts or not all(cad.rectangular(q) for q in parts):return None
        if getattr(cad,'organic_policy',False):cad.verify_partition(f,parts)
        elif not math.isclose(sum(cad.area(q) for q in parts),cad.area(f),rel_tol=1e-7,abs_tol=1e-9):return None
        out.extend(parts)
    r=cad.sew(out);cad.basic(r)
    if getattr(cad,'organic_policy',False):cad.verify_split(shape,r)
    else:
        cad.check_bounds(shape,r)
        if not math.isclose(cad.volume(r),cad.volume(shape),rel_tol=1e-7,abs_tol=1e-8):raise ValueError('La preparación ortogonal no conserva el volumen.')
    r=conform(cad,r)
    operation_bop(cad,r)
    return r


def prepare_smooth_model(cad,shape,ids,nu,nv,orthogonal=False):
    """Retry exact partition only for ambiguous periodic edge endpoints.
    No arbitrary topology or tolerance relaxation; report actual U/V."""
    from freeform_tools_uv_core import partition
    from freeform_tools_conform import conform
    ids=tuple(ids);faces=cad.faces(shape)
    if not ids or any(not isinstance(i,int) or not 0<=i<len(faces) for i in ids):raise ValueError('Selecciona caras válidas.')
    candidates=list(dict.fromkeys([(nu,nv),(max(nu,4),nv),(max(nu,4),max(nv,4))]))
    curved=any(not cad.planar(faces[i]) for i in ids)
    if orthogonal and set(ids)==set(range(len(faces))) and not curved:
        base=orthogonal_base(cad,shape)
        if base is not None:
            count=len(cad.faces(base))
            from freeform_tools_budget import MAX_EDIT_FACES
            if count*nu*nv>MAX_EDIT_FACES:raise ValueError('Preparación ortogonal: %d caras base, %d regiones previstas; máximo %d. Reduce U/V; no hace falta aumentar las divisiones para mejorar el ajuste.'%(count,count*nu*nv,MAX_EDIT_FACES))
            result,info=partition(cad,base,range(count),nu,nv)
            m=Model(cad,conform(cad,result))
            if not all(spec[0]=='quad' for spec in m.specs):raise ValueError('No se obtuvo una retícula ortogonal completamente cuadrangular.')
            info.update(before=len(faces),added=len(m.faces)-len(faces),after=len(m.faces),volume_before=cad.volume(shape),requested_uv=(nu,nv),actual_uv=(nu,nv),orthogonal_base=count)
            return m,info
    for u,v in candidates if curved else candidates[:1]:
        result,info=partition(cad,shape,ids,u,v)
        try:
            m=Model(cad,conform(cad,result))
        except ValueError as exc:
            if not any(x in str(exc) for x in ('Arista cerrada o degenerada','Correspondencia de esquinas ambigua','Parche con costura o polo degenerado')):raise
            continue
        keys=[key(*e) for e in m.ends]
        if len(set(keys))==len(keys):
            info.update(requested_uv=(nu,nv),actual_uv=(u,v))
            return m,info
    raise ValueError('Aristas con extremos idénticos o costura degenerada. En cilindros prueba todas las caras curvas con U=4, V=2. Para otras superficies prueba U y V de al menos 3.')


def smooth_model(m,strength,protect=True,angle=30.,manual=(),tangent_blend=False,extra_refinement=False):
    if not np.isfinite(strength) or not 0<=strength<=1:raise ValueError('Intensidad entre 0 y 100 %.')
    if not np.isfinite(angle) or not 1<=angle<=90:raise ValueError('Umbral de protección entre 1 y 90 grados.')
    if strength==0:return m.source,{'error':0.,'protected':0,'max_angle':0.,'samples':0,'movement':0.}
    # The first beta is deliberately limited to rectangular UV cells or
    # quadrilateral planar cells. Non-quad planar caps stay fixed.
    loops=[];which=[];fixed=set(manual);mandatory=set()
    original=continuity(m.cad,m.source,m.points,nearest)
    if not fixed.issubset(original):raise ValueError('Arista protegida no válida en la retícula.')
    if protect:fixed.update(k for k,(hi,lo) in original.items() if hi>=angle)
    for i,spec in enumerate(m.specs):
        if spec[0] in ('quad','trim_quad'):loop=spec[1]
        elif spec[2] is not None:loop=spec[2][0]
        else:
            mandatory.update(key(*m.ends[j]) for j in m.face_ids[i]);continue
        loops.append(loop);which.append(i)
    if not loops:raise ValueError('El suavizado necesita regiones cuadrangulares compatibles.')
    _,adj,_,_=topology(np.asarray(loops))
    mandatory.update(k for k,fs in adj.items() if len(fs)==1);fixed.update(mandatory)
    if any(not m.cad.planar(f) for f in m.faces):
        return relax_curved(m,loops,fixed,strength,original)
    # Protect all incident endpoints and exact reference edge shape. For
    # curved patches add the control-net smoothing displacement to the real
    # CAD samples rather than replacing them with the polygonal cage.
    # A selectively pinned edge creates a sharp numerical transition if its
    # control nodes are frozen at every refinement level. Instead use the
    # free limit and attenuate its displacement smoothly near the protected
    # edge. Mandatory open boundaries still use the fixed stencil.
    sharp={k for k,(hi,lo) in original.items() if lo>=15.}
    masked=fixed-mandatory if fixed and not sharp.issubset(fixed) else set()
    stencil_fixed=fixed-masked
    lengths=[np.linalg.norm(m.points[a]-m.points[b]) for a,b in m.ends]
    width=max(1e-6,float(np.median(lengths))*.8)
    protected_segments=[]
    for j,e in enumerate(m.ends):
        if key(*e) in masked:
            q=m.cad.edge_samples(m.edges[j],np.linspace(0,1,17));protected_segments.append(list(zip(q[:-1],q[1:])))
    def mask(q):
        from freeform_tools_smooth_field import smoothstep
        factor=np.ones(q.shape[:-1])
        for segments in protected_segments:
            d2=np.full(q.shape[:-1],np.inf)
            for a,b in segments:
                v=b-a;den=float(v@v)
                if den<1e-20:continue
                r=q-a;t=np.clip(r@v/den,0.,1.);d2=np.minimum(d2,np.sum((r-t[...,None]*v)**2,axis=-1))
            factor*=smoothstep(np.sqrt(d2)/width)
        return factor
    last=None;last_continuity=None
    for depth in (4,5,6,7):
        count=2**depth+1;n=2**(depth-1)+1
        if len(loops)*(count**2)>((1000000 if extra_refinement else 600000) if tangent_blend else (450000 if masked else 200000)):break
        grids=control_grids(m.points,loops,stencil_fixed,depth)
        t,E,F=m.samples(n);new_edges=[None]*len(E);new_faces=[None]*len(F);target=m.points.copy()
        for i,loop,g in zip(which,loops,grids):
            spec=m.specs[i];sides=spec[2] if spec[0] in ('quad','trim_quad') else spec[2][1]
            ref=bilinear(m.points[list(loop)],t);d=(g-ref)*strength
            if tangent_blend and not fixed and strength<1:
                # Match tangent planes at nonuniform rectangular seams by
                # easing the original parametrization at patch boundaries.
                # The exact planar reference remains geometrically unchanged.
                ease=t*t*(3-2*t)
                d+=(1-strength)*(bilinear(m.points[list(loop)],ease)-ref)
            if F[i] is None:raise ValueError('No se puede parametrizar una cara plana para el suavizado.')
            if masked:
                d*=mask(F[i])[...,None]
                # Preserve the entire reference edge, including curved planar
                # contours, not just its polygonal chord.
                for side,(j,*_) in enumerate(sides):
                    if key(*m.ends[j]) not in masked:continue
                    if side==0:d[:,0]=0.
                    elif side==1:d[-1,:]=0.
                    elif side==2:d[:,-1]=0.
                    else:d[0,:]=0.
            q=F[i]+d;new_faces[i]=q
            for a,x in zip(loop,(d[0,0],d[-1,0],d[-1,-1],d[0,-1])):target[a]=m.points[a]+x
            for side,(j,*rest) in enumerate(sides):
                rev=rest[-1];delta=(d[:,0],d[-1,:],d[:,-1],d[0,:])[side]
                candidate=E[j]+(delta[::-1] if rev else delta)
                if new_edges[j] is not None and np.max(np.abs(candidate-new_edges[j]))>1e-7:raise ValueError('Desplazamiento incompatible en arista compartida.')
                new_edges[j]=candidate
        for j,q in enumerate(new_edges):
            if q is None:new_edges[j]=E[j]
            if key(*m.ends[j]) in fixed and np.max(np.linalg.norm(new_edges[j]-E[j],axis=1))>1e-7:raise ValueError('Una arista protegida se ha desplazado; se conserva el original.')
        move=max(float(np.linalg.norm(q-e,axis=1).max()) for q,e in zip(new_edges,E))
        if move<1e-9 and all(q is None or np.max(np.abs(q-F[i]))<1e-9 for i,q in enumerate(new_faces)):
            return m.source,{'error':0.,'protected':len(fixed),'max_angle':max((x[0] for x in original.values() if x[0]<=1),default=0.),'samples':0,'movement':0.,'method':'cage'}
        ep=[];fp=[];err=0.
        for q in new_edges:
            p,r=fit_curve(q,n);ep.append(p);err=max(err,r)
        for q in new_faces:
            if q is None:fp.append(None);continue
            p,r=fit_surface(q,n);fp.append(p);err=max(err,r)
        last=err
        if err>m.tol:continue
        result=m._assemble(target,ep,fp,n)
        after=continuity(m.cad,result,target,nearest)
        # Smooth original seams must stay smooth, intentional rounding of
        # sharp unprotected edges is permitted. Preserve protected creases.
        smooth=[k for k,(hi,lo) in original.items() if hi<=1.]
        max_angle=max((after[k][0] for k in smooth),default=0.)
        if max_angle>2. and not getattr(m,'organic_policy',False):
            last_continuity=ValueError('Suavizado: continuidad original no validada (%.3f°). Reduce intensidad o usa subdivisión exacta.'%max_angle)
            if tangent_blend:continue
            raise last_continuity
        for k in fixed:
            if k in original and original[k][1]>=15 and after[k][1]<min(10.,original[k][1]*.5):raise ValueError('Una arista protegida pierde su carácter pronunciado. Reduce intensidad.')
        rounded=[k for k,(hi,lo) in original.items() if lo>=15 and k not in fixed]
        return result,{'error':err,'protected':len(fixed),'max_angle':max_angle,'samples':n,'movement':move,'rounded':len(rounded),'rounded_angle':max((after[k][0] for k in rounded),default=0.),'method':'cage','warnings':getattr(m,'_assembly_warnings',[])+(['Tangencia aproximada: %.3f°.'%max_angle] if max_angle>2. else [])}
    if last_continuity is not None:raise last_continuity
    hint=' Prueba el refinamiento adicional (lento).' if tangent_blend and not extra_refinement else ''
    raise ValueError('Ajuste de suavizado insuficiente (%s mm; objetivo %.6g). Reduce intensidad o divisiones; se conserva el original.%s'%('sin muestreo' if last is None else '%.6g'%last,m.tol,hint))


def relax_curved(m,loops,fixed,strength,original):
    """Relax control nodes on existing curved CAD with a common spatial field.
    Unlike planar cage smoothing, this does not replace the input curvature
    or deliberately remove its sharp creases. Trimmed caps stay protected.
    """
    from freeform_tools_smooth_field import SmoothField,LocalSmoothField,ProtectedField
    fixed=set(fixed);loops=np.asarray(loops,dtype=int)
    target=limit(m.points,loops,fixed)
    delta=(target-m.points)*strength
    movement=float(np.linalg.norm(delta,axis=1).max())
    if movement<1e-10:return m.source,{'error':0.,'protected':len(fixed),'max_angle':0.,'samples':0,'movement':0.,'method':'relax'}
    js=[j for j,ends in enumerate(m.ends) if key(*ends) in fixed]
    probes=[m.cad.edge_samples(m.edges[j],np.linspace(0,1,65)) for j in js]
    def deviation(field):return max((float(np.linalg.norm(field(q)-q,axis=1).max()) for q in probes),default=0.)
    field,_=m.smooth_field(delta)
    # Add stationary edge samples only where the existing field needs them.
    # Anchors interpolate displacements, not geometry; the dense check below
    # ensures that the whole protected edge is respected within tolerance.
    if deviation(field)>m.tol*.25:
        ps=list(m.points);ds=list(delta)
        for q in probes:
            if np.linalg.norm(field(q)-q,axis=1).max()<=m.tol*.25:continue
            for x in q[::8][1:-1]:
                if min(np.linalg.norm(np.asarray(ps)-x,axis=1))>1e-7:ps.append(x);ds.append(np.zeros(3))
        if len(ps)>500:raise ValueError('Demasiados anclajes para proteger las aristas curvas. Reduce las divisiones o la intensidad.')
        ps=np.asarray(ps);ds=np.asarray(ds)
        field=SmoothField(ps,ds)
        if np.max(np.linalg.norm(field(m._field_probe)-m._field_probe,axis=1))>2*movement+1e-8:field=LocalSmoothField(ps,ds)
        planes=[]
        _,E,F=m.samples(9)
        for spec,grid in zip(m.specs,F):
            if spec[0]!='plane' or grid is not None:continue
            b=np.concatenate([E[j] for w in spec[1] for j,_ in w]);_,_,vh=np.linalg.svd(b-b.mean(0),full_matrices=False);planes.append((b,vh[-1]))
        if planes:field=ProtectedField(field,m.points,delta,planes)
    dev=deviation(field)
    if dev>m.tol*.25:raise ValueError('No se puede fijar la arista curva dentro de la tolerancia (%.6g mm). Reduce intensidad; se conserva el original.'%dev)
    result,info=m.build_modifier(field,'subdivision-relax')
    # Fit error plus sampled motion are both accounted for conservatively.
    if dev+info['error']>m.tol:raise ValueError('La protección de aristas supera la tolerancia CAD. Reduce la intensidad.')
    info.update(protected=len(fixed),movement=movement,method='relax',protected_error=dev,rounded=0)
    return result,info
