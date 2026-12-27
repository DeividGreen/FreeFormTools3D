"""Rebuild coherent analytic support regions from original shared chains.

Both incident faces derive boundaries from the same source chain. Curved
faces use native iso-parametric curves; planes use native lines/circular
arcs. Sewing unifies the separate exact pcurves only within a bounded local
CAD budget. General freeform or non-iso intersections are not promoted.
"""
from collections import Counter
import math
from time import perf_counter
import numpy as np
from freeform_tools_brep_meridian import recognize
from freeform_tools_brep_regional import _chain_map
from freeform_tools_brep_limits import signed_area
from freeform_tools_brep_cylinder import basis

TAU=math.tau


def _surface(s,App,Part):
    v=lambda a:App.Vector(*map(float,a))
    if s.kind=='cylinder':
        c=Part.Cylinder();c.Center=v(s.origin);c.Axis=v(s.axis);c.Radius=float(s.radius)
    elif s.kind=='cone':
        # Use the positive radius at an observed station, never an apex
        # far outside the model or a negative reference radius.
        z=(s.low+s.high)*.5
        c=Part.Cone();c.Center=v(s.origin+z*s.axis);c.Axis=v(s.axis)
        c.Radius=float(s.radius_at(z));c.SemiAngle=math.atan(s.slope)
    elif s.kind=='torus':
        c=Part.Toroid();c.Center=v(s.origin);c.Axis=v(s.axis);c.MajorRadius=s.major;c.MinorRadius=s.minor
    else:raise ValueError('Meridian atlas: unsupported trimmed '+s.kind)
    return c


def _plane_face(model,k,rows,App,Part,eps):
    s=model.regions[k].surface;frame=basis(s.normal);v=lambda p:App.Vector(*map(float,p))
    wires=[];areas=[]
    for row in rows:
        es=[];ids=[]
        for key,fw in row:
            key=key if fw else key[::-1]
            pts=model.points[list(key)];pts=pts-((pts-s.origin)@s.normal)[:,None]*s.normal
            ids.extend(key[:-1])
            d=pts[-1]-pts[0];length=np.linalg.norm(d)
            if length<1e-10:raise ValueError('Collapsed planar shared chain.')
            line=np.linalg.norm(np.cross(pts-pts[0],d/length),axis=1).max()
            if line<=eps:
                e=Part.makeLine(v(pts[0]),v(pts[-1]))
            else:
                # A three-point arc, with exact projected chain endpoints.
                # Verify all source samples on that finite arc.
                mid=int(np.argmax(np.linalg.norm(np.cross(pts-pts[0],d/length),axis=1)))
                e=Part.Arc(v(pts[0]),v(pts[mid]),v(pts[-1])).toShape()
                if any(Part.Vertex(v(q)).distToShape(e)[0]>eps for q in pts):
                    raise ValueError('Planar shared chain is neither line nor circular arc.')
            es.append(e)
        w=Part.Wire(es)
        if not w.isClosed() or not w.isValid():raise ValueError('Planar regional wire does not close.')
        wires.append(w);areas.append(signed_area(model.points[ids],s.normal))
    outer=int(np.argmax(areas))
    if sum(a>0 for a in areas)!=1:raise ValueError('Planar regional loop orientation.')
    ws=[wires[outer]]+[w for i,w in enumerate(wires) if i!=outer]
    face=Part.Face(ws[0]) if len(ws)==1 else Part.makeFace(ws,'Part::FaceMakerBullseye')
    if not face.isValid() or len(face.Wires)!=len(ws):raise ValueError('Invalid native planar trim.')
    if np.array(tuple(face.normalAt(0,0)))@s.normal<0:face.reverse()
    return [face]


def _uv_loop(model,support,rows,toroidal,eps):
    """Unwrap each original boundary consistently. Snap only the coordinate
    that is demonstrably constant on a shared analytic trim chain.
    """
    import FreeCAD as App
    seq=[];typ=[];last=None
    for key,fw in rows:
        xyz=model.points[list(key if fw else key[::-1])]
        uv=np.array([support.parameter(App.Vector(*map(float,q))) for q in xyz])
        uv[:,0]=np.unwrap(uv[:,0])
        if toroidal:uv[:,1]=np.unwrap(uv[:,1])
        if last is not None:
            uv[:,0]+=TAU*round((last[0]-uv[0,0])/TAU)
            if toroidal:uv[:,1]+=TAU*round((last[1]-uv[0,1])/TAU)
        last=uv[-1].copy()
        cand=[]
        for dim in (0,1):
            val=float(np.mean(uv[:,dim]));test=uv.copy();test[:,dim]=val
            move=max((support.value(float(u),float(v))-App.Vector(*map(float,q))).Length for (u,v),q in zip(test,xyz))
            if move<=eps:cand.append((move,dim,val))
        if not cand:raise ValueError('Shared analytic boundary is not isoparametric.')
        _,dim,val=min(cand)
        other=1-dim
        if abs(uv[-1,other]-uv[0,other])<1e-10 or np.sum(abs(np.diff(uv[:,other])))>abs(uv[-1,other]-uv[0,other])+1e-5:
            raise ValueError('Shared analytic trim reverses direction.')
        seq.append(uv[[0,-1]].copy());typ.append((dim,val))
    winding=int(round((seq[-1][-1,0]-seq[0][0,0])/TAU))
    if abs(winding)>1 or abs(seq[-1][-1,1]-seq[0][0,1])>1e-4:
        raise ValueError('Unsupported periodic boundary winding.')
    out=[]
    for j in range(len(seq)):
        before=seq[j-1][-1].copy();after=seq[j][0].copy()
        if j==0:before[0]-=winding*TAU
        q=(before+after)*.5
        for dim,val in (typ[j-1],typ[j]):
            if dim==0:val+=TAU*round((q[0]-val)/TAU)
            if dim==1 and toroidal:val+=TAU*round((q[1]-val)/TAU)
            q[dim]=val
        if np.max(abs(before-after))>1e-4:raise ValueError('Inconsistent analytic UV junction.')
        out.append(q)
    out=np.asarray(out)
    # Ensure exact collinearity of chains sharing the same iso-parameter
    # (including two halves of one ring), with no geometric tolerance forcing.
    for dim in (0,1):
        for j in range(len(out)):
            l=(j+1)%len(out)
            if typ[j][0]!=dim:continue
            val=out[j,dim];nextval=out[l,dim]
            offset=winding*TAU if l==0 and dim==0 else 0
            if abs(val-nextval-offset)>1e-4:raise ValueError('Inconsistent shared isoparametric chain.')
            out[l,dim]=val-offset
    return out,winding


def _clip(poly,index,bound,greater):
    out=[]
    for a,b in zip(poly,np.roll(poly,-1,axis=0)):
        i=(a[index]>=bound-1e-11) if greater else (a[index]<=bound+1e-11)
        j=(b[index]>=bound-1e-11) if greater else (b[index]<=bound+1e-11)
        if i:out.append(a)
        if i!=j:
            q=a+(b-a)*((bound-a[index])/(b[index]-a[index]));q[index]=bound;out.append(q)
    return np.array(out)


def _path_at_cut(loop,winding,cut):
    if winding<0:loop=loop[::-1].copy()
    # Increasing angular path, with vertical steps. Unwrap from original
    # sequence, not a sort that would erase notches.
    loop=loop.copy()
    # np.unwrap at exactly pi is ambiguous; use original winding convention.
    if np.min(np.diff(loop[:,0]))<-1e-5:raise ValueError('Non-monotone periodic rim.')
    u0=loop[0,0];end=loop[0].copy();end[0]+=TAU
    path=np.vstack((loop,end))
    cut=cut+TAU*math.ceil((u0-cut)/TAU)
    if cut>=u0+TAU-1e-10:cut-=TAU
    for i,(a,b) in enumerate(zip(path,path[1:])):
        if a[0]+1e-9<cut<b[0]-1e-9:
            q=a+(b-a)*((cut-a[0])/(b[0]-a[0]))
            shifted=path[:i+1]+[TAU,0]
            out=np.vstack((q,path[i+1:-1],shifted,q+[TAU,0]))
            out[:,0]-=cut
            return out
    raise ValueError('Periodic chart cut coincides with original corner.')


def _make_chart(support,poly,App,Part):
    pts=[];v=App.Base.Vector2d
    for q in poly:
        if not pts or np.linalg.norm(q-pts[-1])>1e-10:pts.append(q)
    if np.linalg.norm(pts[0]-pts[-1])<1e-10:pts.pop()
    if len(pts)<3:raise ValueError('Collapsed regional UV chart.')
    a=np.asarray(pts)
    if np.sum(a[:,0]*np.roll(a[:,1],-1)-a[:,1]*np.roll(a[:,0],-1))<0:pts.reverse()
    es=[Part.Geom2d.Line2dSegment(v(*map(float,a)),v(*map(float,b))).toShape(support) for a,b in zip(pts,pts[1:]+pts[:1])]
    w=Part.Wire(es)
    face=Part.Face(support,w)
    if not face.isValid() or face.Area<=1e-12:raise ValueError('Invalid native regional UV chart.')
    return face


def _curved_faces(model,k,rows,App,Part,eps):
    s=model.regions[k].surface;support=_surface(s,App,Part)
    loops=[_uv_loop(model,support,row,s.kind=='torus',eps) for row in rows]
    if s.kind=='torus':
        # The meridian angle is periodic as well. Choose the observed
        # occupied arc, not its complement across the native parameter seam.
        verts=model.points[np.unique(model.faces[model.regions[k].indices])]
        up=np.array([support.parameter(App.Vector(*map(float,q)))[1] for q in verts])
        vals=np.sort(np.mod(up,TAU));gaps=np.diff(np.r_[vals,vals[0]+TAU]);i=int(np.argmax(gaps))
        cut=float(vals[i]+gaps[i]*.5)
        for q,_ in loops:
            q[:,1]=cut+np.mod(q[:,1]-cut,TAU)
    if len(loops)==1 and loops[0][1]==0:
        faces=[_make_chart(support,loops[0][0],App,Part)]
    elif len(loops)==2 and abs(loops[0][1])==1 and loops[0][1]==-loops[1][1]:
        low,high=sorted(loops,key=lambda r:r[0][:,1].mean())
        if np.ptp(low[0][:,1])<1e-5 and np.ptp(high[0][:,1])<1e-5:
            faces=[support.toShape(0.,TAU,float(low[0][:,1].mean()),float(high[0][:,1].mean()))]
        else:
            corners=np.sort(np.mod(np.r_[low[0][:,0],high[0][:,0]],TAU));gaps=np.diff(np.r_[corners,corners[0]+TAU])
            i=int(np.argmax(gaps));cut=float(corners[i]+gaps[i]*.5)
            a=_path_at_cut(*low,cut);b=_path_at_cut(*high,cut)
            b[:,1]+=TAU*round((a[:,1].mean()-b[:,1].mean())/TAU) if s.kind=='torus' else 0.
            poly=np.vstack((a,b[::-1]));poly[:,0]+=cut
            # A native periodic face with a nontrivial rim is represented
            # by two charts. They use the same generator on their interface.
            polys=(_clip(poly,0,cut+math.pi,False),_clip(poly,0,cut+math.pi,True))
            faces=[_make_chart(support,q,App,Part) for q in polys]
    else:raise ValueError('Unsupported analytic regional boundary topology.')
    for f in faces:
        if s.inward:f.reverse()
        if not f.isValid():raise ValueError('Invalid native analytic region.')
    return faces


def build(model,tick,diagnostic=None):
    import FreeCAD as App
    import Part
    from freeform_tools_brep_cad import Result
    from freeform_tools_brep_validation import check_topology,check_bop,topology_budget
    from freeform_tools_brep_quality import stats
    from freeform_tools_brep_protected import validate_final
    from freeform_tools_brep_volume import budget
    from freeform_tools_sewing import _solid, _native
    if len(model.pending):raise ValueError('%d triangles without reliable analytic support.'%len(model.pending))
    if len(model.regions)>180:raise ValueError('Analytic regional face budget exceeded.')
    if any(r.surface.kind not in ('plane','cylinder','cone','torus') for r in model.regions):raise ValueError('Unsupported analytic regional support.')
    loops,shared,_=_chain_map(model)
    if len(loops)!=len(model.regions):raise ValueError('Analytic region lacks original boundary.')
    extent=float(np.linalg.norm(np.ptp(model.points,axis=0)))
    eps=min(model.settings.tolerance*.025,max(extent*2e-6,float(abs(model.points).max())*2e-6,1e-6))
    faces=[]
    for k,region in enumerate(model.regions):
        tick('Constructing common native analytic trims')
        try:
            fs=_plane_face(model,k,loops[k],App,Part,eps) if region.surface.kind=='plane' else _curved_faces(model,k,loops[k],App,Part,eps)
        except Exception as exc:raise ValueError('Region %d (%s): %s'%(k,region.surface.kind,exc)) from exc
        measured=sum(f.Area for f in fs)
        if abs(measured-region.area)>max(.025*region.area,model.settings.tolerance*.3*sum(e.Length for f in fs for e in f.Edges)):
            raise ValueError('Regional native trim area mismatch (%d): %.6g / %.6g.'%(k,measured,region.area))
        faces.extend(fs)
    tick('Sewing shared analytic boundaries')
    make_compound=getattr(Part,'makeCompound',None) or Part.Compound
    source=make_compound(faces)
    limit=topology_budget(source,model.settings.tolerance)
    # Start tight, then use measured fit scale. Never call fixTolerance or
    # LimitTolerance. Increasing sewing does not increase mesh deviation.
    attempts=sorted(set([1e-7,min(limit*.4,eps*.02),min(limit*.4,eps*.15),min(limit*.4,eps),min(limit*.4,eps*4),min(limit*.4,.005)]))
    errors=[];shape=None;warnings=[];chosen=0.
    for margin in attempts:
        if margin<1e-7:continue
        tick('Checking analytic shell at local sewing tolerance')
        try:
            compound=source.copy();compound.sewShape(float(margin))
            try:
                candidate=_solid(Part,compound,len(faces),limit)
            except ValueError:
                candidate=_solid(Part,_native(App,Part,faces,margin),len(faces),limit)
            observed,local=check_topology(candidate,model.settings.tolerance)
            euler=len(candidate.Vertexes)-sum(e.Length>1e-9 for e in candidate.Edges)+sum(2-len(f.Wires) for f in candidate.Faces)
            if euler!=model.euler:raise ValueError('Analytic regional Euler mismatch.')
            if abs(candidate.Volume-model.volume)>budget(model):raise ValueError('Analytic regional volume exceeds budget.')
            w=check_bop(candidate,advisory=True)
            if shape is None or (warnings and not w):
                shape=candidate;warnings=w;chosen=margin;chosen_limit=local
            if not w:break
        except Exception as exc:errors.append('sewing %.6g: %s'%(margin,str(exc)[:650]))
    if shape is None:raise ValueError('; '.join(errors))
    tick('Checking two-way original mesh deviation')
    a,b=validate_final(model,dict(enumerate(shape.Faces)),Part,tick,allow_native_projection=True)
    counts=Counter(type(f.Surface).__name__ for f in shape.Faces)
    general=dict(strategy='hybrid_meridian',fallback_validated=True,planar_faces=counts['Plane'],
                 cylindrical_faces=counts['Cylinder'],conical_faces=counts['Cone'],toroidal_faces=counts['Toroid'],
                 faceted_faces=0,patches=0,poles=0,analytic_regions=len(model.regions),
                 bop_status='warnings' if warnings else 'passed',bop_warnings=warnings[:50],bop_warning_count=len(warnings),
                 sewing_margin_mm=chosen,topological_budget_mm=chosen_limit,surface_types=dict(counts))
    if diagnostic is not None:diagnostic.event('meridian_complete',**general)
    return Result('complete',shape,model.labels.copy(),coverage=1.,forward=stats(a),reverse=stats(b),
                  volume=float(shape.Volume),tolerance=float(shape.getTolerance(1)),general=general)


def reconstruct_meridian(model,checkpoint=None,diagnostic=None,seconds=85.):
    from freeform_tools_brep_cad import Result
    from freeform_tools_brep_auto import StopReconstruction
    from freeform_tools_mesh_cad import verified_native
    start=perf_counter();tick0=checkpoint or (lambda stage:None)
    def tick(stage):
        tick0(stage)
        if perf_counter()-start>seconds:raise ValueError('Meridian atlas effort limit reached.')
    result=Result('failed',None,np.full(len(model.faces),-1,dtype=int),general={'attempts':[]})
    try:
        if model.volume is None or not model.cylinders:return result
        region_model=recognize(model,tick)
        counts=Counter(r.surface.kind for r in region_model.regions)
        info='Meridian recognition: %d regions (%s), %.3f%% area, %d pending triangles.'%(len(region_model.regions),', '.join('%s %d'%(k,v) for k,v in sorted(counts.items())),100*region_model.coverage,len(region_model.pending))
        result.notes.append(info)
        if diagnostic is not None:diagnostic.event('meridian_recognition',regions=dict(counts),coverage=region_model.coverage,pending=len(region_model.pending))
        if len(region_model.pending):return result
        if not (counts['torus'] or counts['cone']):
            result.notes.append('Planar/cylindrical-only reconstruction left to established analytic routes.')
            return result
        tick('Validating original closed mesh')
        _,note=verified_native(model.points,model.faces,allow_exact=True)
        r=build(region_model,tick,diagnostic)
        r.seconds=perf_counter()-start;r.notes.extend([info]+([note] if note else []))
        return r
    except StopReconstruction:raise
    except Exception as exc:
        result.general['attempts'].append(str(exc) or type(exc).__name__)
        return result
