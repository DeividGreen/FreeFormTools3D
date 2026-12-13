"""Exact parametric partition. No vertex displacement, smoothing or mesh conversion."""
import math

MAX_FACES=500
MAX_DIVISIONS=16

def grid(bounds,nu,nv):
    if not isinstance(nu,int) or not isinstance(nv,int) or not (1<=nu<=MAX_DIVISIONS and 1<=nv<=MAX_DIVISIONS) or nu*nv==1:
        raise ValueError('Elige de 1 a 16 divisiones U/V, con al menos una dirección mayor que 1.')
    a,b,c,d=bounds
    if not all(math.isfinite(x) for x in bounds) or b<=a or d<=c:
        raise ValueError('Dominio UV no válido o infinito.')
    u=[a+(b-a)*i/nu for i in range(nu)]+[b]
    v=[c+(d-c)*i/nv for i in range(nv)]+[d]
    return [(p,q,r,t) for p,q in zip(u,u[1:]) for r,t in zip(v,v[1:])]


def partition(cad,source,ids,nu,nv):
    cad.basic(source)
    err=cad.bop_error(source)
    if err:raise ValueError('El sólido original no supera BOP. Prueba primero J, N (Preparar CAD).\n'+err)
    faces=cad.faces(source);ids=set(ids)
    if not ids or any(not isinstance(i,int) or not 0<=i<len(faces) for i in ids):raise ValueError('Selecciona caras válidas.')
    if len(faces)+len(ids)*(nu*nv-1)>MAX_FACES:raise ValueError('La retícula prevista supera 500 caras. Reduce las divisiones o selecciona menos caras.')
    out=[];added=0
    for i,f in enumerate(faces):
        if i not in ids:out.append(f);continue
        cells=grid(cad.bounds_uv(f),nu,nv)
        full=cad.rectangular(f)
        parts=[]
        for cell in cells:
            parts.extend(cad.patch(f,cell,full))
        if len(parts)<2:raise ValueError('Face%d: no se obtuvieron al menos dos regiones.'%(i+1))
        if not math.isclose(sum(cad.area(g) for g in parts),cad.area(f),rel_tol=.002,abs_tol=1e-8):raise ValueError('Face%d: la suma de áreas no coincide.'%(i+1))
        out.extend(parts);added+=len(parts)-1
        if len(out)>MAX_FACES:raise ValueError('La subdivisión supera 500 caras.')
    result=cad.sew(out);cad.basic(result)
    if len(cad.faces(result))!=len(out):raise ValueError('El cosido no conserva todas las regiones previstas.')
    cad.check_bounds(source,result)
    err=cad.bop_error(result)
    if err:raise ValueError('La subdivisión no supera BOP. Se conserva el original.\n'+err)
    a,b=cad.volume(source),cad.volume(result)
    if not all(math.isfinite(x) and x>0 for x in (a,b)):raise ValueError('Volumen no válido.')
    if not math.isclose(a,b,rel_tol=.002,abs_tol=1e-7):cad.equivalent(source,result)
    return result,{'before':len(faces),'after':len(out),'added':added,'volume_before':a,'volume_after':b}
