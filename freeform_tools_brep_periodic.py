"""Two-loop patches. Smooth periodic U and clamped cubic V.

Uniform periodic splines reproduce the low angular harmonics of the fit.
Degree seven limits angular parameter drift on shared circular edges. Their
agreement is checked again by sewing and native topology/geometry checks.
"""
from dataclasses import dataclass, replace
import math
import numpy as np

from freeform_tools_brep_freeform import _basis
from freeform_tools_brep_regions import Plane
from freeform_tools_brep_trim import Chain, Patch, _xyz


@dataclass(frozen=True)
class Band:
    net: np.ndarray
    knots: tuple
    sides: tuple
    reverse: bool
    peak: float
    rms: float
    witness: np.ndarray
    probes: tuple
    move: float
    witnesses: tuple
    periodic = True
    kind = 'bspline'
    tangent = ()


def _unit(a):
    d = np.linalg.norm(a)
    if d < 1e-10:
        raise ValueError('Proyección degenerada.')
    return a/d


def _rim(model,loop,neighbors):
    ids = loop+[loop[0]]
    owners = {neighbors[e] for e in zip(ids,ids[1:])}
    if len(owners)!=1 or len(loop)<8:
        raise ValueError('Límite compartido incompatible.')
    k = owners.pop()
    p = model.points[loop]
    center = p.mean(0)
    s = model.regions[k].surface if k>=0 else None
    if s and s.kind in ('cone','cylinder'):
        n = s.axis
        h = (center-s.origin)@n
        center = s.origin+h*n
        r = s.radius if s.kind=='cylinder' else s.radius_at(h)
    else:
        if s and s.kind!='plane':
            raise ValueError('Límite compartido incompatible.')
        _,_,axes = np.linalg.svd(p-center,full_matrices=False)
        n = s.normal if s else axes[-1]
        if s:
            center += ((s.origin-center)@n)*n
        q = p-center
        q -= (q@n)[:,None]*n
        offset = np.linalg.lstsq(np.c_[2*q,np.ones(len(p))],np.sum(q*q,axis=1),rcond=1e-9)[0][:3]
        center += offset
        r = np.linalg.norm(q-offset,axis=1).mean()
    safe = model.settings.organic_tolerance
    if s:
        safe = min(safe,model.settings.tolerance)
    q = p-center
    z = q@n
    radial = np.linalg.norm(q-z[:,None]*n,axis=1)
    circular = np.hypot(z,radial-r).max() <= safe
    if (r <= 1e-7 or (s and abs(z).max()>safe) or
            (not circular and s and s.kind!='plane')):
        raise ValueError('Límite compartido incompatible.')
    return ids,k,center,n,r,circular,safe


def _frame(n,x,y):
    """Transport the first seam direction to a locally oriented end plane."""
    if n@np.cross(x,y)<0:
        n = -n
    a = _unit(x-n*(n@x))
    return a,np.cross(n,a)


def _moving_uv(p,rims,x,y,model):
    """End-relative tube and annulus coordinates, tested for folds downstream."""
    a,b = rims
    normal = np.cross(x,y)
    vectors = []
    for ids,k,c,n,r,circle,limit in rims:
        u,v = _frame(n,x,y)
        q = p-c
        vectors.append(q@u+1j*(q@v))
    def coords(t):
        z = (1-t)*vectors[0]+t*vectors[1]
        return np.c_[np.angle(z),t]
    # Signed end distances allow oblique cuts. For a wavy free rim,
    # subtract the measured height at the corresponding azimuth.
    dist = []
    for rim,z in zip(rims,vectors):
        ids,k,c,n,r,circle,limit = rim
        n = n if n@normal>=0 else -n
        h = (p-c)@n
        if k<0 and not circle:
            q = model.points[ids[:-1]]-c
            u,v = _frame(n,x,y)
            h -= np.interp(np.angle(z),np.arctan2(q@v,q@u),q@n,period=2*np.pi)
        dist.append(h)
    den = dist[0]-dist[1]
    if np.min(den)>1e-7 or np.max(den)<-1e-7:
        t = dist[0]/den
        if t.min()>=-.003 and t.max()<=1.003:
            yield coords(np.clip(t,0.,1.))
    # For nested rims use a common polar chart and actual local widths
    # instead of a single difference of mean radii.
    center = min(rims,key=lambda rim:rim[4])[2]
    q = p-center
    phi = np.arctan2(q@y,q@x)
    radii = []
    for rim in rims:
        q0 = model.points[rim[0]]-center
        angles = np.unwrap(np.arctan2(q0@y,q0@x))
        if not (np.all(np.diff(angles)>0) or np.all(np.diff(angles)<0)):
            return
        radii.append(np.interp(phi,angles[:-1],np.hypot(q0@x,q0@y)[:-1],period=2*np.pi))
    width = radii[1]-radii[0]
    if width.min()>1e-7 or width.max()<-1e-7:
        t = (np.hypot(q@x,q@y)-radii[0])/width
        if t.min()>=-.003 and t.max()<=1.003:
            yield coords(np.clip(t,0.,1.))


def _angular(phi,m):
    """Cardinal uniform basis, with the same cyclic pole origin as OCCT."""
    u = np.remainder(phi/(2*np.pi),1.)*m
    j = np.floor(u).astype(int)
    t = u-j
    b = np.ones((len(u),1))
    for d in range(1,8):
        offset = np.arange(d)
        alpha = (t[:,None]+d-1-offset)/d
        old = b
        b = np.zeros((len(u),d+1))
        b[:,:-1] = old*(1-alpha)
        b[:,1:] += old*alpha
    mat = np.zeros((len(u),m))
    mat[np.arange(len(u))[:,None],(j[:,None]+np.arange(8))%m] = b
    return mat


def _harmonics(m,order):
    t = (np.arange(m)-3)*2*np.pi/m
    cols = [np.ones(m)]
    for k in range(1,order+1):
        cols.extend((np.cos(t*k),np.sin(t*k)))
    return np.column_stack(cols)


def _solve_band(m,order,knots,coords,points,weights,rims,x,y,model):
    # Fixed control rows for both original rims, shared with the native trims.
    n = len(knots)+2
    angles = (np.arange(m)-3)*(2*np.pi/m)
    scale = float((_angular(np.zeros(1),m)@np.cos(angles))[0])
    net = np.zeros((m,n,3))
    for j,(ids,k,c,axis,r,circular,limit) in zip((0,-1),rims):
        p = model.points[ids[:-1]]-c
        ex,ey = _frame(axis,x,y)
        basis = _angular(np.arctan2(p@ey,p@ex),m)
        if circular:
            edge = r*(np.cos(angles)[:,None]*ex+np.sin(angles)[:,None]*ey)/scale
        else:
            target = p if k<0 else p-(p@axis)[:,None]*axis
            edge = np.linalg.lstsq(basis,target,rcond=1e-8)[0]
        if np.max(np.linalg.norm(basis@edge-p,axis=1)) > limit:
            return None
        net[:,j] = c+edge
    origin = rims[0][2]
    net -= origin
    u,v = coords.T
    a = _angular(u,m)
    b = _basis(v,knots)
    rhs = points-origin-(a@net[:,0])*b[:,:1]-(a@net[:,-1])*b[:,-1:]
    harmonics = _harmonics(m,order)
    design = ((a@harmonics)[:,:,None]*b[:,None,1:-1]).reshape(len(u),-1)
    # Regularize changes of slope relative to an interpolation of the rims.
    ref = net[:,:1]+(net[:,-1:]-net[:,:1])*np.linspace(0,1,n)[None,:,None]
    ref = ref[:,1:-1]
    rhs -= np.einsum("ij,ijk->ik",b[:,1:-1],(a@ref.reshape(m,-1)).reshape(len(a),n-2,3))
    d = np.eye(m)
    du = np.roll(d,1,axis=0)+np.roll(d,-1,axis=0)-2*d
    dv = np.diff(np.eye(n),n=2,axis=0)[:,1:-1]
    reg = np.kron(harmonics.T@du.T@du@harmonics,np.eye(n-2))+np.kron(harmonics.T@harmonics,dv.T@dv)
    weighted = design.T*weights
    system = weighted@design + (2e-5/(m*n))*reg
    correction = np.linalg.solve(system,weighted@rhs)
    net[:,1:-1] = ref+(harmonics@correction.reshape(2*order+1,-1)).reshape(m,n-2,3)
    return net+origin


def _evaluate(net,knots,uv):
    out = np.empty((len(uv),3))
    for start in range(0,len(uv),8192):
        sl = slice(start,start+8192)
        u,v = uv[sl].T
        a = _angular(u,len(net))
        b = _basis(v,knots)
        out[sl] = np.einsum('ij,ijk->ik',b,(a@net.reshape(len(net),-1)).reshape(len(a),-1,3))
    return out


def _parameters(p,rims,axis,x,y):
    # Choose the better-conditioned meridian projection. Axial height works
    # for flared tubes, radial distance for flat rings, a blend for shoulders.
    a,b = rims
    q = p-a[2]
    phi = np.arctan2(q@y,q@x)
    r = np.hypot(q@x,q@y)
    z = q@axis
    dr = b[4]-a[4]
    dz = (b[2]-a[2])@axis
    if r.min()<1e-7 or math.hypot(dr,dz)<1e-7:
        raise ValueError('Proyección degenerada.')
    values = []
    if abs(dz)>1e-7:
        values.append(z/dz)
    if a[5] and b[5] and abs(dr)>1e-7:
        radial = (r-a[4])/dr
        if values:
            values.insert(0,(values[0]*abs(dz)+radial*abs(dr))/(abs(dr)+abs(dz)))
        values.append(radial)
    for v in values:
        if v.min()>=-.003 and v.max()<=1.003:
            yield np.c_[phi,np.clip(v,0.,1.)]


def _intrinsic(p,f,vertices,rims,x,y):
    """Unroll returning profiles by distance along the mesh, never across a gap."""
    import heapq
    axis = np.cross(x,y)
    a,b = rims
    q = p-a[2]
    r = np.hypot(q@x,q@y)
    if r.min()<1e-7:
        return
    # Project out circumferential motion while retaining meridian length.
    rz = np.c_[r,q@axis]
    u,v = f.ravel(),np.roll(f,-1,axis=1).ravel()
    cost = np.linalg.norm(rz[u]-rz[v],axis=1)
    graph = [[] for _ in p]
    for i,j,w in zip(u.tolist(),v.tolist(),cost.tolist()):
        graph[i].append((j,w))
        graph[j].append((i,w))
    def distance(rim):
        d = [math.inf]*len(p)
        queue = []
        for i in np.searchsorted(vertices,rim[0][:-1]).tolist():
            d[i] = 0.
            heapq.heappush(queue,(0.,i))
        while queue:
            length,i = heapq.heappop(queue)
            if length>d[i]:
                continue
            for j,w in graph[i]:
                if length+w<d[j]:
                    d[j] = length+w
                    heapq.heappush(queue,(d[j],j))
        return np.array(d)
    left,right = distance(a),distance(b)
    if (left+right).min()>1e-8:
        t = left/(left+right)
        offset = q-t[:,None]*(b[2]-a[2])
        yield np.c_[np.arctan2(offset@y,offset@x),t]


def _attempt(uv,p,f,rims,x,y,model,area,adaptive=False,tick=lambda s:None,diagnostic=None):
    tol = model.settings.organic_tolerance
    w = np.bincount(f.ravel(),weights=np.repeat(area,3))
    w /= w.sum()
    pick = np.arange(len(p))
    if len(p)>6000:
        pick = np.searchsorted(np.cumsum(w),(np.arange(6000)+.5)/6000)
        w = np.full(len(pick),1./len(pick))
    # Evaluate all input vertices and a deterministic subset of facet interiors.
    ids = np.linspace(0,len(f)-1,min(len(f),4096),dtype=int)
    tri = f[ids]
    u = uv[tri,0]
    u = u[:,:1]+(u-u[:,:1]+np.pi)%(2*np.pi)-np.pi
    tuv = np.stack((u,uv[tri,1]),axis=2)
    def probes(t):
        nxt = np.roll(t,1,axis=1)
        return np.vstack([t.mean(axis=1)]+[((1-w)*t+w*nxt).reshape(-1,t.shape[2])
                                           for w in (.25,.5,.75)])
    checks = np.vstack((p,probes(p[tri])))
    params = np.vstack((uv,probes(tuv)))
    # Add face samples for intervals spanned by long triangles with no
    # interior vertices. Balance them with area-weighted vertex samples.
    sample_area = np.r_[area[ids],np.tile(np.repeat(area[ids],3),3)]
    cdf = np.cumsum(sample_area)
    count = min(len(sample_area),5000)
    extra = len(p)+np.searchsorted(cdf,(np.arange(count)+.5)*(cdf[-1]/count))
    pick = np.r_[pick,extra]
    w = np.r_[.6*w,np.full(len(extra),.4/len(extra))]
    if adaptive:
        # Refine both directions: splitting only V cannot recover missing
        # angular detail. Bound the number of poles and retain exact rim rows.
        for m,order,nk in ((24,6,14),(24,6,24),(32,10,14),(32,10,24),
                           (40,12,18),(40,12,24),(48,14,24)):
            tick('Refining periodic freeform surface')
            knots = np.linspace(0,1,nk).tolist()
            try:
                net = _solve_band(m,order,knots,params[pick],checks[pick],w,rims,x,y,model)
            except np.linalg.LinAlgError:
                continue
            if net is None:
                continue
            err = np.linalg.norm(_evaluate(net,knots,params)-checks,axis=1)
            if not np.isfinite(err).all():
                continue
            worst = np.argmax(err)
            if diagnostic is not None:
                diagnostic.event('periodic_refinement',poles=list(net.shape[:2]),peak_mm=float(err[worst]))
            if err[worst]<=tol:
                chosen = np.unique(np.r_[np.linspace(0,len(p)-1,min(len(p),384),dtype=int),
                                         np.linspace(len(p),len(checks)-1,384,dtype=int),worst])
                uv_final = params[chosen].copy()
                uv_final[:,0] = (uv_final[:,0]/(2*np.pi))%1.
                return (net,knots,float(err[worst]),float(np.sqrt(np.mean(err**2))),
                        checks[worst].copy(),(uv_final,checks[chosen]))
        return None
    m = 24
    for order in (1,3,6):
        knots = [0.,1.]
        for _ in range(26 if order==1 else 12):
            net = _solve_band(m,order,knots,params[pick],checks[pick],w,rims,x,y,model)
            if net is None:
                break
            err = np.linalg.norm(_evaluate(net,knots,params)-checks,axis=1)
            if not np.isfinite(err).all():
                break
            worst = np.argmax(err)
            if err[worst]<=tol:
                chosen = np.unique(np.r_[np.linspace(0,len(p)-1,min(len(p),384),dtype=int),
                                         np.linspace(len(p),len(checks)-1,384,dtype=int),worst])
                uv_final = params[chosen].copy()
                uv_final[:,0] = (uv_final[:,0]/(2*np.pi))%1.
                return (net,knots,float(err[worst]),float(np.sqrt(np.mean(err**2))),
                        checks[worst].copy(),(uv_final,checks[chosen]))
            # Split the V span around the largest residual. Angular refinement
            # is tried separately if finer meridians stop improving the fit.
            v = params[worst,1]
            j = int(np.clip(np.searchsorted(knots,v),1,len(knots)-1))
            lo,hi = knots[j-1:j+1]
            if hi-lo<.0002 or len(knots)>10 and order>1:
                break
            knots.insert(j,float(np.clip(v,lo+.28*(hi-lo),hi-.28*(hi-lo))))


def fit_band(model,ids,edges,loops,area,normals,adaptive=False,tick=lambda s:None,diagnostic=None):
    neighbors = {(a,b):k for a,b,k,_ in edges}
    rims = [_rim(model,loop,neighbors) for loop in loops]
    vertices,inv = np.unique(model.faces[ids],return_inverse=True)
    if 2*len(vertices)!=len(ids)+len(edges):
        raise ValueError('Se requiere una banda con dos contornos.')
    f = inv.reshape(-1,3)
    p = model.points[vertices]
    # Prefer the analytic axis so the seam coincides with the native seam.
    rims.sort(key=lambda r:(r[1]<0 or model.regions[r[1]].surface.kind=='plane',min(r[0])))
    axis = rims[0][3]
    delta = rims[1][2]-rims[0][2]
    aligned = (abs(axis@rims[1][3])>=1.-1e-12 and
               np.linalg.norm(np.cross(axis,delta))<=min(.01,model.settings.organic_tolerance))
    x = np.eye(3)[0 if abs(axis[0])<.99999 else 1]
    x = _unit(x-axis*(x@axis))
    y = np.cross(axis,x)
    reverse = None
    for side,(loop,k,c,n,r,circular,limit) in enumerate(rims):
        q = model.points[loop]-c
        ex,ey = _frame(n,x,y)
        angles = np.unwrap(np.arctan2(q@ey,q@ex))
        sweep = angles[-1]-angles[0]
        if (abs(abs(sweep)-2*np.pi)>1e-5 or np.any(np.diff(angles)*sweep<=0)
                or side and reverse==(sweep<0)):
            raise ValueError('La costura periódica no completa una vuelta.')
        if not side:
            reverse = sweep<0
    def charts():
        if aligned and all(r[5] for r in rims):
            yield from _parameters(p,rims,axis,x,y)
        else:
            yield from _moving_uv(p,rims,x,y,model)
        yield from _intrinsic(p,f,vertices,rims,x,y)
    for uv in charts():
        for j,rim in enumerate(rims):
            uv[np.searchsorted(vertices,rim[0]),1] = j
        d = uv[f[:,1:]]-uv[f[:,:1]]
        d[:,:,0] = (d[:,:,0]+np.pi)%(2*np.pi)-np.pi
        det = (d[:,0,0]*d[:,1,1]-d[:,0,1]*d[:,1,0])*(-1 if reverse else 1)
        if np.min(det)<=1e-14 or np.max(abs(d[:,:,0]))>np.pi/2:
            continue
        result = (_attempt(uv,p,f,rims,x,y,model,area[ids],True,tick,diagnostic)
                  if adaptive else _attempt(uv,p,f,rims,x,y,model,area[ids]))
        if result is None:
            continue
        net,knots,peak,rms,witness,witnesses = result
        # Source normals are compared again against the actual post-sew
        # face. Unwrap each triangle locally before averaging its azimuth.
        index = np.linspace(0,len(ids)-1,min(len(ids),512),dtype=int)
        params = uv[f[index,0]]+d[index].sum(axis=1)/3.
        params[:,0] = (params[:,0]/(2*np.pi))%1.
        probes = params,normals[ids[index]]
        sides = []
        move = 0.
        for loop,k,c,n,r,circular,limit in rims:
            samples = uv[np.searchsorted(vertices,loop)]
            err = np.linalg.norm(_evaluate(net,knots,samples)-model.points[loop],axis=1).max()
            if not err <= limit:
                raise ValueError('Límite compartido incompatible.')
            move = max(move,float(err))
        for loop,k,c,n,r,circular,limit in rims:
            sides.append(loop)
            if k>=0 and model.regions[k].surface.kind!='plane':
                joint = Plane(c,n,0.,0.)
                key = len(model.regions)
                model.joints[k,key] = model.joints[key,k] = joint
        return Band(net,(np.linspace(0.,1.,len(net)+1).tolist(),knots),
                    tuple(sides),reverse,peak,rms,witness,probes,move,witnesses)
    raise ValueError('La banda periódica no admite un ajuste dentro de tolerancia.')


def retry_bands(model,issues):
    """Try rejected analytic walls with independent planar or open rims."""
    from freeform_tools_brep_limits import _loops
    rejected = {i for i in issues if i>=0 and
                model.regions[i].surface.kind in ('cone','cylinder','sphere')}
    if not rejected:
        return {}
    boundaries = {k:[] for k in rejected}
    for a,b,i,j in model.borders.tolist():
        if i in rejected:
            boundaries[i].append((a,b,j,0))
        if j in rejected:
            boundaries[j].append((b,a,i,0))
    result = {}
    area = normals = None
    for k,edges in boundaries.items():
        if any(j>=0 and model.regions[j].surface.kind!='plane' for _,_,j,_ in edges):
            continue
        try:
            loops = list(_loops([(a,b) for a,b,_,_ in edges]))
            if len(loops)!=2:
                continue
            if normals is None:
                a,b,c = model.points[model.faces].transpose(1,0,2)
                normals = np.cross(b-a,c-a)
                area = np.linalg.norm(normals,axis=1)*.5
                normals /= 2.*area[:,None]
            region = model.regions[k]
            patch = fit_band(model,region.indices,edges,loops,area,normals)
            result[k] = replace(region,surface=patch)
        except (ValueError,np.linalg.LinAlgError):
            continue
    return result


def build_band(model,k,app,part):
    s = model.regions[k].surface
    nv = s.net.shape[1]
    surf = part.BSplineSurface()
    surf.buildFromPolesMultsKnots([[app.Vector(*v) for v in row] for row in s.net.tolist()],
                                 [1]*len(s.knots[0]),[4]+[1]*(nv-4)+[4],
                                 *s.knots,True,False,7,3)
    face = surf.toShape()
    if s.reverse:
        face.reverse()
    verify_band(s,face)
    owners = {}
    for a,b,i,j in model.borders.tolist():
        if i==k:
            owners[a,b] = j
        if j==k:
            owners[b,a] = i
    rims = [e for e in face.Edges if e.isClosed()]
    if len(rims)!=2:
        raise ValueError('Límite compartido incompatible.')
    chains = []
    for j,loop in enumerate(s.sides):
        edge = min(rims,key=lambda e:np.linalg.norm(_xyz(e.Vertexes[0].Point)-_xyz(surf.value(0.,float(j)))))
        if np.linalg.norm(_xyz(edge.Vertexes[0].Point)-_xyz(surf.value(0.,float(j))))>1e-7:
            raise ValueError('Límite compartido incompatible.')
        rims.remove(edge)
        chains.append(Chain(loop,owners[loop[0],loop[1]],False,edge=edge))
    return Patch(face,chains,s.move)


def verify_band(s,face):
    surf = face.Surface
    if (not face.isValid() or type(surf).__name__!='BSplineSurface' or not surf.isUPeriodic()
            or (surf.NbUPoles,surf.NbVPoles)!=s.net.shape[:2] or len(face.Edges)!=3):
        raise ValueError('Cara B-spline inválida.')
    for (u,v),expected in zip(*s.probes):
        if not _xyz(face.normalAt(float(u),float(v)))@expected > 0.:
            raise ValueError('Orientación B-spline incorrecta.')
    for u in s.knots[0]:
        for v in s.knots[1]:
            normal = _xyz(face.normalAt(float(u),float(v)))
            if not np.isfinite(normal).all() or np.linalg.norm(normal)<.99:
                raise ValueError('Orientación B-spline incorrecta.')


def sample_band(model,region,face):
    """Conservative forward distance at corresponding native UV points.

    Reverse samples cover all knot spans and the worst observed input
    deviation. Measure against complete triangles, including their edges.
    """
    from freeform_tools_brep_quality import TriangleSearch
    s = region.surface
    params,source = s.witnesses
    actual = np.array([_xyz(face.valueAt(float(u),float(v))) for u,v in params])
    forward = np.linalg.norm(actual-source,axis=1)
    def stations(k):
        return np.sort(np.r_[k,(np.array(k[1:])+k[:-1])*.5])
    us,vs = map(stations,s.knots)
    samples = [_xyz(face.valueAt(float(u),float(v))) for u in us[:-1] for v in vs]
    samples.append(actual[np.argmax(forward)])
    search = _BandSearch(model.points[model.faces[region.indices]],TriangleSearch)
    return forward,[search.distance(q) for q in samples]


class _BandSearch:
    """Partition triangles spatially, pruning by complete bounding boxes."""
    def __init__(self,triangles,search):
        centers = triangles.mean(axis=1)
        self.groups = []
        def split(ids):
            if len(ids)<=256:
                self.groups.append(search(triangles[ids]))
                return
            c = centers[ids]
            dim = np.argmax(np.ptp(c,axis=0))
            half = len(ids)//2
            order = ids[np.argpartition(c[:,dim],half)]
            split(order[:half])
            split(order[half:])
        split(np.arange(len(triangles)))
        self.lo = np.array([g.lo.min(axis=0) for g in self.groups])
        self.hi = np.array([g.hi.max(axis=0) for g in self.groups])

    def distance(self,q):
        d = np.maximum(0.,np.maximum(self.lo-q,q-self.hi))
        lower = np.einsum('ij,ij->i',d,d)
        best = math.inf
        for i in np.argsort(lower):
            if lower[i]>(best+1e-12)**2:
                break
            best = min(best,self.groups[i].distance(q))
        return best
