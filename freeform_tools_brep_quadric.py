"""NumPy fits of a single cone nappe and spherical supports, with evidence tests."""
from dataclasses import dataclass, replace
import math
import numpy as np

from freeform_tools_brep_cylinder import basis


@dataclass(frozen=True)
class Cone:
    origin: np.ndarray
    axis: np.ndarray
    radius: float
    slope: float
    low: float
    high: float
    sweep: float
    inward: bool
    residual: float
    rms: float
    facet: float
    stability: float
    witness: object = None
    kind = 'cone'

    @property
    def apex(self):
        return self.origin - self.axis*(self.radius/self.slope)

    @property
    def semiangle(self):
        return math.atan(abs(self.slope))

    def radius_at(self, z):
        return self.radius + z*self.slope

    def radial(self, p):
        d = p-self.origin
        return d - (d @ self.axis)[..., None]*self.axis

    def errors(self, p):
        d = p-self.origin
        z = d @ self.axis
        rho = np.linalg.norm(d-z[..., None]*self.axis, axis=-1)
        return (rho-self.radius_at(z))*math.cos(self.semiangle)


@dataclass(frozen=True)
class Sphere:
    origin: np.ndarray
    radius: float
    inward: bool
    residual: float
    rms: float
    facet: float
    stability: float
    coverage: float
    witness: object = None
    kind = 'sphere'

    def errors(self, p):
        return np.linalg.norm(p-self.origin, axis=-1)-self.radius


class Samples:
    """A single connected set of triangles supplied to competing fitters."""
    def __init__(self, p, f, area, normals, ids):
        self.p, self.f, self.area, self.normals, self.ids = p, f, area, normals, ids
        vertices, inverse = np.unique(f[ids], return_inverse=True)
        self.faces = inverse.reshape(-1, 3)
        self.points = p[vertices]
        self.n = normals[ids]
        self.w = area[ids] / area[ids].sum()
        self.a = np.bincount(inverse.ravel(), weights=np.repeat(self.w, 3))/3
        self.origin = self.points[0] + self.a @ (self.points-self.points[0])
        self.mean = self.w @ self.n
        centered = self.n-self.mean
        self.values, self.axes = np.linalg.eigh((centered.T*self.w) @ centered)
        self._mask = None

    def anchors(self):
        """Detect full normal fans. A new point on a chord has only two normals."""
        if self._mask is None:
            index = self.faces.ravel()
            counts = np.bincount(index)
            def average(x):
                return np.bincount(index, weights=np.repeat(x, 3))/counts
            mean = np.stack([average(q) for q in self.n.T], axis=1)
            cov = np.empty((len(counts), 3, 3))
            for i in range(3):
                for j in range(i+1):
                    cov[:,i,j] = cov[:,j,i] = average(self.n[:,i]*self.n[:,j])-mean[:,i]*mean[:,j]
            spread = np.linalg.eigvalsh(cov)
            keep = spread[:,1] > 1e-11
            if keep.sum() < 12:
                keep = spread[:,2] > 1e-10
            if keep.sum() < 10:
                keep[:] = True
            self._mask = keep
        return self._mask

    def check(self, support):
        """Include the worst observed point in the downstream native samples."""
        q = self.points
        err = support.errors(q)
        residual = float(np.max(np.abs(err)))
        rms = float(np.sqrt(np.mean(err**2)))
        i, j, k = self.faces.T
        peak, point = residual, q[np.argmax(np.abs(err))]
        def check(points):
            nonlocal peak, point
            if not len(points):
                return
            errors = abs(support.errors(points))
            worst = np.argmax(errors)
            if errors[worst] > peak:
                peak, point = float(errors[worst]), points[worst]
        for a,b in ((i,j),(j,k),(k,i)):
            check((q[a]+q[b])*.5)
            # Projection of the center (sphere) or axis (cone) onto each chord.
            v, d = q[a]-support.origin, q[b]-q[a]
            if support.kind == 'cone':
                dz = d @ support.axis
                v -= (v @ support.axis)[:,None]*support.axis
                d -= dz[:,None]*support.axis
            length2 = np.maximum(1e-24,np.einsum('ij,ij->i',d,d))
            t = -np.einsum('ij,ij->i',v,d)/length2
            if support.kind == 'cone':
                # Stationary point of radial distance minus the varying radius.
                slope = dz*support.slope
                h = np.linalg.norm(v+t[:,None]*d,axis=1)
                valid = length2 > slope*slope
                t[valid] += (slope*h)[valid]/np.sqrt((length2*(length2-slope*slope))[valid])
            t = np.clip(t,0.,1.)
            check(q[a]+(q[b]-q[a])*t[:,None])
        check((q[i]+q[j]+q[k])/3)
        if support.kind == 'sphere':
            n = self.n
            foot = support.origin + n*np.einsum('ij,ij->i',q[i]-support.origin,n)[:,None]
            inside = np.ones(len(i),bool)
            for a,b in ((i,j),(j,k),(k,i)):
                inside &= np.einsum('ij,ij->i',np.cross(q[b]-q[a],foot-q[a]),n) >= 0
            check(foot[inside])
        if not math.isfinite(peak):
            return None
        return replace(support, residual=residual, rms=rms, facet=peak, witness=point.copy())


def _weights(err, w):
    cutoff = max(1e-9, 2.5*float(np.median(np.abs(err))))
    return np.sqrt(w/np.maximum(1., abs(err)/cutoff))


def _pattern(err, design, w, scale):
    """Detect systematic departures from the support, independent of user budget."""
    if len(err) < 3*design.shape[1]:
        return False
    energy = w @ (err*err)
    if energy < max(2e-6, scale*2e-5)**2*w.sum():
        return False
    root = np.sqrt(w)
    fit = np.linalg.lstsq(design*root[:,None], err*root, rcond=1e-7)[0]
    return w @ (design @ fit - err)**2 < .22*energy


def sphere_fit(data, cfg):
    if len(data.ids) < 16 or data.values[0] < .00015:
        return None
    mask = data.anchors()
    p = data.points[mask]-data.origin
    w = data.a[mask]
    if len(p) < 10:
        return None
    root = np.sqrt(w)
    mat = np.column_stack((2*p,np.ones(len(p))))
    coeff, _, rank, _ = np.linalg.lstsq(mat*root[:,None],(p*p).sum(axis=1)*root,rcond=1e-9)
    center = coeff[:3]
    r2 = coeff[3]+center @ center
    if rank != 4 or r2 <= 1e-16:
        return None
    radius = math.sqrt(r2)
    for _ in range(8):
        d = p-center
        lengths = np.linalg.norm(d, axis=1)
        if lengths.min() < 1e-10:
            return None
        normal = d/lengths[:,None]
        err = lengths-radius
        root = _weights(err,w)
        jac = np.column_stack((normal,np.ones(len(p))))
        delta, _, rank, sv = np.linalg.lstsq(jac*root[:,None], err*root, rcond=1e-8)
        if rank != 4 or sv[-1]/sv[0] < .003:
            return None
        center += delta[:3]
        radius += delta[3]
        if max(abs(delta)) < 1e-11:
            break
    if radius <= 1e-8:
        return None
    center += data.origin
    q = data.points-center
    r = np.linalg.norm(q, axis=1)
    if r.min() <= 1e-10 or max(abs(r[mask]-radius)) > .015*radius:
        return None
    unit = q/r[:,None]
    x,y,z = unit[mask].T
    if _pattern(r[mask]-radius, np.column_stack((x*x-y*y,y*y-z*z,x*y,y*z,z*x)),
                w, radius):
        return None
    # Guard against patches of a plane, torus or freeform surface.
    mid = q[data.faces].mean(axis=1)
    dots = np.einsum('ij,ij->i',mid,data.n)/np.maximum(np.linalg.norm(mid,axis=1),1e-20)
    sign = -1 if data.w @ dots < 0 else 1
    if (sign*dots).min() < .90 or data.w @ (1.-sign*dots) > .01:
        return None
    coverage = float(data.area[data.ids].sum()/(4.*math.pi*radius**2))
    if not .012 < coverage < 1.03:
        return None
    fit = Sphere(center,float(radius),sign < 0,0.,0.,0.,float(sv[-1]/sv[0]),coverage)
    result = data.check(fit)
    return result if result and result.facet < .045*radius else None


def cone_fit(data, cfg):
    """Estimate a plane in normal space, then jointly fit axis, offset and taper."""
    if (len(data.ids) < 8 or data.values[1] < .0003 or
            data.values[0] > min(.003, .12*data.values[1])):
        return None
    axis = data.axes[:,0].copy()
    if axis[np.argmax(abs(axis))] < 0:
        axis *= -1
    axial = float(axis @ data.mean)
    if abs(axial) < 5e-5 or abs(axial) > .9995:
        return None
    mask = data.anchors()
    p = data.points[mask]-data.origin
    w = data.a[mask]
    if len(p) < 8:
        return None
    # Estimate the projected center from the normal lines, allowing different
    # radii at each station. This also handles a short sector of a frustum.
    frame = basis(axis)
    sideways = np.cross(data.n,axis) @ frame.T
    mid = (data.points[data.faces].mean(axis=1)-data.origin) @ frame.T
    root = np.sqrt(data.w)
    uv = np.linalg.lstsq(sideways*root[:,None], (sideways*mid).sum(axis=1)*root,rcond=1e-8)[0]
    center = uv @ frame
    if not np.isfinite(center).all():
        return None
    z = p @ axis
    radius, slope = np.linalg.lstsq(np.c_[np.ones(len(z)),z]*np.sqrt(w[:,None]),
                                    np.linalg.norm((p-center) @ frame.T,axis=1)*np.sqrt(w),rcond=1e-9)[0]
    for _ in range(12):
        d = p-center
        frame = basis(axis)
        z = d @ axis
        uv = d @ frame.T
        rho = np.linalg.norm(uv,axis=1)
        use = rho > max(1e-9, rho.max()*.002)
        if use.sum() < 8 or radius <= 0 or abs(slope) > 30:
            return None
        radial = uv/np.maximum(rho[:,None],1e-20)
        err = rho-radius-slope*z
        root = _weights(err[use], w[use])
        dz = max(float(np.ptp(z)),1e-9)
        mat = np.column_stack((radial,np.ones(len(p)),z/dz,radial*((z+slope*rho)/dz)[:,None]))
        delta, _, rank, sv = np.linalg.lstsq(mat[use]*root[:,None],err[use]*root,rcond=1e-9)
        if rank != 6 or sv[-1]/sv[0] < 1e-5:
            # A single fan has only one nonzero station. The observed apex
            # supplies the two missing tilt constraints, never invent a tip.
            if (~use).sum() != 1 or np.ptp(z[use]) > 1e-5*dz:
                return None
            apex = p[~use][0]
            center = apex-axis*(apex@axis)
            heights = z[use]-apex@axis
            slope = np.median(np.linalg.norm((p[use]-apex) @ frame.T,axis=1)/heights)
            radius = -slope*(apex@axis)
            sv = np.array([1.,.01])
            break
        center += delta[:2] @ frame
        radius += delta[2]
        slope += delta[3]/dz
        axis = axis + (delta[4:] @ frame)/dz
        axis /= np.linalg.norm(axis)
        off = center @ axis
        center -= off*axis
        radius -= off*slope
        if max(abs(delta)) < 1e-10:
            break
    if abs(slope) < 1e-4 or abs(slope) > 15. or not np.isfinite(radius):
        return None
    center += data.origin
    d = data.points-center
    z = d @ axis
    radial = d-z[:,None]*axis
    rho = np.linalg.norm(radial,axis=1)
    r = radius+slope*z
    residuals = rho-r
    if (r.min() < -cfg.tolerance or r.max() <= 1e-8 or
            abs(slope)*np.ptp(z) < max(1e-5, r.max()*1e-4) or
            np.max(abs(residuals[mask])) > .02*r.max()):
        return None
    use = mask & (rho > r.max()*.002)
    unit = radial/np.maximum(rho[:,None],1e-20)
    x,y = (unit[use] @ basis(axis).T).T
    h = z[use]/max(float(np.ptp(z)),1e-12)
    if _pattern(residuals[use],np.column_stack((np.ones(len(h)),h,x*x-y*y,x*y,h*h,h*h*x,h*h*y)),
                data.a[use],radius):
        return None
    mid = radial[data.faces].mean(axis=1)
    predicted = mid/np.maximum(np.linalg.norm(mid,axis=1)[:,None],1e-20)-slope*axis
    dots = np.einsum('ij,ij->i',predicted,data.n)/math.hypot(1.,slope)
    sign = -1 if data.w @ dots < 0 else 1
    if (sign*dots).min() < .90 or data.w @ (1.-sign*dots) > .012:
        return None
    # Infer angular support away from the pole, whose azimuth is undefined.
    u,v = (unit[rho > r.max()*.002] @ basis(axis).T).T
    phi = np.sort(np.arctan2(v,u))
    gap = math.degrees(float(np.diff(np.r_[phi,phi[0]+2*math.pi]).max()))
    sweep = 360. if gap <= cfg.cylinder_step + 1e-5 else 360.-gap
    if sweep < 30.-1e-4:
        return None
    fit = Cone(center,axis,float(radius),float(slope),float(z.min()),float(z.max()),
               sweep,sign < 0,0.,0.,0.,float(sv[-1]/sv[0]))
    result = data.check(fit)
    return result if result and result.facet <= .045*r.max() else None
