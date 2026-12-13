"""Conservative single-face B-spline simplification. No mesh, no face merging.
Independent sampled position, rim and normal checks against the ORIGINAL face.
"""
import math
from time import perf_counter
import numpy as np
from freeform_tools_uv_boundary import rectangular_boundary
from freeform_tools_reconstruct_core import verify_organic_exterior
from freeform_tools_smooth_local_core import degree_basis


def count(data):
    return tuple(sum(m)-p-1 for k,m,p in data[:2])


def samples(original, candidate, lo, hi):
    k=np.unique(np.r_[lo,hi,original,candidate]);k=k[(k>=lo)&(k<=hi)]
    return np.unique(np.r_[k,np.linspace(lo,hi,41),[a+(b-a)*t for a,b in zip(k[:-1],k[1:]) for t in (.125,.375,.625,.875)]])


def measure(cad,f,g,old,new,bounds):
    a,b,c,d=bounds
    if not np.allclose(cad.bounds_uv(g),bounds,rtol=0,atol=1e-10*max(1.,b-a,d-c)):raise ValueError('Dominio UV modificado.')
    u=samples(old[0][0],new[0][0],a,b);v=samples(old[1][0],new[1][0],c,d)
    if len(u)*len(v)>180000:raise ValueError('Presupuesto de muestreo superado; simplifica una región menor.')
    error=rim=ang=0.
    for i,x in enumerate(u):
        for j,y in enumerate(v):
            e=float(np.linalg.norm(np.asarray(cad.point(f,x,y))-cad.point(g,x,y)))
            if not math.isfinite(e):raise ValueError('Desviación no finita.')
            error=max(error,e)
            if i in (0,len(u)-1) or j in (0,len(v)-1):rim=max(rim,e)
    for x,y in [(x,y) for x in u for y in (c,d)]+[(x,y) for x in (a,b) for y in v]:
        n=np.asarray(cad.normal(f,x,y),float);m=np.asarray(cad.normal(g,x,y),float);den=np.linalg.norm(n)*np.linalg.norm(m)
        if not math.isfinite(den) or den<1e-25:raise ValueError('Normal degenerada en el perímetro.')
        ang=max(ang,math.degrees(math.acos(float(np.clip(n@m/den,-1,1)))))
    return error,rim,ang,len(u)*len(v)


def compact_candidates(cad,f,bounds,old):
    """Low-degree polynomial candidates, independently fitted U/V; not a certified bound."""
    a,b,c,d=bounds;nu,nv=count(old)
    # Preserve parameterization; choose anisotropic sizes, not necessarily square.
    pairs=[]
    for n in (4,6,9,13,19,27,40):
        for u,v in ((min(n,nu),min(n,nv)),(min(n,nu),min(2*n,nv)),(min(2*n,nu),min(n,nv))):
            if min(u,v)>=4 and u*v<nu*nv and (u,v) not in pairs:pairs.append((u,v))
    pairs=sorted(pairs,key=lambda p:p[0]*p[1])[:16]
    from functools import lru_cache
    @lru_cache(maxsize=60000)
    def at(x,y):return np.asarray(cad.point(f,a+(b-a)*x,c+(d-c)*y),float)
    def space(n):
        k=np.linspace(0,1,n-2);m=[4]+[1]*(len(k)-2)+[4];expanded=np.repeat(k,m)
        t=np.array([expanded[i+1:i+4].mean() for i in range(n)]);t[0]=0.;t[-1]=1.
        B=degree_basis(k,m,t,3);return k,m,t,np.linalg.inv(B)
    for nu,nv in pairs:
        ku,mu,u,iu=space(nu);kv,mv,v,iv=space(nv)
        q=np.array([[at(x,y) for y in v] for x in u]);p=np.einsum('ia,abc,jb->ijc',iu,q,iv,optimize=True)
        # Fit interior overdetermined, with outer two control rows fixed.
        if nu>4 and nv>4:
            from freeform_tools_reconstruct_grid import fit_interior
            p=fit_interior(at,p,ku,mu,kv,mv,3,3,u,v)
        # Fast reject before expensive kernel evaluation.
        t=np.linspace(0,1,25);A=degree_basis(ku,mu,t,3);B=degree_basis(kv,mv,t,3)
        pred=np.einsum('ia,abc,jb->ijc',A,p,B,optimize=True);ref=np.array([[at(x,y) for y in t] for x in t]);e=np.linalg.norm(pred-ref,axis=-1)
        yield (p,list(a+(b-a)*ku),mu,list(c+(d-c)*kv),mv,float(e.max()),float(max(e[0].max(),e[-1].max(),e[:,0].max(),e[:,-1].max())))


def face_candidates(cad,f,tol,rim_limit):
    """Prepare independently checked candidates without sewing or BOP."""
    if not rectangular_boundary(cad,f):raise ValueError('Requiere cara rectangular UV sin polos ni agujeros.')
    bounds=cad.bounds_uv(f);old=cad.native_relief_data(f,bounds)
    if old is None:raise ValueError('Requiere soporte B-spline no periódico.')
    old_count=count(old);old_n=math.prod(old_count)
    if old_n<=4:raise ValueError('La superficie ya tiene la mínima retícula de control.')
    candidates=[];failures=[]
    def candidate(g,method):
        new=cad.native_relief_data(g,cad.bounds_uv(g));n=count(new)
        if math.prod(n)>=old_n:return
        error,rim,angle,ns=measure(cad,f,g,old,new,bounds)
        if error>tol or rim>rim_limit or angle>1.:raise ValueError('%s: interior %.6g mm, perímetro %.6g mm, tangencia %.6g°.'%(method,error,rim,angle))
        candidates.append((math.prod(n),g,dict(before=old_count,after=n,degree_before=tuple(x[2] for x in old[:2]),degree_after=tuple(x[2] for x in new[:2]),knots_before=tuple(len(x[0]) for x in old[:2]),knots_after=tuple(len(x[0]) for x in new[:2]),error=error,rim=rim,angle=angle,samples=ns,method=method)))
    # Native knot removal: retain rational weights and use a conservative per-step budget.
    for fraction in (.25,.025):
        try:
            g=cad.remove_redundant_knots(f,bounds,min(tol,rim_limit)*fraction)
            if g is not None:candidate(g,'Eliminación nativa de nudos')
        except Exception as exc:failures.append(str(exc))
        if candidates:break
    # Try a compact polynomial fit only when it can beat the current result.
    if old_n>=25 and (not candidates or candidates[0][0]>max(36,old_n*.25)):
        try:
            for p,ku,mu,kv,mv,e,r in compact_candidates(cad,f,bounds,old):
                if e>tol or r>rim_limit or (candidates and p.shape[0]*p.shape[1]>=min(x[0] for x in candidates)):continue
                try:
                    candidate(cad.make_relief_patch(f,p,ku,mu,kv,mv,3,3,None),'Ajuste cúbico compacto')
                    if candidates and candidates[-1][2]['method']=='Ajuste cúbico compacto':break
                except Exception as exc:failures.append(str(exc))
        except Exception as exc:failures.append('Ajuste compacto: '+str(exc))
    return sorted(candidates,key=lambda x:x[0]),failures


def simplify(cad,s,names,tol=.02,volume_percent=.5,rim_limit=1e-6):
    start=perf_counter()
    if not (math.isfinite(tol) and 1e-6<=tol<=.1 and math.isfinite(volume_percent) and .01<=volume_percent<=5 and math.isfinite(rim_limit) and 4e-8<=rim_limit<=2e-6):raise ValueError('Tolerancias fuera de rango.')
    fs=cad.faces(s)
    if len(names)!=1 or not names[0].startswith('Face') or not names[0][4:].isdigit() or not 1<=int(names[0][4:])<=len(fs):raise ValueError('Simplificación: selecciona una sola cara B-spline.')
    i=int(names[0][4:])-1;f=fs[i];outside=fs[:i]+fs[i+1:]
    if not rectangular_boundary(cad,f):raise ValueError('Simplificación inicial: requiere una cara rectangular UV, sin polos ni agujeros.')
    bounds=cad.bounds_uv(f);old=cad.native_relief_data(f,bounds)
    if old is None:raise ValueError('Simplificación: requiere soporte B-spline no periódico.')
    old_count=count(old);old_n=math.prod(old_count)
    if old_n<=4:raise ValueError('La superficie ya tiene la mínima retícula de control.')
    cad.basic(s);err=cad.bop_error(s)
    if err:raise ValueError('El sólido original no supera BOP. '+err)
    source_tol=cad.max_tolerance(s);vol=cad.volume(s)
    if not math.isfinite(source_tol) or not math.isfinite(vol) or vol<=0:raise ValueError('Sólido original no válido.')
    limit=vol*volume_percent/100;failures=[];candidates=[]
    candidates,failures=face_candidates(cad,f,tol,rim_limit)
    for _,g,info in sorted(candidates,key=lambda x:x[0]):
        try:
            # Native sewing with explicit margin, preserving every outside face.
            out=cad.sew_organic(outside+[g],rim_limit);cad.basic(out);new=cad.faces(out)
            if len(new)!=len(fs):raise ValueError('El cosido alteró el número de caras.')
            verify_organic_exterior(cad,outside,new,g,rim_limit)
            if not cad.boundary_matches(f,g,max(1e-7,rim_limit)):raise ValueError('El contorno 3D no coincide con el original.')
            t=cad.max_tolerance(out)
            if not math.isfinite(t) or t>max(source_tol,2*rim_limit,1e-7)+1e-12:raise ValueError('Tolerancia topológica excesiva.')
            delta=abs(cad.volume(out)-vol)
            if not math.isfinite(delta) or delta>limit:raise ValueError('Variación de volumen excesiva.')
            err=cad.bop_error(out)
            if err:raise ValueError('La simplificación no supera BOP. '+err)
            info.update(faces=len(fs),volume_percent=100*delta/vol,seconds=perf_counter()-start)
            return out,info
        except Exception as exc:failures.append(str(exc))
    raise ValueError('No se encontró una simplificación que reduzca los polos y conserve el sólido dentro de las tolerancias. Se conserva el original.\n'+'\n'.join(failures[-4:]))


def simplify_many(cad,s,names,tol=.02,volume_percent=.5,rim_limit=1e-6):
    """Batch candidate generation; atomic sewing and global validation.

    Unsupported or locally unsimplifiable faces remain unchanged. No result
    is returned if the combined candidate fails global checks.
    """
    start=perf_counter()
    if not (math.isfinite(tol) and 1e-6<=tol<=.1 and math.isfinite(volume_percent) and .01<=volume_percent<=5 and math.isfinite(rim_limit) and 4e-8<=rim_limit<=2e-6):raise ValueError('Tolerancias fuera de rango.')
    fs=cad.faces(s);names=tuple(names)
    if not 2<=len(names)<=12 or len(set(names))!=len(names) or any(not n.startswith('Face') or not n[4:].isdigit() or not 1<=int(n[4:])<=len(fs) for n in names):raise ValueError('Simplificación múltiple: selecciona de 2 a 12 caras distintas.')
    ids=[int(n[4:])-1 for n in names]
    cad.basic(s);err=cad.bop_error(s)
    if err:raise ValueError('El sólido original no supera BOP. '+err)
    source_tol=cad.max_tolerance(s);vol=cad.volume(s)
    if not math.isfinite(source_tol) or not math.isfinite(vol) or vol<=0:raise ValueError('Sólido original no válido.')
    changed={};skipped={};details={}
    for i in ids:
        f=fs[i];name='Face%d'%(i+1)
        try:
            candidates,failures=face_candidates(cad,f,tol,rim_limit)
            if not candidates:raise ValueError('Sin reducción compatible. '+'; '.join(failures[-2:]))
            for _,g,info in candidates:
                if cad.boundary_matches(f,g,max(1e-7,rim_limit)):
                    changed[i]=g;details[name]=info;break
            else:raise ValueError('No coincide el contorno 3D.')
        except Exception as exc:skipped[name]=str(exc)
    if not changed:raise ValueError('Ninguna cara admite simplificación. Se conserva el original.\n'+'\n'.join(k+': '+v for k,v in skipped.items()))
    expected=[changed.get(i,f) for i,f in enumerate(fs)]
    out=cad.sew_organic(expected,rim_limit);cad.basic(out);new=cad.faces(out)
    if len(new)!=len(fs):raise ValueError('El cosido múltiple alteró el número de caras. Se conserva el original.')
    # Confirm each replacement on its own support without the ordinary area
    # integral (which can vary numerically after sewing complex NURBS).
    # Leave one patch for the established exterior correspondence verifier.
    remaining=list(new);last=next(reversed(changed))
    for i,g in changed.items():
        if i==last:continue
        a,b,c,d=cad.bounds_uv(g);hits=[]
        for k,h in enumerate(remaining):
            if not np.allclose([a,b,c,d],cad.bounds_uv(h),rtol=1e-7,atol=1e-6):continue
            if any(not np.isfinite(e) or e>1e-8 for e in (np.linalg.norm(np.asarray(cad.point(g,u,v))-cad.point(h,u,v)) for u in np.linspace(a,b,5) for v in np.linspace(c,d,5))):continue
            if cad.boundary_matches(g,h,max(4e-7,2*rim_limit)):hits.append(k)
        if len(hits)!=1:raise ValueError('Correspondencia ambigua o alterada de Face%d tras cosido múltiple.'%(i+1))
        remaining.pop(hits[0])
    verify_organic_exterior(cad,[f for i,f in enumerate(fs) if i not in changed],remaining,expected[last],rim_limit)
    t=cad.max_tolerance(out)
    if not math.isfinite(t) or t>max(source_tol,2*rim_limit,1e-7)+1e-12:raise ValueError('Tolerancia topológica excesiva.')
    delta=abs(cad.volume(out)-vol)
    if not math.isfinite(delta) or delta>vol*volume_percent/100:raise ValueError('Variación de volumen múltiple excesiva. Se conserva el original.')
    err=cad.bop_error(out)
    if err:raise ValueError('La simplificación múltiple no supera BOP. Se conserva el original. '+err)
    before=sum(math.prod(d['before']) for d in details.values());after=sum(math.prod(d['after']) for d in details.values())
    return out,dict(batch=True,faces=len(fs),requested=len(ids),changed=len(changed),skipped=skipped,details=details,before_total=before,after_total=after,error=max(d['error'] for d in details.values()),rim=max(d['rim'] for d in details.values()),angle=max(d['angle'] for d in details.values()),volume_percent=100*delta/vol,seconds=perf_counter()-start)
