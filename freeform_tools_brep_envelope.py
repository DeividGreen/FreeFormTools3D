"""Preserve globally supported native geometry even with an incomplete partition.

An independently fitted support is eligible only when the entire source is
on its *material* side, within measured discretisation error. Build a small
faceted guide extended across those supports, then clip with their exact
native solids. Unknown regions remain local faceted trims. This is a
candidate generator, NOT a global replacement for the existing assemblers.
Every result is checked against the unchanged source mesh and native BRep.
"""
from collections import Counter
from time import perf_counter
import numpy as np

KINDS=('plane','cylinder','cone','sphere','torus')
NATIVE={'plane':'Plane','cylinder':'Cylinder','cone':'Cone','sphere':'Sphere','torus':'Toroid'}


def signed(s,p):
    """Material-side signed distance and outward gradient."""
    p=np.asarray(p,dtype=float)
    if s.kind=='plane':
        return (p-s.origin)@s.normal,np.broadcast_to(s.normal,p.shape)
    d=p-s.origin
    if s.kind=='sphere':
        radius=np.linalg.norm(d,axis=1)
        value=radius-s.radius;grad=d/np.maximum(radius[:,None],1e-14)
    else:
        z=d@s.axis;rad=d-z[:,None]*s.axis;rho=np.linalg.norm(rad,axis=1)
        grad=rad/np.maximum(rho[:,None],1e-14)
        if s.kind=='cylinder':
            value=rho-s.radius
        elif s.kind=='cone':
            c=np.cos(s.semiangle);value=(rho-s.radius_at(z))*c;grad=(grad-s.slope*s.axis)*c
        elif s.kind=='torus':
            r=rho-s.major;length=np.hypot(r,z)
            value=length-s.minor;grad=(r[:,None]*grad+z[:,None]*s.axis)/np.maximum(length[:,None],1e-14)
        else:raise ValueError('Unsupported native envelope surface.')
    return (-value,-grad) if s.inward else (value,grad)


def select_supports(model):
    """No preferred axis, density or fixture. Merge duplicate fits by
    their signed distances/normals over the finite original regions."""
    p=model.points;tol=model.settings.tolerance
    extent=float(np.linalg.norm(np.ptp(p,axis=0)))
    selected=[]
    for k,r in sorted(enumerate(model.regions),key=lambda x:-x[1].area):
        s=r.surface
        if s.kind not in KINDS:continue
        err=max(float(getattr(s,'residual',0)),float(getattr(s,'facet',0)))
        if err>tol:continue
        # A global material-side constraint must not swallow a local convex
        # boss or invent a hole. Use support orientation, not either sign.
        d,g=signed(s,p)
        margin=min(.25*tol,max(2e-6*extent,2*err))
        if not np.isfinite(d).all() or d.max()>margin:continue
        # Compare functions on the actual source, including varying radius/
        # axis. Do not equate parallel offset faces or narrow opposite walls.
        duplicate=None
        for item in selected:
            old=item['surface']
            if old.kind!=s.kind:continue
            u,v=signed(old,p)
            eps=min(.02*tol,max(2e-6*extent,4*max(s.residual,old.residual)))
            if np.max(abs(u-d))<=eps and np.mean(np.einsum('ij,ij->i',v,g))>.999:
                duplicate=item;break
        if duplicate is not None:
            duplicate['ids'].append(k);duplicate['area']+=r.area
        else:selected.append(dict(surface=s,ids=[k],area=r.area))
    # Effort limit only. Select the most substantial supports; others remain
    # residual, never mark them preserved merely because they were fitted.
    selected.sort(key=lambda i:-i['area'])
    return selected[:12]


def _tool(s,p,app,part,tol):
    vec=lambda q:app.Vector(*map(float,q))
    extent=float(np.linalg.norm(np.ptp(p,axis=0)))
    if s.kind=='plane':
        size=4*extent+10*tol
        return part.Plane(vec(s.origin),vec(s.normal)).toShape(-size,size,-size,size).makeHalfSpace(vec(s.origin-extent*s.normal))
    if s.kind=='sphere':return part.makeSphere(float(s.radius),vec(s.origin))
    if s.kind=='torus':return part.makeTorus(float(s.major),float(s.minor),vec(s.origin),vec(s.axis))
    z=(p-s.origin)@s.axis;pad=max(3*tol,extent*.02)
    a=float(z.min())-pad;b=float(z.max())+pad
    if s.kind=='cone':
        apex=-s.radius/s.slope
        if s.slope>0:a=max(a,apex)
        else:b=min(b,apex)
        if b<=a:raise ValueError('Empty cone working domain.')
        return part.makeCone(max(0.,float(s.radius_at(a))),max(0.,float(s.radius_at(b))),b-a,vec(s.origin+a*s.axis),vec(s.axis))
    return part.makeCylinder(float(s.radius),b-a,vec(s.origin+a*s.axis),vec(s.axis))


def _expand(q,supports,tol,fraction):
    # Guides are disposable. Preserve original point membership for the
    # selection masks and never change the user's source or fitted supports.
    out=q.copy(); masks=[]
    for item in supports:
        d,_=signed(item['surface'],q)
        masks.append(d>=-tol*.55)
    for _ in range(3):
        for item,mask in zip(supports,masks):
            d,n=signed(item['surface'],out)
            out[mask]+=n[mask]*np.maximum(0.,fraction*tol-d[mask])[:,None]
    move=np.linalg.norm(out-q,axis=1)
    if not np.isfinite(out).all() or move.max()>tol*1.1:
        raise ValueError('Guide displacement exceeds working budget.')
    return out,float(move.max())


def _guide(p,f,app,part,tick):
    from freeform_tools_brep_fallback import planar_partition
    from freeform_tools_brep_cad import _face
    regions,rings=planar_partition(p,f);pool={};faces=[]
    for k,r in enumerate(regions):
        if k%64==0:tick('Building analytic trimming guide')
        try:faces.append(_face(part,app,r,rings[k],p,pool))
        except Exception:
            # Fallback to exact individual facets if a planar island has
            # awkward wires. Never change its actual boundary.
            for j in r.indices:
                t=p[f[j]];n=np.cross(t[1]-t[0],t[2]-t[0]);a=np.linalg.norm(n)
                from freeform_tools_brep_regions import Plane,Region
                faces.append(_face(part,app,Region(np.array([j]),a*.5,Plane(t[0],n/a,0.,0.)),[f[j].tolist()],p,pool))
    shell=part.makeShell(faces)
    if not shell.isClosed() or not shell.isValid():raise ValueError('Trimming guide is not closed.')
    s=part.makeSolid(shell)
    if s.Volume<0:s.reverse()
    if not s.isValid() or s.Volume<=0:raise ValueError('Invalid trimming guide.')
    return s


def _measure(model,shape,part,tick,reserve_fraction=.08):
    """Two-way sampled geometric error with an explicit tessellation reserve.
    All original vertices plus patch samples, all final tessellation vertices
    plus patch samples, and actual native edges. Not a certified Hausdorff
    estimate; reserve is deliberately subtracted from the geometric budget.
    """
    from freeform_tools_brep_fallback import _samples,_distance_index
    from freeform_tools_brep_quality import stats
    tol=model.settings.tolerance;deviation=tol*.025; reserve=tol*reserve_fraction
    pp=[];ff=[];offset=0;native=[]
    for k,face in enumerate(shape.Faces):
        if k%16==0:tick('Sampling final analytic and residual surfaces')
        vertices,triangles=face.tessellate(deviation)
        p=np.asarray([tuple(v) for v in vertices],dtype=float);f=np.asarray(triangles,dtype=int)
        if not len(f) or not np.isfinite(p).all():raise ValueError('No final CAD tessellation.')
        pp.append(p);ff.append(f+offset);offset+=len(p)
        if type(face.Surface).__name__!='Plane':
            # Witnesses directly on the native support, including trims.
            for e in face.Edges:
                if e.Length>1e-9:native.extend(tuple(v) for v in e.discretize(Number=9))
    q,g=np.vstack(pp),np.vstack(ff)
    orig=_distance_index(model.points,model.faces);cad=_distance_index(q,g)
    a=[];b=[]
    for samples,index,out in ((_samples(model.points,model.faces),cad,a),(_samples(q,g),orig,b)):
        for start in range(0,len(samples),512):
            tick('Checking bidirectional source deviation')
            d=index(samples[start:start+512])+reserve
            if not np.isfinite(d).all() or d.max()>tol:raise ValueError('Trimmed CAD deviation %.5g exceeds %.5g mm.'%(d.max(),tol))
            out.extend(d)
    if native:
        d=orig(np.asarray(native))
        if not np.isfinite(d).all() or d.max()>tol:raise ValueError('Native boundary deviation exceeds tolerance.')
        b.extend(d)
    return stats(a),stats(b)


def _retained(model,shape,supports,part,tick):
    """Area-weighted sampled correspondence to actual trimmed native faces.
    A count of CAD planes is not evidence that a source plane was preserved.
    """
    tol=model.settings.tolerance;bykind={}
    for face in shape.Faces:bykind.setdefault(type(face.Surface).__name__,[]).append(face)
    result=[]; matched_planes=set(); witnesses={}
    for item in supports:
        tick('Comparing native support coverage')
        s=item['surface'];kind=NATIVE[s.kind];matches=[]
        for j,face in enumerate(bykind.get(kind,())):
            if j%64==0:tick('Comparing native support coverage')
            # Check several points of the actual finite native face against
            # the fitted support (not just a type or an infinite extension).
            try:
                if id(face) not in witnesses:
                    vertices,tri=face.tessellate(tol*.05)
                    q=np.array([tuple(v) for v in vertices])
                    witnesses[id(face)]=q[np.linspace(0,len(q)-1,min(16,len(q)),dtype=int)] if len(q) else q
                q=witnesses[id(face)]
                if len(q)==0:continue
                if max(abs(signed(s,q)[0]))<=max(2e-6,tol*.02):matches.append(face)
            except Exception:continue
        if not matches:continue
        if s.kind=="plane":
            matched_planes.update(id(f) for f in matches)
        for k in item['ids']:
            r=model.regions[k];tri=model.points[model.faces[r.indices]]
            areas=np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)
            ids=np.searchsorted(np.cumsum(areas),(np.arange(24)+.5)*areas.sum()/24)
            probes=tri[ids].mean(axis=1)
            hits=sum(min(part.Vertex(*map(float,x)).distToShape(f)[0] for f in matches)<=tol for x in probes)
            if hits>=18:result.append((k,hits/len(probes)*r.area))
    return result,len(matched_planes)


def reconstruct_envelope(model,checkpoint=None,diagnostic=None,seconds=50.):
    from freeform_tools_brep_auto import StopReconstruction
    from freeform_tools_brep_cad import Result,_validate_shape
    from freeform_tools_brep_fallback import compare
    from freeform_tools_brep_scaffold import vtk_backend
    from freeform_tools_mesh_cad import verified_native,native_arrays
    from freeform_tools_brep_general import _geometry
    import FreeCAD as app
    import Part as part
    start=perf_counter();attempts=[];tick0=checkpoint or (lambda s:None)
    def tick(s):
        tick0(s)
        if perf_counter()-start>seconds:raise TimeoutError('Analytic guide effort limit reached.')
    def fail(e):
        attempts.append(str(e)[:800])
        if diagnostic is not None:diagnostic.event('analytic_guide_rejected',reason=attempts[-1])
    failed=Result('failed',None,np.full(len(model.faces),-1,dtype=int),general={'attempts':attempts})
    if model.volume is None:return failed
    try:
        p,f=model.points,model.faces;tol=model.settings.tolerance
        supports=select_supports(model)
        if not any(i['surface'].kind!='plane' for i in supports):return failed
        if diagnostic is not None:diagnostic.event('analytic_guide_supports',supports=len(supports),source_regions=sum(len(i['ids']) for i in supports),area_percent=100*sum(i['area'] for i in supports)/model.area)
        tools=[_tool(i['surface'],p,app,part,tol) for i in supports]
        original,note=verified_native(p,f,allow_exact=True)
        try:decimate=vtk_backend(quadric=True)
        except Exception:decimate=None
        targets=[x for x in (384,500,1024,2048,3000) if x<len(f)]
        if len(f)<=3000:targets.append(len(f))
        for target in targets:
            tick('Preparing bounded trimming guide')
            try:
                if target==len(f):q,g=p.copy(),f.copy()
                elif decimate is not None:q,g=decimate(p,f,target)
                else:
                    mesh=original.copy();mesh.decimate(target);q,g=native_arrays(mesh)
                if len(g)>3500 or _geometry(q,g)[-1]!=model.euler:raise ValueError('Guide topology or complexity changed.')
                compare(p,f,q,g,tol*.85,tick)
                # Independent check of actual simplified mesh before moving.
                verified_native(q,g,allow_exact=True)
                for fraction in (.4,.25):
                    tick('Extending disposable guide across recognized supports')
                    try:
                        xyz,move=_expand(q,supports,tol,fraction)
                        # Avoid face inversions from an ill-conditioned thin
                        # feature. The final candidate is independently tested.
                        a=q[g];b=xyz[g]
                        na=np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]);nb=np.cross(b[:,1]-b[:,0],b[:,2]-b[:,0])
                        if np.any(np.einsum('ij,ij->i',na,nb)<=0):raise ValueError('Guide triangle inverted.')
                        shape=_guide(xyz,g,app,part,tick)
                        for item,tool in zip(supports,tools):
                            tick('Clipping guide to native '+item['surface'].kind)
                            shape=shape.cut(tool) if getattr(item['surface'],'inward',False) else shape.common(tool)
                            if len(shape.Solids)!=1 or not shape.isClosed() or not shape.isValid():raise ValueError('Native guide clipping did not retain one solid.')
                        shape=shape.removeSplitter()
                        if len(shape.Solids)==1:shape=shape.Solids[0]
                        if len(shape.Faces)>=len(f):raise ValueError('Guide does not reduce source face count.')
                        tick('Validating native clipped solid')
                        _validate_shape(model,shape,shape.Faces,True)
                        a,b=_measure(model,shape,part,tick)
                        retained,nplanes=_retained(model,shape,supports,part,tick)
                        if not any(model.regions[k].surface.kind!='plane' for k,_ in retained):raise ValueError('No recognized curved support actually retained.')
                        counts=Counter(type(x.Surface).__name__ for x in shape.Faces)
                        info=dict(strategy='hybrid_analytic_guide',fallback_validated=True,bop_status='passed',
                            candidate_triangles=len(g),guide_move_mm=move,retained_source_regions=[k for k,_ in retained],
                            retained_source_area_percent=100*sum(v for _,v in retained)/model.area,
                            planar_faces=nplanes,faceted_faces=counts['Plane']-nplanes,cylindrical_faces=counts['Cylinder'],conical_faces=counts['Cone'],
                            spherical_faces=counts['Sphere'],toroidal_faces=counts['Toroid'],surface_types=dict(counts),
                            patches=0,poles=0)
                        if diagnostic is not None:diagnostic.event('analytic_guide_complete',**info)
                        return Result('complete',shape,np.zeros(len(f),dtype=int),coverage=1.,forward=a,reverse=b,
                                      volume=float(shape.Volume),tolerance=float(shape.getTolerance(1)),move=move,general=info,
                                      notes=attempts+([note] if note else []),seconds=perf_counter()-start)
                    except (StopReconstruction,TimeoutError):raise
                    except Exception as e:fail(e)
            except (StopReconstruction,TimeoutError):raise
            except Exception as e:fail(e)
    except StopReconstruction:raise
    except Exception as e:fail(e)
    failed.seconds=perf_counter()-start
    return failed
