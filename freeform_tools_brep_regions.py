"""Indexed mesh segmentation. Distances are in mm. No FreeCAD or GUI imports."""
from dataclasses import dataclass, field
import math
from time import perf_counter

import numpy as np

from freeform_tools_mesh_ffd import arrays, edge_data


@dataclass(frozen=True)
class Settings:
    tolerance: float = 0.01
    angle: float = 1.0
    cylinders: bool = True
    cylinder_step: float = 24.
    balance_radius: bool = False
    cones: bool = True
    spheres: bool = True
    freeform: bool = False
    organic_tolerance: float = .1
    uv_freeform: bool = False

    def __post_init__(self):
        if not (1e-6 <= self.tolerance <= 100 and 0.01 <= self.angle <= 15):
            raise ValueError('Tolerancia de 0,000001 a 100 mm y ángulo de 0,01 a 15 grados.')
        if not 3. <= self.cylinder_step <= 35.:
            raise ValueError('Paso angular cilíndrico entre 3 y 35 grados.')
        if not 1e-6 <= self.organic_tolerance <= 100.:
            raise ValueError('Tolerancia orgánica de 0,000001 a 100 mm.')


@dataclass(frozen=True)
class Plane:
    origin: np.ndarray
    normal: np.ndarray
    residual: float
    angle: float
    kind = 'plane'


@dataclass(frozen=True)
class Region:
    # IDs refer to the unmodified input, even for partial results.
    indices: np.ndarray
    area: float
    surface: object


@dataclass
class Analysis:
    points: np.ndarray
    faces: np.ndarray
    settings: Settings
    regions: list
    labels: np.ndarray
    area: float
    volume: object
    euler: int
    # (start vertex, end vertex, left region, right region)
    # -1 = pending triangle, -2 = open mesh boundary
    borders: np.ndarray
    reasons: dict
    seconds: float
    rejected: list = field(default_factory=list)
    decisions: list = field(default_factory=list)
    joints: dict = field(default_factory=dict)
    freeform_issues: list = field(default_factory=list)
    closed_atlas: object = None
    closed_atlas_angle: float = 0.

    @property
    def cylinders(self):
        return [k for k, r in enumerate(self.regions) if r.surface.kind == 'cylinder']

    @property
    def curved(self):
        return [k for k, r in enumerate(self.regions) if r.surface.kind != 'plane']

    @property
    def pending(self):
        return np.flatnonzero(self.labels < 0)

    @property
    def coverage(self):
        return sum(r.area for r in self.regions) / self.area


def _components(count, a, b):
    """Vectorised union by minimum label with path compression, no SciPy."""
    parent = np.arange(count)
    while len(a):
        u, v = parent[a], parent[b]
        active = u != v
        if not active.any():
            break
        a, b = a[active], b[active]
        u, v = u[active], v[active]
        np.minimum.at(parent, np.maximum(u, v), np.minimum(u, v))
        while True:
            shortened = parent[parent]
            if np.array_equal(shortened, parent):
                break
            parent = shortened
    return parent


def _groups(labels):
    order = np.argsort(labels, kind='stable')
    starts = np.r_[0, np.flatnonzero(np.diff(labels[order])) + 1, len(order)]
    for i, j in zip(starts[:-1], starts[1:]):
        yield order[i:j]


def _topology(p, f):
    """Oriented manifold with boundary. Check vertex fans as well as edge valence."""
    directed, edges, index, counts = edge_data(f)
    if np.any(counts > 2) or len(np.unique(np.sort(f, axis=1), axis=0)) != len(f):
        raise ValueError('Triángulos repetidos o aristas con más de dos caras.')
    order = np.argsort(index.ravel(), kind='stable')
    first = order[np.cumsum(counts) - counts]
    double = counts == 2
    i, j = first[double], order[np.cumsum(counts)[double] - 1]
    if np.any(directed[i, 0] != directed[j, 1]):
        raise ValueError('Orientación incoherente entre triángulos vecinos.')
    # An incident face corner belongs to exactly one connected fan per vertex.
    ni = i - i % 3 + (i + 1) % 3
    nj = j - j % 3 + (j + 1) % 3
    fans = _components(f.size, np.r_[i, ni], np.r_[nj, j])
    used = len(np.unique(f))
    if len(np.unique(fans)) != used or used != len(p):
        raise ValueError('Hay vértices sin usar o con abanicos desconectados.')
    volume = None
    if double.all():
        q = p[f] - p.mean(axis=0)
        flux = np.einsum('ij,ij->i', q[:, 0], np.cross(q[:, 1], q[:, 2])) / 6
        shells = _components(len(f), i // 3, j // 3)
        if any(flux[ids].sum() <= 1e-12 for ids in _groups(shells)):
            raise ValueError('La malla cerrada debe estar orientada hacia fuera.')
        volume = float(flux.sum())
    return directed, i, j, first[~double], volume, used - len(edges) + len(f)


def _coherent_bend(x, residuals, weights, tol):
    """A systematic quadratic sag is suspect even when it fits the mm budget."""
    if len(x) < 12 or np.max(np.abs(residuals)) < max(1e-8, min(1e-4, tol * .02)):
        return False
    # Normalise in-plane coordinates before comparing linear and quadratic fits.
    u, v = (x / np.maximum(np.ptp(x, axis=0), 1e-14)).T
    design = np.column_stack((np.ones(len(u)), u, v, u*u, v*v, u*v))
    w = np.sqrt(weights)
    target = residuals * w
    fit, _, rank, _ = np.linalg.lstsq(design * w[:, None], target, rcond=None)
    error = (design @ fit - residuals) * w
    return rank >= 4 and error @ error < .1 * (target @ target)


def _plane(p, f, area, normals, ids, cfg):
    """Area-weighted TLS with bounded influence, then strict checks on ALL data."""
    vertices, inv = np.unique(f[ids], return_inverse=True)
    pts = p[vertices]
    weights = np.bincount(inv.ravel(), weights=np.repeat(area[ids], 3))
    weights /= weights.sum()
    w = weights
    for _ in range(3):
        origin = pts[0] + np.einsum('i,ij->j', w, pts - pts[0])
        delta = pts - origin
        values, axes = np.linalg.eigh((delta.T * w) @ delta)
        if values[1] <= 1e-20:
            return None
        normal = axes[:, 0]
        distances = delta @ normal
        worst = float(np.max(np.abs(distances)))
        if worst < cfg.tolerance * .5:
            break
        w = weights / np.maximum(1., np.abs(distances) / (cfg.tolerance * .5))
        w /= w.sum()
    if normal @ normals[ids[0]] < 0:
        normal = -normal
    cosine = float(np.min(normals[ids] @ normal))
    angle = math.degrees(math.acos(np.clip(cosine, -1., 1.)))
    if worst > cfg.tolerance or angle > cfg.angle:
        return None
    if _coherent_bend(delta @ axes[:, 1:], distances, weights, cfg.tolerance):
        return None
    return Plane(origin, normal, worst, angle)


def _surrounded_planes(curved, candidate, sizes, normals, a, b, gentle):
    """Keep broad flat islands bounded by bends in two independent directions.

    A subdivided chord strip has neighboring normals turning along one
    direction only. A planar end surrounded by a slope has two.
    """
    boundary = gentle & (candidate[a] != candidate[b])
    left = np.r_[a[boundary], b[boundary]]
    right = np.r_[b[boundary], a[boundary]]
    eligible = np.flatnonzero(curved[left] & (sizes[candidate[left]] >= 4))
    if not len(eligible):
        return
    recovered = np.zeros(len(candidate), bool)
    for group in _groups(candidate[left[eligible]]):
        if len(group) < 6:
            continue
        indices = eligible[group]
        n = normals[left[indices]]
        axis = n.mean(axis=0)
        if np.linalg.norm(axis) < .99999:
            continue
        axis /= np.linalg.norm(axis)
        adjacent = normals[right[indices]]
        tilt = adjacent - (adjacent @ axis)[:, None]*axis
        values = np.linalg.eigvalsh(tilt.T @ tilt / len(indices))
        if values[1] > .01 and values[1] > .15*values[2]:
            recovered[candidate[left[indices[0]]]] = True
    curved[recovered[candidate]] = False


def analyze(points, faces, settings=Settings()):
    """Flood only proposes candidates. A single global fit must explain a region."""
    start = perf_counter()
    if not np.issubdtype(np.asarray(faces).dtype, np.integer):
        raise ValueError('Los índices de los triángulos deben ser enteros.')
    p, f = arrays(points, faces)
    p, f = p.copy(), f.copy()
    p.flags.writeable = f.flags.writeable = False
    t = p[f]
    normals = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    area = np.linalg.norm(normals, axis=1) * .5
    if not np.isfinite(area).all() or np.any(area <= 5e-15):
        raise ValueError('La malla contiene triángulos degenerados.')
    normals /= 2 * area[:, None]
    directed, i, j, outer, volume, euler = _topology(p, f)
    a, b = i // 3, j // 3
    cosines = np.einsum('ij,ij->i', normals[a], normals[b])
    near = cosines >= math.cos(math.radians(2 * settings.angle))
    candidate = _components(len(f), a[near], b[near])
    # A succession of shallow dihedrals can be tessellated curvature even
    # when each strip is EXACTLY planar. Keep such bands for future fitters.
    gentle = cosines >= math.cos(math.radians(35))
    bands = _components(len(f), a[gentle], b[gentle])
    seeds = candidate == np.arange(len(f))
    count = np.bincount(bands[seeds], minlength=len(f))
    curved = count[bands] >= 3
    sizes = np.bincount(candidate, minlength=len(f))
    if (settings.cylinders or settings.cones or settings.spheres) and curved.any():
        _surrounded_planes(curved, candidate, sizes, normals, a, b, gentle)
    # A triangular end cap is admissible when braced by planar groups.
    # An arbitrary collection of isolated facets is not evidence of planes.
    support = np.zeros(len(f), dtype=np.int64)
    for left, right in ((a, b), (b, a)):
        braced = (sizes[candidate[right]] > 1) & ~curved[right] & ~gentle
        support += np.bincount(left[braced], minlength=len(f))
    isolated = (sizes[candidate] == 1) & (support < 2)
    if settings.cones and isolated.any():
        # A triangular sector cut can meet one cap, one ruled fan and the
        # opposite cut. Still require independent groups across sharp edges.
        band_size = np.bincount(bands,minlength=len(f))
        for left,right in ((a,b),(b,a)):
            fan = ~gentle & (band_size[bands[right]] >= 8) & (sizes[candidate[right]] == 1)
            isolated[left[fan & (support[left] > 0)]] = False
    labels = np.full(len(f), -1, dtype=np.int64)
    reasons = {'bend': int(curved.sum()), 'isolated': int((isolated & ~curved).sum()), 'fit': 0}
    regions = []
    eligible = np.flatnonzero(~(curved | isolated))
    if len(eligible):
        for group in _groups(candidate[eligible]):
            ids = eligible[group]
            plane = _plane(p, f, area, normals, ids, settings)
            if plane is None:
                reasons['fit'] += len(ids)
                continue
            if len(regions) >= 512:
                raise ValueError('Más de 512 regiones. Se interrumpe el análisis por seguridad.')
            labels[ids] = len(regions)
            regions.append(Region(ids, float(area[ids].sum()), plane))
    model = Analysis(p, f, settings, regions, labels, float(area.sum()), volume,
                     euler, None, reasons, 0.)
    if settings.cylinders or settings.cones or settings.spheres:
        from freeform_tools_brep_candidates import select_regions
        select_regions(model, area, normals, a, b, gentle, cosines)
    def borders():
        split = labels[a] != labels[b]
        h = np.r_[i[split], outer]
        edges = np.column_stack((directed[h], labels[h // 3],
                                 np.r_[labels[b[split]], np.full(len(outer), -2, dtype=int)]))
        return edges[np.any(edges[:, 2:] >= 0, axis=1)]

    model.borders = borders()
    if model.cylinders:
        from freeform_tools_brep_cylinder import align_caps
        align_caps(model, area, normals)
    if any(r.surface.kind in ('cone','sphere') for r in model.regions):
        from freeform_tools_brep_stations import reconcile
        reconcile(model, area, normals)
    if settings.freeform and np.any(labels < 0):
        from freeform_tools_brep_freeform import extend
        from freeform_tools_brep_closed import extend_closed
        if not extend_closed(model,area):
            extend(model, area, normals, directed, i, j, outer)
        model.borders = borders()
    if settings.cylinders or settings.cones or settings.spheres or settings.freeform:
        pending = labels < 0
        reasons.update(bend=int((pending & curved).sum()),
                       isolated=int((pending & isolated & ~curved).sum()),
                       fit=int((pending & ~(curved | isolated)).sum()))
    model.seconds = perf_counter() - start
    return model
