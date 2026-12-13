"""Selected-face simplification: same-domain merge or checked two-patch fit.
No mesh conversion. Approximation error is sampled, not a certified bound.
"""
import math
from functools import lru_cache
from time import perf_counter
import numpy as np
from freeform_tools_crease_core import angle
from freeform_tools_smooth_local_core import degree_basis


def equivalent_refined(a,b):
    """Use refined validation copies only. Null cuts need common-volume proof."""
    x,y=a.removeSplitter(),b.removeSplitter()
    v=float(a.Volume);w=float(b.Volume);tol=max(1e-9,abs(v)*1e-8)
    def solid(q):return not q.isNull() and q.isValid() and len(q.Solids)==1
    if not all(solid(q) for q in (x,y)) or not all(math.isfinite(z) for z in (v,w,x.Volume,y.Volume)) or max(abs(v-w),abs(x.Volume-v),abs(y.Volume-w))>tol:
        raise ValueError('No se pudo confirmar el volumen de las copias de validación.')
    for l,r in ((x,y),(y,x)):
        d=l.cut(r)
        if not d.isNull() and (not d.isValid() or d.Solids):raise ValueError('La diferencia booleana contiene geometría sólida o no es válida.')
    c=x.common(y)
    if not solid(c) or not math.isfinite(c.Volume) or max(abs(c.Volume-v),abs(c.Volume-w))>tol:
        raise ValueError('No se pudo confirmar el volumen común de las regiones unificadas.')


def _topology_index(items,same,key=None):
    """Use orientation-independent identity buckets; always confirm isSame.
    Fall back to the original search if the adapter cannot hash a shape.
    """
    buckets={}
    if key is not None:
        try:
            for i,item in enumerate(items):buckets.setdefault(key(item),[]).append(i)
        except Exception:buckets={}
    def lookup(item):
        if buckets:
            try:
                for i in buckets.get(key(item),()):
                    if same(items[i],item):return i
            except Exception:pass
        return next((i for i,x in enumerate(items) if same(x,item)),None)
    return lookup


def selected(cad,s,names,allow_single=False,allow_disconnected=False):
    fs=cad.faces(s); ids=[]
    for name in names:
        if not name.startswith('Face') or not name[4:].isdigit() or not 1<=int(name[4:])<=len(fs):
            raise ValueError('Selecciona únicamente caras de un mismo sólido.')
        i=int(name[4:])-1
        if i not in ids:ids.append(i)
    if len(ids)<(1 if allow_single else 2):raise ValueError('Selecciona al menos una cara.' if allow_single else 'Selecciona al menos dos caras contiguas.')
    if len(ids)>100:raise ValueError('Máximo 100 caras seleccionadas por operación.')
    edges=cad.edges(s); owners=[[] for _ in edges]
    lookup=_topology_index(edges,cad.same,getattr(cad,"topology_key",None))
    for i,f in enumerate(fs):
        for e in cad.face_edges(f):
            j=lookup(e)
            if j is None:raise ValueError('Arista sin correspondencia topológica.')
            if i not in owners[j]:owners[j].append(i)
    chosen=set(ids); internal=[]; links={i:set() for i in ids}
    for j,o in enumerate(owners):
        if len(o)==2 and set(o)<=chosen:
            internal.append(j);a,b=o;links[a].add(b);links[b].add(a)
    reached={ids[0]};todo=[ids[0]]
    while todo:
        for j in links[todo.pop()]-reached:reached.add(j);todo.append(j)
    if reached!=chosen and not allow_disconnected:raise ValueError('Las caras seleccionadas no forman una región conectada por aristas.')
    return fs,ids,edges,internal


def _mapping(f,cad,rotation,flip=False):
    a,b,c,d=cad.bounds_uv(f)
    @lru_cache(maxsize=32768)
    def at(u,v):
        if flip:v=1-v
        x,y=((u,v),(1-v,u),(1-u,1-v),(v,1-u))[rotation]
        return np.asarray(cad.point(f,a+(b-a)*x,c+(d-c)*y),float)
    at.rotation=rotation;at.flip=flip
    return at


def _side_coverage(cad,f,mapping,edges,side):
    a,b,c,d=cad.bounds_uv(f);intervals=[]
    for e in edges:
        uv=np.asarray(cad.edge_uv(f,e,np.linspace(0,1,17)),float)
        x=(uv[:,0]-a)/(b-a);y=(uv[:,1]-c)/(d-c)
        u,v=((x,y),(y,1-x),(1-x,1-y),(1-y,x))[mapping.rotation]
        if mapping.flip:v=1-v
        if np.max(abs(u-side))>1e-7 or min(v)<-1e-7 or max(v)>1+1e-7:return False
        intervals.append((min(v),max(v)))
    end=0.
    for lo,hi in sorted(intervals):
        if abs(lo-end)>1e-7 or hi<=lo:return False
        end=hi
    return abs(end-1.)<=1e-7


def _pair(cad,fa,fb,edge,crest_limit=1.):
    edges=list(edge) if isinstance(edge,(list,tuple)) else [edge]
    if not cad.rectangular(fa) or not cad.rectangular(fb):
        raise ValueError('Reconstrucción: dos parches rectangulares UV sin agujeros.')
    angles=[angle(cad,[fa,fb],e) for e in edges]
    if not angles or any(a is None or not math.isfinite(a) for a in angles):raise ValueError('No se pudo medir la cresta interna.')
    crest=max(angles)
    if crest>crest_limit:raise ValueError('Cresta interna medida: %.6g°; máximo autorizado: %.6g°. La tolerancia interior en mm no modifica este límite angular. Se conserva el original.'%(crest,crest_limit))
    t=np.linspace(0,1,65);limit=4e-8
    for a in range(4):
        A=_mapping(fa,cad,a)
        if not _side_coverage(cad,fa,A,edges,1):continue
        for b in range(4):
            for flip in (False,True):
                B=_mapping(fb,cad,b,flip)
                if not _side_coverage(cad,fb,B,edges,0):continue
                if max(np.linalg.norm(A(1,v)-B(0,v)) for v in t)>limit:continue
                h=1e-4;da=np.array([np.linalg.norm(3*A(1,v)-4*A(1-h,v)+A(1-2*h,v)) for v in t]);db=np.array([np.linalg.norm(-3*B(0,v)+4*B(h,v)-B(2*h,v)) for v in t]);den=da+db
                if min(den)<=1e-15:continue
                # Favor the common speed ratio at the two boundary ends when it
                # agrees, instead of fitting the interior at the rim's expense.
                ratios=da/den;split=float(np.clip(np.median(ratios),.05,.95))
                ends=ratios[[0,-1]]
                if abs(ends[0]-ends[1])<=1e-7 and .05<=np.mean(ends)<=.95:
                    split=float(np.mean(ends))
                def at(u,v):return A(u/split,v) if u<=split else B((u-split)/(1-split),v)
                at.maps=(A,B);at.crest=crest
                return at,split
    raise ValueError('Los parches no comparten un lado UV completo con parametrización compatible.')


def _space(entries,p):
    k=sorted(entries);m=[entries[x] for x in k];expanded=np.repeat(k,m);n=len(expanded)-p-1
    if n<p+1 or n>240 or any(x>p-1 for x in m[1:-1]):return None
    t=np.array([expanded[i+1:i+p+1].mean() for i in range(n)]);t[0]=0.;t[-1]=1.
    a=degree_basis(k,m,t,p)
    if np.linalg.cond(a)>1e8:return None
    return k,m,p,t,np.linalg.inv(a)


def _oriented_data(cad,f,mapping):
    getter=getattr(cad,'native_relief_data',None)
    if getter is None:return None
    data=getter(f,cad.bounds_uv(f))
    if data is None:return None
    bounds=cad.bounds_uv(f);axes=[]
    for i,(k,m,p) in enumerate(data[:2]):
        lo,hi=bounds[2*i:2*i+2];kn=[(x-lo)/(hi-lo) for x in k]
        # The kernel may snap segment endpoints to an existing knot by a
        # few ulps or its UV precision. Never treat a clamped endpoint as
        # an internal knot (multiplicity degree+1 makes _space reject it).
        if abs(kn[0])>1e-8 or abs(kn[-1]-1)>1e-8:return None
        kn[0]=0.;kn[-1]=1.
        axes.append((kn,m,p))
    def rev(a):return ([1-x for x in a[0][::-1]],a[1][::-1],a[2])
    x,y=axes;u,v=((x,y),(y,rev(x)),(rev(x),rev(y)),(rev(y),x))[mapping.rotation]
    w=data[2]
    if w is not None:
        w=(w,w.T[:,::-1],w[::-1,::-1],w.T[::-1,:])[mapping.rotation]
        if mapping.flip:w=w[:,::-1]
    return u,rev(v) if mapping.flip else v,w


def _native_spaces(cad,fa,fb,at,split,refine=0):
    a,b=(_oriented_data(cad,f,m) for f,m in zip((fa,fb),at.maps))
    if a is None or b is None:return None
    result=[]
    for axis in (0,1):
        p=max(3,a[axis][2],b[axis][2]);entries={0.:p+1,1.:p+1}
        if p>20:return None
        if axis==0:
            entries[split]=p-1
            if refine:
                for x in (split*(1-refine),split+(1-split)*refine):entries[x]=p-1
        for i,data in enumerate((a,b)):
            k,m,degree=data[axis]
            for x,mult in zip(k,m):
                if not 1e-12<x<1-1e-12:continue
                if axis==0:x=x*split if i==0 else split+(1-split)*x
                near=next((v for v in entries if abs(v-x)<1e-12),x)
                entries[near]=max(entries.get(near,0),int(mult)+p-degree)
        space=_space(entries,p)
        if space is None:return None
        result.append(space)
    if len(result[0][3])*len(result[1][3])>50000:return None
    if a[2] is None and b[2] is None:return (*result,None)
    def weights(data,u,v):
        if data[2] is None:return np.ones((len(u),len(v)))
        ku,mu,du=data[0];kv,mv,dv=data[1]
        return degree_basis(ku,mu,u,du)@data[2]@degree_basis(kv,mv,v,dv).T
    t=np.linspace(0,1,65);wa=weights(a,[1.],t)[0];wb=weights(b,[0.],t)[0]
    if min(wa.min(),wb.min())<=0:return None
    ratio=wa/wb;factor=float(np.median(ratio))
    if not np.allclose(ratio,factor,rtol=1e-10,atol=1e-12):return None
    def denominator(u,v):
        u=np.asarray(u);w=np.empty((len(u),len(v)));left=u<=split
        if left.any():w[left]=weights(a,u[left]/split,v)
        if (~left).any():w[~left]=factor*weights(b,(u[~left]-split)/(1-split),v)
        return w
    return (*result,denominator)


def _adaptive_spaces(split,n):
    u={0.:4,1.:4,split:2};v={0.:4,1.:4}
    for x in np.linspace(0,1,n+1)[1:-1]:
        u[float(x*split)]=1;u[float(split+(1-split)*x)]=1;v[float(x)]=1
    return _space(u,3),_space(v,3),None


def _rim_curve(at,side):
    return lambda t:at(*((0.,t),(1.,t),(t,0.),(t,1.))[side])


def _closest_parameter(curve,point,t,knots):
    """Closest sampled side correspondence. Failure is conservative."""
    point=np.asarray(point,float)
    def d(x):
        q=np.asarray(curve(float(x)),float)-point
        return float(q@q)
    best=(d(t),float(t))
    if best[0]<=1e-28:return best[1],math.sqrt(best[0])
    grid=np.unique(np.r_[knots,np.linspace(0,1,33),t]);k=int(np.searchsorted(grid,t));k=min(k,len(grid)-1)
    def minimize(lo,hi):
        nonlocal best
        for x in (lo,hi):
            y=d(x)
            if y<best[0]:best=(y,float(x))
        if hi<=lo:return
        phi=(math.sqrt(5)-1)/2
        a=hi-phi*(hi-lo);b=lo+phi*(hi-lo);fa=d(a);fb=d(b)
        for _ in range(52):
            if hi-lo<2e-15:break
            if fa<=fb:hi,b,fb=b,a,fa;a=hi-phi*(hi-lo);fa=d(a)
            else:lo,a,fa=a,b,fb;b=lo+phi*(hi-lo);fb=d(b)
        x,y=(a,fa) if fa<fb else (b,fb)
        if y<best[0]:best=(y,float(x))
    for i in (k-1,k):
        if 0<=i<len(grid)-1:minimize(grid[i],grid[i+1])
    if best[0]>1e-16:
        vals=[d(x) for x in grid];j=int(np.argmin(vals))
        for i in (j-1,j):
            if 0<=i<len(grid)-1 and i not in (k-1,k):minimize(grid[i],grid[i+1])
    return best[1],math.sqrt(best[0])


def _geometric_rim(cad,out,at,split,ku,kv,limit=4e-8):
    """Bidirectional sampled distance of corresponding sides, fixed corners.
    A parametric mismatch alone is not a geometric displacement.
    """
    a,b,c,d=cad.bounds_uv(out)
    @lru_cache(maxsize=65536)
    def new(u,v):return np.asarray(cad.point(out,a+(b-a)*u,c+(d-c)*v),float)
    worst=0.;matches={}
    for side in range(4):
        original=_rim_curve(at,side);result=_rim_curve(new,side)
        knots=np.asarray(kv if side<2 else sorted(set(ku)|{split}),float)
        ts=np.unique(np.r_[np.linspace(0,1,129),knots,(knots[1:]+knots[:-1])*.5])
        for t in (0.,1.):
            worst=max(worst,float(np.linalg.norm(original(t)-result(t))))
        if not math.isfinite(worst) or worst>limit:return worst,None
        for t in ts[1:-1]:
            _,err=_closest_parameter(original,result(t),t,knots);worst=max(worst,err)
            if not math.isfinite(err) or worst>limit:return worst,None
            _,err=_closest_parameter(result,original(t),t,knots);worst=max(worst,err)
            if not math.isfinite(err) or worst>limit:return worst,None
        for t in np.linspace(.025,.975,17):
            matches[(side,float(t))]=_closest_parameter(original,result(t),t,knots)[0]
    return worst,matches


def _check_tangent(cad,out,at,matches=None):
    h=1e-6;max_angle=0.
    a,b,c,d=cad.bounds_uv(out)
    for t0 in np.linspace(.025,.975,17):
        for side,(u,v) in enumerate(((0.,t0),(1.,t0),(t0,0.),(t0,1.))):
            t=matches[(side,float(t0))] if matches is not None else t0
            x,y=((0.,t),(1.,t),(t,0.),(t,1.))[side]
            du=at(min(1.,x+h),y)-at(max(0.,x-h),y)
            dv=at(x,min(1.,y+h))-at(x,max(0.,y-h))
            norm=np.cross(du,dv);new=np.asarray(cad.normal(out,a+(b-a)*u,c+(d-c)*v),float)
            l=np.linalg.norm(norm)*np.linalg.norm(new)
            if l<1e-25 or not math.isfinite(l):raise ValueError('Tangencia de perímetro degenerada.')
            max_angle=max(max_angle,math.degrees(math.acos(float(np.clip(abs(np.dot(norm,new))/l,0.,1.)))))
    return max_angle


def _projected_target(at,split):
    """Reparameterize each longitudinal curve by monotone chord projection.
    No movement of the source surface: invert a scalar map on each V line.
    Reject folds, non-finite projections and vanishing chords.
    """
    @lru_cache(maxsize=1024)
    def line(v):
        start=at(0.,v);axis=at(1.,v)-start;length=float(axis@axis)
        if not math.isfinite(length) or length<=1e-18:raise ValueError('Reparametrización: cuerda degenerada.')
        grid=np.unique(np.r_[np.linspace(0,1,65),split])
        vals=np.array([float((at(x,v)-start)@axis/length) for x in grid]);vals[0]=0.;vals[-1]=1.
        if not np.isfinite(vals).all() or np.min(np.diff(vals))<=1e-8:raise ValueError('Reparametrización: recorrido UV no monótono.')
        return start,axis/length,grid,vals
    def seam(v):
        start,axis,_,_=line(float(v));return float((at(split,v)-start)@axis)
    @lru_cache(maxsize=32768)
    def target(u,v):
        if u==0. or u==1.:return at(u,v)
        start,axis,grid,vals=line(float(v));j=int(np.searchsorted(vals,u));j=min(max(j,1),len(vals)-1)
        a,b=float(grid[j-1]),float(grid[j]);pa,pb=float(vals[j-1]),float(vals[j]);x=a
        for _ in range(52):
            x=(a+b)*.5;q=at(x,v);p=float((q-start)@axis)
            if abs(p-u)<=2e-15:return q
            if p<u:a=x;pa=p
            else:b=x;pb=p
        if abs(p-u)>1e-12:raise ValueError('Reparametrización: inversión insuficiente.')
        return q
    for v in np.linspace(0,1,17):line(float(v))
    target.maps=at.maps;target.crest=at.crest;target.seam_at=seam
    return target


def _seam_angle(cad,out,split):
    """Check both sides of the removed seam, including near its ends."""
    a,b,c,d=cad.bounds_uv(out);worst=0.
    for t in np.linspace(.001,.999,33):
        x=split(t) if callable(split) else split;h=min(1e-7,x*.01,(1-x)*.01)
        n=[np.asarray(cad.normal(out,a+(b-a)*u,c+(d-c)*t),float) for u in (x-h,x+h)]
        norm=np.linalg.norm(n[0])*np.linalg.norm(n[1])
        if not math.isfinite(norm) or norm<=1e-25:raise ValueError('Tangencia interior degenerada.')
        worst=max(worst,math.degrees(math.acos(float(np.clip(abs(np.dot(*n))/norm,0.,1.)))))
    return worst


def _rim_join_angles(at,split):
    """One-sided directions of both outer rims at the removed seam."""
    h=min(1e-6,split*.01,(1-split)*.01);angles=[]
    for v in (0.,1.):
        d0=(3*at(split,v)-4*at(split-h,v)+at(split-2*h,v))/(2*h)
        d1=(-3*at(split,v)+4*at(split+h,v)-at(split+2*h,v))/(2*h)
        length=np.linalg.norm(d0)*np.linalg.norm(d1)
        if not math.isfinite(length) or length<=1e-20:return None
        angles.append(math.degrees(math.acos(float(np.clip(d0@d1/length,-1.,1.)))))
    return angles


def _fit(cad,fa,fb,edge,tol,crest_limit=1.,projected=False,accept_candidate=None):
    at,split=_pair(cad,fa,fb,edge,crest_limit);last=(float('inf'),float('inf'));last_angle=None;last_seam=None
    rim_join=_rim_join_angles(at,split) if not projected else None
    if projected:at=_projected_target(at,split)
    rejected=[];best=None
    def attempts():
        if projected:
            for n in (4,8,16,32):
                k={0.:4,1.:4,**{float(x):1 for x in np.linspace(0,1,n+1)[1:-1]}}
                space=_space(k,3);yield space,space,None,'reparametrización geométrica longitudinal'
            return
        try:native=_native_spaces(cad,fa,fb,at,split)
        except Exception:native=None
        if native is not None:yield (*native,'nudos NURBS' if native[-1] is not None else 'nudos originales')
        # Bound the refinement: sub-microscopic spans can create fragile
        # curvature and ill-conditioned CAD intersections.
        for width in (.125,.03125,.0078125,.001953125,.00048828125,.0001220703125,.000030517578125,.00000762939453125):
            try:native=_native_spaces(cad,fa,fb,at,split,width)
            except Exception:native=None
            if native is not None:yield (*native,'nudos originales + refinamiento local de unión')
        for n in (4,8,16,32,64):yield (*_adaptive_spaces(split,n),'adaptativo con nudo de unión')
    for udata,vdata,denominator,method in attempts():
        if udata is None or vdata is None:continue
        ku,mu,du,u,iu=udata;kv,mv,dv,v,iv=vdata
        q=np.array([[at(x,y) for y in v] for x in u]);weights=None
        if denominator is None:p=np.einsum('ia,abc,jb->ijc',iu,q,iv,optimize=True)
        else:
            w=denominator(u,v);weights=iu@w@iv.T
            if not np.isfinite(weights).all() or np.min(weights)<=0:continue
            p=np.einsum('ia,abc,jb->ijc',iu,q*w[:,:,None],iv,optimize=True)/weights[:,:,None]
        def verification(k):
            # Uniform samples alone can miss the narrow transition around
            # the former seam. Sample each knot span, including its eighths.
            return np.unique(np.r_[k,[a+(b-a)*t for a,b in zip(k[:-1],k[1:]) for t in (.125,.25,.5,.75,.875)],np.linspace(0,1,65)])
        us=verification(ku);vs=verification(kv)
        target=np.array([[at(x,y) for y in vs] for x in us]);bu=degree_basis(ku,mu,us,du);bv=degree_basis(kv,mv,vs,dv)
        if weights is None:pred=np.einsum('ia,abc,jb->ijc',bu,p,bv,optimize=True)
        else:pred=np.einsum('ia,abc,jb->ijc',bu,p*weights[:,:,None],bv,optimize=True)/(bu@weights@bv.T)[:,:,None]
        d=np.linalg.norm(pred-target,axis=-1);err=float(d.max());rim=float(max(d[0].max(),d[-1].max(),d[:,0].max(),d[:,-1].max()));last=(err,rim)
        if math.isfinite(err) and math.isfinite(rim):
            score=max(err/tol,rim/4e-8)
            if best is None or score<best[0]:best=(score,err,rim,method)
        if not math.isfinite(err) or not math.isfinite(rim) or err>tol:continue
        if du==dv==3 and weights is None:out=cad.make_patch(fa,p,ku,mu,kv,mv)
        else:out=cad.make_relief_patch(fa,p,ku,mu,kv,mv,du,dv,weights)
        a,b,c,e=cad.bounds_uv(out)
        # Check the constructed CAD surface itself, not only the NumPy
        # spline evaluator, also inside the narrow knot intervals.
        for side,ts in enumerate((np.union1d(vs,np.linspace(0,1,129)),)*2+(np.union1d(us,np.linspace(0,1,129)),)*2):
            for t in ts:
                x,y=((0.,t),(1.,t),(t,0.),(t,1.))[side]
                rim=max(rim,float(np.linalg.norm(at(x,y)-cad.point(out,a+(b-a)*x,c+(e-c)*y))))
        last=(err,rim)
        matches=None
        if rim>4e-8:
            if projected:continue
            geometric,matches=_geometric_rim(cad,out,at,split,ku,kv)
            if matches is None:continue
            rim=geometric;last=(err,rim);method+=' + perímetro geométrico'
        if projected:
            for y in np.linspace(0,1,65):
                seam=at.seam_at(y)
                for x in (max(0.,seam-1e-4),seam,min(1.,seam+1e-4)):
                    err=max(err,float(np.linalg.norm(at(x,y)-cad.point(out,a+(b-a)*x,c+(e-c)*y))))
            if err>tol:continue
        last_angle=_check_tangent(cad,out,at,matches)
        if last_angle<=.2:
            last_seam=_seam_angle(cad,out,at.seam_at if projected else split)
            if last_seam<=.2:
                candidate=(out,err,rim,max(len(u),len(v)),last_angle,method,at.crest,last_seam,sum(m.cache_info().hits for m in at.maps))
                if accept_candidate is None:return candidate
                try:
                    accept_candidate(candidate)
                    return candidate
                except Exception as exc:
                    rejected.append(method+' [resolución %d]: '%max(len(u),len(v))+str(exc))
                    if len(rejected)>=3:break
    if rejected:raise ValueError('Ajustes locales rechazados al validar el sólido (%d):\n'%len(rejected)+'\n'.join(rejected))
    if last_seam is not None and last_seam>.2:raise ValueError('No se consigue una transición interna suave (%.6g°; objetivo 0,2°). Se conserva el original.'%last_seam)
    if last_angle is not None and last_angle>.2:raise ValueError('No se conserva la tangencia del perímetro (%.6g°; objetivo 0,2°).'%last_angle)
    detail='' if best is None else ' Mejor ajuste paramétrico probado: interior %.6g mm; perímetro %.6g mm (%s).'%(best[1],best[2],best[3])
    if rim_join is not None and max(rim_join)>.2:
        detail+=' Cambios de dirección de los bordes exteriores en la unión: %.4g° / %.4g°. Un perímetro fijo puede impedir una transición suave; considera reconstruir una región más amplia.'%tuple(rim_join)
    raise ValueError('Reconstrucción insuficiente: error muestreado %.6g mm (objetivo %.6g); perímetro %.6g mm (objetivo 4e-8). Se conserva el original.'%(last[0],tol,last[1])+detail)


def verify_organic_exterior(cad,outside,new_faces,patch,margin):
    """Check unchanged supporting geometry and sampled trim after sewing.
    Topological identity is sufficient; otherwise require unique correspondence.
    """
    lookup=_topology_index(new_faces,cad.same,getattr(cad,'topology_key',None));used=set();pending=[]
    def sign(f):return cad.orientation_sign(f)
    for f in outside:
        k=lookup(f)
        if k is None:pending.append(f);continue
        if k in used or sign(f)!=sign(new_faces[k]):raise ValueError('Correspondencia exterior ambigua.')
        used.add(k)
    def equivalent(f,g):
        if sign(f)!=sign(g):return False
        a,b,c,d=cad.bounds_uv(f);p=np.array([a,b,c,d]);q=np.array(cad.bounds_uv(g))
        if not np.allclose(p,q,rtol=1e-7,atol=1e-6):return False
        if not math.isclose(cad.area(f),cad.area(g),rel_tol=1e-6,abs_tol=1e-5):return False
        for u in np.linspace(a,b,3):
            for v in np.linspace(c,d,3):
                delta=np.linalg.norm(np.asarray(cad.point(f,u,v))-cad.point(g,u,v))
                if not math.isfinite(delta) or delta>1e-8:return False
        return cad.boundary_matches(f,g,max(4e-7,2*margin))
    for f in pending:
        hits=[k for k,g in enumerate(new_faces) if k not in used and equivalent(f,g)]
        if len(hits)!=1:raise ValueError('No se pudo confirmar la conservación de una cara exterior tras el cosido orgánico.')
        used.add(hits[0])
    rest=[g for k,g in enumerate(new_faces) if k not in used]
    if len(rest)!=1 or not (cad.same(patch,rest[0]) and sign(patch)==sign(rest[0]) or equivalent(patch,rest[0])):
        # The sewing kernel can reverse the patch to orient a closed solid;
        # its geometry must nevertheless match exactly on the same support.
        if len(rest)!=1 or not cad.boundary_matches(patch,rest[0],max(4e-7,2*margin)):
            raise ValueError('No se pudo confirmar el contorno del parche reconstruido tras cosido.')
        a,b,c,d=cad.bounds_uv(patch)
        if not np.allclose([a,b,c,d],cad.bounds_uv(rest[0]),rtol=1e-7,atol=1e-6):raise ValueError('Dominio del parche alterado durante cosido.')
        if any(np.linalg.norm(np.asarray(cad.point(patch,u,v))-cad.point(rest[0],u,v))>1e-8 for u in np.linspace(a,b,5) for v in np.linspace(c,d,5)):raise ValueError('Soporte del parche alterado durante cosido.')
    return True


def reconstruct(cad,s,names,mode='exact',tol=.001,crest_limit=1.,volume_percent=.5,rim_limit=4e-8,adaptive=False,adapt_neighbors=False):
    """Opt-in bounded retry, only for a diagnosed perimeter shortfall."""
    from freeform_tools_reconstruct_grid import GridRimError
    start=perf_counter();attempts=[rim_limit]
    try:
        out,info=_reconstruct(cad,s,names,mode,tol,crest_limit,volume_percent,rim_limit,adapt_neighbors)
    except GridRimError:
        if mode!='organic' or not adaptive or rim_limit>=2e-6:raise
        attempts.append(2e-6)
        out,info=_reconstruct(cad,s,names,mode,tol,crest_limit,volume_percent,2e-6,adapt_neighbors)
    info['rim_attempts']=attempts;info['times']['total']=perf_counter()-start
    return out,info


def _reconstruct(cad,s,names,mode='exact',tol=.001,crest_limit=1.,volume_percent=.5,rim_limit=4e-8,adapt_neighbors=False):
    start=perf_counter();cad.basic(s);err=cad.bop_error(s)
    if err:raise ValueError('El sólido original no supera BOP. '+err)
    source_time=perf_counter()-start;stage=perf_counter()
    fs,ids,edges,internal=selected(cad,s,names)
    selection_time=perf_counter()-stage;stage=perf_counter()
    if mode not in ('exact','fit','organic'):raise ValueError('Modo desconocido.')
    if not math.isfinite(tol) or not 1e-6<=tol<=.1:raise ValueError('Tolerancia de reconstrucción entre 0,000001 y 0,1 mm.')
    if not math.isfinite(crest_limit) or not 1<=crest_limit<=5:raise ValueError('Umbral de crestas leves entre 1 y 5 grados.')
    organic=mode=='organic'
    if organic:
        if not math.isfinite(volume_percent) or not .01<=volume_percent<=5.:raise ValueError('Variación de volumen orgánica: entre 0,01 y 5 %.')
        if not math.isfinite(rim_limit) or not 4e-8<=rim_limit<=2e-6:raise ValueError('Margen CAD orgánico entre 4e-8 y 2e-6 mm.')
    else:rim_limit=4e-8
    outside=[f for i,f in enumerate(fs) if i not in ids];err=rim=crest=seam=0.;n=hits=0;max_angle=0.;method='dominio común';volume_check=None
    def exact_merge():
        stage=perf_counter()
        out=cad.unify(s,[e for j,e in enumerate(edges) if j not in internal])
        build_time=perf_counter()-stage;stage=perf_counter()
        cad.basic(out);new=cad.faces(out)
        if len(new)!=len(fs)-len(ids)+1:raise ValueError('No se pudo unificar toda la selección en una sola cara sin afectar otras regiones.')
        lookup=_topology_index(new,cad.same,getattr(cad,'topology_key',None))
        if any(lookup(f) is None for f in outside):raise ValueError('La unificación modificaría caras no seleccionadas; se conserva el original.')
        cad.check_bounds(s,out);cad.equivalent(s,out)
        geometry_time=perf_counter()-stage;stage=perf_counter()
        e=cad.bop_error(out)
        if e:raise ValueError('La reconstrucción no supera BOP. Se conserva el original.\n'+e)
        bop_time=perf_counter()-stage
        return out,new,build_time,geometry_time,bop_time
    if mode=='exact':
        out,new,build_time,geometry_time,bop_time=exact_merge()
    else:
        if not internal:raise ValueError('Reconstrucción B-spline: selecciona caras con lados comunes completos.')
        failures=[];build_time=geometry_time=bop_time=0.
        expected=len(fs)-len(ids)+1
        source_volume=cad.volume(s);volume_limit=abs(source_volume)*volume_percent/100 if organic else max(1e-6,sum(cad.area(fs[i]) for i in ids)*tol)
        if not math.isfinite(source_volume) or source_volume<=1e-9:raise ValueError('Volumen original no válido.')
        source_tolerance=cad.max_tolerance(s) if organic and hasattr(cad,'max_tolerance') else None
        if organic and (source_tolerance is None or not math.isfinite(source_tolerance)):raise ValueError('No se pudo verificar la tolerancia topológica original.')
        accepted=[];adapted_ids=[];adaptation=None;adaptation_note=None
        def validate_candidate(candidate):
            nonlocal geometry_time,bop_time,volume_check,adaptation
            extra=candidate[9] if len(candidate)>9 else None
            retained=[f for i,f in enumerate(fs) if i not in ids and (extra is None or i not in adapted_ids)]
            patches=extra['patches'] if extra is not None else []
            replacement=retained+patches+[candidate[0]]
            stage=perf_counter()
            try:
                if organic and candidate[2]>4e-8:
                    result=cad.sew_organic(replacement,rim_limit)
                else:result=cad.sew(replacement)
                cad.basic(result);new_faces=cad.faces(result)
                if len(new_faces)!=expected:raise ValueError('No se pudo unificar toda la selección en una sola cara sin afectar otras regiones.')
                if organic:
                    verify_organic_exterior(cad,retained+patches,new_faces,candidate[0],rim_limit)
                    result_tolerance=cad.max_tolerance(result)
                    if not math.isfinite(result_tolerance) or result_tolerance>max(source_tolerance,2*rim_limit,1e-7)+1e-12:
                        raise ValueError('La tolerancia topológica resultante excede el presupuesto CAD (%.6g mm).'%result_tolerance)
                volume=cad.volume(result);delta=abs(source_volume-volume)
                if not all(math.isfinite(x) for x in (source_volume,volume)):
                    raise ValueError('Volumen no finito.')
                volume_check=dict(method='núcleo CAD',delta=delta,limit=volume_limit,uncertainty=0.)
                if delta>volume_limit:
                    reason='Variación de volumen excesiva: original %.12g; resultado %.12g; diferencia %.9g mm³ (límite %.9g mm³).'%(source_volume,volume,delta,volume_limit)
                    # Only rescue an almost exact fit; never waive a true change.
                    if extra is not None or (not organic and candidate[1]>min(tol*.01,1e-6)) or not hasattr(cad,'orientation_sign'):raise ValueError(reason)
                    try:
                        from freeform_tools_reconstruct_volume import local_volume_delta
                        checked,uncertainty=local_volume_delta(cad,[fs[i] for i in ids],outside,new_faces,candidate[0],volume_limit)
                    except Exception as exc:raise ValueError(reason+' Integración local: '+str(exc)) from exc
                    volume_check=dict(method='integración local por nudos',delta=checked,limit=volume_limit,uncertainty=uncertainty,raw_delta=delta)
            finally:geometry_time+=perf_counter()-stage
            stage=perf_counter()
            try:
                e=cad.bop_error(result)
                if e:raise ValueError('La reconstrucción no supera BOP. Se conserva el original.\n'+e)
            finally:bop_time+=perf_counter()-stage
            accepted[:]=[(result,new_faces)]
            adaptation=None if extra is None else dict(details=extra['details'],join=extra['join'])
        if len(ids)>2 or organic:
            from freeform_tools_reconstruct_grid import fit_grid,GridMappingError,IncompleteGridError
            stage=perf_counter()
            if organic and adapt_neighbors:
                try:
                    from freeform_tools_reconstruct_neighbors import neighbor_layout
                    layout,mask,adapted_ids,group,inner=neighbor_layout(cad,s,fs,ids,edges,internal,tol,crest_limit,rim_limit)
                    face,err,rim,n,max_angle,method,crest,seam,hits=fit_grid(cad,[fs[i] for i in group],[edges[j] for j in inner],tol,crest_limit,validate_candidate,organic=True,rim_limit=rim_limit,layout=layout,trim_cells=mask,adapt_group=group)
                    out,new=accepted[0];build_time=max(0.,perf_counter()-stage-geometry_time-bop_time)
                except ValueError as exc:
                    adaptation_note=str(exc);adapted_ids=[];accepted.clear()
            if adaptation is None:
                try:
                    face,err,rim,n,max_angle,method,crest,seam,hits=fit_grid(cad,[fs[i] for i in ids],[edges[j] for j in internal],tol,crest_limit,validate_candidate,organic=True,rim_limit=rim_limit) if organic else fit_grid(cad,[fs[i] for i in ids],[edges[j] for j in internal],tol,crest_limit,validate_candidate)
                    out,new=accepted[0];build_time=max(0.,perf_counter()-stage-geometry_time-bop_time)
                except IncompleteGridError:
                    if not organic:raise
                    from freeform_tools_reconstruct_irregular import complete_region
                    layout,mask=complete_region(cad,fs,ids,edges,internal,tol,crest_limit,rim_limit)
                    face,err,rim,n,max_angle,method,crest,seam,hits=fit_grid(cad,[fs[i] for i in ids],[edges[j] for j in internal],tol,crest_limit,validate_candidate,organic=True,rim_limit=rim_limit,layout=layout,trim_cells=mask)
                    out,new=accepted[0];build_time=max(0.,perf_counter()-stage-geometry_time-bop_time)
                except GridMappingError as exc:
                    # A full periodic band cannot be laid out on the open grid.
                    # Same-domain merge is allowed only with all exact checks.
                    grid_time=perf_counter()-stage
                    try:out,new,build_time,geometry_time,bop_time=exact_merge()
                    except Exception as exact_exc:
                        raise ValueError(str(exc)+' La unificación exacta alternativa tampoco es válida: '+str(exact_exc)+' Se conserva el original.') from exact_exc
                    mode='exact';method='dominio común (alternativa exacta para parametrización UV incompatible o periódica)';build_time+=grid_time
        else:
            for projected in (False,True):
                stage=perf_counter();validation_before=geometry_time+bop_time
                try:
                    face,err,rim,n,max_angle,method,crest,seam,hits=_fit(cad,fs[ids[0]],fs[ids[1]],[edges[j] for j in internal],tol,crest_limit,projected,accept_candidate=validate_candidate)
                    out,new=accepted[0];break
                except Exception as exc:
                    if str(exc).startswith(('Cresta interna','No se pudo medir','Reconstrucción: dos parches','Los parches no comparten')):raise
                    failures.append(('Reparametrización longitudinal' if projected else 'Ajuste original')+': '+str(exc))
                finally:build_time+=max(0.,perf_counter()-stage-(geometry_time+bop_time-validation_before))
            else:raise ValueError('\n'.join(failures)+'\nSe conserva el original.')
    control_poles=None
    if mode=='exact' and not organic:adaptation=adaptation_note=None
    if organic and mode!='exact':
        try:
            data=cad.native_relief_data(face,cad.bounds_uv(face));control_poles=tuple(sum(a[1])-a[2]-1 for a in data[:2])
        except Exception:pass
    return out,dict(adaptation=adaptation,adaptation_note=adaptation_note,control_poles=control_poles,before=len(fs),after=len(new),selected=len(ids),error=err,rim=rim,samples=n,perimeter_angle=max_angle,mode=mode,method=method,volume_before=cad.volume(s),volume_after=cad.volume(out),crease_before=crest,crease_after=seam,sample_hits=hits,volume_check=volume_check,organic=organic,rim_limit=rim_limit,volume_percent=volume_percent if organic else None,topological_tolerance=cad.max_tolerance(out) if organic else None,times=dict(source=source_time,selection=selection_time,build=build_time,geometry=geometry_time,bop=bop_time,total=perf_counter()-start))
