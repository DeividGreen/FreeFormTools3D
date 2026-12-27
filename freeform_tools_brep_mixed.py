"""Shared analytic interfaces, sewing and validation of mixed surfaces."""
from collections import defaultdict
from itertools import combinations

import numpy as np

from freeform_tools_brep_cad import Result, _assemble, _face
from freeform_tools_brep_cylinder import subset
from freeform_tools_brep_limits import boundaries
from freeform_tools_brep_trim import cylinder_patch, _xyz
from freeform_tools_brep_quadric_trim import quadric_patch
from freeform_tools_brep_spline_trim import spline_patch, verify_spline
from freeform_tools_brep_quality import sample_analytic, sample_region, stats


def _wire(part, app, xyz, ring, lookup):
    # Every analytic chain has the reverse traversal on its incident plane.
    marked = [lookup.get(v) for v in ring]
    indices = [i for i in range(len(ring)) if marked[i] is None or marked[i] is not marked[i-1]]
    if not indices:
        edge = marked[0].edge
        if not edge.isClosed():
            raise ValueError('Falta el cierre del borde analítico.')
        return part.Wire([edge.copy()])
    edges = []
    for i, j in zip(indices, indices[1:] + indices[:1]):
        a, b = ring[i], ring[j]
        if marked[i] is None:
            e = part.makeLine(app.Vector(*xyz[a].tolist()), app.Vector(*xyz[b].tolist()))
        else:
            chain = marked[i]
            if (a, b) != (chain.ids[-1], chain.ids[0]):
                raise ValueError('Se han perdido extremos de una cadena compartida.')
            e = chain.edge.copy()
            first = _xyz(e.valueAt(e.FirstParameter))
            last = _xyz(e.valueAt(e.LastParameter))
            reverse = np.linalg.norm(last-xyz[a]) < np.linalg.norm(first-xyz[a])
            if reverse != (e.Orientation == 'Reversed'):
                e.reverse()
        edges.append(e)
    wire = part.Wire(edges)
    if not wire.isClosed() or not wire.isValid() or len(wire.Edges) != len(edges):
        raise ValueError('El contorno mixto no cierra.')
    return wire


def _plane(part, app, region, loops, xyz, lookup):
    wires = [_wire(part, app, xyz, ring, lookup) for ring in loops]
    face = part.Face(wires[0]) if len(wires) == 1 else part.makeFace(wires, 'Part::FaceMakerBullseye')
    if (face.ShapeType != 'Face' or type(face.Surface).__name__ != 'Plane'
            or len(face.Wires) != len(loops) or not face.isValid()):
        raise ValueError('El recorte analítico de la cara plana es inválido.')
    alignment = _xyz(face.normalAt(0., 0.)) @ region.surface.normal
    if abs(alignment) < 1-1e-8:
        raise ValueError('El plano de recorte se ha desviado.')
    if alignment < 0:
        face.reverse()
    return face


def _match(model, faces, shape):
    """Match actual post-sew faces. Check orientation and the incidence graph."""
    expected = {(min(a,b), max(a,b)) for a,b in model.borders[:, 2:].tolist()
                if a in faces and b in faces}
    found, actual, buckets = {}, set(), defaultdict(list)
    # Cache native properties once. This preserves the same matching gates
    # while avoiding repeated OCCT mass-property calls for residual facets.
    keys=list(faces)
    centers=np.array([tuple(faces[k].CenterOfMass) for k in keys])
    areas=np.array([faces[k].Area for k in keys])
    types=[type(faces[k].Surface) for k in keys]
    wires=np.array([len(faces[k].Wires) for k in keys])
    edges=np.array([len(faces[k].Edges) for k in keys])
    for face in shape.Faces:
        center=np.array(tuple(face.CenterOfMass));area=face.Area
        surface=type(face.Surface)
        compatible=(np.abs(areas-area)<1e-7*max(1.,area))&(np.linalg.norm(centers-center,axis=1)<1e-6)&(wires==len(face.Wires))&(edges==len(face.Edges))
        options=[keys[i] for i in np.flatnonzero(compatible) if keys[i] not in found and types[i]==surface]
        if len(options) != 1:
            raise ValueError('Correspondencia ambigua de caras después del cosido.')
        k = options[0]
        s = model.regions[k].surface
        if s.kind == 'cylinder':
            native = face.Surface
            u, v = face.ParameterRange[0], face.ParameterRange[2]
            radial = s.radial(_xyz(face.valueAt(u, v)))
            dot = _xyz(face.normalAt(u, v)) @ radial / s.radius
            if (abs(native.Radius-s.radius) > 1e-7 or abs(_xyz(native.Axis) @ s.axis) < 1.-1e-9
                    or np.linalg.norm(s.radial(_xyz(native.Center))) > 1e-7
                    or dot * (-1 if s.inward else 1) < 1.-1e-8):
                raise ValueError('Soporte u orientación cilíndrica incorrectos.')
        elif s.kind == 'bspline':
            verify_spline(s,face)
        elif s.kind in ('cone','sphere'):
            native = face.Surface
            u0,u1,v0,v1 = face.ParameterRange
            u,v = (u0+u1)/2., (v0+v1)/2.
            point = _xyz(face.valueAt(u,v))
            direction = point-s.origin
            if s.kind == 'cone':
                direction = s.radial(point)
                compatible = (abs(abs(native.SemiAngle)-s.semiangle) < 1e-8 and
                              abs(_xyz(native.Axis) @ s.axis) > 1.-1e-9 and
                              np.linalg.norm(_xyz(native.Apex)-s.apex) < 1e-6)
            else:
                compatible = (abs(native.Radius-s.radius) < 1e-7 and
                              np.linalg.norm(_xyz(native.Center)-s.origin) < 1e-7)
            if not compatible or (_xyz(face.normalAt(u,v)) @ direction < 0) != s.inward:
                raise ValueError('Soporte u orientación analítica incorrectos.')
        elif _xyz(face.normalAt(0., 0.)) @ s.normal < 1.-1e-9:
            raise ValueError('Orientación de cara incorrecta tras el cosido.')
        found[k] = face
        for e in face.Edges:
            buckets[e.hashCode()].append((k, e))
    for group in buckets.values():
        for (a, first), (b, second) in combinations(group, 2):
            if a != b and first.isSame(second):
                actual.add((min(a,b), max(a,b)))
    if actual != expected:
        raise ValueError('La incidencia de aristas no coincide con la malla.')
    return found


def build_mixed(model):
    import FreeCAD as App
    import Part
    patches, declined = {}, {}
    planes, mapping = subset(model, set(model.curved))
    assert np.array_equal(mapping, np.arange(len(mapping)))

    def adjust(xyz):
        for k in model.curved:
            try:
                builder = {'cylinder': cylinder_patch, 'bspline': spline_patch,
                           'cone': quadric_patch, 'sphere': quadric_patch}[model.regions[k].surface.kind]
                patches[k] = builder(model, k, App, Part, xyz)
            except Exception as exc:
                declined[k] = str(exc) or type(exc).__name__
        return max((patch.move for patch in patches.values()), default=0.)

    limits = boundaries(planes, adjust=adjust)
    if declined:
        return None, declined
    lookups = defaultdict(dict)
    for k, patch in patches.items():
        for chain in patch.chains:
            if chain.owner < 0:
                continue
            if chain.owner in patches:
                continue
            if chain.owner not in limits.rings:
                declined[k] = limits.issues.get(chain.owner, 'Contorno CAD inválido.')
                continue
            for vertex in chain.ids[1:]:
                lookups[chain.owner][vertex] = chain
    if declined:
        return None, declined
    if sum(len(r) for rings in limits.rings.values() for r in rings) > 12000:
        raise ValueError('Se superan los 12000 segmentos de contorno admitidos.')
    faces = {k: patch.face for k, patch in patches.items()}
    pool = {}
    for k, loops in limits.rings.items():
        region = model.regions[k]
        try:
            if lookups[k]:
                faces[k] = _plane(Part, App, region, loops, limits.xyz, lookups[k])
            else:
                faces[k] = _face(Part, App, region, loops, limits.xyz, pool)
        except Exception as exc:
            if lookups[k]:
                # Retry this plane with polygonal boundaries before discarding it.
                for i, patch in patches.items():
                    if any(ch.owner == k for ch in patch.chains):
                        declined[i] = str(exc)
            else:
                limits.issues[k] = str(exc)
    if declined:
        return None, declined
    complete = model.volume is not None and not len(model.pending) and len(faces) == len(model.regions)
    volume_samples = []
    shape = _assemble(App, Part, model, list(faces.values()), complete,volume_samples)
    matched = _match(model, faces, shape)
    forward, reverse, organic = [], [], {}
    labels = model.labels.copy()
    for k in limits.issues:
        labels[model.regions[k].indices] = -1
    for k, face in matched.items():
        measure = sample_analytic if k in patches or lookups[k] else sample_region
        try:
            a, b = measure(model, model.regions[k], face, Part)
            limit = model.settings.tolerance
            if model.regions[k].surface.kind == 'bspline':
                limit = model.settings.organic_tolerance
                organic[k] = (stats(a),stats(b))
            if max(stats(a).maximum, stats(b).maximum) > limit:
                raise ValueError('La desviación muestreada supera la tolerancia.')
        except Exception as exc:
            # A local measurement failure invalidates this support. For a
            # planar trim retry the original polygon before giving up the plane.
            reason = str(exc) or 'No se pudo muestrear la cara reconstruida.'
            if k in patches or not lookups[k]:
                declined[k] = reason
            else:
                for i, patch in patches.items():
                    if any(ch.owner == k for ch in patch.chains):
                        declined[i] = reason
            continue
        forward.extend(a)
        reverse.extend(b)
    if declined:
        return None, declined
    return Result('complete' if complete else 'partial', shape, labels,
                  coverage=sum(model.regions[k].area for k in faces) / model.area,
                  forward=stats(forward), reverse=stats(reverse),
                  volume=float(shape.Volume) if complete else None, issues=limits.issues,
                  move=limits.max_move, chord=limits.max_chord,
                  tolerance=float(shape.getTolerance(1)),organic=organic,volume_samples=tuple(volume_samples[1:]),
                  volume_method=volume_samples[0] if volume_samples else ""), {}
