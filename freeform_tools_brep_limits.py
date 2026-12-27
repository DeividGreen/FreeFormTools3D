"""Shared planar boundaries. Vertices keep their input IDs, never spatially welded."""
from collections import defaultdict
from dataclasses import dataclass
import math

import numpy as np


@dataclass
class Limits:
    xyz: np.ndarray
    rings: dict
    issues: dict
    max_move: float
    max_chord: float


def _corners(model):
    """Minimum displacement subject to ALL incident plane equations."""
    owners = defaultdict(set)
    for a, b, left, right in model.borders.tolist():
        for owner in (left, right):
            if owner >= 0:
                owners[a].add(owner)
                owners[b].add(owner)
    groups = defaultdict(list)
    for vertex, planes in owners.items():
        groups[tuple(sorted(planes))].append(vertex)
    xyz = model.points.copy()
    issues = {}
    worst = 0.
    for ids, vertices in groups.items():
        surfaces = [model.regions[k].surface for k in ids]
        normals = np.array([s.normal for s in surfaces])
        points = xyz[vertices]
        rhs = np.column_stack([(s.origin - points) @ s.normal for s in surfaces])
        shifts = rhs @ np.linalg.pinv(normals, rcond=1e-10).T
        move = float(np.max(np.linalg.norm(shifts, axis=1)))
        if (not np.isfinite(move) or move > model.settings.tolerance
                or np.max(np.abs(shifts @ normals.T - rhs)) > 1e-8):
            for k in ids:
                issues[k] = 'Intersección de planos incompatible con la tolerancia.'
        else:
            xyz[vertices] += shifts
            worst = max(worst, move)
    return xyz, issues, worst


def _loops(edges):
    successor = dict(edges)
    if not edges or len(successor) != len(edges) or set(successor) != set(successor.values()):
        raise ValueError('Contorno abierto, ramificado o con contacto puntual.')
    while successor:
        start = next(iter(successor))
        ring = [start]
        current = successor.pop(start)
        while current != start:
            ring.append(current)
            current = successor.pop(current)
        if len(ring) < 3:
            raise ValueError('Contorno degenerado.')
        yield ring


def _reduce(chain, xyz, original, cfg, pending):
    """Canonical RDP. Reject backtracking and retain corners sharper than angle."""
    keep = {0, len(chain) - 1}
    work = [(0, len(chain) - 1)]
    worst = 0.
    cosine = math.cos(math.radians(cfg.angle))
    while work:
        a, b = work.pop()
        if b <= a + 1:
            continue
        ids = chain[a:b + 1]
        q = xyz[ids]
        d = q[-1] - q[0]
        length = np.linalg.norm(d)
        if length < 1e-10:
            raise ValueError('Extremos coincidentes en una cadena de aristas.')
        unit = d / length
        steps = np.diff(q, axis=0)
        along = steps @ unit
        bad = np.flatnonzero(along < np.linalg.norm(steps, axis=1) * cosine)
        offsets = original[ids[1:-1]] - q[0]
        foot = np.clip(offsets @ unit, 0., length)
        errors = np.linalg.norm(offsets - foot[:, None] * unit, axis=1)
        scores = errors / cfg.tolerance
        if pending:
            # Retain polygonal samples on the interface with an unknown
            # surface. Only simplify straight runs on the projected boundary.
            v = q[1:-1] - q[0]
            lateral = np.linalg.norm(v - (v @ unit)[:, None] * unit, axis=1)
            scores = np.maximum(scores, lateral / 1e-8)
        peak = int(np.argmax(scores))
        if scores[peak] <= 1 and not len(bad):
            worst = max(worst, float(errors[peak]))
            continue
        split = peak + a + 1
        if len(bad) and scores[peak] <= 1:
            split = min(b - 1, a + int(bad[len(bad) // 2]) + 1)
        keep.add(split)
        work.extend(((a, split), (split, b)))
    return [chain[i] for i in sorted(keep)], worst


def _simplify(ring, junctions, xyz, model, cache, pending):
    # Shared chains have fixed junctions and are simplified once in the same
    # direction for both faces. Give a free cycle two deterministic anchors.
    anchors = [i for i, v in enumerate(ring) if v in junctions]
    if len(anchors) < 2:
        first = anchors[0] if anchors else ring.index(min(ring))
        distance = np.linalg.norm(xyz[ring] - xyz[ring[first]], axis=1)
        other = min(np.flatnonzero(distance == distance.max()), key=ring.__getitem__)
        anchors = sorted((first, int(other)))
    result = []
    worst = 0.
    for a, b in zip(anchors, anchors[1:] + [anchors[0] + len(ring)]):
        chain = ring[a:b + 1] if b < len(ring) else ring[a:] + ring[:b - len(ring) + 1]
        reverse = chain[0] > chain[-1]
        key = tuple(reversed(chain)) if reverse else tuple(chain)
        if key not in cache:
            border = tuple(sorted(key[:2])) in pending
            cache[key] = _reduce(list(key), xyz, model.points, model.settings, border)
        reduced, error = cache[key]
        worst = max(worst, error)
        result.extend((reduced[::-1] if reverse else reduced)[:-1])
    if len(result) < 3 or len(set(result)) != len(result):
        raise ValueError('El contorno simplificado pierde su topología.')
    return result, worst


def signed_area(points, normal):
    q = points - points[0]
    return float(np.sum(np.cross(q, np.roll(q, -1, axis=0)), axis=0) @ normal) * .5


def boundaries(model, adjust=None):
    xyz, issues, move = _corners(model)
    if adjust is not None:
        move = max(move, adjust(xyz))
    by_region = defaultdict(list)
    degree = defaultdict(int)
    pairs = defaultdict(set)
    pending = set()
    for a, b, left, right in model.borders.tolist():
        if -1 in (left, right):
            pending.add(tuple(sorted((a, b))))
        if left >= 0:
            by_region[left].append((a, b))
        if right >= 0:
            by_region[right].append((b, a))
        for vertex in (a, b):
            degree[vertex] += 1
            pairs[vertex].add(tuple(sorted((left, right))))
    junctions = {v for v in degree if degree[v] != 2 or len(pairs[v]) != 1}
    rings, cache = {}, {}
    chord = 0.
    for k, region in enumerate(model.regions):
        if k in issues:
            continue
        try:
            normal = region.surface.normal
            loops = []
            for ring in _loops(by_region[k]):
                reduced, error = _simplify(ring, junctions, xyz, model, cache, pending)
                chord = max(chord, error)
                area = signed_area(xyz[reduced], normal)
                if abs(area) <= 1e-12 or area * signed_area(model.points[ring], normal) <= 0:
                    raise ValueError('El contorno cambia de orientación o pierde área.')
                loops.append((area, reduced))
            if sum(area > 0 for area, _ in loops) != 1:
                raise ValueError('Se requiere un contorno exterior único por región.')
            rings[k] = [r for _, r in sorted(loops, reverse=True)]
        except ValueError as exc:
            issues[k] = str(exc)
    return Limits(xyz, rings, issues, move, chord)
