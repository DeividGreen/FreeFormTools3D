"""Conservative continuity normalization. No smoothing or mesh conversion."""
import math

def intervals(lo,hi,knots,mults,degree):
    if not math.isfinite(lo) or not math.isfinite(hi) or hi<=lo or len(knots)!=len(mults) or degree<1:
        raise ValueError('Dominio B-spline no válido.')
    eps=max(1e-14,(hi-lo)*1e-10)
    cuts=[lo]+sorted({float(k) for k,m in zip(knots,mults) if lo+eps<k<hi-eps and m>=degree})+[hi]
    return list(zip(cuts,cuts[1:]))

def normalize(cad,source):
    """Only split at C0 knots; reconstruct planar boundaries when needed."""
    cad.basic(source)
    error=cad.bop_error(source)
    if not error:
        return source,None
    faces=[]; count=0
    for f in cad.faces(source):
        parts=cad.split_face(f)
        if not parts: raise ValueError('No se pudo preparar una cara.')
        count+=len(parts)-1
        faces.extend(parts)
        if len(faces)>500: raise ValueError('La preparación supera 500 caras.')
    if not count and not cad.has_c0_edges(source):
        raise ValueError('No se identificaron discontinuidades C0 reparables mediante este motor.\n'+error)
    result=cad.sew(faces)
    cad.basic(result)
    issue=cad.bop_error(result)
    if issue: raise ValueError('La preparación no supera BOP. Se conserva el original.\n'+issue)
    if len(cad.faces(result))!=len(faces): raise ValueError('El cosido ha cambiado el número previsto de caras.')
    a,b=cad.volume(source),cad.volume(result)
    if not all(math.isfinite(x) and x>0 for x in (a,b)) or not math.isclose(a,b,rel_tol=.001,abs_tol=1e-7):
        raise ValueError('El volumen de contraste no coincide (%.9g / %.9g mm³).'%(a,b))
    cad.check_bounds(source,result)
    return result,{'split':count,'before':len(cad.faces(source)),'after':len(faces),'volume_before':a,'volume_after':b,'original_error':error}
