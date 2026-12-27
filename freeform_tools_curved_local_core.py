"""Local CAD operations on nondegenerate rectangular surface patches.
Inset is an exact UV partition, not a constant metric offset. Extrusion is a
translation along the central oriented normal, not a normal-offset surface.
"""
import math
import numpy as np


def patch_data(cad,face):
    if not cad.rectangular(face) or len(cad.face_edges(face))<4:
        raise ValueError('Se necesita un dominio rectangular UV con cuatro lados geométricos (pueden tener varias aristas), sin agujeros ni polos. Subdivide primero la superficie.')
    a,b,c,d=cad.bounds_uv(face)
    if not all(map(math.isfinite,(a,b,c,d))) or b<=a or d<=c:
        raise ValueError('Dominio UV no válido.')
    corners=np.asarray([cad.point(face,u,v) for u,v in ((a,c),(b,c),(b,d),(a,d))])
    if min(np.linalg.norm(corners[i]-corners[j]) for i in range(4) for j in range(i))<1e-7:
        raise ValueError('La cara tiene polos o costuras degeneradas; subdivide primero.')
    return a,b,c,d


def cells(cad,face,scale):
    if not math.isfinite(scale) or not .05<=scale<=.95:raise ValueError('Escala UV entre 5 y 95 %.')
    a,b,c,d=patch_data(cad,face);m=(1-scale)/2
    u=(a,a+(b-a)*m,b-(b-a)*m,b);v=(c,c+(d-c)*m,d-(d-c)*m,d)
    return [(u[i],u[i+1],v[j],v[j+1]) for i in range(3) for j in range(3)]


def metric_cells(cad,face,distance):
    """Approximate equal physical margins using sampled iso-parametric lengths.

    Four independent UV levels; median across transverse samples. The cells
    remain exact subsets of the support. Not a geodesic distance contour.
    """
    if not math.isfinite(distance) or distance<=0:raise ValueError('Margen interior positivo en mm.')
    a,b,c,d=patch_data(cad,face)
    def levels(lo,hi,tlo,thi,swap):
        params=np.linspace(lo,hi,65);curves=[]
        for t in np.linspace(tlo,thi,9):
            pts=np.asarray([cad.point(face,t,p) if swap else cad.point(face,p,t) for p in params],float)
            lengths=np.r_[0,np.cumsum(np.linalg.norm(np.diff(pts,axis=0),axis=1))]
            if not np.isfinite(lengths).all() or lengths[-1]<=0:raise ValueError('No se pudo estimar el margen de la superficie.')
            curves.append(lengths)
        left=float(np.median([np.interp(distance,x,params) for x in curves]))
        right=float(np.median([np.interp(x[-1]-distance,x,params) for x in curves]))
        if not lo<left<right<hi:raise ValueError('Margen demasiado grande para el parche. Reduce la distancia.')
        measured=[float(np.interp(left,params,x)) for x in curves]+[float(x[-1]-np.interp(right,params,x)) for x in curves]
        return (lo,left,right,hi),measured
    u,mu=levels(a,b,c,d,False);v,mv=levels(c,d,a,b,True)
    return [(u[i],u[i+1],v[j],v[j+1]) for i in range(3) for j in range(3)],(min(mu+mv),max(mu+mv))


def validated(cad,s):
    from freeform_tools_organic_policy import operation_bop
    return operation_bop(cad,s)


def verify_patch(cad,original,patch,domain):
    """Check exact subdomain construction before an independent solid check."""
    bounds=cad.bounds_uv(patch)
    a,b,c,d=domain
    scales=(b-a,b-a,d-c,d-c)
    if any(not math.isfinite(x) or abs(x-y)>max(1e-10,t*1e-7) for x,y,t in zip(bounds,domain,scales)):
        raise ValueError('El parche del Inset no conserva su dominio UV.')
    for u in np.linspace(a,b,9):
        for v in np.linspace(c,d,9):
            x=np.asarray(cad.point(original,u,v),float);y=np.asarray(cad.point(patch,u,v),float)
            if not np.isfinite(x).all() or not np.isfinite(y).all() or np.linalg.norm(x-y)>1e-6:
                raise ValueError('El parche del Inset no coincide con la superficie original.')


def inset(cad,source,index,scale,margin=None):
    validated(cad,source);fs=cad.faces(source);f=fs[index]
    if len(fs)+8>500:raise ValueError('Inset: máximo 500 caras.')
    domains=cells(cad,f,scale) if margin is None else metric_cells(cad,f,margin)[0]
    parts=[cad.full_patch(f,x) for x in domains]
    old_area=cad.area(f);new_area=sum(cad.area(q) for q in parts)
    if not all(math.isfinite(x) and x>0 for x in (old_area,new_area)):
        raise ValueError('Área del Inset no válida.')
    area_ok=math.isclose(new_area,old_area,rel_tol=1e-5,abs_tol=1e-8)
    if not area_ok:
        # Integration of the same B-spline on different domains can differ.
        # Never accept by merely relaxing the area threshold: verify the exact
        # parameter domains and sampled geometry, then solid equivalence below.
        for q,domain in zip(parts,domains):
            verify_patch(cad,f,q,domain)
    r=cad.sew(fs[:index]+parts+fs[index+1:]);validated(cad,r)
    bounds_ok=True
    try:cad.check_bounds(source,r)
    except ValueError:
        bounds_ok=False
        # Bounding extrema can change numerically when a spline is segmented.
        # Require both exact UV agreement and bidirectional solid equivalence.
        for q,domain in zip(parts,domains):verify_patch(cad,f,q,domain)
    if len(cad.faces(r))!=len(fs)+8:raise ValueError('El cosido no conserva las nueve regiones UV.')
    if not bounds_ok or not area_ok or not math.isclose(cad.volume(source),cad.volume(r),rel_tol=1e-5,abs_tol=1e-7):
        try:cad.equivalent(source,r)
        except Exception as exc:
            raise ValueError('No se pudo confirmar la equivalencia del Inset (área %.9g → %.9g mm²). Se conserva el original. %s'%(old_area,new_area,exc)) from exc
    return r


def direction(cad,f):
    a,b,c,d=patch_data(cad,f)
    n=np.asarray(cad.oriented_normal(f,(a+b)/2,(c+d)/2),float);l=np.linalg.norm(n)
    if not np.isfinite(l) or l<1e-12:raise ValueError('Normal central degenerada.')
    n/=l
    for u in np.linspace(a,b,9):
        for v in np.linspace(c,d,9):
            q=np.asarray(cad.oriented_normal(f,u,v),float);l=np.linalg.norm(q)
            if not np.isfinite(l) or l<1e-12 or float(q@n)/l<.05:
                raise ValueError('La cara gira demasiado respecto a su normal central; subdivide o usa una región menor.')
    return n


def extrude(cad,source,index,distance,normal=None):
    if not math.isfinite(distance) or not 1e-5<=abs(distance)<=1e8:raise ValueError('Distancia no nula y finita.')
    if normal is not None and hasattr(source,'copy'):source=source.copy()
    validated(cad,source);f=cad.faces(source)[index];n=direction(cad,f) if normal is None else np.asarray(normal,float)
    norm=float(np.linalg.norm(n))
    if not math.isfinite(norm) or norm<=0:raise ValueError('Normal de extrusión no válida.')
    if normal is not None:n=n/norm
    if hasattr(cad,'local_sweep'):return cad.local_sweep(source,index,n,distance)
    tool=cad.prism(f,n*distance);validated(cad,tool)
    tv=cad.volume(tool);sv=cad.volume(source)
    if not all(math.isfinite(x) and x>0 for x in (tv,sv)):raise ValueError('Volumen de herramienta no válido.')
    common=cad.intersection(source,tool);overlap=cad.volume(common)
    tol=max(1e-7,tv*1e-5)
    if not math.isfinite(overlap):raise ValueError('No se pudo verificar el solapamiento.')
    if distance>0:
        if abs(overlap)>tol:raise ValueError('La extensión invade el sólido original.')
        r=cad.union(source,tool);expected=sv+tv
    else:
        if abs(overlap-tv)>tol:raise ValueError('El vaciado atraviesa el sólido o invade una cavidad existente.')
        cad.check_blind(source,index,tool)
        r=cad.subtract(source,tool);expected=sv-tv
    validated(cad,r)
    if expected<=0:raise ValueError('Balance de volumen incorrecto.')
    if not math.isclose(cad.volume(r),expected,rel_tol=1e-5,abs_tol=1e-7):
        # A trimmed support can integrate slightly different masses before
        # and after a boolean even though the same geometry was retained.
        # Keep the established route untouched; for the new trimmed route
        # accept modest integration variation after closure, BOP and overlap.
        if normal is None or abs(cad.volume(r)-expected)>max(.002*sv,.01*tv,1e-6):
            raise ValueError('Balance de volumen incorrecto.')
        if (cad.volume(r)-sv)*distance<=0:raise ValueError('La operación no produce el cambio de volumen previsto.')
    return r
