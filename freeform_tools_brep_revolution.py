"""Experimental native revolution for closed genus-zero meshes (Euler 2).

A real triangle-plane section supplies one open meridian from axis to axis.
Only a single unbranched path, no intermediate axis contacts, is admissible.
Lines preserve analytic supports; smooth spans use cubic Bezier curves.
No original CAD, part names, tolerance relaxation or mesh mutation.
"""
import numpy as np
from time import perf_counter


def axis_frames(points, faces):
    """Area-weighted exact triangular surface moments (not vertex density)."""
    t = points[faces]
    weights = np.linalg.norm(np.cross(t[:,1]-t[:,0], t[:,2]-t[:,0]), axis=1)
    weights /= weights.sum()
    center = weights @ t.mean(axis=1)
    q = t-center
    sums = q.sum(axis=1)
    cov = (np.einsum('i,ijk,ijl->kl',weights,q,q) +
           np.einsum('i,ij,ik->jk',weights,sums,sums))/12
    values, axes = np.linalg.eigh(cov)
    def score(k):
        a,b = [j for j in range(3) if j != k]
        return abs(values[a]-values[b])/max(values[b],1e-30)
    # Try plausible axes only. A second plausible axis may be useful for
    # almost spherical objects, but do not revolve arbitrary non-round bodies.
    for k in sorted(range(3),key=score):
        if score(k) > .12:
            continue
        z = axes[:,k]; x = axes[:,(k+1)%3]; y = np.cross(z,x)
        yield center,np.column_stack((x,y,z))


def half_section(points, faces, center, frame, angle=.17320508075688773):
    """Intersect the actual mesh; retain the positive radial half-plane.

    Graph endpoints are triangle edge/vertex identities, not fuzzy welds.
    Axis crossings in triangle interiors are shared only within their segment.
    Exact on-plane vertices (including poles) are supported.
    """
    c,s = np.cos(angle),np.sin(angle)
    frame = frame @ np.array([[c,-s,0.],[s,c,0.],[0.,0.,1.]])
    q = (points-center) @ frame
    eps = max(float(np.ptp(q,axis=0).max())*1e-11,1e-12)
    q[np.abs(q[:,1])<=eps,1] = 0.
    ys = q[faces,1]
    ids = np.flatnonzero((ys.min(axis=1)<=0)&(ys.max(axis=1)>=0))
    nodes = {}; edges = set()
    for i in ids:
        f=faces[i]; v=q[f,1]
        if np.all(v==0):
            raise ValueError('Coplanar triangle in revolution section.')
        hits={}
        for a,b in zip(f,np.roll(f,-1)):
            a,b=int(a),int(b)
            if q[a,1]==0:
                hits[('v',a)]=q[a,[0,2]].copy()
            if q[a,1]*q[b,1]<0:
                a,b=sorted((a,b))
                u=q[a]+(q[b]-q[a])*(-q[a,1]/(q[b,1]-q[a,1]))
                hits[('e',a,b)]=u[[0,2]]
        if len(hits)<=1: continue
        if len(hits)!=2: raise ValueError('Ambiguous revolution section.')
        (a,p),(b,r)=hits.items()
        if abs(p[0])<=eps: p[0]=0.
        if abs(r[0])<=eps: r[0]=0.
        if p[0]==r[0]==0.:
            raise ValueError('Meridian contains an axial surface segment.')
        if max(p[0],r[0])<=0.:continue
        if p[0]<0. or r[0]<0.:
            cross=p+(r-p)*(-p[0]/(r[0]-p[0]));cross[0]=0.
            key=('axis',)+tuple(sorted((a,b)))
            if p[0]<0.: a,p=key,cross
            else:b,r=key,cross
        nodes[a]=p; nodes[b]=r; edges.add(tuple(sorted((a,b))))
    adj={}
    for a,b in edges:
        adj.setdefault(a,[]).append(b);adj.setdefault(b,[]).append(a)
    ends=[k for k,v in adj.items() if len(v)==1]
    if len(ends)!=2 or any(len(v)>2 for v in adj.values()):
        raise ValueError('Meridian is not one open, unbranched path.')
    if any(nodes[k][0]!=0. for k in ends):
        raise ValueError('Meridian ends do not reach the rotation axis.')
    start=min(ends,key=lambda k:nodes[k][1])
    path=[start];seen={start};prev=None;cur=start
    while True:
        follow=[k for k in adj[cur] if k!=prev]
        if not follow:break
        nxt=follow[0]
        if nxt in seen:raise ValueError('Cyclic meridian graph.')
        path.append(nxt);seen.add(nxt);prev,cur=cur,nxt
    if len(path)!=len(adj):raise ValueError('Multiple revolution sections.')
    profile=np.array([nodes[k] for k in path])
    if len(profile)<3 or np.any(profile[1:-1,0]<=eps) or abs(profile[0,1]-profile[-1,1])<=eps:
        raise ValueError('Intermediate axis contact or collapsed meridian.')
    return frame,profile


def _segment_distance(points,a,b):
    d=b-a; dd=float(d@d)
    if dd<=0:return np.linalg.norm(points-a,axis=1)
    return np.linalg.norm(points-(a+np.clip((points-a)@d/dd,0.,1.)[:,None]*d),axis=1)


def simplify(profile,tolerance):
    """Douglas-Peucker retaining both axis endpoints."""
    todo=[(0,len(profile)-1)];keep={0,len(profile)-1}
    while todo:
        a,b=todo.pop()
        if b<=a+1:continue
        d=_segment_distance(profile[a+1:b],profile[a],profile[b])
        k=int(np.argmax(d))
        if d[k]>tolerance:
            k+=a+1;keep.add(k);todo.extend(((a,k),(k,b)))
    return np.asarray(sorted(keep),dtype=int)


def symmetry_error(points,center,frame,profile,tolerance):
    """Screen every source vertex in radial coordinates before native fitting."""
    xyz=(points-center)@frame
    p=np.column_stack((np.hypot(xyz[:,0],xyz[:,1]),xyz[:,2]))
    ids=simplify(profile,tolerance*.05)
    if len(ids)>512:raise ValueError('Revolution profile too complex.')
    best=np.full(len(p),np.inf)
    for a,b in zip(profile[ids[:-1]],profile[ids[1:]]):
        best=np.minimum(best,_segment_distance(p,a,b))
    return float(best.max())


def fit_profile(profile,tol,max_segments=64):
    """Adaptive cubic fits with sharp turns split and exact straight spans.

    Control radius and chord monotonicity are conservative prefilters.
    Final native topology and bidirectional samples remain mandatory.
    """
    from freeform_tools_brep_general import basis
    ids=simplify(profile,tol*.3)
    p=profile[ids]
    d=np.diff(p,axis=0);length=np.linalg.norm(d,axis=1)
    angles=np.sum(d[:-1]*d[1:],axis=1)/(length[:-1]*length[1:])
    cuts=[0]+[int(ids[i+1]) for i in np.flatnonzero(angles<np.cos(np.deg2rad(28)))]+[len(profile)-1]
    work=list(zip(cuts[:-1],cuts[1:]));result=[]
    while work:
        if len(work)+len(result)>max_segments:
            raise ValueError('Revolution meridian exceeds segment budget.')
        a,b=work.pop(0); q=profile[a:b+1]
        err=_segment_distance(q,q[0],q[-1])
        if err.max()<=tol:
            result.append(q[[0,-1]].copy());continue
        length=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))]
        t=length/length[-1]
        # Uniform arclength samples prevent irregular triangle density bias.
        ts=np.linspace(0,1,max(16,min(128,len(q))))
        v=np.column_stack([np.interp(ts,t,q[:,j]) for j in range(2)])
        mat=basis(ts)
        inner=np.linalg.lstsq(mat[:,1:3],v-mat[:,0,None]*q[0]-mat[:,3,None]*q[-1],rcond=None)[0]
        ctrl=np.vstack((q[0],inner,q[-1]))
        stations=np.unique(np.r_[t,np.linspace(0,1,65)])
        target=np.column_stack([np.interp(stations,t,q[:,j]) for j in range(2)])
        fiterr=np.linalg.norm(basis(stations)@ctrl-target,axis=1)
        chord=q[-1]-q[0]
        safe=(np.isfinite(ctrl).all() and np.all(ctrl[1:-1,0]>0) and
              np.all(np.diff(ctrl,axis=0)@chord>1e-14*float(chord@chord)))
        if safe and fiterr.max()<=tol:
            result.append(ctrl);continue
        k=a+int(np.argmax(err))
        if k<=a or k>=b:k=(a+b)//2
        if k<=a or k>=b:raise ValueError('Cannot fit revolution meridian.')
        work[:0]=[(a,k),(k,b)]
    # Recover exact horizontal/vertical meridian supports despite floating
    # point noise in a tilted STL. The displacement is far smaller than the
    # fitting budget; adjacent segments always receive the same endpoint.
    scale=float(np.linalg.norm(np.ptp(profile,axis=0)))
    limit=min(tol*.1,scale*1e-5)
    joints=np.vstack((result[0][0], [seg[-1] for seg in result]))
    for coord in (0,1):
        a=0
        while a<len(result):
            b=a
            while (b<len(result) and len(result[b])==2 and
                   abs(joints[b+1,coord]-joints[b,coord])<=limit and
                   np.ptp(joints[a:b+2,coord])<=limit and
                   (coord!=0 or min(joints[b:b+2,0])>0)):
                b+=1
            if b>a:joints[a:b+1,coord]=joints[a:b+1,coord].mean()
            a=b+1
    for i,seg in enumerate(result):
        seg[0]=joints[i];seg[-1]=joints[i+1]
    return result


def native_revolution(center,frame,segments,app,part):
    def vec(p):
        return app.Vector(float(p[0]),0.,float(p[1]))
    edges=[]
    for ctrl in segments:
        if len(ctrl)==2:
            edges.append(part.makeLine(vec(ctrl[0]),vec(ctrl[-1])))
        else:
            curve=part.BezierCurve()
            curve.setPoles([vec(x) for x in ctrl]);edges.append(curve.toShape())
    edges.append(part.makeLine(vec(segments[-1][-1]),vec(segments[0][0])))
    wire=part.Wire(edges)
    if not wire.isClosed() or not wire.isValid():raise ValueError('Invalid revolution wire.')
    face=part.Face(wire)
    if not face.isValid() or face.Area<=0:raise ValueError('Invalid revolution profile face.')
    # Construct at the exact local axis, then apply a rigid placement.
    # This avoids converting near-horizontal planar disks into tiny cones
    # merely because a tilted world-space point was rounded.
    shape=face.revolve(app.Vector(),app.Vector(0,0,1),360.)
    rotation=app.Rotation(*(app.Vector(*frame[:,i].tolist()) for i in range(3)), 'ZXY')
    shape.Placement=app.Placement(app.Vector(*center.tolist()),rotation)
    return shape


def validate_revolution(shape,model,tree,samples,tick,app,part):
    from freeform_tools_brep_cad import _validate_shape
    from freeform_tools_brep_quality import stats,_samples
    tol=model.settings.organic_tolerance
    if not 0<len(shape.Faces)<len(model.faces):raise ValueError('Revolution does not reduce face count.')
    # Same solid, shell, Euler (periodic seams and poles), native BOP,
    # topological tolerance and volume gates as analytic surfaces.
    tick('Checking revolution topology and BOP')
    _validate_shape(model,shape,shape.Faces,True)
    reverse=[]
    for face in shape.Faces:
        tick('Checking revolution BRep-to-mesh distances')
        u0,u1,v0,v1=face.ParameterRange
        seeds=[]
        if type(face.Surface).__name__=='Plane':
            # Rectangular UV corners need not belong to trimmed disks.
            pp,ff=face.tessellate(max(tol*.2,1e-6))
            xyz=np.array([(v.x,v.y,v.z) for v in pp])
            for q in _samples(xyz[np.asarray(ff,dtype=int)]):
                _,pairs,_=part.Vertex(app.Vector(*q.tolist())).distToShape(face)
                if not pairs:raise ValueError('Cannot sample trimmed revolution face.')
                seeds.append(tuple(pairs[0][1]))
        else:
            # Faces generated by a full revolution are complete angular
            # domains; verify sampled points belong to the actual trim.
            for u in np.linspace(u0,u1,25):
                for v in np.linspace(v0,v1,17):
                    q=face.valueAt(float(u),float(v))
                    if face.isInside(q,1e-7,True):seeds.append(tuple(q))
        for edge in face.Edges:
            if edge.Length<=1e-9:seeds.extend(tuple(v.Point) for v in edge.Vertexes)
            else:seeds.extend(tuple(v) for v in edge.discretize(Number=65))
        if not seeds:raise ValueError('Empty revolution face samples.')
        d=tree.distances(np.unique(np.asarray(seeds),axis=0))
        if not np.isfinite(d).all() or d.max()>tol:
            raise ValueError('Revolution BRep-to-mesh deviation %.6g mm > %.6g mm.'%(d.max(),tol))
        reverse.extend(d)
    forward=[];boundary=part.Compound(shape.Faces)
    for i,q in enumerate(samples):
        if i%16==0:tick('Checking revolution mesh-to-BRep distances')
        d=float(boundary.distToShape(part.Vertex(app.Vector(*q.tolist())))[0])
        if not np.isfinite(d) or d>tol:
            raise ValueError('Revolution mesh-to-BRep deviation %.6g mm > %.6g mm.'%(d,tol))
        forward.append(d)
    return stats(forward),stats(reverse)


def reconstruct_revolution(model,checkpoint=None,diagnostic=None):
    from freeform_tools_brep_auto import StopReconstruction
    from freeform_tools_brep_general import ProjectionTree,source_samples
    from freeform_tools_brep_cad import Result
    from freeform_tools_mesh_cad import verified_native
    import FreeCAD as App
    import Part
    tick=checkpoint or (lambda stage:None)
    start=perf_counter();attempts=[]
    result=Result('failed',None,np.full_like(model.labels,-1),general={'attempts':attempts})
    tol=model.settings.organic_tolerance
    def failure(exc):
        attempts.append(str(exc) or type(exc).__name__)
        if diagnostic is not None:diagnostic.event('attempt_rejected',reason=attempts[-1])
    try:
        if model.euler!=2:raise ValueError('Axis-to-axis revolution requires Euler characteristic two.')
        tick('Estimating revolution axis')
        candidates=[]
        for center,frame in axis_frames(model.points,model.faces):
            for angle in (.1732050808,.419,.791):
                tick('Extracting axis-to-axis meridian')
                try:
                    fr,profile=half_section(model.points,model.faces,center,frame,angle)
                    error=symmetry_error(model.points,center,fr,profile,tol)
                    if error>tol*.9:raise ValueError('Rotational symmetry error %.6g mm exceeds screening budget %.6g mm.'%(error,tol*.9))
                    candidates.append((center,fr,profile,error))
                    break
                except ValueError as exc:failure(exc)
            if candidates:break
        if not candidates:raise ValueError('No single near-axisymmetric axis-to-axis section.')
        tick('Validating source mesh for revolution')
        _,note=verified_native(model.points,model.faces,allow_exact=True)
        if note:result.notes.append(note)
        tree=ProjectionTree(model.points[model.faces]);samples=source_samples(model.points,model.faces)
        for center,fr,profile,error in candidates:
            for fraction in (.1,.04,.25):
                tick('Fitting revolution profile')
                try:
                    segments=fit_profile(profile,tol*fraction)
                    if diagnostic is not None:
                        diagnostic.event('revolution_fit',axis=fr[:,2].tolist(),axis_origin=center.tolist(),
                                         symmetry_error_mm=error,profile_tolerance_mm=tol*fraction,
                                         sections=len(segments),linear_sections=sum(len(s)==2 for s in segments))
                    shape=native_revolution(center,fr,segments,App,Part)
                    forward,reverse=validate_revolution(shape,model,tree,samples,tick,App,Part)
                    result.status='complete';result.shape=shape;result.labels[:]=0;result.coverage=1.
                    result.forward=forward;result.reverse=reverse;result.volume=float(shape.Volume);result.tolerance=float(shape.getTolerance(1))
                    result.general.update(strategy='revolution',sections=len(segments),
                                          linear_sections=sum(len(s)==2 for s in segments),
                                          cubic_sections=sum(len(s)==4 for s in segments),
                                          axis=fr[:,2].tolist(),axis_origin=center.tolist(),
                                          symmetry_error_mm=error,poles=0,patches=0,
                                          surface_types=[type(f.Surface).__name__ for f in shape.Faces])
                    break
                except StopReconstruction:raise
                except Exception as exc:failure(exc)
            if result.shape is not None:break
    except StopReconstruction:raise
    except Exception as exc:failure(exc)
    if result.shape is None:result.issues[-1]='No axis-to-axis revolution passed all validation gates.'
    result.seconds=perf_counter()-start
    return result
