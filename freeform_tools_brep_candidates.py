"""Local model selection on shared triangle IDs. No GUI or FreeCAD objects."""
from dataclasses import dataclass
import math
import numpy as np

from freeform_tools_brep_cylinder import fit_cylinder
from freeform_tools_brep_quadric import Samples, cone_fit, sphere_fit
from freeform_tools_brep_regions import Region, _components, _groups


@dataclass(frozen=True)
class Proposal:
    surface: object
    peak: float
    rms: float
    coverage: float
    complexity: float
    instability: float
    trim_cost: float

    def score(self, tolerance):
        # The dimensional guard is mandatory before comparing preferences.
        if self.peak > tolerance or not math.isfinite(self.peak+self.rms):
            return math.inf
        return ((.55*self.peak + .45*self.rms)/tolerance + .015*self.complexity
                + .06*self.instability + .1*self.trim_cost + 2*(1-self.coverage))


def best(proposals, tolerance):
    eligible = [q for q in proposals if math.isfinite(q.score(tolerance))]
    return min(eligible, key=lambda q:(q.score(tolerance),q.surface.kind), default=None)


def _cylinder(data, settings):
    return fit_cylinder(data.p, data.f, data.area, data.normals, data.ids, settings)


# The interface allows future fitters to return a different support and cost.
FITTERS = (('cylinders', _cylinder, 5), ('cones', cone_fit, 6), ('spheres', sphere_fit, 4))


def proposals(data, cfg, neighbors=(), plane=None):
    if plane is not None:
        d = (data.points-plane.origin) @ plane.normal
        yield Proposal(plane, plane.residual, float(np.sqrt(np.mean(d*d))), 1., 3., 0., 0.)
    for option, fit, complexity in FITTERS:
        if not getattr(cfg, option):
            continue
        surface = fit(data, cfg)
        if surface is None:
            continue
        # A sphere can meet any plane in a circle. Prefer end planes normal
        # to an axis or supported longitudinal cuts for ruled surfaces.
        oblique = 0
        if hasattr(surface, 'axis'):
            for neighbor in neighbors:
                dot = abs(float(neighbor.normal @ surface.axis))
                oblique += .01 < dot < .999
        trim = oblique/max(1, len(neighbors))
        stability = getattr(surface, 'stability', .1)
        unstable = min(1., .003/max(1e-8, stability))
        yield Proposal(surface, surface.facet, surface.rms, 1., complexity, unstable, trim)


def _alternative_groups(ids, links, cosine, size, normals, neighbors):
    """Retry a failed smooth group at sharper seams. Do not tile it into slivers."""
    a,b = links
    local = np.full(size, -1, dtype=int)
    local[ids] = np.arange(len(ids))
    valid = (local[a] >= 0) & (local[b] >= 0)
    if not valid.any():
        return
    u,v = local[a[valid]],local[b[valid]]
    dots = cosine[valid]
    seen = set()
    def cuts():
        for cut in (15.,8.,4.):
            yield dots > math.cos(math.radians(cut))
        # A tangential cylinder-to-cap join may have no sharp crease. Test
        # partitions parallel to a neighboring plane's normal, then require
        # independent global fits and an actual shared circle downstream.
        directions = []
        for plane in neighbors:
            axis = plane.normal
            if any(abs(axis@n) > .99999 for n in directions):
                continue
            directions.append(axis)
            parallel = np.abs(normals[ids] @ axis) < .002
            if .01 < parallel.mean() < .99:
                yield parallel[u] == parallel[v]
            if len(directions) >= 6:
                break
    for keep in cuts():
        labels = _components(len(ids),u[keep],v[keep])
        counts = np.bincount(labels)
        significant = counts >= max(8, .005*len(ids))
        if not 2 <= significant.sum() <= 16 or counts[significant].sum() < .98*len(ids):
            continue
        # Avoid refitting the same partition or accepting isolated fragments.
        signature = tuple(zip(np.flatnonzero(significant),counts[significant]))
        if signature in seen:
            continue
        seen.add(signature)
        yield [ids[g] for g in _groups(labels) if significant[labels[g[0]]]]


def select_regions(model, area, normals, a, b, gentle, cosines):
    cfg = model.settings
    labels = model.labels
    free = labels < 0
    links = gentle & free[a] & free[b]
    islands = _components(len(labels), a[links], b[links])
    sizes = np.bincount(islands, minlength=len(labels))
    eligible = np.flatnonzero(free & (sizes[islands] >= 6))
    # Preserve the planar prefix required by the contour builder. Reconsider
    # nontrivial approximate planar fits before committing an analytic type.
    promoted = []
    if cfg.cones or cfg.spheres:
        retained = []
        for region in model.regions:
            plane = region.surface
            if len(region.indices) >= 12 and plane.residual > max(1e-6, cfg.tolerance*.02):
                samples = Samples(model.points,model.faces,area,normals,region.indices)
                choice = best(proposals(samples,cfg,plane=plane),cfg.tolerance)
                if choice and choice.surface.kind != 'plane':
                    promoted.append(Region(region.indices,region.area,choice.surface))
                    continue
            labels[region.indices] = len(retained)
            retained.append(region)
        model.regions[:] = retained
    adjacency = {}
    for u,v in ((a,b),(b,a)):
        mask = free[u] & ~free[v]
        for group, owner in zip(islands[u[mask]], labels[v[mask]]):
            adjacency.setdefault(group,set()).add(owner)
    for region in promoted:
        labels[region.indices] = len(model.regions)
        model.regions.append(region)

    def evaluate(ids, neighbors):
        samples = Samples(model.points,model.faces,area,normals,ids)
        fits = list(proposals(samples,cfg,neighbors))
        pick = best(fits,cfg.tolerance)
        return pick, fits

    if not len(eligible):
        return
    for group in _groups(islands[eligible]):
        ids = eligible[group]
        neighbors = [model.regions[k].surface for k in adjacency.get(islands[ids[0]], ())
                     if k < len(model.regions) and model.regions[k].surface.kind == 'plane']
        pick, fits = evaluate(ids, neighbors)
        selected = [(ids,pick)] if pick else []
        # A sound support outside tolerance is not a reason to split chords.
        # Retry compound surfaces only where no global model is convincing.
        if not fits and (cfg.cones or cfg.spheres) and len(ids) >= 24:
            top = math.inf
            for partition in _alternative_groups(ids,(a,b),cosines,len(labels),normals,neighbors):
                batch = [(q,evaluate(q,neighbors)[0]) for q in partition]
                batch = [(q,c) for q,c in batch if c is not None]
                if not batch:
                    continue
                total = float(area[ids].sum())
                fraction = sum(area[q].sum() for q,c in batch)/total
                # Do not reinterpret a few narrow latitude strips of an
                # otherwise unsupported smooth patch as ruled surfaces.
                # This guard applies only to speculative secondary splits.
                if fraction < .55:
                    continue
                score = sum(area[q].sum()*c.score(cfg.tolerance) for q,c in batch)/total
                score += 2*(1.-fraction) + .01*len(batch)
                if score < top:
                    top, selected = score, batch
        if fits or selected:
            model.decisions.append((len(ids),tuple((q.surface.kind,q.peak,q.score(cfg.tolerance))
                                                   for q in fits),
                                    tuple(c.surface.kind for _,c in selected)))
        if not selected:
            model.rejected.extend(q.surface for q in fits)
        for q, choice in selected:
            if len(model.regions) >= 512:
                raise ValueError('Más de 512 regiones. Se interrumpe el análisis por seguridad.')
            labels[q] = len(model.regions)
            model.regions.append(Region(q, float(area[q].sum()), choice.surface))
