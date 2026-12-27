"""Local relief on a rectangular CAD patch, stationary rim and smooth falloff."""
import math
import numpy as np
from freeform_tools_curved_local_core import direction,patch_data,validated
from freeform_tools_general_edit_core import basis
from functools import lru_cache

def profile(t,scale):
    x=np.clip(np.minimum(t,1-t)/((1-scale)/2),0.,1.)
    return x*x*(3-2*x)

def target_point(cad,f,bounds,u,v,distance,scale,normal):
    a,b,c,d=bounds
    return np.asarray(cad.point(f,a+(b-a)*u,c+(d-c)*v),float)+distance*float(profile(u,scale)*profile(v,scale))*normal

def check_rim(cad,f,g,bounds):
    a,b,c,d=bounds; e,h,i,j=cad.bounds_uv(g);worst=ang=0.
    for t in np.linspace(0,1,129):
        for u,v in ((0,t),(1,t),(t,0),(t,1)):
            x,y=a+(b-a)*u,c+(d-c)*v;z,w=e+(h-e)*u,i+(j-i)*v
            p=np.asarray(cad.point(f,x,y));q=np.asarray(cad.point(g,z,w))
            if not np.isfinite(p).all() or not np.isfinite(q).all():raise ValueError('Coordenadas no válidas en el borde del relieve.')
            worst=max(worst,float(np.linalg.norm(p-q)))
            n=np.asarray(cad.normal(f,x,y));k=np.asarray(cad.normal(g,z,w));den=np.linalg.norm(n)*np.linalg.norm(k)
            if not math.isfinite(den) or den<1e-14:raise ValueError('Normal degenerada en el borde del relieve.')
            ang=max(ang,math.degrees(math.acos(np.clip(float(n@k)/den,-1,1))))
    return worst,ang

@lru_cache(maxsize=32)
def spline_data(n,scale):
    # C1 knots at both plateau boundaries make the cubic transition exact.
    m=(1-scale)/2; interior=[x for x in np.linspace(0,1,n+1)[1:-1] if min(abs(x-m),abs(x-(1-m)))>.4/n]
    k=sorted([0.,1.,m,1-m]+interior);mult=[4 if x in (0.,1.) else 2 if x in (m,1-m) else 1 for x in k]
    expanded=np.repeat(k,mult);t=np.array([expanded[i+1:i+4].mean() for i in range(len(expanded)-4)])
    t[0]=0.;t[-1]=1.
    return k,mult,t,np.linalg.inv(basis(k,mult,t))


def degree_basis(knots,mults,t,degree):
    k=np.repeat(knots,mults);t=np.asarray(t,float);x=t[:,None]
    b=((x>=k[:-1])&(x<k[1:])).astype(float)
    for p in range(1,degree+1):
        n=len(k)-p-1;l=k[p:p+n]-k[:n];r=k[p+1:p+1+n]-k[1:1+n]
        b=np.divide(x-k[:n],l,out=np.zeros((len(t),n)),where=l>0)*b[:,:n]+np.divide(k[p+1:p+1+n]-x,r,out=np.zeros((len(t),n)),where=r>0)*b[:,1:n+1]
    b[t==k[-1]]=0;b[t==k[-1],-1]=1
    return b


def native_spline_data(knots,mults,degree,lo,hi,scale,rational=False):
    """Spline space containing S + cubic profile, or its homogeneous numerator."""
    if not 1<=degree<=12 or hi<=lo:return None
    p=degree+3 if rational else max(3,degree)
    entries={0.:p+1,1.:p+1}
    for k,m in zip(knots,mults):
        x=(float(k)-lo)/(hi-lo)
        if 1e-12<x<1-1e-12:entries[x]=max(entries.get(x,0),int(m)+p-degree)
    for x in ((1-scale)/2,(1+scale)/2):
        near=next((k for k in entries if abs(k-x)<1e-14),x)
        entries[near]=max(entries.get(near,0),p-1)
    k=sorted(entries);mult=[entries[x] for x in k];n=sum(mult)-p-1
    if any(m>p for m in mult[1:-1]) or n>240:return None
    expanded=np.repeat(k,mult);t=np.array([expanded[i+1:i+p+1].mean() for i in range(n)])
    t[0]=0.;t[-1]=1.
    matrix=degree_basis(k,mult,t,p)
    if not np.isfinite(matrix).all() or np.linalg.cond(matrix)>1e8:return None
    return k,mult,t,np.linalg.inv(matrix),p


def native_spaces(cad,f,bounds,scale):
    getter=getattr(cad,'native_relief_data',None)
    if getter is None:return None
    data=getter(f,bounds)
    if data is None:return None
    ud,vd,weights=data;rational=weights is not None
    u=native_spline_data(*ud,*bounds[:2],scale,rational)
    v=native_spline_data(*vd,*bounds[2:],scale,rational)
    if u is None or v is None or len(u[2])*len(v[2])>50000:
        raise ValueError('Espacio nativo fuera del presupuesto o mal condicionado (grados U/V %d/%d; racional %s; nudos %d/%d).'%(ud[2],vd[2],rational,len(ud[0]),len(vd[0])))
    def denominator(x,y):
        if not rational:return np.ones((len(x),len(y)))
        a,b,c,d=bounds
        ku=(np.asarray(ud[0])-a)/(b-a);kv=(np.asarray(vd[0])-c)/(d-c)
        # BRep UV bounds can differ from clamped support bounds by roundoff.
        for k in (ku,kv):
            if abs(k[0])<1e-12:k[0]=0.
            if abs(k[-1]-1)<1e-12:k[-1]=1.
        bu=degree_basis(ku,ud[1],x,ud[2]);bv=degree_basis(kv,vd[1],y,vd[2])
        return bu@weights@bv.T
    return u,v,denominator,rational


def smooth_extrude(cad,source,index,distance,scale=.5):
    if not math.isfinite(distance) or not 1e-5<=abs(distance)<=1e8:raise ValueError('Distancia no nula y finita.')
    if not math.isfinite(scale) or not .1<=scale<=.8:raise ValueError('Escala de meseta entre 10 y 80 %.')
    validated(cad,source);fs=cad.faces(source);f=fs[index];bounds=patch_data(cad,f);normal=direction(cad,f)
    if len(fs)+8>500:raise ValueError('Relieve: máximo 500 caras.')
    a,b,c,d=bounds;tol=min(.005,max(1e-6,math.sqrt(cad.area(f))*1e-4));rim_tol=4e-8
    last=None;nu=nv=8;m=(1-scale)/2
    native_status='Superficie de soporte sin espacio nativo disponible.'
    try:
        native=native_spaces(cad,f,bounds,scale)
        if native is not None:native_status='Espacio nativo probado (grados U/V %d/%d; racional %s).'%(native[0][4],native[1][4],native[3])
    except Exception as exc:
        native=None;native_status=str(exc)
    rim=angle=None
    for _ in range(10):
        if max(nu,nv)>128:break
        using_native=native is not None
        if using_native:
            (ku,mu,u,iu,du),(kv,mv,v,iv,dv),denominator,rational=native;native=None
        else:
            ku,mu,u,iu=spline_data(nu,scale);kv,mv,v,iv=spline_data(nv,scale);du=dv=3;rational=False
        q=np.array([[cad.point(f,a+(b-a)*x,c+(d-c)*y) for y in v] for x in u],float)
        displacement=distance*profile(u,scale)[:,None,None]*profile(v,scale)[None,:,None]*normal
        weights=None
        if rational:
            w=denominator(u,v)
            if not np.isfinite(w).all() or np.min(w)<=0:
                native_status+=' Denominador no positivo o no finito.';continue
            weights=iu@w@iv.T
            if not np.isfinite(weights).all() or np.min(weights)<=0:
                native_status+=' Pesos reconstruidos no positivos o no finitos.';continue
            p=np.einsum('ia,abc,jb->ijc',iu,(q+displacement)*w[:,:,None],iv,optimize=True)/weights[:,:,None]
        else:
            p=np.einsum('ia,abc,jb->ijc',iu,q,iv,optimize=True)
            p+=distance*(iu@profile(u,scale))[:,None,None]*(iv@profile(v,scale))[None,:,None]*normal
        pu=np.unique(np.r_[ku,[(x+y)/2 for x,y in zip(ku[:-1],ku[1:])]])
        pv=np.unique(np.r_[kv,[(x+y)/2 for x,y in zip(kv[:-1],kv[1:])]])
        bu=degree_basis(ku,mu,pu,du);bv=degree_basis(kv,mv,pv,dv)
        reference=np.array([[cad.point(f,a+(b-a)*x,c+(d-c)*y) for y in pv] for x in pu],float)
        reference+=distance*profile(pu,scale)[:,None,None]*profile(pv,scale)[None,:,None]*normal
        if rational:
            pred=np.einsum('ia,abc,jb->ijc',bu,p*weights[:,:,None],bv,optimize=True)/(bu@weights@bv.T)[:,:,None]
        else:pred=np.einsum('ia,abc,jb->ijc',bu,p,bv,optimize=True)
        residual=np.linalg.norm(pred-reference,axis=-1)
        err=float(residual.max())
        if not math.isfinite(err):raise ValueError('Ajuste de relieve no finito.')
        ru=float(residual[:,[0,-1]].max());rv=float(residual[[0,-1],:].max());last=(err,ru,rv)
        if err<=tol and max(ru,rv)<=rim_tol:
            g=cad.make_relief_patch(f,p,ku,mu,kv,mv,du,dv,weights) if using_native else cad.make_patch(f,p,ku,mu,kv,mv);rim,angle=check_rim(cad,f,g,bounds)
            if rim<=rim_tol and angle<=.5:
                x,y,z,w=cad.bounds_uv(g);us=[x,x+(y-x)*m,y-(y-x)*m,y];vs=[z,z+(w-z)*m,w-(w-z)*m,w]
                parts=[cad.full_patch(g,(us[i],us[i+1],vs[j],vs[j+1])) for i in range(3) for j in range(3)]
                r=cad.sew(fs[:index]+parts+fs[index+1:]);validated(cad,r)
                if len(cad.faces(r))!=len(fs)+8:raise ValueError('El cosido no conserva las nueve regiones del relieve.')
                change=cad.volume(r)-cad.volume(source)
                if not math.isfinite(change):raise ValueError('El cambio de volumen no es finito.')
                if change*distance<=0:
                    if not hasattr(cad,'confirm_relief_direction'):raise ValueError('El cambio de volumen no corresponde al sentido solicitado.')
                    cad.confirm_relief_direction(source,r,f,g,bounds,distance)
                return r,{'error':err,'rim':rim,'angle':angle,'samples':(len(u),len(v)),'volume_change':change,'native_knots':using_native,'degree':(du,dv),'rational':rational}
        if using_native:
            native_status+=' Error nativo %.6g mm; borde U/V %.6g / %.6g mm.'%last
            continue
        grow_u=ru>rim_tol;grow_v=rv>rim_tol
        if err>tol or not (grow_u or grow_v):grow_u=grow_v=True
        if grow_u:nu*=2
        if grow_v:nv*=2
    raise ValueError('Relieve suave: ajuste insuficiente. Interior %.6g mm (objetivo %.6g); borde U/V %.6g / %.6g mm (objetivo %.6g).%s Reduce la distancia o usa una cara menor. Se conserva el original.'%(*((last[0],tol,last[1],last[2],rim_tol) if last else (float('nan'),tol,float('nan'),float('nan'),rim_tol)), '' if rim is None else ' Borde verificado %.6g mm; ángulo %.6g° (objetivo 0.5°).'%(rim,angle))+'\n'+native_status)
