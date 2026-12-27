"""Straight extension of an intact planar face with arbitrary closed wires."""
import math


def plane_member(points, origin, normal, tolerance=1e-6):
    return bool(points) and all(abs(sum((x-y)*n for x,y,n in zip(p,origin,normal)))<=tolerance for p in points)


def extend(cad, source, index, distance):
    if not math.isfinite(distance) or not 1e-5<=distance<=1e8:
        raise ValueError('La distancia exterior debe ser positiva y finita.')
    original=cad.faces(source)
    if not 0<=index<len(original): raise ValueError('Cara no encontrada.')
    face=original[index]
    origin,n,area=cad.cap_data(face)
    if not math.isfinite(area) or area<=1e-9: raise ValueError('Cara sin área válida.')
    if hasattr(cad,'local_sweep'):return cad.local_sweep(source,index,n,distance)
    extension=cad.prism(face,tuple(distance*x for x in n))
    added=area*distance
    ev=cad.volume(extension)
    # OCC integrates B-spline face area and prism volume independently.
    # On a modest discrepancy, require independent boolean equivalence of the
    # sewn result to a union, in addition to the normal geometry guards.
    if not math.isfinite(ev) or ev<=0:
        raise ValueError('Volumen de la extensión aislada no válido.')
    uncertain=not math.isclose(ev,added,rel_tol=2e-6,abs_tol=1e-6)
    if uncertain and (not math.isclose(ev,added,rel_tol=.01,abs_tol=1e-6) or not hasattr(cad,'confirm_union')):
        raise ValueError('Volumen de la extensión: área × distancia %.9g mm³; medido %.9g mm³ (diferencia %.4g %%).'%(added,ev,100*abs(ev-added)/added))
    # Check every time, including if mass balance happens to agree.
    cad.no_overlap(source,extension)
    new=cad.faces(extension)
    base=[i for i,f in enumerate(new) if cad.is_plane(f) and plane_member(cad.points(f),origin,n)]
    if len(base)!=1: raise ValueError('No se pudo identificar la base de unión de la extensión.')
    faces=original[:index]+original[index+1:]+[f for i,f in enumerate(new) if i!=base[0]]
    result=cad.close(faces)
    expected=cad.volume(source)+added; after=cad.volume(result)
    if not all(math.isfinite(x) and x>0 for x in (expected,after)):
        raise ValueError('Volumen final no válido.')
    mismatch=not math.isclose(expected,after,rel_tol=.002,abs_tol=1e-6)
    if mismatch and (not math.isclose(expected,after,rel_tol=.01,abs_tol=1e-6) or not hasattr(cad,'confirm_union')):
        raise ValueError('Discrepancia de volumen: previsto %.9g mm³; obtenido %.9g mm³.'%(expected,after))
    if uncertain or mismatch:
        cad.confirm_union(source,extension,result)
    return result
