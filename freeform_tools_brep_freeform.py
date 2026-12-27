"""Regularized cubic height fields on oriented, four-sided mesh disks.

Fitting is independent of FreeCAD. Bilinear projection fixes the footprint of
the surface, so varying the height controls cannot fold the parameterization.
"""
from collections import defaultdict
from dataclasses import dataclass
import numpy as np

from freeform_tools_brep_limits import _loops
from freeform_tools_brep_regions import Region, _components, _groups
from freeform_tools_spline_math import knot_data
from freeform_tools_curved_math import greville


@dataclass(frozen=True)
class Spline:
    net: np.ndarray
    knots: tuple
    sides: tuple
    normal: np.ndarray
    peak: float
    rms: float
    witness: np.ndarray
    tangent: tuple
    method: str = 'projected height field'
    kind = 'bspline'


def _basis(t, knots):
    """Vectorized Cox-de Boor basis on an open cubic knot vector."""
    n = len(knots)+2
    degree, mults, _ = knot_data(n)
    k = np.repeat(knots, mults)
    x = np.clip(t, 0., 1.)[:, None]
    b = ((x >= k[:-1]) & (x < k[1:])).astype(float)
    b[x[:,0] == 1., n-1] = 1.
    for d in range(1, degree+1):
        den = k[d:]-k[:-d]
        alpha = (x-k[:-d])/np.where(den > 0, den, 1.)
        b = alpha[:,:-1]*b[:,:-1] + (1.-alpha[:,1:])*b[:,1:]
    return b


def _controls(knots):
    degree, mults, _ = knot_data(len(knots)+2)
    return np.array(greville(knots, mults, degree))


def _resolutions(samples, heights, weights):
    """Try concentrating knots around localized relief before adding poles."""
    mass = weights*abs(heights)
    localized = abs(heights).max() > 3.*mass.sum() > 1e-8
    if localized:
        mass /= mass.sum()
        center = mass@samples
        span = 3.*np.sqrt(mass@((samples-center)**2))
    for n in range(4,17):
        knots = knot_data(n)[2]
        if localized and n>=6:
            # Keep well separated end spans even near the edge of a disk.
            margin = .5/(n-3)
            lo,hi = np.maximum(margin,center-span),np.minimum(1.-margin,center+span)
            if np.min(hi-lo) >= .2:
                yield n,tuple([0.,*np.linspace(a,b,n-4),1.] for a,b in zip(lo,hi))
        yield n,(knots,knots)


class ProjectedDisk:
    def __init__(self, corners):
        a,b,c,d = corners
        self.origin = a
        self.u, self.v, self.twist = b-a,d-a,a-b+c-d
        vector = np.cross(c-a,d-b)
        length = np.linalg.norm(vector)
        if length < 1e-12:
            raise ValueError('Proyección degenerada.')
        self.normal = vector/length
        spans = np.stack((self.u,self.v))
        self.frame = np.linalg.pinv(spans-(spans@self.normal)[:,None]*self.normal)
        self.warp = self.twist @ self.frame
        # The projected Jacobian is affine. Its minimum is at a corner.
        if (np.cross(self.u,self.v) @ self.normal < 1e-5*length or
                1.+np.minimum(self.warp,0.).sum() < 1e-4):
            raise ValueError('Proyección degenerada.')

    def base(self, uv):
        u,v = uv[:,0:1],uv[:,1:2]
        return self.origin+u*self.u+v*self.v+u*v*self.twist

    def parameters(self, q):
        # Drop height before inverting the bilinear footprint, also for
        # non-coplanar corners. The frame maps projected sides to unit axes.
        delta = q-self.origin
        projected = (delta-(delta@self.normal)[:,None]*self.normal) @ self.frame
        uv = projected.copy()
        for _ in range(12):
            u,v = uv.T
            err = uv+(u*v)[:,None]*self.warp-projected
            if np.max(abs(err)) < 1e-11:
                break
            det = 1.+v*self.warp[0]+u*self.warp[1]
            if np.min(det) < 1e-6:
                raise ValueError('Proyección degenerada.')
            uv -= err-((v*err[:,0]+u*err[:,1])/det)[:,None]*self.warp
        residual = uv+np.prod(uv,axis=1)[:,None]*self.warp-projected
        if not np.isfinite(uv).all() or np.max(abs(residual)) > 1e-9:
            raise ValueError('Proyección degenerada.')
        if uv.min() < -.005 or uv.max() > 1.005:
            raise ValueError('El parche excede su contorno.')
        uv = np.clip(uv, 0., 1.)
        height = (q-self.base(uv)) @ self.normal
        return uv, height


def _outline(model, edges):
    """Oriented disk boundary split at neighbor changes or open corners."""
    graph = {(a,b): (owner,tri) for a,b,owner,tri in edges}
    loops = list(_loops(list(graph)))
    if len(loops) != 1:
        raise ValueError('Se requiere un contorno único sin agujeros.')
    ring = loops[0]
    neighbors = [graph[p][0] for p in zip(ring, ring[1:]+ring[:1])]
    if any(k >= 0 and model.regions[k].surface.kind != 'plane' for k in neighbors):
        raise ValueError('El parche requiere bordes abiertos o planos.')
    q = model.points[ring]
    step = np.roll(q,-1,axis=0)-q
    step /= np.linalg.norm(step,axis=1)[:,None]
    turns = np.einsum('ij,ij->i',step,np.roll(step,1,axis=0))
    cuts = [i for i,k in enumerate(neighbors) if k != neighbors[i-1] or turns[i] < .90]
    if len(cuts) != 4:
        raise ValueError('Se requieren cuatro lados definidos.')
    sides, corners, owners, incident = [], [], [], []
    budget = min(model.settings.organic_tolerance,model.settings.tolerance)
    for i,j in zip(cuts,cuts[1:]+[cuts[0]+len(ring)]):
        side = (ring+ring)[i:j+1]
        sides.append(side)
        incident.append([graph[p][1] for p in zip(side,side[1:])])
        owners.append(neighbors[i])
        planes = [model.regions[k].surface for k in {neighbors[i-1],neighbors[i]} if k >= 0]
        vertex = q[i].copy()
        if planes:
            n = np.array([s.normal for s in planes])
            rhs = np.array([(s.origin-vertex)@s.normal for s in planes])
            delta = np.linalg.pinv(n,rcond=1e-10)@rhs
            if np.linalg.norm(delta) > budget or np.max(abs(n@delta-rhs)) > 1e-8:
                raise ValueError('Esquina incompatible con los planos.')
            vertex += delta
        corners.append(vertex)
    for i,side in enumerate(sides):
        d = corners[(i+1)%4]-corners[i]
        p = model.points[side]-corners[i]
        t = p@d/max(d@d,1e-24)
        limit = budget if owners[i]>=0 else model.settings.organic_tolerance
        if (np.min(np.diff(t)) <= 0 or
                np.linalg.norm(p-np.clip(t,0.,1.)[:,None]*d,axis=1).max() > limit):
            raise ValueError('El contorno libre no admite cuatro segmentos rectos.')
    return np.array(corners),tuple(sides),owners,incident


def _regularizer(n, mask, knots):
    """Penalty on changes of slope, accounting for clamped end spans."""
    eye = np.eye(n)
    def second(k):
        g = _controls(k)
        return np.diff(np.diff(eye,axis=0)/np.diff(g)[:,None],axis=0)/(n-3)
    return np.vstack((np.kron(second(knots[0]),eye),np.kron(eye,second(knots[1]))))[:,mask.ravel()]


def _solve(uv, height, weights, n, knots, tangent, sign):
    mask = np.ones((n,n),dtype=bool)
    mask[[0,-1],:] = False
    mask[:,[0,-1]] = False
    for side in tangent:
        np.rot90(mask,side,axes=(1,0))[:,1] = False
    # A C2 cubic graph with a bilinear base has exact straight boundary
    # curves when the first and last control rows and columns vanish.
    a,b = (_basis(t,k) for t,k in zip(uv.T,knots))
    design = a[:,1:-1,None]*b[:,None,1:-1]
    design = design[:,mask[1:-1,1:-1]]
    penalty = _regularizer(n,mask,knots)
    smooth = (2e-4/(n-2)**2)*(penalty.T@penalty)
    weighted = design.T*weights
    system, rhs = weighted@design+smooth, weighted@height
    h = np.zeros_like(mask,dtype=float)
    values = np.linalg.solve(system,rhs)
    # A one-sided displacement should not create a depression on the
    # opposite side. Projected gradient iterations allow a clamped pole
    # to move again when the neighboring controls have changed.
    if sign and np.any(values*sign < 0):
        scale = np.max(np.sum(abs(system),axis=1))
        y = values = np.maximum(0.,sign*values)
        for i in range(72):
            step = np.maximum(0.,y-(system@y-sign*rhs)/scale)
            y = step + (i/(i+3))*(step-values)
            values = step
        values *= sign
    h[mask] = values
    return h


def _fit(model, ids, edges, area, normals):
    corners, sides, owners, incident = _outline(model,edges)
    disk = ProjectedDisk(corners)
    if np.min(normals[ids] @ disk.normal) < .12:
        raise ValueError('Pliegue o pendiente excesiva en la proyección.')
    vertices, inv = np.unique(model.faces[ids],return_inverse=True)
    f = inv.reshape(-1,3)
    if 2*len(vertices)-len(ids)-len(edges) != 2:
        raise ValueError('Se requiere un disco topológico.')
    points = model.points[vertices]
    uv, h = disk.parameters(points)
    a,b,c = uv[f].transpose(1,0,2)
    if np.min((b[:,0]-a[:,0])*(c[:,1]-a[:,1])-(c[:,0]-a[:,0])*(b[:,1]-a[:,1])) <= 1e-14:
        raise ValueError('Pliegue o pendiente excesiva en la proyección.')
    # A tangent join to an adjacent plane is possible with a coplanar
    # base and a flat first control strip. Never smooth a deliberate crease.
    tangent = []
    for side,k in enumerate(owners):
        if k >= 0:
            s = model.regions[k].surface
            if (np.max(abs((corners-s.origin)@s.normal)) < 1e-8 and
                    np.min(normals[incident[side]]@s.normal) > .999):
                tangent.append(side)

    # Use area weights to avoid fitting a locally over-refined triangle
    # preferentially. Include facet interiors in the objective.
    triangles = points[f]
    weights = np.bincount(f.ravel(),weights=np.repeat(area[ids],3))/3.
    centers = triangles.mean(axis=1)
    cuv, ch = disk.parameters(centers)
    samples = np.vstack((uv,cuv))
    heights = np.r_[h,ch]
    w = np.r_[weights,area[ids]]
    w /= w.sum()
    if len(w) > 8192:
        pick = np.searchsorted(np.cumsum(w),(np.arange(8192)+.5)/8192)
        samples, heights, w = samples[pick], heights[pick], np.full(8192,1./8192)
    # Check every vertex, triangle centroid and edge midpoint. Evaluate
    # true 3D discrepancies to include any clamping at the boundary.
    mids = ((triangles+np.roll(triangles,1,axis=1))*.5).reshape(-1,3)
    checks = np.vstack((points,centers,mids))
    coords = np.vstack((uv,cuv,disk.parameters(mids)[0]))
    delta = checks-disk.base(coords)
    tol = model.settings.organic_tolerance
    sign = 1 if h.min() >= -1e-8 else (-1 if h.max() <= 1e-8 else 0)
    # A likely tangent seam is a preference. If its extra constraint
    # prevents fitting, retain the positional boundary and try G0.
    def candidates():
        for constraint in ([tangent, []] if tangent else [[]]):
            for n,knots in _resolutions(samples,heights,w):
                yield n,knots,constraint

    for n,knots,constraint in candidates():
        if (n-2)**2 > len(vertices) or (n < 5 and constraint):
            continue
        z = _solve(samples,heights,w,n,knots,constraint,sign)
        if not np.isfinite(z).all():
            continue
        errors = []
        for start in range(0,len(coords),16384):
            sl = slice(start,start+16384)
            u,v = (_basis(t,k) for t,k in zip(coords[sl].T,knots))
            dz = np.einsum('ij,ij->i',u@z,v)
            err = np.linalg.norm(delta[sl]-dz[:,None]*disk.normal,axis=1)
            if np.max(err) > tol:
                break
            errors.append(err)
        else:
            errors = np.concatenate(errors)
            gu,gv = map(_controls,knots)
            grid = np.stack(np.meshgrid(gu,gv,indexing='ij'),axis=-1).reshape(-1,2)
            net = disk.base(grid).reshape(n,n,3)+z[:,:,None]*disk.normal
            peak = int(np.argmax(errors))
            return Spline(net,knots,sides,disk.normal,float(errors[peak]),
                          float(np.sqrt(np.mean(errors**2))),checks[peak],tuple(constraint))
    raise ValueError('El ajuste B-spline supera la tolerancia orgánica.')


def extend(model, area, normals, directed, i, j, outer, band_only=False, tick=lambda s:None, diagnostic=None):
    """Only still-unassigned components are eligible. Preserve source IDs."""
    free = model.labels < 0
    a,b = i//3,j//3
    inside = free[a] & free[b]
    islands = _components(len(free),a[inside],b[inside])
    border = defaultdict(list)
    for left,right in ((i,j),(j,i)):
        cross = free[left//3] & ~free[right//3]
        for e,other in zip(left[cross],right[cross]):
            border[islands[e//3]].append((*directed[e],model.labels[other//3],e//3))
    for e in outer[free[outer//3]]:
        border[islands[e//3]].append((*directed[e],-2,e//3))
    remaining = np.flatnonzero(free)
    for group in _groups(islands[remaining]):
        ids = remaining[group]
        if len(ids)<12:
            continue
        edges = border[islands[ids[0]]]
        if not edges:
            model.freeform_issues.append((len(ids),'Región cerrada sin contorno para un parche.'))
            continue
        if len(model.regions)>=512:
            break
        try:
            loops = list(_loops([(a,b) for a,b,_,_ in edges]))
            if len(loops)==2:
                from freeform_tools_brep_periodic import fit_band
                patch = (fit_band(model,ids,edges,loops,area,normals,True,tick,diagnostic)
                         if band_only else fit_band(model,ids,edges,loops,area,normals))
            elif band_only:
                continue
            else:
                try:
                    patch = _fit(model,ids,edges,area,normals)
                except (ValueError,np.linalg.LinAlgError) as original:
                    if not model.settings.uv_freeform: raise
                    try:
                        from freeform_tools_brep_uv import fit_disk
                        patch = fit_disk(model,ids,edges,area,normals)
                    except (ImportError,ValueError,np.linalg.LinAlgError,RuntimeError) as exc:
                        raise ValueError('%s | UV fallback: %s' % (original,exc)) from exc
        except (ValueError,np.linalg.LinAlgError) as exc:
            model.freeform_issues.append((len(ids),str(exc)))
            continue
        model.labels[ids] = len(model.regions)
        model.regions.append(Region(ids,float(area[ids].sum()),patch))

def retry_pending_bands(model, checkpoint=lambda s:None, diagnostic=None, seconds=30.):
    """Retry two-loop freeform components without changing any accepted support."""
    from dataclasses import replace
    from time import perf_counter
    from freeform_tools_brep_regions import _topology
    start = perf_counter()
    if not len(model.pending) or not model.settings.freeform:
        return None
    def tick(stage):
        checkpoint(stage)
        if perf_counter()-start > seconds:
            raise TimeoutError('Periodic refinement budget reached.')
    out = replace(model, labels=model.labels.copy(), regions=list(model.regions),
                  joints=dict(model.joints), freeform_issues=[], reasons=dict(model.reasons))
    tri = out.points[out.faces]
    normals = np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
    area = np.linalg.norm(normals,axis=1)*.5
    normals /= 2*area[:,None]
    directed,i,j,outer,_,_ = _topology(out.points,out.faces)
    try:
        extend(out,area,normals,directed,i,j,outer,True,tick,diagnostic)
    except TimeoutError:
        pass
    if len(out.pending) >= len(model.pending):
        return None
    a,b = i//3,j//3
    labels = out.labels
    split = labels[a]!=labels[b]
    h = np.r_[i[split],outer]
    edges = np.column_stack((directed[h],labels[h//3],
                             np.r_[labels[b[split]],np.full(len(outer),-2,dtype=int)]))
    out.borders = edges[np.any(edges[:,2:]>=0,axis=1)]
    out.reasons = {'remaining_after_refinement':len(out.pending)}
    out.seconds = model.seconds + perf_counter()-start
    return out
