"""Shared circle constraints for axial analytic supports, in global mm."""
from collections import defaultdict
from dataclasses import replace
import math
import numpy as np

from freeform_tools_brep_regions import Plane, _components, _groups
from freeform_tools_brep_quadric import Samples


def _plane(model, k, normal, origin, normals):
    reg = model.regions[k]
    old = reg.surface
    if normal @ old.normal < 0:
        normal = -normal
    pts = model.points[np.unique(model.faces[reg.indices])]
    residual = float(np.max(np.abs((pts-origin) @ normal)))
    cosine = float((normals[reg.indices] @ normal).min())
    angle = math.degrees(math.acos(np.clip(cosine,-1.,1.)))
    if residual <= model.settings.tolerance and angle <= model.settings.angle:
        return replace(reg,surface=Plane(origin,normal,residual,angle))
    return None


def _update(model, k, support, area, normals):
    reg = model.regions[k]
    data = Samples(model.points,model.faces,area,normals,reg.indices)
    if support.kind == 'cylinder':
        from freeform_tools_brep_cylinder import _range
        radial = support.radial(data.points)
        bounds = _range(radial,data.faces)
        if bounds is None:
            return None
        lo, hi, _ = bounds
        err = np.linalg.norm(radial,axis=1)-support.radius
        new = replace(support, residual=float(np.max(abs(err))),
                      rms=float(np.sqrt(np.mean(err*err))),
                      facet=max(abs(lo-support.radius),abs(hi-support.radius)))
    else:
        new = data.check(support)
    if new and new.facet <= model.settings.tolerance:
        return replace(reg,surface=new)
    return None


def reconcile(model, area, normals):
    """Solve each axial family together. Commit only fully checked adjustments."""
    groups = defaultdict(list)
    for a,b,i,j in model.borders.tolist():
        if min(i,j) >= 0:
            groups[tuple(sorted((i,j)))].extend((a,b))
    kinds = [r.surface.kind for r in model.regions]
    links, sides, circles = [], [], {}
    for (i,j),ids in groups.items():
        first, second = model.regions[i].surface, model.regions[j].surface
        if first.kind == 'plane':
            if second.kind in ('cone','cylinder'):
                tilt = abs(first.normal @ second.axis)
                if tilt > 1.-5e-7:
                    links.append((i,j))
                elif tilt < .001:
                    sides.append((i,j))
        elif first.kind != 'sphere' and second.kind != 'sphere':
            if abs(first.axis @ second.axis) > 1.-5e-7:
                links.append((i,j))
                circles[i,j] = np.unique(ids)
    labels = _components(len(kinds),*np.asarray(links,dtype=int).reshape(-1,2).T)
    for ids in _groups(labels):
        if not any(kinds[i] == 'cone' for i in ids):
            continue
        curved = [i for i in ids if kinds[i] != 'plane']
        axes = [model.regions[i].surface.axis for i in curved]
        axis = sum((v if v @ axes[0] > 0 else -v) for v in axes)
        axis /= np.linalg.norm(axis)
        updates = {}
        for i in ids:
            old = model.regions[i].surface
            if old.kind == 'plane':
                updates[i] = _plane(model,i,axis,old.origin,normals)
        if any(v is None for v in updates.values()):
            continue
        # A plane may have several independent holes. Only a direct edge
        # between analytic regions constrains their centers to the same axis.
        family_edges = [(i,j) for i,j in circles if i in curved and j in curved]
        local = _components(len(kinds),*np.asarray(family_edges,dtype=int).reshape(-1,2).T)
        centers = {}
        for group in _groups(local[curved]):
            owners = [curved[i] for i in group]
            center = np.mean([model.regions[i].surface.origin for i in owners],axis=0)
            centers.update({i:center for i in owners})
        supports, stations = {}, {}
        anchors = defaultdict(list)
        for i in curved:
            s = model.regions[i].surface
            origin = centers[i]+axis*((s.origin-centers[i]) @ axis)
            z = (model.points[np.unique(model.faces[model.regions[i].indices])]-origin) @ axis
            values = dict(origin=origin,axis=axis,low=float(z.min()),high=float(z.max()))
            if s.kind == 'cone' and s.axis @ axis < 0:
                values['slope'] = -s.slope
            supports[i] = replace(s,**values)
        for i,j in family_edges:
            pts = model.points[circles[i,j]]
            center = centers[i]
            origin = center + axis*((pts.mean(axis=0)-center) @ axis)
            plane = Plane(origin,axis,0.,0.)
            stations[i,j] = stations[j,i] = plane
            estimates = []
            for k in (i,j):
                s = supports[k]
                h = (origin-s.origin) @ axis
                if s.kind == 'cylinder':
                    estimates = [s.radius]
                    break
                estimates.append(s.radius_at(h))
            radius = float(np.mean(estimates))
            for k in (i,j):
                s = supports[k]
                anchors[k].append(((origin-s.origin) @ axis,radius))
        for i,s in supports.items():
            if s.kind == 'cone' and anchors[i]:
                pairs = sorted(anchors[i])
                if len(pairs) == 1:
                    z = s.high if abs(pairs[0][0]-s.low) < abs(pairs[0][0]-s.high) else s.low
                    pairs.append((z,max(0.,s.radius_at(z))))
                (a,r),(b,t) = pairs[0],pairs[-1]
                if abs(a-b) < 1e-8 or abs(t-r) < 1e-8:
                    break
                slope = (t-r)/(b-a)
                s = replace(s,radius=float(r-a*slope),slope=float(slope))
            updates[i] = _update(model,i,s,area,normals)
            if updates[i] is None:
                break
        else:
            for i,reg in updates.items():
                model.regions[i] = reg
            model.joints.update(stations)
    for i,j in sides:
        if kinds[j] != 'cone':
            continue
        s = model.regions[j].surface
        n = model.regions[i].surface.normal
        n = n-s.axis*(s.axis@n)
        n /= np.linalg.norm(n)
        aligned = _plane(model,i,n,s.origin,normals)
        if aligned is not None:
            model.regions[i] = aligned
    # One coaxial circle between a spherical end and a ruled surface.
    # Keep the native cylinder/cone radius and solve the sphere on that rim.
    for i,kind in enumerate(kinds):
        if kind != 'sphere':
            continue
        pairs = [(j,pts) for pair,pts in groups.items() if i in pair
                 for j in pair if kinds[j] in ('cone','cylinder')]
        if len(pairs) != 1:
            continue
        j,ids = pairs[0]
        sh,side = model.regions[i].surface,model.regions[j].surface
        n = side.axis
        points = model.points[np.unique(ids)]
        h = float((points.mean(axis=0)-side.origin) @ n)
        station = side.origin+n*h
        if np.max(abs((points-station)@n)) > model.settings.tolerance:
            continue
        radius = side.radius if kinds[j]=='cylinder' else side.radius_at(h)
        offset = (sh.origin-station)@n
        fitted = replace(sh,origin=station+n*offset,radius=math.hypot(radius,offset))
        update = _update(model,i,fitted,area,normals)
        if update is not None and np.linalg.norm(fitted.origin-sh.origin) <= model.settings.tolerance:
            model.regions[i] = update
            model.joints[i,j] = model.joints[j,i] = Plane(station,n,0.,0.)
