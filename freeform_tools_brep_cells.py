"""Bounded analytic cell classification for cylinder/plane assemblies.

Only fully recognized, single external cylindrical supports with disjoint
parallel bores. Global planes are clipped first. Other planes partition the
remaining material; classify connected solid cells against the original
closed mesh. This avoids relying on the STL's particular generator seams.
Every retained native face must match an original support and incidence.
"""
import numpy as np
from time import perf_counter
from freeform_tools_brep_cad import Result,_validate_shape
from freeform_tools_brep_mixed import _match
from freeform_tools_brep_quality import sample_analytic,stats

MAX_CELLS=32


def winding(triangles,q):
    a,b,c=(triangles-q).transpose(1,0,2)
    la,lb,lc=(np.linalg.norm(x,axis=1) for x in (a,b,c))
    dot=lambda x,y:np.einsum('ij,ij->i',x,y)
    top=dot(a,np.cross(b,c))
    bot=la*lb*lc+dot(a,b)*lc+dot(b,c)*la+dot(c,a)*lb
    return abs(float(np.sum(2*np.arctan2(top,bot))))/(4*np.pi)


def _classify(cell,model,app,part,search,margin,tick):
    """Multiple well-separated interior witnesses; near-boundary ambiguity
    is explicitly rejected, not assigned to a favored solid."""
    box=cell.BoundBox
    lo=np.array([box.XMin,box.YMin,box.ZMin]);hi=np.array([box.XMax,box.YMax,box.ZMax])
    grid=np.array(np.meshgrid(*([np.linspace(.1,.9,5)]*3),indexing='ij')).reshape(3,-1).T
    probes=[np.array(tuple(cell.CenterOfMass))]
    probes.extend(lo+grid*(hi-lo))
    triangles=model.points[model.faces]
    found=[];seen=[]
    for q in probes:
        if not cell.isInside(app.Vector(*q.tolist()),1e-7,False):continue
        if search(np.asarray([q]))[0]<=margin:continue
        if any(np.linalg.norm(q-p)<margin for p in seen):continue
        w=winding(triangles,q)
        if min(abs(w),abs(w-1.))>1e-5:raise ValueError('Ambiguous winding in analytic cell.')
        found.append(w>.5);seen.append(q)
        if len(set(found))>1:raise ValueError('A cell contains both material and void witnesses.')
        if len(found)>=9:break
    if len(found)<3:raise ValueError('Insufficient interior evidence for analytic cell.')
    tick('Classifying analytic solid cells')
    return found[0]


def reconstruct_cells(model,checkpoint=None,diagnostic=None,seconds=16.):
    from freeform_tools_brep_auto import StopReconstruction
    from freeform_tools_brep_fallback import _distance_index
    from freeform_tools_mesh_cad import verified_native
    import FreeCAD as App
    import Part
    start=perf_counter();tick0=checkpoint or (lambda stage:None)
    def tick(stage):
        tick0(stage)
        if perf_counter()-start>seconds:raise ValueError('Analytic cell effort limit reached.')
    result=Result('failed',None,np.full(len(model.faces),-1,dtype=int),general={'attempts':[]})
    try:
        if model.volume is None or len(model.pending) or model.closed_atlas is not None:return result
        ids=model.cylinders
        planes=[k for k,r in enumerate(model.regions) if r.surface.kind=='plane']
        if len(planes)+len(ids)!=len(model.regions) or not 1<=len(ids)<=8 or not 3<=len(planes)<=9:return result
        outer=[k for k in ids if not model.regions[k].surface.inward]
        if len(outer)!=1:return result
        s=model.regions[outer[0]].surface
        p=model.points;tol=model.settings.tolerance
        # The source fits must be reliable, not merely close at a generous
        # tolerance. Cylinders can be partial but large enough for screening.
        if any(model.regions[k].surface.facet>tol*.15 for k in ids) or any(model.regions[k].surface.residual>tol*.05 for k in planes):return result
        extent=max(float(np.linalg.norm(np.ptp(p,axis=0))),1.)
        holes=[k for k in ids if k!=outer[0]]
        for k in ids:
            c=model.regions[k].surface
            if abs(c.axis@s.axis)<1-1e-9:return result
            if k!=outer[0] and np.linalg.norm(s.radial(c.origin))+c.radius+tol>=s.radius:return result
        for i,k in enumerate(holes):
            c=model.regions[k].surface
            for j in holes[:i]:
                d=model.regions[j].surface
                if np.linalg.norm(c.radial(d.origin))<=c.radius+d.radius+tol:return result
        g=[];local=[]
        for k in planes:
            z=model.regions[k].surface
            if np.max((p-z.origin)@z.normal)<=min(tol*.05,.01):g.append(k)
            else:local.append(k)
        if not local or len(local)>6:return result # earlier convex clip path handles all-global planes
        if not g:return result
        if not (min(model.regions[k].surface.normal@s.axis for k in g)<-.01 and max(model.regions[k].surface.normal@s.axis for k in g)>.01):return result
        tick('Validating source for analytic cell classification')
        _,note=verified_native(p,model.faces,allow_exact=True)
        vec=lambda x:App.Vector(*map(float,x))
        def cylinder(c):
            z=(p-c.origin)@c.axis;lo=float(z.min())-extent;hi=float(z.max())+extent
            return Part.makeCylinder(float(c.radius),hi-lo,vec(c.origin+lo*c.axis),vec(c.axis))
        shape=cylinder(s)
        for k in holes:shape=shape.cut(cylinder(model.regions[k].surface))
        def half(k):
            z=model.regions[k].surface;size=8*extent
            return Part.Plane(vec(z.origin),vec(z.normal)).toShape(-size,size,-size,size).makeHalfSpace(vec(z.origin-extent*z.normal))
        for k in g:
            tick('Clipping globally supported planes')
            shape=shape.common(half(k))
        cells=list(shape.Solids)
        if not cells:raise ValueError('No initial analytic cell.')
        for k in local:
            tick('Partitioning by local analytic planes')
            h=half(k);out=[]
            for cell in cells:
                a=cell.common(h);b=cell.cut(h)
                pieces=list(a.Solids)+list(b.Solids)
                if abs(sum(x.Volume for x in pieces)-cell.Volume)>max(1e-7,1e-7*cell.Volume):
                    raise ValueError('Analytic plane partition lost volume.')
                if any(not x.isValid() or not x.isClosed() for x in pieces):raise ValueError('Invalid analytic partition cell.')
                out.extend(pieces)
            cells=out
            if not cells or len(cells)>MAX_CELLS:raise ValueError('Analytic cell budget exceeded.')
        if diagnostic is not None:diagnostic.event('analytic_cells',cells=len(cells),local_planes=len(local),global_planes=len(g))
        # Use a small separation margin tied to the measured fitting error,
        # not to a potentially much larger automatic tolerance. Narrow voids
        # must not be erased simply because they are narrower than tolerance.
        margin=max(1e-6,2*max([model.regions[k].surface.facet for k in ids]+[model.regions[k].surface.residual for k in planes]))
        search=_distance_index(p,model.faces)
        keep=[x for x in cells if _classify(x,model,App,Part,search,margin,tick)]
        if not keep:raise ValueError('No analytic cell classified as material.')
        tick('Joining material cells')
        shape=keep[0]
        if len(keep)>1:shape=shape.fuse(keep[1:])
        shape=shape.removeSplitter()
        if len(shape.Solids)==1:shape=shape.Solids[0]
        if len(shape.Faces)!=len(model.regions):raise ValueError('Analytic cells changed recognized face count.')
        native={}
        for face in shape.Faces:
            u0,u1,v0,v1=face.ParameterRange;u,v=(u0+u1)/2,(v0+v1)/2
            n=np.array(tuple(face.normalAt(u,v)));point=np.array(tuple(face.valueAt(u,v)))
            support=face.Surface;options=[]
            for k,r in enumerate(model.regions):
                if k in native:continue
                c=r.surface
                if c.kind=='plane' and type(support).__name__=='Plane':
                    if n@c.normal>1-1e-9 and abs((np.array(tuple(face.CenterOfMass))-c.origin)@c.normal)<1e-7:options.append(k)
                elif c.kind=='cylinder' and type(support).__name__=='Cylinder':
                    if abs(support.Radius-c.radius)<1e-7 and abs(np.array(tuple(support.Axis))@c.axis)>1-1e-9 and np.linalg.norm(c.radial(np.array(tuple(support.Center))))<1e-7 and ((n@c.radial(point)<0)==c.inward):options.append(k)
            if len(options)!=1:raise ValueError('Ambiguous analytic cell support correspondence.')
            native[options[0]]=face
        tick('Validating analytic cell BRep')
        _validate_shape(model,shape,list(native.values()),True)
        matched=_match(model,native,shape)
        forward=[];reverse=[]
        for k,face in matched.items():
            tick('Measuring final analytic cell faces')
            a,b=sample_analytic(model,model.regions[k],face,Part)
            if max(stats(a).maximum,stats(b).maximum)>tol:raise ValueError('Analytic cell deviation exceeds tolerance.')
            forward.extend(a);reverse.extend(b)
        general=dict(strategy='hybrid_cells',fallback_validated=True,planar_faces=len(planes),
                     faceted_faces=0,cylindrical_faces=len(ids),cylindrical_supports=len(ids),
                     regional_boundary_move_mm=0.,cell_count=len(cells),patches=0,poles=0)
        if diagnostic is not None:diagnostic.event('analytic_cells_complete',**general)
        return Result('complete',shape,model.labels.copy(),coverage=1.,forward=stats(forward),reverse=stats(reverse),
                      volume=float(shape.Volume),tolerance=float(shape.getTolerance(1)),general=general,
                      notes=['Local analytic plane cell classification.']+([note] if note else []),seconds=perf_counter()-start)
    except StopReconstruction:raise
    except Exception as e:
        result.general['attempts'].append(str(e))
        if diagnostic is not None:diagnostic.event('analytic_cells_rejected',reason=str(e))
    result.seconds=perf_counter()-start
    return result
