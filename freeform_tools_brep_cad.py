"""FreeCAD/OCCT bridge. No document, selection or viewport required."""
from collections import Counter, defaultdict
from dataclasses import dataclass, field, replace
from itertools import product
import math
from time import perf_counter

import numpy as np

from freeform_tools_brep_limits import boundaries, signed_area
from freeform_tools_brep_quality import sample_region, stats


@dataclass
class Result:
    status: str
    shape: object
    labels: np.ndarray
    coverage: float = 0.
    forward: object = None
    reverse: object = None
    volume: object = None
    issues: dict = field(default_factory=dict)
    seconds: float = 0.
    move: float = 0.
    chord: float = 0.
    tolerance: float = 0.
    organic: dict = field(default_factory=dict)
    alternatives: dict = field(default_factory=dict)
    notes: list = field(default_factory=list)
    volume_samples: tuple = ()
    volume_method: str = ""
    general: dict = field(default_factory=dict)

    def resolved(self,model):
        if not self.alternatives:
            return model
        regions = [self.alternatives.get(i,r) for i,r in enumerate(model.regions)]
        return replace(model,regions=regions)

    @property
    def pending(self):
        return np.flatnonzero(self.labels < 0)


def _check_mesh(model):
    from freeform_tools_mesh_cad import verified_native, NativeMeshError
    if model.volume is not None:
        try:
            _, note = verified_native(model.points, model.faces, allow_exact=True)
            return note
        except NativeMeshError as exc:
            reason = exc.details.get("exact_reason", "")
            if reason:
                raise ValueError(str(exc) + " · " + reason) from exc
            raise
    import Mesh
    # Open surfaces may produce faces only. No repair, welding or hole filling.
    m = Mesh.Mesh([tuple(q) for q in model.points[model.faces.ravel()].tolist()])
    if (m.CountPoints != len(model.points) or m.CountFacets != len(model.faces)
            or m.hasNonManifolds() or m.countNonUniformOrientedFacets()
            or m.hasSelfIntersections()):
        raise ValueError('La malla abierta no supera la validación nativa.')


def _face(part, app, region, loops, xyz, pool):
    wires = []
    for ring in loops:
        edges = []
        for a, b in zip(ring, ring[1:] + ring[:1]):
            key = min(a, b), max(a, b)
            if key not in pool:
                pool[key] = part.makeLine(*(app.Vector(*xyz[v].tolist()) for v in key))
            edge = pool[key].copy()
            if a > b:
                edge.reverse()
            edges.append(edge)
        wire = part.Wire(edges)
        if not wire.isClosed() or not wire.isValid() or len(wire.Edges) != len(ring):
            raise ValueError('Contorno CAD inválido.')
        wires.append(wire)
    face = part.Face(wires[0]) if len(wires) == 1 else part.makeFace(wires, 'Part::FaceMakerBullseye')
    if (face.ShapeType != 'Face' or not face.isValid() or len(face.Wires) != len(loops)
            or type(face.Surface).__name__ != 'Plane'):
        raise ValueError('Cara plana o agujeros no válidos.')
    normal = region.surface.normal
    expected = sum(signed_area(xyz[r], normal) for r in loops)
    if expected <= 0 or not math.isclose(face.Area, expected, abs_tol=1e-9, rel_tol=1e-7):
        raise ValueError('El área CAD no corresponde a los contornos.')
    if face.normalAt(0., 0.).dot(app.Vector(*normal.tolist())) < 0:
        face.reverse()
    return face


def _assemble(app, part, model, faces, complete, volume_report=None):
    if complete:
        from freeform_tools_sewing import sew_solid
        if len(faces) == 1 and type(faces[0].Surface).__name__ == 'Sphere':
            shell = part.makeShell(faces)
            if not shell.isClosed():
                raise ValueError('La envolvente esférica no está cerrada.')
            shape = part.makeSolid(shell)
        else:
            shape = sew_solid(app, part, faces, 1e-7)
    elif len(faces) == 1:
        shape = faces[0]
    else:
        shape = part.makeCompound(faces)
        shape.sewShape(1e-7)
    _validate_shape(model,shape,faces,complete,volume_report)
    return shape


def _validate_shape(model,shape,faces,complete,volume_report=None):
    if complete:
        if (len(shape.Solids) != 1 or len(shape.Shells) != 1 or not shape.isClosed()
                or not shape.Shells[0].isClosed() or not math.isfinite(shape.Volume) or shape.Volume <= 0):
            raise ValueError('El cosido no forma un sólido cerrado y orientado.')
        edges = sum(e.Length > 1e-9 for e in shape.Edges)
        euler = len(shape.Vertexes) - edges + sum(2-len(f.Wires) for f in shape.Faces)
        if euler != model.euler:
            raise ValueError('Ha cambiado la característica de Euler.')
    if shape.isNull() or len(shape.Faces) != len(faces) or not shape.isValid():
        raise ValueError('El cosido altera las caras o produce un BRep inválido.')
    if not complete and shape.Solids:
        raise ValueError('Una reconstrucción parcial no puede generar sólidos.')
    from freeform_tools_brep_validation import check_topology, check_bop
    check_topology(shape, model.settings.tolerance)
    check_bop(shape)
    if complete:
        from freeform_tools_brep_volume import budget, verify
        if abs(shape.Volume-model.volume)>budget(model):
            if volume_report is None or not any(r.surface.kind=='bspline' for r in model.regions):
                raise ValueError('La variación de volumen supera el presupuesto.')
            volume_report.extend(verify(shape,model))


def _match(model, limits, keys, shape):
    """Match post-sewing topology by oriented loops and incidence, not face order."""
    wanted = {}
    incidence = Counter()
    grid = defaultdict(list)
    radius = 2.1e-7

    def cell(p):
        return tuple(math.floor(x / radius) for x in p)

    def edge(a, b):
        return min(a, b), max(a, b)

    def signature(rings):
        return frozenset(frozenset(edge(a, b) for a, b in zip(r, r[1:] + r[:1]))
                         for r in rings)

    for k in keys:
        loops = limits.rings[k]
        wanted[signature(loops)] = k
        for ring in loops:
            incidence.update(edge(a, b) for a, b in zip(ring, ring[1:] + ring[:1]))
    vertices = {v for pair in incidence for v in pair}
    if len(shape.Vertexes) != len(vertices) or len(shape.Edges) != len(incidence):
        raise ValueError('El cosido ha cambiado el número de vértices o aristas.')
    for v in vertices:
        grid[cell(limits.xyz[v])].append(v)

    def lookup(vertex):
        q = vertex.Point
        point = np.array((q.x, q.y, q.z))
        x, y, z = cell(point)
        hits = [v for i, j, l in product((-1, 0, 1), repeat=3)
                for v in grid.get((x+i, y+j, z+l), ())
                if np.linalg.norm(point - limits.xyz[v]) <= radius]
        if len(hits) != 1:
            raise ValueError('Correspondencia ambigua de vértices CAD.')
        return hits[0]

    matched = {}
    actual = Counter()
    shared = {}
    for face in shape.Faces:
        if type(face.Surface).__name__ != 'Plane':
            raise ValueError('La superficie reconstruida no es plana.')
        rings = []
        for wire in face.Wires:
            loop = set()
            for e in wire.Edges:
                if type(e.Curve).__name__ not in ('Line', 'LineSegment') or len(e.Vertexes) != 2:
                    raise ValueError('Arista CAD inesperada.')
                pair = edge(*map(lookup, e.Vertexes))
                if pair in shared and not shared[pair].isSame(e):
                    raise ValueError('Arista común sin coser.')
                shared[pair] = e
                actual[pair] += 1
                loop.add(pair)
            rings.append(frozenset(loop))
        k = wanted.get(frozenset(rings))
        if k is None or k in matched:
            raise ValueError('La conectividad de los contornos CAD ha cambiado.')
        normal = face.normalAt(0., 0.)
        dot = np.array([normal.x, normal.y, normal.z]) @ model.regions[k].surface.normal
        if not math.isfinite(dot) or dot < 1 - 1e-9:
            raise ValueError('Orientación de cara incorrecta tras el cosido.')
        matched[k] = face
    if actual != incidence or len(matched) != len(keys):
        raise ValueError('La incidencia de aristas no coincide con la malla.')
    return matched


def _planar(model, checked=False):
    """Return a checked solid, checked surfaces, or a failure without geometry."""
    import FreeCAD as App
    import Part
    start = perf_counter()
    result = Result('failed', None, np.full_like(model.labels, -1))
    try:
        if not model.regions:
            raise ValueError('Sin superficies compatibles dentro de la tolerancia.')
        if not checked:
            _check_mesh(model)
        limits = boundaries(model)
        result.move, result.chord = limits.max_move, limits.max_chord
        result.issues.update(limits.issues)
        if sum(len(r) for rings in limits.rings.values() for r in rings) > 12000:
            raise ValueError('Se superan los 12000 segmentos de contorno admitidos.')
        pool, faces = {}, {}
        for k, loops in limits.rings.items():
            try:
                faces[k] = _face(Part, App, model.regions[k], loops, limits.xyz, pool)
            except Exception as exc:
                result.issues[k] = str(exc)
        if not faces:
            raise ValueError('No se ha podido validar ninguna cara plana.')
        complete = (model.volume is not None and not len(model.pending)
                    and len(faces) == len(model.regions))
        shape = _assemble(App, Part, model, list(faces.values()), complete)
        matched = _match(model, limits, faces, shape)
        forward, reverse = [], []
        for k, face in matched.items():
            a, b = sample_region(model, model.regions[k], face, Part)
            forward.extend(a)
            reverse.extend(b)
        result.forward, result.reverse = stats(forward), stats(reverse)
        if max(result.forward.maximum, result.reverse.maximum) > model.settings.tolerance:
            raise ValueError('La desviación muestreada supera la tolerancia.')
        result.tolerance = float(shape.getTolerance(1))
        result.volume = float(shape.Volume) if complete else None
        result.coverage = sum(model.regions[k].area for k in faces) / model.area
        for k in faces:
            result.labels[model.regions[k].indices] = k
        result.shape = shape
        result.status = 'complete' if complete else 'partial'
    except Exception as exc:
        result.issues[-1] = str(exc) or type(exc).__name__
    result.seconds = perf_counter() - start
    return result


def _recover_planes(model, checked=False):
    """If a partial batch fails, isolate its bad regions and recheck the union.

    Never bypass the mesh gate, return unsewn conflicting faces or disguise
    a failed whole-solid validation by dropping an arbitrary face.
    """
    from freeform_tools_brep_cylinder import subset
    if not checked and model.regions:
        try:
            _check_mesh(model)
        except Exception as exc:
            return Result('failed', None, np.full_like(model.labels, -1), issues={-1:str(exc)})
    result = _planar(model, checked=True)
    if (result.status != 'failed' or len(model.regions) < 2 or
            (not len(model.pending) and model.volume is not None and not any(k >= 0 for k in result.issues))):
        return result
    # Test larger regions first. Every accepted subset passes the full
    # boundary, sewing, incidence, BOP and bidirectional distance checks.
    all_ids = set(range(len(model.regions)))
    queue = [sorted(all_ids,key=lambda i:-model.regions[i].area)]
    accepted, refused = set(), dict(result.issues)
    winner = None
    while queue:
        batch = queue.pop()
        trial = accepted.union(batch)
        if trial == all_ids:
            test, mapping = result, np.arange(len(all_ids))
        else:
            part, mapping = subset(model, all_ids-trial)
            test = _planar(part,checked=True)
        if test.status == 'partial' and test.shape is not None and not test.issues:
            accepted = trial
            winner = test
            mask = winner.labels >= 0
            winner.labels[mask] = mapping[winner.labels[mask]]
        elif len(batch) > 1:
            mid = len(batch)//2
            queue.extend((batch[mid:],batch[:mid]))
        else:
            refused[batch[0]] = next(iter(test.issues.values()),'Contorno CAD inválido.')
    if winner is None:
        return result
    winner.issues = {k:v for k,v in refused.items() if k not in accepted}
    return winner


def reconstruct(model):
    """Validate the source once; retain only checked improvements in coverage."""
    start = perf_counter()
    note = ''
    if model.regions:
        try:
            note = _check_mesh(model) or ''
        except Exception as exc:
            return Result('failed',None,np.full_like(model.labels,-1),
                          issues={-1:str(exc) or type(exc).__name__},seconds=perf_counter()-start)
    def finish(result):
        if note:
            result.notes.append(note)
        result.seconds=perf_counter()-start
        return result
    if model.closed_atlas is not None:
        try:
            from freeform_tools_brep_closed import build_closed
            result = build_closed(model)
        except Exception as exc:
            result = Result('failed',None,np.full_like(model.labels,-1),issues={-1:str(exc) or type(exc).__name__})
        return finish(result)
    original = _reconstruct(model,checked=True)
    if original.status!='complete':
        from freeform_tools_brep_compound_trim import plan, build
        spec=plan(model)
        if spec is not None:
            try:
                return finish(build(model,spec))
            except Exception as exc:
                original.notes.append(str(exc) or type(exc).__name__)
    # All pre-existing analytic and periodic successes retain precedence.
    if model.settings.freeform and original.issues:
        from freeform_tools_brep_periodic import retry_bands
        alternatives = retry_bands(model,original.issues)
        if alternatives:
            trial = _reconstruct(replace(model,regions=[
                alternatives.get(i,r) for i,r in enumerate(model.regions)]),checked=True)
            recovered = {i:r for i,r in alternatives.items() if i in trial.organic}
            if (recovered and trial.coverage>original.coverage and
                    np.all(trial.labels[original.labels>=0]>=0)):
                trial.alternatives = recovered
                if trial.status=='complete':
                    return finish(trial)
                original = trial
    if original.status!='complete':
        from freeform_tools_brep_intersect import reconstruct as intersect
        try:
            trial, errors = intersect(model)
            if trial is not None:
                return finish(trial)
            original.notes.extend('Intersecting analytic supports: '+e for e in errors)
        except Exception as exc:
            original.notes.append('Intersecting analytic supports: '+str(exc))
    return finish(original)


def _reconstruct(model, checked=False):
    """Keep the original planar path, including partial output, as a safe fallback."""
    start = perf_counter()
    if not model.curved:
        result = _recover_planes(model,checked=checked)
        result.seconds = perf_counter()-start
        return result
    from freeform_tools_brep_mixed import build_mixed
    from freeform_tools_brep_cylinder import subset
    try:
        if not checked:
            _check_mesh(model)
    except Exception as exc:
        return Result('failed', None, np.full_like(model.labels, -1),
                      issues={-1: str(exc)}, seconds=perf_counter()-start)
    excluded = {}
    while True:
        current, keep = subset(model, excluded)
        if not current.curved:
            result = _recover_planes(current, checked=True)
            break
        try:
            result, unsupported = build_mixed(current)
            if not unsupported:
                break
            excluded.update({int(keep[k]): issue for k, issue in unsupported.items()})
        except Exception as exc:
            # Never keep circular trims after rejecting their analytic support.
            splines = [k for k in current.curved if current.regions[k].surface.kind == 'bspline']
            excluded.update({int(keep[k]): str(exc) or type(exc).__name__ for k in splines or current.curved})
    recovered = result.labels >= 0
    result.labels[recovered] = keep[result.labels[recovered]]
    result.issues = {int(keep[k]) if k >= 0 else k:v for k,v in result.issues.items()}
    result.issues.update(excluded)
    result.organic = {int(keep[k]):v for k,v in result.organic.items()}
    result.seconds = perf_counter()-start
    return result
