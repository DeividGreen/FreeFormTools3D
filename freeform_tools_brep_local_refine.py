"""Refine a validated hybrid solid using bounded native support bands.

Replace the near-surface material in finite analytic parameter domains.
Both sides of the band are modelled by native booleans. A failed operation
never alters the accepted input solid. Full solid validation and measured
source-region retention arbitrate the replacement, not triangle count alone.
"""
from collections import Counter
from dataclasses import replace
from time import perf_counter
import numpy as np
from freeform_tools_brep_envelope import _measure,_retained,NATIVE,select_supports,_tool
from freeform_tools_brep_cylinder import basis

def _domain(model,region):
    s=region.surface
    p=model.points[np.unique(model.faces[region.indices])]
    x,y=basis(s.axis);d=p-s.origin
    z=d@s.axis;theta=np.sort(np.mod(np.arctan2(d@y,d@x),2*np.pi))
    gaps=np.diff(np.r_[theta,theta[0]+2*np.pi]);k=int(np.argmax(gaps))
    start=theta[(k+1)%len(theta)];span=2*np.pi-gaps[k]
    # Full-period regions have no dominant empty azimuth.
    radius=float(s.radius_at(z.mean())) if s.kind=='cone' else s.radius
    if gaps[k]<.12 and region.area/(max(1e-12,2*np.pi*radius*np.ptp(z)))>.7:
        span=2*np.pi
    return x,y,float(start),float(span),float(z.min()),float(z.max())

def _sector(s,domain,lo,hi,r0,r1,part,app):
    x,y,start,span,_,_=domain
    u=x*np.cos(start)+y*np.sin(start);v=np.cross(s.axis,u)
    vec=lambda q:app.Vector(*map(float,q))
    # Local z-axis with known azimuth, then rigid transform to the fit frame.
    angle=min(360.,np.degrees(span));h=hi-lo
    def primitive(radius):
        if s.kind=='cone':
            a=float(radius+s.slope*lo);b=float(radius+s.slope*hi)
            if min(a,b)<=1e-8:raise ValueError('Regional cone band reaches its apex.')
            return part.makeCone(a,b,float(h),app.Vector(),app.Vector(0,0,1),float(angle))
        return part.makeCylinder(float(radius),float(h),app.Vector(),app.Vector(0,0,1),float(angle))
    outer=primitive(r1)
    if r0>0:outer=outer.cut(primitive(r0))
    outer.Placement=app.Placement(vec(s.origin+lo*s.axis),app.Rotation(vec(u),vec(v),vec(s.axis),'ZXY'))
    return outer

def _planar_candidate(model,shape,region,app,part,band):
    from freeform_tools_brep_limits import _loops
    from freeform_tools_mesh_ffd import edge_data
    s=region.surface
    directed,_,index,counts=edge_data(model.faces[region.indices])
    edges=directed[counts[index.ravel()]==1]
    if not len(edges) or len(edges)>480:return None
    xyz=model.points.copy()
    xyz-=((xyz-s.origin)@s.normal)[:,None]*s.normal
    vec=lambda q:app.Vector(*map(float,q))
    wires=[]
    for ring in _loops(edges.tolist()):
        # Drop only truly collinear intermediate vertices: preserve actual
        # footprint and holes, not an unrestricted infinite plane.
        ring=list(ring)
        changed=True
        while changed and len(ring)>3:
            changed=False
            for j in range(len(ring)):
                a,b,c=xyz[ring[j-1]],xyz[ring[j]],xyz[ring[(j+1)%len(ring)]]
                d=c-a;n=float(d@d)
                if n>1e-20 and 0<(b-a)@d<n and np.linalg.norm(np.cross(b-a,d))/np.sqrt(n)<1e-7:
                    ring.pop(j);changed=True;break
        wires.append(part.makePolygon([vec(xyz[i]) for i in ring+[ring[0]]]))
    face=part.Face(wires[0]) if len(wires)==1 else part.makeFace(wires,'Part::FaceMakerBullseye')
    if not face.isValid() or face.ShapeType!='Face':return None
    inside=face.extrude(vec(-band*s.normal));outside=face.extrude(vec(band*s.normal))
    result=shape.fuse(inside).cut(outside).removeSplitter()
    if len(result.Solids)!=1 or not result.isValid() or not result.isClosed():return None
    return result.Solids[0]

def _candidate(model,shape,region,app,part,band,shrink=0.,clips=()):
    s=region.surface;domain=_domain(model,region)
    x,y,start,span,lo,hi=domain
    if span<.12 or hi-lo<model.settings.tolerance:return None
    # When a trim is irregular the full bounding domain may be unsuitable.
    # An interior domain is an alternative, not a bypass of fidelity checks.
    if shrink:
        pad=min((hi-lo)*.15,model.settings.tolerance*shrink)
        lo+=pad;hi-=pad;start+=min(span*.06,pad/s.radius);span-=2*min(span*.06,pad/s.radius)
        domain=(x,y,start,span,lo,hi)
    if clips and span>2*np.pi-.001:
        pad=model.settings.tolerance*.18
        lo-=pad;hi+=pad
    r=s.radius
    minimum=min(float(s.radius_at(lo)),float(s.radius_at(hi))) if s.kind=='cone' else r
    if band>=minimum*.45:band=minimum*.45
    if band<=0:return None
    inside=_sector(s,domain,lo,hi,r-band,r,part,app)
    outside=_sector(s,domain,lo,hi,r,r+band,part,app)
    if s.inward:trial=shape.fuse(outside).cut(inside)
    else:trial=shape.fuse(inside).cut(outside)
    for support,tool in clips:
        trial=trial.cut(tool) if getattr(support,'inward',False) else trial.common(tool)
    trial=trial.removeSplitter()
    if len(trial.Solids)!=1 or not trial.isValid() or not trial.isClosed():return None
    return trial.Solids[0]

def refine(model,baseline,checkpoint=None,diagnostic=None,seconds=35.):
    from freeform_tools_brep_cad import _validate_shape
    from freeform_tools_brep_auto import StopReconstruction,EffortLimit
    import FreeCAD as app
    import Part as part
    start=perf_counter();tick0=checkpoint or (lambda x:None);tol=model.settings.tolerance
    def tick(s):
        tick0(s)
        if perf_counter()-start>seconds:raise TimeoutError('Regional refinement effort limit.')
    items=[dict(surface=r.surface,ids=[i],area=r.area) for i,r in enumerate(model.regions) if r.surface.kind in NATIVE]
    cur=baseline
    try:
        # A baseline measured against every recognized support is the comparator.
        old,planes=_retained(model,cur.shape.copy(),items,part,tick)
        score=sum(a for _,a in old)
        accepted=set(k for k,_ in old)
        starting_score=100*score/model.area
        if diagnostic is not None:diagnostic.event('regional_band_baseline',area_percent=starting_score,faces=len(cur.shape.Faces),regions=sorted(accepted))
        ordered=sorted((i for i in items if i['surface'].kind in ('plane','cylinder','cone') and i['ids'][0] not in accepted),key=lambda i:(i['surface'].kind=='plane',-i['area']))
        for item in ordered[:8]:
            k=item['ids'][0];r=model.regions[k]
            if k in accepted or r.area<4*tol**2:continue
            if max(float(r.surface.residual),float(getattr(r.surface,'facet',0.)))>tol*.7:continue
            for shrink,clipped in (((0.,False),) if r.surface.kind=='plane' else ((0.,False),(.6,False),(0.,True))):
                tick('Refining finite '+r.surface.kind+' region')
                try:
                    clips=[]
                    if clipped:
                        for support in select_supports(model):
                            s=support['surface']
                            clips.append((s,_tool(s,model.points,app,part,tol)))
                    # OCCT booleans can update tolerances of shared input
                    # subshapes even on a rejected trial. Always deep-copy.
                    source=cur.shape.copy()
                    trial=_planar_candidate(model,source,r,app,part,tol*.8) if r.surface.kind=='plane' else _candidate(model,source,r,app,part,tol*.8,shrink,clips)
                    if trial is None:raise ValueError('Regional material band did not yield one valid solid.')
                    if len(trial.Faces)>=len(model.faces) or len(trial.Faces)>max(len(baseline.shape.Faces)+24,int(1.5*len(baseline.shape.Faces))):
                        raise ValueError('Regional refinement exceeded face complexity budget.')
                    # Require local evidence even before expensive global audit.
                    retained,nplanes=_retained(model,trial,items,part,tick)
                    ids=set(j for j,_ in retained);newscore=sum(a for _,a in retained)
                    if k not in ids or not accepted.issubset(ids) or newscore<=score+model.area*.001:
                        raise ValueError('No net improvement in recognized region coverage.')
                    _validate_shape(model,trial,trial.Faces,True)
                    a,b=_measure(model,trial,part,tick)
                    _validate_shape(model,trial,trial.Faces,True)
                    counts=Counter(type(x.Surface).__name__ for x in trial.Faces)
                    info=dict(cur.general,strategy='hybrid_local_native_bands',retained_source_regions=sorted(ids),
                        retained_source_area_percent=100*newscore/model.area,regional_baseline_area_percent=starting_score,planar_faces=nplanes,faceted_faces=counts['Plane']-nplanes,
                        cylindrical_faces=counts['Cylinder'],conical_faces=counts['Cone'],spherical_faces=counts['Sphere'],toroidal_faces=counts['Toroid'],surface_types=dict(counts))
                    cur=replace(cur,shape=trial,forward=a,reverse=b,volume=float(trial.Volume),tolerance=float(trial.getTolerance(1)),general=info)
                    score=newscore;accepted=ids
                    if diagnostic is not None:diagnostic.event('regional_band_accepted',region=k,area_percent=info['retained_source_area_percent'],faces=len(trial.Faces))
                    break
                except (StopReconstruction,TimeoutError):raise
                except Exception as exc:
                    if diagnostic is not None:diagnostic.event('regional_band_rejected',region=k,reason=str(exc)[:800])
    except (EffortLimit,TimeoutError) as exc:
        if diagnostic is not None:diagnostic.event('regional_band_budget',reason=str(exc))
    except StopReconstruction:raise
    except Exception as exc:
        if diagnostic is not None:diagnostic.event('regional_band_aborted',reason=str(exc)[:800])
    return cur
