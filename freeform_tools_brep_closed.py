"""Experimental six-chart reconstruction of closed radial genus-zero meshes.

No mesh repair, no analytic substitution. A radial atlas is accepted only
when the complete oriented input has degree one about a common center.
Shared chart edges use the same clamped cubic control curves. Distance checks
are point correspondences on the original triangles, not a certified bound.
"""
from dataclasses import dataclass
import numpy as np
from freeform_tools_spline_math import knot_data
from freeform_tools_brep_freeform import _basis, _controls


@dataclass(frozen=True)
class AtlasPatch:
    net: np.ndarray
    knots: tuple
    normal: np.ndarray
    peak: float
    rms: float
    tangent: tuple = ()
    kind = 'bspline'
    atlas = True


def frames():
    result = []
    for axis in range(3):
        for sign in (-1.,1.):
            n = np.eye(3)[axis]*sign
            u = np.eye(3)[(axis+1)%3]
            result.append(np.array([n,u,np.cross(n,u)]))
    return np.array(result)


FRAMES = frames()


def _chart(points):
    return np.argmax(points@FRAMES[:,0].T,axis=1)


def _uv(points, frame):
    q = points@frame.T
    return np.clip(.5*(q[:,1:]/q[:,0,None]+1.),0.,1.)


def _rays(uv,frame):
    return frame[0]+(2*uv[:,0:1]-1)*frame[1]+(2*uv[:,1:2]-1)*frame[2]


def radial_center(points,faces):
    """Strictly positive radial face orientation and degree one, not a guess.

    This is a conservative kernel test: reject folded/overhanging inputs.
    Native self-intersection validation remains mandatory before CAD output.
    """
    t = points[faces]
    origin = (points.min(axis=0)+points.max(axis=0))/2
    q = t-origin
    flux = np.einsum('ij,ij->i',q[:,0],np.cross(q[:,1],q[:,2]))
    centroid = origin + np.sum(flux[:,None]*q.sum(axis=1),axis=0)/(4*flux.sum())
    normal = np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
    normal /= np.linalg.norm(normal,axis=1)[:,None]
    scale = np.linalg.norm(np.ptp(points,axis=0))
    def candidates():
        yield centroid
        yield origin
        yield points.mean(axis=0)
        # Feasibility search in the intersection of inward face halfspaces.
        # Bounded effort: a failure is not proof that the kernel is empty.
        x=centroid-origin
        offsets=np.einsum('ij,ij->i',normal,t[:,0]-origin)
        margin=scale*1e-8
        for _ in range(160):
            violation=normal@x-offsets+margin
            k=int(np.argmax(violation))
            if violation[k]<=0:
                yield x+origin
                return
            x-=violation[k]*normal[k]
    for center in candidates():
        q = t-center
        if np.min(np.einsum('ij,ij->i',normal,q[:,0])) <= scale*1e-10:
            continue
        a,b,c = q.transpose(1,0,2)
        la,lb,lc = np.linalg.norm(q,axis=2).T
        det = np.einsum('ij,ij->i',a,np.cross(b,c))
        den = la*lb*lc + np.einsum('ij,ij->i',a,b)*lc + np.einsum('ij,ij->i',b,c)*la + np.einsum('ij,ij->i',c,a)*lb
        if abs(np.arctan2(det,den).sum()*2-4*np.pi)<1e-6:
            return center
    raise ValueError('La malla cerrada no admite una parametrización radial segura.')


class RayChart:
    """Intersect cube-map rays with the actual triangles, using conservative bins."""
    def __init__(self,triangles,frame):
        self.frame=frame
        q=triangles@frame.T
        # Any point of the triangle in this cube cone satisfies these four
        # linear inequalities. Reject only if all its vertices violate one.
        z,x,y=q.transpose(2,0,1)
        keep=(z.max(axis=1)>0)
        for w in (z+x,z-x,z+y,z-y):
            keep &= w.max(axis=1)>=-1e-12
        q=q[keep]
        if not len(q): raise ValueError('Carta radial sin intersecciones.')
        self.cross=np.cross(q,np.roll(q,-1,axis=1))
        self.cross_eps=1e-11*np.maximum(np.linalg.norm(self.cross,axis=2),1e-15)
        self.n=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0])
        self.h=np.einsum('ij,ij->i',self.n,q[:,0])
        positive=np.min(q[:,:,0],axis=1)>0
        self.lo=np.full((len(q),2),-1.)
        self.hi=np.full((len(q),2),1.)
        projected=q[positive,:,1:]/q[positive,:,0,None]
        self.lo[positive]=projected.min(axis=1)
        self.hi[positive]=projected.max(axis=1)

    def hit(self,uv):
        xy=2*uv-1
        cell=np.clip(((xy+1)*8).astype(int),0,15)
        key=cell[:,0]*16+cell[:,1]
        out=np.empty((len(xy),3))
        for k in np.unique(key):
            ids=np.flatnonzero(key==k)
            lo=np.array([k//16,k%16])/8.-1
            hi=lo+.125
            take=np.flatnonzero(np.all(self.lo<=hi+1e-12,axis=1)&np.all(self.hi>=lo-1e-12,axis=1))
            rays=np.column_stack((np.ones(len(ids)),xy[ids]))
            for i,ray in zip(ids,rays):
                # Oriented spherical edge halfspaces select the intersected facet.
                ok=np.all(self.cross[take]@ray >= -self.cross_eps[take],axis=1)
                candidates=take[ok]
                if not len(candidates): raise ValueError('Carta radial sin intersecciones.')
                depth=self.h[candidates]/(self.n[candidates]@ray)
                if not np.isfinite(depth).all() or depth.min()<=0 or np.ptp(depth)>1e-6*max(1.,depth.max()):
                    raise ValueError('La malla cerrada no admite una parametrización radial segura.')
                out[i]=(ray*depth.mean())@self.frame
        return out


def evaluate(net,knots,uv):
    out=[]
    for start in range(0,len(uv),8192):
        a,b=(_basis(t,knots) for t in uv[start:start+8192].T)
        out.append(np.einsum('ij,ijm->im',a,np.einsum('jlm,il->ijm',net,b)))
    return np.vstack(out)


def _grid(t):
    return np.stack(np.meshgrid(t,t,indexing='ij'),axis=-1).reshape(-1,2)


def fit(points,faces,tolerance):
    center=radial_center(points,faces)
    q=points-center
    tri=q[faces]
    charts=[RayChart(tri,frame) for frame in FRAMES]
    # Sample every vertex, triangle centroid and unique edge midpoint.
    edges=np.unique(np.sort(faces[:,[0,1,1,2,2,0]].reshape(-1,2),axis=1),axis=0)
    source=np.vstack((q,tri.mean(axis=1),q[edges].mean(axis=1)))
    labels=_chart(source)
    samples=[source[labels==i] for i in range(6)]
    params=[_uv(s,frame) for s,frame in zip(samples,FRAMES)]
    # Triangle colors are assigned by centroid; charts themselves cut across
    # triangles, and their shared boundary is independent of triangulation.
    groups=_chart(tri.mean(axis=1))
    if len(np.unique(groups))!=6: raise ValueError('Carta radial sin intersecciones.')
    for n in (5,7,9,13,17,21):
        _,_,knots=knot_data(n)
        ts=_controls(knots)
        uv=_grid(ts)
        inv=np.linalg.inv(_basis(ts,knots))
        patches=[]
        for i,chart in enumerate(charts):
            grid=chart.hit(uv).reshape(n,n,3)
            net=np.einsum('ij,jkm,lk->ilm',inv,grid,inv)
            forward=np.linalg.norm(evaluate(net,knots,params[i])-samples[i],axis=1)
            # Uniform within every knot interval, including both boundaries.
            stations=np.linspace(0,1,4*(n-3)+1)
            checks=_grid(stations)
            pred=evaluate(net,knots,checks)
            ref=chart.hit(checks)
            reverse=np.linalg.norm(pred-ref,axis=1)
            # Check orientation of the surface at a dense regular sampling.
            grid_pred=pred.reshape(len(stations),len(stations),3)
            du=np.diff(grid_pred,axis=0)[:,:-1]
            dv=np.diff(grid_pred,axis=1)[:-1,:]
            if np.min(np.einsum('ijk,ijk->ij',np.cross(du,dv),grid_pred[:-1,:-1]))<=0:
                break
            peak=max(forward.max(),reverse.max())
            if peak>tolerance:
                break
            patches.append((AtlasPatch(net+center,(knots,knots),FRAMES[i,0],float(peak),float(np.sqrt(np.mean(forward**2)))),forward,reverse))
        if len(patches)==6:
            # Verify all 12 edge curves share identical poles, in either direction.
            check_edges([p[0] for p in patches])
            return patches,groups
    raise ValueError('El atlas B-spline cerrado supera la tolerancia orgánica.')


def check_edges(patches):
    sides=[(i,e) for i,p in enumerate(patches) for e in (p.net[0],p.net[-1],p.net[:,0],p.net[:,-1])]
    for i,e in sides:
        matches=[j for j,b in sides if j!=i and (np.max(abs(e-b))<1e-8 or np.max(abs(e-b[::-1]))<1e-8)]
        if len(matches)!=1: raise ValueError('Límite compartido incompatible.')


def seam_angle(patches):
    """Maximum sampled tangent-plane mismatch along the 12 matched edges."""
    t=np.linspace(0,1,33)
    h=1e-5
    sides=[]
    for i,p in enumerate(patches):
        for side,edge in enumerate((p.net[0],p.net[-1],p.net[:,0],p.net[:,-1])):
            uv=(np.c_[np.full_like(t,side),t] if side<2 else np.c_[t,np.full_like(t,side-2)])
            derivatives=[]
            for k in (0,1):
                delta=np.eye(2)[k]*h
                a=np.clip(uv-delta,0,1);b=np.clip(uv+delta,0,1)
                derivatives.append(evaluate(p.net,p.knots[0],b)-evaluate(p.net,p.knots[0],a))
            n=np.cross(*derivatives)
            lengths=np.linalg.norm(n,axis=1)
            if not np.isfinite(lengths).all() or lengths.min()<=1e-20:
                raise ValueError('Orientación B-spline incorrecta.')
            n/=lengths[:,None]
            sides.append((i,edge,n))
    worst=0.
    for index,(i,e,n) in enumerate(sides):
        for j,b,m in sides[index+1:]:
            if i==j: continue
            if np.max(abs(e-b))<1e-8: aligned=m
            elif np.max(abs(e-b[::-1]))<1e-8: aligned=m[::-1]
            else: continue
            worst=max(worst,float(np.degrees(np.arccos(np.clip(np.einsum('ij,ij->i',n,aligned),-1,1))).max()))
    return worst


def extend_closed(model,area):
    # Do not replace recognized functional surfaces or fill missing regions.
    if model.regions or model.volume is None or model.euler!=2:
        return False
    try:
        patches,groups=fit(model.points,model.faces,model.settings.organic_tolerance)
        angle=seam_angle([p[0] for p in patches])
    except (ValueError,np.linalg.LinAlgError) as exc:
        model.freeform_issues.append((len(model.faces),str(exc)))
        return False
    from freeform_tools_brep_regions import Region
    for k,(patch,_,_) in enumerate(patches):
        ids=np.flatnonzero(groups==k)
        model.regions.append(Region(ids,float(area[ids].sum()),patch))
        model.labels[ids]=k
    model.closed_atlas=patches
    model.closed_atlas_angle=angle
    model.freeform_issues.clear()
    return True


def build_closed(model):
    import FreeCAD as App
    import Part
    from freeform_tools_brep_cad import Result,_assemble
    from freeform_tools_brep_quality import stats
    faces=[]
    for s,_,_ in model.closed_atlas:
        n=len(s.net)
        degree,mults,knots=knot_data(n)
        surface=Part.BSplineSurface()
        surface.buildFromPolesMultsKnots([[App.Vector(*p) for p in row] for row in s.net.tolist()],mults,mults,knots,knots,False,False,degree,degree)
        face=surface.toShape()
        if face.isNull() or not face.isValid() or len(face.Edges)!=4:
            raise ValueError('Cara B-spline inválida.')
        faces.append(face)
    shape=_assemble(App,Part,model,faces,True)
    # Verify post-sew surfaces by matching full control nets; retain the
    # original mathematical correspondence samples only if support unchanged.
    unmatched=list(shape.Faces)
    for s,_,_ in model.closed_atlas:
        for face in unmatched:
            native=face.Surface
            if type(native).__name__!='BSplineSurface': continue
            degree,mults,knots=knot_data(len(s.net))
            if (native.UDegree!=degree or native.VDegree!=degree
                    or native.isURational() or native.isVRational()
                    or native.isUPeriodic() or native.isVPeriodic()
                    or list(native.getUMultiplicities())!=mults
                    or list(native.getVMultiplicities())!=mults
                    or len(native.getUKnots())!=len(knots)
                    or len(native.getVKnots())!=len(knots)
                    or np.max(abs(np.array(native.getUKnots())-knots))>1e-12
                    or np.max(abs(np.array(native.getVKnots())-knots))>1e-12
                    or np.max(abs(np.array(face.ParameterRange)-[0.,1.,0.,1.]))>1e-10
                    or len(face.Edges)!=4): continue
            poles=np.array([[(v.x,v.y,v.z) for v in row] for row in native.getPoles()])
            if poles.shape!=s.net.shape or np.max(abs(poles-s.net))>1e-8: continue
            normal=face.normalAt(.5,.5)
            if np.array([normal.x,normal.y,normal.z])@s.normal<=0:
                raise ValueError('Orientación B-spline incorrecta.')
            unmatched.remove(face)
            break
        else: raise ValueError('El cosido ha cambiado la superficie libre.')
    if unmatched or len(shape.Edges)!=12 or len(shape.Vertexes)!=8:
        raise ValueError('Límite compartido incompatible.')
    # Native geometry is unchanged; samples measured against exact source
    # points and the corresponding UV points, not nearest-distance estimates.
    organic={i:(stats(a),stats(b)) for i,(_,a,b) in enumerate(model.closed_atlas)}
    return Result('complete',shape,model.labels.copy(),coverage=1.,forward=stats(np.concatenate([a for _,a,b in model.closed_atlas])),reverse=stats(np.concatenate([b for _,a,b in model.closed_atlas])),volume=float(shape.Volume),tolerance=float(shape.getTolerance(1)),organic=organic)
