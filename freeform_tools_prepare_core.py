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
        if len(faces)>(1200 if hasattr(cad,'verify_prepare') else 500): raise ValueError('Presupuesto de caras de preparación superado.')
    if not count and not cad.has_c0_edges(source):
        from freeform_tools_organic_policy import operation_bop
        try:warnings=operation_bop(cad,source)
        except ValueError:raise ValueError('No se identificaron discontinuidades C0 reparables mediante este motor.\n'+error)
        return source,{'no_change':True,'warnings':warnings}
    result=cad.sew(faces)
    cad.basic(result)
    from freeform_tools_organic_policy import operation_bop
    warnings=operation_bop(cad,result)
    if len(cad.faces(result))!=len(faces): raise ValueError('El cosido ha cambiado el número previsto de caras.')
    a,b=cad.volume(source),cad.volume(result)
    if not all(math.isfinite(x) and x>0 for x in (a,b)) or (not hasattr(cad,'verify_prepare') and not math.isclose(a,b,rel_tol=.001,abs_tol=1e-7)):
        raise ValueError('El volumen de contraste no coincide (%.9g / %.9g mm³).'%(a,b))
    deviation=0.
    if hasattr(cad,'verify_prepare'):
        deviation,more=cad.verify_prepare(source,result);warnings.extend(more)
        if not math.isclose(a,b,rel_tol=.001,abs_tol=1e-7):warnings.append('Diferencia de integración de volumen %.6g mm³.'%(b-a))
    else:cad.check_bounds(source,result)
    return result,{'split':count,'before':len(cad.faces(source)),'after':len(faces),'volume_before':a,'volume_after':b,'original_error':error,'warnings':warnings,'sampled_deviation':deviation}
