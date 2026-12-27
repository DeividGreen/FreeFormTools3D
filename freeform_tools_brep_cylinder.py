"""Connected constant-radius candidates. Pure NumPy, in global mm coordinates."""
from dataclasses import dataclass, replace
import math
import numpy as np


@dataclass(frozen=True)
class Cylinder:
    origin: np.ndarray
    axis: np.ndarray
    radius: float
    fitted_radius: float
    fitted_residual: float
    residual: float
    rms: float
    facet: float
    raw_facet: float
    angle: float
    inward: bool
    sweep: float
    low: float
    high: float
    kind = 'cylinder'

    def radial(self, p):
        d = p - self.origin
        return d - (d @ self.axis)[..., None] * self.axis


def basis(axis):
    x = np.cross(axis, np.eye(3)[np.argmin(np.abs(axis))])
    x /= np.linalg.norm(x)
    return np.array([x, np.cross(axis, x)])


def _circle(p, axis, w):
    frame = basis(axis)
    uv = p @ frame.T
    design = np.column_stack((2*uv, np.ones(len(uv))))
    sol, _, rank, _ = np.linalg.lstsq(design * w[:, None], (uv*uv).sum(axis=1)*w, rcond=None)
    if rank != 3:
        return None
    r2 = sol[2] + sol[:2] @ sol[:2]
    if r2 <= 0:
        return None
    return sol[:2] @ frame, math.sqrt(r2)


def _refine(p, axis, weights, fixed=False):
    """Geometric least squares on offsets, two tilts and radius, in a local frame."""
    w = np.sqrt(weights / weights.sum())
    guess = _circle(p, axis, w)
    if guess is None:
        return None
    center, radius = guess
    for _ in range(8):
        d = p - center
        z = d @ axis
        frame = basis(axis)
        uv = d @ frame.T
        radii = np.linalg.norm(uv, axis=1)
        if radii.min() < 1e-10:
            return None
        radial = uv / radii[:, None]
        err = radii - radius
        mat = np.column_stack((radial, np.ones(len(p))))
        if not fixed:
            mat = np.column_stack((mat, radial * z[:, None]))
        # Limit the influence of occasional points introduced on a chord.
        scale = max(1e-9, 2.5 * float(np.median(np.abs(err))))
        weight = w / np.sqrt(np.maximum(1., np.abs(err)/scale))
        delta, _, rank, _ = np.linalg.lstsq(mat * weight[:, None], err*weight, rcond=1e-9)
        if rank != mat.shape[1]:
            return None
        center += delta[:2] @ frame
        radius += delta[2]
        if not fixed:
            axis = axis + delta[3:] @ frame
            axis /= np.linalg.norm(axis)
            center -= axis * (center @ axis)
        if radius <= 1e-8 or not np.isfinite(radius):
            return None
        if np.max(np.abs(delta)) < 1e-11:
            break
    return center, axis, float(radius)


def _range(radial, faces):
    """Exact radial extrema on projected triangles away from the axis.

    The minimum of the norm on a convex triangle lies on its boundary
    unless the projection contains the origin (excluded by the angular test).
    """
    r = np.linalg.norm(radial, axis=1)
    if r.min() <= 1e-10:
        return None
    lo = float(r.min())
    smallest = 1.
    for i in range(3):
        q = radial[faces[:, i]]
        other = radial[faces[:, (i+1) % 3]]
        d = other - q
        length2 = np.einsum('ij,ij->i', d, d)
        dot = np.einsum('ij,ij->i', q, d)
        t = np.clip(-dot / np.maximum(length2, 1e-30), 0., 1.)
        lo = min(lo, float(np.linalg.norm(q + d*t[:, None], axis=1).min()))
        cosine = np.einsum('ij,ij->i', q, other) / (r[faces[:, i]] * r[faces[:, (i+1) % 3]])
        smallest = min(smallest, float(cosine.min()))
    return lo, float(r.max()), math.degrees(math.acos(np.clip(smallest, -1., 1.)))


def _systematic_error(uv, z, radii, weights):
    """Veto coherent taper, barreling and ovality even at a loose tolerance.

    Run on ridge vertices so that chord subdivisions do not look like
    geometric evidence of a varying cross-section.
    """
    if len(z) < 12:
        return False
    w = weights / weights.sum()
    mean = w @ radii
    err = radii-mean
    energy = w @ (err*err)
    if energy < max(1e-6, 1e-5*mean)**2:
        return False
    t = (z - w @ z) / max(float(np.ptp(z)), 1e-10)
    x, y = (uv / radii[:, None]).T
    design = np.column_stack((np.ones(len(t)), t, t*t, x*x-y*y, 2*x*y))
    root = np.sqrt(w)
    coef = np.linalg.lstsq(design * root[:, None], err*root, rcond=1e-7)[0]
    return w @ (design @ coef - err)**2 < .15*energy


def fit_cylinder(p, f, area, normals, ids, cfg, fixed_axis=None):
    if len(ids) < 6:
        return None
    ns, weights = normals[ids], area[ids]
    weights = weights / weights.sum()
    vals, axes = np.linalg.eigh((ns.T * weights) @ ns)
    # A cylinder needs a unique common tangent direction, radial normals
    # spanning a real arc, and no significant second curvature or axial slope.
    if vals[1] < .012 or vals[0] > min(.0012, .02 * vals[1]):
        return None
    axis = axes[:, 0] if fixed_axis is None else fixed_axis.copy()
    if axis[np.argmax(abs(axis))] < 0:
        axis = -axis
    axial = ns @ axis
    if abs(weights @ axial) > .003 or np.max(np.abs(axial)) > .12:
        return None
    vertices, inv = np.unique(f[ids], return_inverse=True)
    faces = inv.reshape(-1, 3)
    pts = p[vertices]
    # Subdivisions inside one planar facet introduce artificial chord points.
    # Fit the ridges first. All vertices and all facets are checked afterwards.
    w = np.bincount(faces.ravel(), weights=np.repeat(weights, 3)) / 3
    avg = np.stack([np.bincount(faces.ravel(), weights=np.repeat(v, 3)) for v in ns.T], axis=1)
    degree = np.bincount(faces.ravel())
    ridge = np.linalg.norm(avg, axis=1) < degree * (1.-1e-9)
    if ridge.sum() < 10:
        ridge[:] = True
    anchor = pts[0] + w @ (pts-pts[0])
    guess = _refine(pts[ridge]-anchor, axis, w[ridge], fixed_axis is not None)
    if guess is None:
        return None
    center, axis, radius = guess
    center = center + anchor
    d = pts - center
    z = d @ axis
    radial = d - z[:, None]*axis
    bounds = _range(radial, faces)
    if bounds is None:
        return None
    lo, hi, step = bounds
    if step > cfg.cylinder_step + 1e-5 or lo < radius*.94:
        return None
    # Verify a consistent sign for exterior/interior and local alignment.
    middle = radial[faces].mean(axis=1)
    directions = middle / np.linalg.norm(middle, axis=1)[:, None]
    cosines = np.einsum('ij,ij->i', directions, ns)
    sign = -1 if weights @ cosines < 0 else 1
    angle = math.degrees(math.acos(np.clip((cosines * sign).min(), -1., 1.)))
    if angle > min(16., .55*step + max(2., cfg.angle)):
        return None
    # A connected strip cannot cover an angular gap larger than one edge.
    uv = radial @ basis(axis).T
    phi = np.sort(np.arctan2(uv[:, 1], uv[:, 0]))
    gap = math.degrees(float(np.diff(np.r_[phi, phi[0]+2*math.pi]).max()))
    sweep = 360. if gap <= step + 1e-5 else 360.-gap
    if sweep < max(30.-1e-4, 4.*step - 1e-4) or np.ptp(z) < 1e-7:
        return None
    radii = np.linalg.norm(radial, axis=1)
    if _systematic_error(uv[ridge], z[ridge], radii[ridge], w[ridge]):
        return None
    # Detect taper even with a permissive dimensional budget.
    centered_z = z - w @ z
    slope = (w * centered_z) @ (radii - radius) / max(1e-20, (w * centered_z) @ centered_z)
    if abs(slope) > .003 and abs(slope)*np.ptp(z) > max(1e-5, .0005 * radius):
        return None
    raw = max(abs(lo-radius), abs(hi-radius))
    if raw > .045 * radius:
        return None
    chosen = radius
    if cfg.balance_radius and raw > cfg.tolerance:
        # Minimum shift that satisfies both extrema, with a tiny inward
        # numerical margin. Never expand the user's tolerance.
        budget = cfg.tolerance * (1.-1e-8)
        if hi-lo <= 2*budget:
            chosen = float(np.clip(radius, hi-budget, lo+budget))
    error = radii-chosen
    return Cylinder(center, axis, chosen, radius, float(np.max(np.abs(radii-radius))), float(abs(error).max()),
                    float(np.sqrt(np.mean(error**2))), max(abs(lo-chosen), abs(hi-chosen)),
                    raw, angle, sign < 0, sweep, float(z.min()), float(z.max()))


def subset(model, omit):
    """Retain original point and triangle IDs while removing unsupported trims."""
    keep = [i for i in range(len(model.regions)) if i not in omit]
    index = np.full(len(model.regions)+2, -1, dtype=int)
    index[-2] = -2
    index[keep] = np.arange(len(keep))
    borders = model.borders.copy()
    borders[:, 2:] = index[borders[:, 2:]]
    borders = borders[np.any(borders[:, 2:] >= 0, axis=1)]
    joints = {(int(index[i]), int(index[j])):v for (i,j),v in model.joints.items()
              if index[i] >= 0 and index[j] >= 0}
    return replace(model, labels=index[model.labels], borders=borders, joints=joints,
                   regions=[model.regions[k] for k in keep]), np.array(keep, dtype=int)


def align_caps(model, area, normals):
    """Resolve nearly parallel cap/axis estimates jointly within the same budget."""
    from freeform_tools_brep_regions import _components, _groups
    cylinders = set(model.cylinders)
    pairs = []
    lateral = {}
    for left, right in set(map(tuple, model.borders[:, 2:].tolist())):
        if right in cylinders:
            left, right = right, left
        if left not in cylinders or right < 0 or model.regions[right].surface.kind != 'plane':
            continue
        c, plane = model.regions[left].surface, model.regions[right].surface
        tilt = np.linalg.norm(np.cross(c.axis, plane.normal))
        if abs(c.axis @ plane.normal) < .001:
            lateral.setdefault(right, set()).add(left)
        if tilt < .001 and tilt*c.radius <= .2*model.settings.tolerance:
            pairs.append((left, right))
    links = _components(len(model.regions), *np.asarray(pairs, dtype=int).reshape(-1, 2).T)
    for ids in _groups(links):
        if len(ids) == 1:
            continue
        axes = [model.regions[i].surface.axis for i in ids if i in cylinders]
        axis = sum((v if v @ axes[0] > 0 else -v) for v in axes)
        axis /= np.linalg.norm(axis)
        adjusted = {}
        for i in ids:
            region = model.regions[i]
            old = region.surface
            if i in cylinders:
                new = fit_cylinder(model.points, model.faces, area, normals, region.indices,
                                   model.settings, fixed_axis=axis)
                if new is None or new.facet > model.settings.tolerance:
                    break
            else:
                n = axis if axis @ old.normal > 0 else -axis
                v = model.points[np.unique(model.faces[region.indices])]
                residual = float(np.abs((v-old.origin) @ n).max())
                angle = math.degrees(math.acos(np.clip((normals[region.indices] @ n).min(), -1., 1.)))
                if residual > model.settings.tolerance or angle > model.settings.angle:
                    break
                new = replace(old, normal=n, residual=residual, angle=angle)
            adjusted[i] = replace(region, surface=new)
        else:
            for i, region in adjusted.items():
                model.regions[i] = region
    # A sector's longitudinal cut must contain a generator. Refit its
    # supporting plane under that constraint instead of forcing the seam.
    for i, owners in lateral.items():
        region = model.regions[i]
        old = region.surface
        axes = np.array([model.regions[k].surface.axis for k in owners])
        n = old.normal - np.linalg.pinv(axes, rcond=1e-7) @ (axes @ old.normal)
        if np.linalg.norm(n) < .99999:
            continue
        n /= np.linalg.norm(n)
        points = model.points[np.unique(model.faces[region.indices])]
        residual = float(np.abs((points-old.origin) @ n).max())
        angle = math.degrees(math.acos(np.clip((normals[region.indices] @ n).min(), -1., 1.)))
        if residual <= model.settings.tolerance and angle <= model.settings.angle:
            plane = replace(old, normal=n, residual=residual, angle=angle)
            model.regions[i] = replace(region, surface=plane)
