"""Conservative recovery of full periodic CAD faces before solid deformation.

Never whitelist SelfIntersect: only return a separately validated partition
of the very same surface supports. No repair is applied to the document.
"""
import math
import re
from freeform_tools_organic_policy import MAX_FACES, bop, validate_basic

_DIAGNOSTIC = re.compile(
    r'Error in (?:Face|Edge): (?:BOPAlgo[ _]|BRepCheck[ _])?'
    r'(SelfIntersect|GeomAbs_C0|InvalidCurveOnSurface|TooSmallEdge)'
)


def seam_diagnostic(error):
    lines = str(error).removeprefix('BOP validation: ').splitlines()
    codes = []
    for line in lines:
        line = line.strip()
        if not line or line == 'BOP check found the following errors:':
            continue
        match = _DIAGNOSTIC.fullmatch(line)
        if not match:
            return False
        codes.append(match.group(1))
    return 'SelfIntersect' in codes


def periodic_axes(cad, face):
    """Only whole periods on untrimmed rectangular domains; no holes filled."""
    a, b, c, d = face.ParameterRange
    surface = face.Surface
    axes = []
    for axis, span, name in ((0, b-a, 'U'), (1, d-c, 'V')):
        try:
            if not getattr(surface, 'is'+name+'Periodic')():
                continue
            period = float(getattr(surface, name+'Period')())
            if period > 0 and math.isclose(span, period, rel_tol=1e-6):
                axes.append(axis)
        except Exception:
            continue
    return tuple(axes) if axes and cad.rectangular(face) else ()


def subdivided_faces(cad, source, axes_by_face, count):
    faces = []
    expected = sum(count**len(axes) for axes in axes_by_face)
    if expected > MAX_FACES:
        raise ValueError('Presupuesto de caras de preparación CAD superado.')
    for face, axes in zip(source.Faces, axes_by_face):
        if not axes:
            faces.append(face.copy())
            continue
        a, b, c, d = face.ParameterRange
        nu, nv = (count if i in axes else 1 for i in (0, 1))
        us = [a+(b-a)*i/nu for i in range(nu)] + [b]
        vs = [c+(d-c)*i/nv for i in range(nv)] + [d]
        for i in range(nu):
            for j in range(nv):
                faces.append(cad.full_patch(face, (us[i], us[i+1], vs[j], vs[j+1])))
    return faces


def prepare_source(cad, source):
    """Healthy inputs follow the original path; otherwise try exact seam splits.

    The caller retains the original shape and its selection IDs separately.
    """
    try:
        return source, bop(source)
    except ValueError as original:
        if not seam_diagnostic(original):
            raise
        validate_basic(source)
        axes = [periodic_axes(cad, face) for face in source.Faces]
        if not any(axes):
            raise
        failures = []
        for count in (2, 3, 4):
            try:
                faces = subdivided_faces(cad, source, axes, count)
                result = cad.sew(faces)
                validate_basic(result)
                warnings = bop(result)
                error = cad.verify_split(source, result, force=True)
                notice = ('Preparación CAD: costuras periódicas subdivididas '
                          '(%d → %d caras; desviación muestreada %.4g mm).'
                          % (len(source.Faces), len(result.Faces), error))
                return result, [notice] + list(warnings)
            except Exception as exc:
                failures.append('%d: %s' % (count, str(exc)[:350]))
        raise ValueError(str(original) + '\nNo se pudieron recuperar las costuras CAD: '
                         + ' | '.join(failures) + '. Se conserva el original.') from original


def prepare_native(source, preserve_other_routes=False):
    """Common native adapter, imported lazily to avoid CAD/UV import cycles."""
    from freeform_tools_general_edit_object import CAD
    cad=CAD()
    if preserve_other_routes:
        try:return prepare_source(cad,source)
        except ValueError as exc:
            # Unrelated errors still reach the historical operation and its
            # original output checks. Do not treat them as accepted BOP.
            if seam_diagnostic(exc) or "No se pudieron recuperar las costuras CAD" in str(exc):raise
            return source,[]
    return prepare_source(cad,source)


def _points(item):
    from freeform_tools_reconstruct_auto import samples
    if item.ShapeType == 'Face':
        return list(samples(item, False))
    if item.ShapeType == 'Edge':
        a,b=item.FirstParameter,item.LastParameter
        return [item.valueAt(a+(b-a)*i/16) for i in range(17)]
    return [item.Point]


def _distance(item, point, margin):
    import Part
    if item.ShapeType == 'Face':
        from freeform_tools_organic_surface import on_face
        return on_face(item,point,margin)
    if item.ShapeType == 'Vertex':
        return (item.Point-point).Length
    return float(Part.Vertex(point).distToShape(item)[0])


def map_names(source, prepared, names, multiple=False):
    """Resolve whole original elements, never pick an arbitrary child patch.

    Check containment both ways, including actual boundaries. Newly created
    seam edges are not treated as original edges. Multi-region commands can
    opt in to selecting every child; single-face commands refuse ambiguity.
    """
    if prepared is source:
        return tuple(names)
    out=[]
    # Only for correspondence of an exact partition, not a deformation fit.
    margin=.0001
    for name in names:
        match=re.fullmatch(r'(Face|Edge|Vertex)([1-9][0-9]*)',name)
        if not match:
            raise ValueError('Elemento CAD no válido: '+name)
        kind=match.group(1); old=source.getElement(name)
        if old.ShapeType!=kind:
            raise ValueError('Elemento CAD no válido: '+name)
        candidates=getattr(prepared,{'Face':'Faces','Edge':'Edges','Vertex':'Vertexes'}[kind])
        unchanged=[i for i,item in enumerate(candidates) if old.isSame(item)]
        if len(unchanged)==1:
            out.append(kind+str(unchanged[0]+1));continue
        old_points=_points(old)
        hits=[]
        for i,item in enumerate(candidates):
            points=_points(item)
            # Do not map a degenerate pole to a finite edge or vice versa.
            if kind=='Edge' and (old.Length<=1e-10)!=(item.Length<=1e-10):continue
            if points and all(_distance(old,p,margin)<=margin for p in points):
                peers=getattr(source,{"Face":"Faces","Edge":"Edges","Vertex":"Vertexes"}[kind])
                if any(not other.isSame(old) and all(_distance(other,p,margin)<=margin for p in points) for other in peers):
                    raise ValueError("Correspondencia geométrica ambigua para "+name+". Se conserva el original.")
                hits.append((i,item))
        if (not hits or not old_points or
            not all(any(_distance(item,p,margin)<=margin for _,item in hits) for p in old_points)):
            raise ValueError('No se pudo identificar íntegramente '+name+' tras preparar CAD. Se conserva el original.')
        if (not multiple or kind=='Vertex') and len(hits)!=1:
            raise ValueError(name+' se divide en varias regiones al preparar CAD. Usa Preparar geometría CAD y selecciona la región deseada.')
        out.extend(kind+str(i+1) for i,_ in hits)
    return tuple(dict.fromkeys(out))


def prepare_selected(source,names,multiple=False):
    work,notes=prepare_native(source)
    return work,map_names(source,work,names,multiple),notes
