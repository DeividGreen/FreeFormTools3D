"""Analytic cylinder patches and their common trims with neighboring planes."""
from dataclasses import dataclass
import math
import numpy as np

from freeform_tools_brep_limits import _loops
from freeform_tools_brep_regions import Plane


@dataclass
class Chain:
    ids: list
    owner: int
    axial: bool
    plane: object = None
    edge: object = None


@dataclass
class Patch:
    face: object
    chains: list
    move: float


def _xyz(v):
    return np.array([v.x, v.y, v.z])


def _chains(model, k):
    """The cylinder must be an annulus or one strip with two generator cuts."""
    c = model.regions[k].surface
    edges = {}
    for a, b, i, j in model.borders.tolist():
        if i == k:
            edges[a, b] = j
        if j == k:
            edges[b, a] = i
    rings = list(_loops(list(edges)))
    if len(rings) not in (1, 2):
        raise ValueError('Topología de recorte cilíndrico no admitida.')
    result = []
    for loop in rings:
        keys = []
        for a, b in zip(loop, loop[1:] + loop[:1]):
            owner = edges[a, b]
            if owner >= 0:
                surface = model.joints.get((k,owner), model.regions[owner].surface)
                if surface.kind != 'plane':
                    raise ValueError('Intersección entre cilindros no admitida.')
                axial = abs(c.axis @ surface.normal) < .01
            else:
                d = model.points[b] - model.points[a]
                axial = abs(d @ c.axis) > .9999 * np.linalg.norm(d)
            keys.append((owner, axial))
        cuts = [i for i in range(len(loop)) if keys[i-1] != keys[i]]
        if not cuts:
            cuts = [0]
        for a, b in zip(cuts, cuts[1:] + [cuts[0]+len(loop)]):
            chain = (loop+loop[:b-len(loop)+1])[a:b+1] if b >= len(loop) else loop[a:b+1]
            result.append(Chain(chain, *keys[a], model.joints.get((k,keys[a][0]))))
    full = len(rings) == 2
    if (len(result) != (2 if full else 4) or sum(ch.axial for ch in result) != (0 if full else 2)
            or any((ch.ids[0] == ch.ids[-1]) != full for ch in result)):
        raise ValueError('Se requieren dos bordes transversales y, en sectores, dos generatrices.')
    return result


def _station(model, ch, cylinder):
    if ch.plane is not None:
        return ch.plane
    if ch.owner >= 0:
        return model.regions[ch.owner].surface
    # An existing open rim or an interface with pending triangles. This plane
    # defines only the trim. It must never generate a missing cap.
    p = model.points[ch.ids[:-1] if ch.ids[0] == ch.ids[-1] else ch.ids]
    origin = p.mean(axis=0)
    _, s, axes = np.linalg.svd(p-origin, full_matrices=False)
    if len(s) < 3 or s[1] < 1e-8:
        raise ValueError('Borde cilíndrico sin soporte plano fiable.')
    n = axes[-1]
    if np.linalg.norm(np.cross(n, cylinder.axis)) < 1e-6:
        n = cylinder.axis
    residual = float(np.abs((p-origin) @ n).max())
    if residual > model.settings.tolerance or abs(n @ cylinder.axis) < .01:
        raise ValueError('Borde cilíndrico sin soporte plano fiable.')
    return Plane(origin, n, residual, 0.)


def _height(c, plane, radial):
    return (plane.origin - c.origin - radial) @ plane.normal / (plane.normal @ c.axis)


def _generator(model, chain, c):
    radial = c.radial(model.points[chain.ids]).mean(axis=0)
    q = radial * (c.radius / np.linalg.norm(radial))
    if chain.owner >= 0:
        plane = model.regions[chain.owner].surface
        n = plane.normal
        offset = (plane.origin-c.origin) @ n
        if abs(n @ c.axis) * (c.high-c.low) > 2e-8 or abs(offset) > c.radius+1e-9:
            raise ValueError('El plano lateral no contiene una generatriz compatible.')
        perp = np.cross(c.axis, n)
        chord = math.sqrt(max(0., c.radius**2-offset**2))
        q = n*offset + math.copysign(chord, q @ perp)*perp
    return q


def _angles(radial, x, y):
    return np.unwrap(np.arctan2(radial @ y, radial @ x))


def cylinder_patch(model, k, app, part, xyz):
    """Make the trimmed support FIRST. Planar loops will reuse its actual edges."""
    c = model.regions[k].surface
    chains = _chains(model, k)
    ends = [ch for ch in chains if not ch.axial]
    sides = [ch for ch in chains if ch.axial]
    vec = lambda p: app.Vector(*p.tolist())
    support = part.Cylinder()
    support.Radius = c.radius
    support.Axis = vec(c.axis)
    support.Center = vec(c.origin)
    x = (_xyz(support.value(0., 0.))-c.origin) / c.radius
    y = np.cross(c.axis, x)
    move = 0.
    sweeps = []
    for ch in ends:
        plane = ch.plane = _station(model, ch, c)
        p = model.points[ch.ids]
        radial = c.radial(p)
        angles = _angles(radial, x, y)
        delta = np.diff(angles)
        sweep = float(angles[-1] - angles[0])
        if (np.max(np.abs(delta)) > math.radians(model.settings.cylinder_step)+1e-6
                or np.sum(np.abs(delta)) > abs(sweep) + 1e-4):
            raise ValueError('El recorte cilíndrico retrocede o presenta saltos angulares.')
        sweeps.append(sweep)
        radial *= c.radius / np.linalg.norm(radial, axis=1)[:, None]
        projected = c.origin + radial + _height(c, plane, radial)[:, None]*c.axis
        move = max(move, float(np.linalg.norm(projected-p, axis=1).max()))
    if sweeps[0]*sweeps[1] >= 0 or abs(sum(sweeps))*c.radius > 4*model.settings.tolerance:
        raise ValueError('Cobertura angular incompatible entre los extremos.')
    ends.sort(key=lambda ch: float((model.points[ch.ids].mean(axis=0)-c.origin) @ c.axis))
    lower, upper = [ch.plane for ch in ends]
    tau = 2*math.pi
    start, span = 0., tau
    if sides:
        q = [_generator(model, ch, c) for ch in sides]
        u = [math.atan2(v@y, v@x) for v in q]
        # Use the observed unwrapped rim, including sectors larger than 180°.
        angles = _angles(c.radial(model.points[ends[0].ids]), x, y)
        v = ends[0].ids[0 if angles[0] < angles[-1] else -1]
        first = next(i for i, ch in enumerate(sides) if v in (ch.ids[0], ch.ids[-1]))
        start, span = u[first], (u[1-first]-u[first]) % tau
        if abs(span-abs(angles[-1]-angles[0]))*c.radius > 2*model.settings.tolerance:
            raise ValueError('Sector angular incompatible con las generatrices.')
        for ch, radial in zip(sides, q):
            r = c.radial(model.points[ch.ids])
            move = max(move, float(np.linalg.norm(r-radial, axis=1).max()))
            for vertex in (ch.ids[0], ch.ids[-1]):
                plane = next(e.plane for e in ends if vertex in (e.ids[0], e.ids[-1]))
                point = c.origin + radial + _height(c, plane, radial)*c.axis
                move = max(move, float(np.linalg.norm(model.points[vertex]-point)))
                xyz[vertex] = point
    elif abs(abs(sweeps[0])-tau) > 1e-6:
        raise ValueError('La banda periódica no da una vuelta completa.')
    if move > model.settings.tolerance:
        raise ValueError('La desviación de los recortes cilíndricos supera la tolerancia.')
    offsets = []
    cuts = []
    for sign, plane in ((1, lower), (-1, upper)):
        height = _height(c, plane, np.zeros(3))
        slope = np.linalg.norm(np.cross(c.axis, plane.normal)) / abs(c.axis @ plane.normal)
        if slope*c.radius <= 1e-9:
            offsets.append(height)
        else:
            offsets.append(height - sign*(slope*c.radius + c.radius))
            cuts.append(plane)
    if offsets[0] >= offsets[1]:
        raise ValueError('Los límites axiales se cruzan.')
    face = support.toShape(start, start+span, *map(float, offsets))
    radial = c.radius*(x*math.cos(start+.5*span) + y*math.sin(start+.5*span))
    inside = c.origin + radial + .5*(_height(c, lower, radial) + _height(c, upper, radial))*c.axis
    for plane in cuts:
        # OCCT returns a real ellipse on the cylinder, including seam pcurves.
        size = 4*(c.radius + max(abs(v) for v in offsets) + np.linalg.norm(plane.origin-c.origin))
        cutting = part.Plane(vec(plane.origin), vec(plane.normal)).toShape(-size, size, -size, size)
        clipped = face.common(cutting.makeHalfSpace(vec(inside)))
        if len(clipped.Faces) != 1:
            raise ValueError('El recorte oblicuo genera varias caras o ninguna.')
        face = clipped.Faces[0]
    if not face.isValid() or type(face.Surface).__name__ != 'Cylinder':
        raise ValueError('Superficie cilíndrica recortada inválida.')
    mid = start + .5*span
    if (face.normalAt(mid, 0.).dot(vec(radial)) < 0) != c.inward:
        face.reverse()
    lines = [e for e in face.Edges if type(e.Curve).__name__ in ('Line', 'LineSegment')]
    rims = [e for e in face.Edges if type(e.Curve).__name__ in ('Circle', 'Ellipse')]
    if len(rims) != 2 or len(lines) != (2 if sides else 1) or len(face.Edges) != len(rims)+len(lines):
        raise ValueError('Costura o recorte cilíndrico ambiguo.')
    for ch in ends:
        ch.edge = min(rims, key=lambda e: abs((_xyz(e.CenterOfMass)-ch.plane.origin) @ ch.plane.normal))
    if ends[0].edge.isSame(ends[1].edge):
        raise ValueError('Extremos cilíndricos ambiguos.')
    for ch in sides:
        ch.edge = min(lines, key=lambda e: np.linalg.norm(c.radial(_xyz(e.CenterOfMass))-c.radial(xyz[ch.ids[0]])))
    return Patch(face, chains, move)
