"""Deterministic, directed surface samples. These are NOT Hausdorff bounds."""
from dataclasses import dataclass
import math
import numpy as np


@dataclass(frozen=True)
class Stats:
    count: int
    maximum: float
    rms: float


def stats(values):
    d = np.asarray(values, dtype=float)
    if not d.size or not np.isfinite(d).all() or d.min() < 0:
        raise ValueError('Muestras de distancia no válidas.')
    return Stats(len(d), float(d.max()), math.sqrt(float(d @ d) / len(d)))


def _distance(q, triangles):
    """Distance to closed triangles including edges, not just nearest vertices."""
    a, b, c = triangles.transpose(1, 0, 2)
    dot = lambda x, y: np.einsum('ij,ij->i', x, y)
    n = np.cross(b - a, c - a)
    nn = dot(n, n)
    h = dot(q - a, n)
    best = np.full(len(a), np.inf)
    inside = np.ones(len(a), bool)
    for start, end in ((a, b), (b, c), (c, a)):
        u, v = end - start, q - start
        t = np.clip(dot(u, v) / dot(u, u), 0., 1.)
        w = v - u * t[:, None]
        best = np.minimum(best, dot(w, w))
        inside &= dot(np.cross(u, v), n) >= 0
    return math.sqrt(float(np.min(np.where(inside, h*h / nn, best))))


class TriangleSearch:
    """AABB pruning using an actual triangle distance as upper bound."""
    def __init__(self, triangles):
        self.triangles = triangles
        self.lo = triangles.min(axis=1)
        self.hi = triangles.max(axis=1)

    def distance(self, q):
        if len(self.triangles) <= 64:
            return _distance(q, self.triangles)
        delta = np.maximum(0., np.maximum(self.lo - q, q - self.hi))
        squared = np.einsum('ij,ij->i', delta, delta)
        seed = int(np.argmin(squared))
        upper = _distance(q, self.triangles[seed:seed+1])
        ids = np.flatnonzero(squared <= (upper + 1e-12)**2)
        return min(upper, _distance(q, self.triangles[ids])) if len(ids) else upper


def _subset(items, limit):
    if len(items) <= limit:
        return items
    return items[np.linspace(0, len(items)-1, limit, dtype=int)]


def _samples(triangles):
    selected = _subset(triangles, 64)
    center = selected.mean(axis=1)
    pairs = (selected + np.roll(selected, 1, axis=1)) * .5
    inner = (selected + center[:, None, :]) * .5
    return np.unique(np.vstack((center, selected.reshape(-1, 3),
                                pairs.reshape(-1, 3), inner.reshape(-1, 3))), axis=0)


def trimmed_distances(points, edges, normal):
    """Linear wires on a plane. Even/odd crossing includes all inner trims."""
    origin = edges[0, 0]
    tangent = edges[0, 1] - origin
    tangent /= np.linalg.norm(tangent)
    frame = np.array([tangent, np.cross(normal, tangent)])
    a, b = ((edges-origin) @ frame.T).transpose(1, 0, 2)
    d = b - a
    dd = np.einsum('ij,ij->i', d, d)
    if np.any(dd <= 0):
        raise ValueError('Segmento de longitud nula en el contorno final.')
    local = points-origin
    height = np.abs(local @ normal)
    uv = local @ frame.T
    width = max(1, 50000 // len(edges))
    for first in range(0, len(uv), width):
        batch = uv[first:first+width, None, :]
        offset = batch - a
        crosses = (a[:, 1] > batch[:, :, 1]) != (b[:, 1] > batch[:, :, 1])
        cross = d[:, 0]*offset[:, :, 1] - d[:, 1]*offset[:, :, 0]
        outside = ~np.logical_xor.reduce(crosses & ((cross > 0) == (d[:, 1] > 0)), axis=1)
        if outside.any():
            v = offset[outside]
            t = np.clip(np.einsum('ijk,jk->ij', v, d) / dd, 0., 1.)
            v -= t[:, :, None] * d
            lateral = np.linalg.norm(v, axis=2).min(axis=1)
            ids = first + np.flatnonzero(outside)
            height[ids] = np.hypot(height[ids], lateral)
    return height


def sample_region(model, region, face, part):
    """Compare corresponding trimmed faces, excluding unsupported triangles."""
    triangles = model.points[model.faces[region.indices]]
    p, f = face.tessellate(max(1e-5, model.settings.tolerance * .25))
    if not len(f):
        raise ValueError('No se pudo muestrear la cara reconstruida.')
    output = np.array([(v.x, v.y, v.z) for v in p])[np.asarray(f, dtype=int)]
    # Sample actual linear trimmed boundaries, including holes.
    boundary = np.array([[(v.Point.x, v.Point.y, v.Point.z) for v in e.Vertexes]
                         for e in face.Edges])
    edges = _subset(boundary, 96)
    reverse = np.unique(np.vstack((_samples(output), edges.reshape(-1, 3),
                                   edges.mean(axis=1))), axis=0)
    search = TriangleSearch(triangles)
    source = _samples(triangles)
    n = face.normalAt(0., 0.)
    forward = trimmed_distances(source, boundary, np.array([n.x, n.y, n.z]))
    # Independent OCCT spot checks include the largest estimated error.
    for i in np.unique(np.r_[_subset(np.arange(len(source)), 7), np.argmax(forward)]):
        exact = float(part.Vertex(*map(float, source[i])).distToShape(face)[0])
        if not math.isfinite(exact) or abs(exact - forward[i]) > 2.1e-7:
            raise ValueError('Las distancias al contorno no concuerdan con OCCT.')
        forward[i] = max(exact, forward[i])
    return forward, [search.distance(q) for q in reverse]


def sample_analytic(model, region, face, part):
    """Both directions on the final trimmed BRep, including curved holes.

    Tessellation supplies seeds only. Reverse samples are real face points
    returned by OCCT, never unprojected centroids of curved surface chords.
    """
    if getattr(region.surface,'periodic',False):
        from freeform_tools_brep_periodic import sample_band
        return sample_band(model,region,face)
    triangles = model.points[model.faces[region.indices]]
    source = _samples(triangles)
    witness = getattr(region.surface, 'witness', None)
    if witness is not None:
        source = np.vstack((source,witness))
    forward = [float(part.Vertex(*map(float, q)).distToShape(face)[0]) for q in source]
    points, facets = face.tessellate(max(1e-4, model.settings.tolerance * .5))
    if not len(facets):
        raise ValueError('No se pudo muestrear la cara reconstruida.')
    vertices = np.array([(v.x, v.y, v.z) for v in points])
    seeds = _samples(vertices[np.asarray(facets, dtype=int)])
    reverse = []
    if witness is not None:
        _, pairs, _ = part.Vertex(*map(float,witness)).distToShape(face)
        if pairs:
            v = pairs[0][1]
            reverse.append((v.x,v.y,v.z))
    for q in seeds:
        _, pairs, _ = part.Vertex(*map(float, q)).distToShape(face)
        if not pairs:
            raise ValueError('No se pudo proyectar una muestra al recorte CAD.')
        v = pairs[0][1]
        reverse.append((v.x, v.y, v.z))
    for e in face.Edges:
        if e.Length <= 1e-9:
            reverse.extend((v.Point.x, v.Point.y, v.Point.z) for v in e.Vertexes)
            continue
        n = 65 if type(e.Curve).__name__ in ('Circle', 'Ellipse','BSplineCurve') else 5
        reverse.extend((v.x, v.y, v.z) for v in e.discretize(Number=n))
    if region.surface.kind == 'bspline':
        # Also cover every span of a locally refined control net.
        def stations(knots):
            return np.sort(np.r_[knots, (np.array(knots[:-1])+knots[1:])*.5])
        us, vs = map(stations,region.surface.knots)
        for u in us:
            for v in vs:
                point = face.valueAt(float(u),float(v))
                reverse.append((point.x,point.y,point.z))
    search = TriangleSearch(triangles)
    return forward, [search.distance(q) for q in np.unique(reverse, axis=0)]
