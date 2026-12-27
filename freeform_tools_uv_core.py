"""Parametric partition; preserve the real trimmed domain, not scalar integrals."""
import math
from freeform_tools_organic_policy import MAX_FACES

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
    organic=getattr(cad,'organic_policy',False)
    from freeform_tools_organic_policy import operation_bop
    try:warnings=list(cad.organic_bop(source)) if organic else operation_bop(cad,source)
    except ValueError as exc:
        from freeform_tools_cad_input_recovery import seam_diagnostic,prepare_source
        if not organic or not seam_diagnostic(exc) or not hasattr(source,"Faces"):raise
        _,warnings=prepare_source(cad,source)
    faces=cad.faces(source);ids=set(ids)
    if not ids or any(not isinstance(i,int) or not 0<=i<len(faces) for i in ids):raise ValueError('Selecciona caras válidas.')
    if not organic and len(faces)+len(ids)*(nu*nv-1)>500:raise ValueError('La retícula prevista supera 500 caras.')
    # The number of actual trimmed regions, not the rectangular upper bound,
    # determines storage. Keep a separate workload guard.
    if len(ids)*nu*nv>MAX_FACES*4:raise ValueError('Presupuesto de cálculo de subdivisión superado; selecciona menos caras.')
    out=[];added=0;unsplit=[];max_area_error=0.;coverage=0.;face_parts=[]
    for i,f in enumerate(faces):
        if i not in ids:out.append(f);continue
        cells=grid(cad.bounds_uv(f),nu,nv)
        full=cad.rectangular(f);parts=[]
        for cell in cells:parts.extend(cad.patch(f,cell,full))
        if len(parts)<2:
            if not organic:raise ValueError('Face%d: no se obtuvieron al menos dos regiones.'%(i+1))
            out.append(f);unsplit.append(i+1);continue
        old=cad.area(f);new=sum(cad.area(g) for g in parts)
        if not all(math.isfinite(x) and x>0 for x in (old,new)):raise ValueError('Área no válida.')
        discrepancy=abs(new-old);max_area_error=max(max_area_error,discrepancy)
        # Native common() is a domain intersection, not an area approximation.
        # If numerical integration disagrees, check actual boundary/surface coverage.
        if organic and (not full or not math.isclose(new,old,rel_tol=.002,abs_tol=1e-8)):
            coverage=max(coverage,cad.verify_partition(f,parts))
            if not math.isclose(new,old,rel_tol=.002,abs_tol=1e-8):
                warnings.append('Face%d: diferencia de integración de área %.6g mm²; cobertura geométrica comprobada por muestreo.'%(i+1,discrepancy))
        elif not math.isclose(new,old,rel_tol=.002,abs_tol=1e-8):
            raise ValueError('Face%d: la suma de áreas no coincide.'%(i+1))
        face_parts.append((f,parts));out.extend(parts);added+=len(parts)-1
        if len(out)>MAX_FACES:raise ValueError('Presupuesto de %d regiones reales superado.'%MAX_FACES)
    if not added:raise ValueError('No se obtuvo ninguna subdivisión.')
    try:
        result=cad.sew(out);cad.basic(result)
        if len(cad.faces(result))!=len(out):raise ValueError('El cosido no conserva todas las regiones previstas.')
    except ValueError as exc:
        if not organic or not hasattr(cad,'split_native'):raise
        # Native split on the original BRep: may keep fewer distinct cuts
        # than requested but cannot replace the original by a guessed shell.
        result,cad.sew_info=cad.split_native(source,face_parts)
        cad.basic(result);coverage=max(coverage,cad.verify_split(source,result,force=True))
        actual=len(cad.faces(result))
        if actual<=len(faces):raise ValueError('No se obtuvo una subdivisión válida.') from exc
        if actual<len(out):warnings.append('Subdivisión parcial: %d regiones obtenidas de %d previstas; el resto de cortes no se pudo cerrar.'%(actual,len(out)))
        else:warnings.append('Subdivisión por corte nativo sobre el sólido original.')
        added=actual-len(faces)
    a,b=cad.volume(source),cad.volume(result)
    if not all(math.isfinite(x) and x>0 for x in (a,b)):raise ValueError('Volumen no válido.')
    if organic:
        warnings.extend(cad.organic_bop(result))
        warnings.extend(getattr(cad,'sew_info',{}).get('warnings',[]))
        # The exact-support construction plus a full solid comparison protects
        # against missing trims, holes or an incorrectly closed shell.
        coverage=max(coverage,cad.verify_split(source,result))
        if not math.isclose(a,b,rel_tol=.002,abs_tol=1e-7):
            warnings.append('Diferencia de integración de volumen %.6g mm³; geometría comprobada por muestreo.'%(b-a))
        if unsplit:warnings.append('Caras sin corte: '+', '.join('Face%d'%i for i in unsplit))
    else:
        cad.check_bounds(source,result)
        warnings.extend(operation_bop(cad,result))
        if not math.isclose(a,b,rel_tol=.002,abs_tol=1e-7):cad.equivalent(source,result)
    return result,{'before':len(faces),'after':len(cad.faces(result)),'added':added,'volume_before':a,'volume_after':b,
                   'warnings':list(dict.fromkeys(warnings)), 'unsplit':unsplit,'max_area_delta':max_area_error,
                   'sampled_deviation':coverage,**{k:v for k,v in getattr(cad,'sew_info',{}).items() if k!='warnings'}}
