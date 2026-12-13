"""Independent local volume check for nearly exact rectangular reconstructions.
Flux of (x-origin)/3 through oriented surfaces, integrated on knot spans.
Only used after matching every unchanged face of the actual sewn result.
Numerical convergence checks, not a certified interval bound.
"""
import math
import numpy as np


def _sign(cad,f):
    s=cad.orientation_sign(f)
    if s not in (-1,1):raise ValueError('Orientación de cara no admitida.')
    return s


def _corners(cad,f):
    a,b,c,d=cad.bounds_uv(f)
    return np.array([cad.point(f,u,v) for u,v in ((a,c),(a,d),(b,c),(b,d),((a+b)/2,(c+d)/2))],float)


def _same_rectangle(cad,a,b):
    """Sewing can replace a face's topology without changing its support/trim."""
    if _sign(cad,a)!=_sign(cad,b):return False
    p=np.asarray(cad.bounds_uv(a),float);q=np.asarray(cad.bounds_uv(b),float)
    if not np.allclose(p,q,rtol=1e-12,atol=1e-12):return False
    if np.max(np.linalg.norm(_corners(cad,a)-_corners(cad,b),axis=-1))>1e-9:return False
    if not cad.rectangular(a) or not cad.rectangular(b):return False
    # Include original knot spans, not just a uniform coarse grid.
    axes=[]
    for i in (0,1):
        lo,hi=p[2*i:2*i+2];t=list(np.linspace(lo,hi,9))
        for f in (a,b):
            try:data=cad.native_relief_data(f,cad.bounds_uv(f))
            except Exception:data=None
            if data is not None:t.extend(data[i][0])
        t=sorted(set(float(x) for x in t if lo<=x<=hi));axes.append(sorted(set(t+[(x+y)/2 for x,y in zip(t,t[1:])])))
    if len(axes[0])*len(axes[1])>50000:return False
    return all(np.linalg.norm(np.asarray(cad.point(a,u,v))-cad.point(b,u,v))<=1e-9 for u in axes[0] for v in axes[1])


def _flux(cad,f,origin,n):
    if not cad.rectangular(f):raise ValueError('Integración local: región no rectangular.')
    bounds=cad.bounds_uv(f);data=cad.native_relief_data(f,bounds)
    if data is None:raise ValueError('Integración local: soporte B-spline no disponible.')
    axes=[];x,w=np.polynomial.legendre.leggauss(n)
    for i in (0,1):
        lo,hi=bounds[2*i:2*i+2];kn=sorted(set([lo,hi]+[float(t) for t in data[i][0] if lo<t<hi]));axis=[]
        for a,b in zip(kn,kn[1:]):
            if b-a<=1e-14*max(1.,abs(a),abs(b)):raise ValueError('Intervalo paramétrico degenerado.')
            for z,k in zip(x,w):axis.append(((a+b)/2+(b-a)*z/2,k*(b-a)/2,(b-a)*1e-4))
        axes.append(axis)
    if len(axes[0])*len(axes[1])>150000:raise ValueError('Presupuesto de integración local excedido.')
    sign=_sign(cad,f);total=0.
    def p(u,v):return np.asarray(cad.point(f,u,v),float)
    # Fourth-order central derivatives; each stencil remains in its knot span.
    for u,wu,hu in axes[0]:
        for v,wv,hv in axes[1]:
            du=(p(u-2*hu,v)-8*p(u-hu,v)+8*p(u+hu,v)-p(u+2*hu,v))/(12*hu)
            dv=(p(u,v-2*hv)-8*p(u,v-hv)+8*p(u,v+hv)-p(u,v+2*hv))/(12*hv)
            total+=wu*wv*float((p(u,v)-origin)@np.cross(du,dv))
    result=sign*total/3
    if not math.isfinite(result):raise ValueError('Integral local no finita.')
    return result


def local_volume_delta(cad,original_faces,outside,new_faces,patch,limit):
    """Identify the actual new face and prove unchanged regions by identity or
    strict rectangular support samples. Reject ambiguous or unsupported cases.
    """
    from freeform_tools_reconstruct_core import _topology_index
    lookup=_topology_index(new_faces,cad.same,getattr(cad,'topology_key',None));used=set();pending=[]
    for f in outside:
        i=lookup(f)
        if i is None:pending.append(f);continue
        if i in used or _sign(cad,f)!=_sign(cad,new_faces[i]):raise ValueError('Correspondencia exterior ambigua.')
        used.add(i)
    for f in pending:
        hits=[i for i,g in enumerate(new_faces) if i not in used and _same_rectangle(cad,f,g)]
        if len(hits)!=1:raise ValueError('No se pudo confirmar una cara exterior tras cosido.')
        used.add(hits[0])
    rest=[g for i,g in enumerate(new_faces) if i not in used]
    if len(rest)!=1 or not _same_rectangle(cad,patch,rest[0]):raise ValueError('No se pudo confirmar el parche reconstruido tras cosido.')
    origin=np.mean(_corners(cad,original_faces[0]),axis=0)
    estimates=[]
    for n in (6,10,14):
        delta=_flux(cad,rest[0],origin,n)-sum(_flux(cad,f,origin,n) for f in original_faces)
        estimates.append(delta)
        if len(estimates)>=2:
            uncertainty=abs(estimates[-1]-estimates[-2])*4+1e-9
            if uncertainty<=min(limit*.05,1e-5):
                if abs(delta)+uncertainty>limit:raise ValueError('Variación de volumen local excesiva: %.9g mm³ (límite %.9g).'%(abs(delta),limit))
                return abs(delta),uncertainty
    raise ValueError('No converge la integración local del volumen.')
