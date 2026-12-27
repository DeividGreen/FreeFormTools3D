"""Experimental region-constrained residual decimation.

Recognized analytic supports are retained as source faces. Simplification
works on the complement, not on the entire mesh: every oriented interface
edge and its original vertex coordinates must survive verbatim. VTK is
optional; no auto installation, no unconstrained fallback here.
"""
from dataclasses import replace
from time import perf_counter
import numpy as np
from freeform_tools_brep_regions import Region, _topology, _components, _groups
from freeform_tools_mesh_ffd import edge_data

LIMIT=1200
TARGETS=((500,False),(1000,True),(1800,False),(2100,False))
CAD_LIMIT=2200


def protected_regions(model, chosen):
    """Use only previously fitted supports, at a small part of the selected
    geometric tolerance. Native sewing tolerance is entirely unchanged."""
    from freeform_tools_brep_regional import _angle_groups
    labels=np.full(len(model.faces),-1,dtype=int);regions=[];siblings={}
    def add(ids,s):
        if np.any(labels[ids]>=0):raise ValueError('Overlapping protected regions.')
        k=len(regions);t=model.points[model.faces[ids]]
        area=.5*np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1).sum()
        labels[ids]=k;regions.append(Region(np.asarray(ids,dtype=int),float(area),s))
        return k
    for j,r in enumerate(chosen):
        try: groups=_angle_groups(model,r)
        except ValueError: groups=[r.indices]
        for ids in groups:siblings[add(ids,r.surface)]=j
    for r in sorted(model.regions,key=lambda r:-r.area):
        s=r.surface
        if s.kind!='plane' or len(r.indices)<2 or np.any(labels[r.indices]>=0):continue
        if s.residual>model.settings.tolerance*.05:continue
        add(r.indices,s)
    return labels,regions,siblings


def _boundary(f):
    directed,edges,index,counts=edge_data(f)
    if np.any(counts>2):raise ValueError('Nonmanifold residual patch.')
    return set(map(tuple,directed[counts[index.ravel()]==1].tolist()))


def _compact(p,f):
    ids,inv=np.unique(f,return_inverse=True)
    return p[ids],inv.reshape(-1,3),ids


def simplify_patch(p,f,target,backend):
    """Return original global point IDs, not nearest-neighbor welding.
    A decimator may not move, remove, split or reverse any boundary edge."""
    q,g,ids=_compact(p,f)
    if len(g)<=target:return f.copy()
    before=_boundary(f)
    r,h=backend(q,g,max(4,int(target)))
    if len(h)>=len(g):return f.copy()
    # DecimatePro retains existing points. Verify that contract explicitly;
    # nearest-point snapping would hide boundary changes and create T joins.
    lookup={tuple(x):int(i) for i,x in zip(ids,q)}
    try: mapped=np.asarray([lookup[tuple(x)] for x in r],dtype=int)[h]
    except KeyError as exc:raise ValueError('Residual decimator changed source coordinates.') from exc
    if _boundary(mapped)!=before:raise ValueError('Residual decimator altered the protected interface.')
    # Check patch topology, including vertex fans and directed incidence.
    u,v,_=_compact(p,mapped)
    _,a,b,outer,_,euler=_topology(u,v)
    _,_,_,old_outer,_,old_euler=_topology(q,g)
    if euler!=old_euler or len(outer)!=len(old_outer) or len(np.unique(_components(len(v),a//3,b//3)))!=1:
        raise ValueError('Residual patch topology changed.')
    return mapped


def bounded_backend(tolerance):
    from vtkmodules.vtkCommonCore import vtkPoints
    from vtkmodules.vtkCommonDataModel import vtkCellArray,vtkPolyData
    from vtkmodules.vtkFiltersCore import vtkDecimatePro
    from vtkmodules.util.numpy_support import numpy_to_vtk,numpy_to_vtkIdTypeArray,vtk_to_numpy
    def simplify(p,f,target):
        pts=vtkPoints();pts.SetData(numpy_to_vtk(np.ascontiguousarray(p),deep=True))
        cells=vtkCellArray();cells.SetData(3,numpy_to_vtkIdTypeArray(np.ascontiguousarray(f.ravel(),dtype=np.int64),deep=True))
        poly=vtkPolyData();poly.SetPoints(pts);poly.SetPolys(cells)
        d=vtkDecimatePro();d.SetInputData(poly);d.SetTargetReduction(max(0.,1-target/len(f)))
        d.PreserveTopologyOn();d.SplittingOff();d.BoundaryVertexDeletionOff();d.SetFeatureAngle(30)
        d.SetErrorIsAbsolute(1);d.SetAbsoluteError(tolerance*.4);d.AccumulateErrorOn()
        d.Update();out=d.GetOutput()
        if not out.GetNumberOfPolys():raise ValueError('No reduced residual triangles.')
        return vtk_to_numpy(out.GetPoints().GetData()).astype(float,copy=True),vtk_to_numpy(out.GetPolys().GetConnectivityArray()).reshape(-1,3).copy()
    return simplify


def prepare(model,chosen,target,tick,backend=None):
    """Return a temporary closed mesh with original supports unchanged.
    Source triangles of protected regions keep exact original membership.
    Residual groups are simplified independently. No repair or welding."""
    from freeform_tools_brep_scaffold import vtk_backend
    from freeform_tools_brep_general import _geometry
    from freeform_tools_brep_fallback import compare
    labels,regions,siblings=protected_regions(model,chosen)
    if not regions:raise ValueError('No protected analytic support.')
    p,f=model.points,model.faces
    remaining=np.flatnonzero(labels<0)
    if not len(remaining):raise ValueError('No unresolved regions requiring simplification.')
    directed,i,j,_,_,_=_topology(p,f);a,b=i//3,j//3
    mask=(labels[a]<0)&(labels[b]<0)
    cc=_components(len(f),a[mask],b[mask])
    groups=[remaining[g] for g in _groups(cc[remaining])]
    backend=backend or vtk_backend(quadric=False)
    pieces=[];offset=0;new_regions=[]
    # Stable original protected IDs; compact points only after all faces join.
    for r in regions:
        pieces.append(f[r.indices]);ls=np.arange(offset,offset+len(r.indices));offset+=len(ls)
        new_regions.append(replace(r,indices=ls))
    source_residual=[]
    for group in groups:
        tick('Simplifying residual patch with protected boundary')
        # A minimum per island is needed to preserve small components.
        # Allocate by face count, while retaining every interface edge.
        quota=max(8,int(np.ceil(target*len(group)/len(remaining))))
        gg=simplify_patch(p,f[group],quota,backend)
        pieces.append(gg);source_residual.append(group.copy())
    g=np.vstack(pieces)
    q,g,_=_compact(p,g)
    _,_,area,volume,euler=_geometry(q,g)
    if euler!=model.euler:raise ValueError('Protected simplification changed global Euler topology.')
    reduced=len(remaining)-(len(g)-offset)
    if reduced<=0:raise ValueError('No residual triangle reduction.')
    # Independently compare each local residual patch, excluding nearby
    # analytic sheets that might hide accidental loss of thin geometry.
    cursor=offset;local=[]
    for group,piece in zip(source_residual,pieces[len(regions):]):
        tick('Validating local residual simplification')
        origp,origf,_=_compact(p,f[group])
        rp,rf,_=_compact(q,g[cursor:cursor+len(piece)])
        cursor+=len(piece)
        m=compare(origp,origf,rp,rf,model.settings.tolerance,tick)
        local.append(max(m[0].maximum,m[1].maximum))
    new_labels=np.full(len(g),-1,dtype=int)
    for k,r in enumerate(new_regions):new_labels[r.indices]=k
    # Only protected triangles have meaningful source region IDs here.
    temp=replace(model,points=q,faces=g,regions=new_regions,labels=new_labels,
                 borders=np.empty((0,4),dtype=int),joints={},closed_atlas=None)
    return temp,siblings,labels,dict(protected_regions=len(regions),protected_planes=len(regions)-len(siblings),
                                   protected_triangles=int(offset),residual_source_triangles=len(remaining),
                                   residual_simplified_triangles=len(g)-offset,
                                   residual_sample_peak_mm=max(local),candidate_triangles=len(g))


def independent_supports(model,candidates):
    """Select area-prioritized supports not touching other selected cylinders.
    Intersecting cylinder trims need a different builder; never pretend the
    two supports can use the same generator. Other regions stay residual."""
    occupied=set();keep=[]
    for r in candidates:
        ids=set(np.unique(model.faces[r.indices]).tolist())
        if ids.isdisjoint(occupied):
            occupied.update(ids);keep.append(r)
    return keep


def reconstruct_protected(model,checkpoint=None,diagnostic=None,seconds=40.,planes_only=False):
    """Try constrained simplification and assemble a closed hybrid.
    No successful candidate is published without original-source validation."""
    from freeform_tools_brep_auto import StopReconstruction
    from freeform_tools_brep_cad import Result
    from freeform_tools_brep_regional import _recognize_extra, finish_partition, build
    from freeform_tools_mesh_cad import verified_native
    tick0=checkpoint or (lambda stage:None);start=perf_counter();attempts=[]
    def tick(stage):
        tick0(stage)
        if perf_counter()-start>seconds:raise ValueError('Protected regional effort limit reached.')
    def fail(e):
        reason=str(e) or type(e).__name__
        attempts.append(reason if len(reason)<=800 else reason[:800]+' … (additional native errors omitted)')
        if diagnostic is not None:diagnostic.event('protected_regional_rejected',reason=attempts[-1],planes_only=planes_only)
    failed=Result('failed',None,np.full(len(model.faces),-1,dtype=int),general={'attempts':attempts})
    try:
        # Keep the new path for meshes that actually need a reduced residual.
        if len(model.faces)<=LIMIT or model.volume is None:return failed
        candidates=[] if planes_only else sorted([model.regions[k] for k in model.cylinders]+_recognize_extra(model,tick),key=lambda r:-r.area)[:8]
        if not planes_only and not candidates:raise ValueError('No verified cylindrical supports.')
        src_labels,regs,sibs=protected_regions(model,candidates)
        if not regs or (planes_only and sum(r.area for r in regs)<model.area*.05):
            raise ValueError('Insufficient reliable original planar support.')
        tick('Validating original mesh for protected reconstruction')
        _,note=verified_native(model.points,model.faces,allow_exact=True)
        compatible=independent_supports(model,candidates)
        plans=[(compatible if len(compatible)<len(candidates) else candidates,t,c) for t,c in TARGETS]
        # If cylinders do meet, prioritize the disjoint set for this builder.
        # The earlier analytic/cell engines still test the complete supports.
        for selected,target,constrained in plans:
            tick('Preparing protected regional candidate')
            try:
                work,siblings,_,meta=prepare(model,selected,target,tick,backend=bounded_backend(model.settings.tolerance) if constrained else None)
                if diagnostic is not None:diagnostic.event('protected_regional_prepared',target=target,feature_error_control=constrained,**meta)
                m=finish_partition(work,siblings,tick,limit=CAD_LIMIT,merge_residual=False)
                r=build(m,siblings,tick,diagnostic,source_model=model,protected_meta=meta)
                if planes_only and r.general.get('planar_faces',0)==0:raise ValueError('No planar face retained.')
                r.notes.extend(attempts+([note] if note else []));r.seconds=perf_counter()-start
                return r
            except StopReconstruction:raise
            except Exception as e:fail(e)
    except StopReconstruction:raise
    except Exception as e:fail(e)
    failed.issues[-1]='No protected regional candidate passed all validation gates.'
    failed.seconds=perf_counter()-start
    return failed


def _index_with_face(p,f):
    """Nearest *triangle* and its ID, needed to find a real native face.
    No approximation via nearest vertices."""
    from vtkmodules.vtkCommonCore import vtkPoints, reference
    from vtkmodules.vtkCommonDataModel import vtkCellArray, vtkPolyData, vtkStaticCellLocator
    from vtkmodules.util.numpy_support import numpy_to_vtk,numpy_to_vtkIdTypeArray
    pts=vtkPoints();pts.SetData(numpy_to_vtk(np.ascontiguousarray(p,dtype=float),deep=True))
    cells=vtkCellArray();cells.SetData(3,numpy_to_vtkIdTypeArray(np.ascontiguousarray(f.ravel(),dtype=np.int64),deep=True))
    poly=vtkPolyData();poly.SetPoints(pts);poly.SetPolys(cells)
    loc=vtkStaticCellLocator();loc.SetDataSet(poly);loc.BuildLocator()
    def nearest(q):
        dist=np.empty(len(q));ids=np.empty(len(q),dtype=int)
        hit=[0.,0.,0.];cid=reference(0);sub=reference(0);d2=reference(0.)
        for k,x in enumerate(q):
            loc.FindClosestPoint(x,hit,cid,sub,d2)
            dist[k]=np.sqrt(max(0.,float(d2)));ids[k]=int(cid)
        if not np.isfinite(dist).all() or np.any(ids<0):raise ValueError('Invalid native surface sample.')
        return dist,ids
    return nearest


def validate_final(source,matched,part,tick,allow_native_projection=False):
    """Measure original source directly against final CAD trim geometry.

    For linear planar faces the tessellated actual face is exact (native
    planar area is also checked). For curved faces tessellation only selects
    the native face to query, so the distance to that face is a conservative
    sampled upper estimate of distance to the whole shell. Reverse curved
    samples are projected to the actual face and include curved edge points.
    No certified Hausdorff bound is claimed.
    """
    from freeform_tools_brep_fallback import _samples,_distance_index
    tol=source.settings.tolerance
    pp=[];ff=[];owners=[];linear={};rev=[];offset=0
    ref=_distance_index(source.points,source.faces)
    for k,face in matched.items():
        if k%16==0:tick('Sampling final protected CAD faces')
        q,g=face.tessellate(max(1e-6,tol*.04))
        p=np.array([tuple(v) for v in q],dtype=float);f=np.array(g,dtype=int)
        if not len(f) or not np.isfinite(p).all():raise ValueError('Missing final native face samples.')
        linear[k]=type(face.Surface).__name__=='Plane' and all(type(e.Curve).__name__ in ('Line','LineSegment') for e in face.Edges)
        t=p[f];area=.5*np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1).sum()
        if linear[k] and abs(area-face.Area)>max(1e-8,face.Area*1e-7):
            if not allow_native_projection:raise ValueError('Linear native face tessellation area mismatch.')
            # With independently fitted/sewn supports, tiny vertex/curve
            # differences can invalidate the exact tessellation shortcut.
            # Query the actual CAD face instead, in BOTH directions.
            linear[k]=False
        pp.append(p);ff.append(f+offset);offset+=len(p);owners.extend([k]*len(f))
        seeds=_samples(p,f)
        if not linear[k]:
            # Bound expensive native queries but cover actual trim edges.
            if len(seeds)>1200:seeds=seeds[np.linspace(0,len(seeds)-1,1200,dtype=int)]
            projected=[]
            for x in seeds:
                _,pairs,_=part.Vertex(*map(float,x)).distToShape(face)
                if not pairs:raise ValueError('Cannot project final reverse sample.')
                projected.append(tuple(pairs[0][1]))
            for e in face.Edges:
                # A pole of a sphere or cone may be represented by a zero-
                # length topological edge without a 3D geometric curve.
                # Sample the actual pole instead of asking for that curve.
                if e.Length<=1e-9:
                    projected.extend(tuple(v.Point) for v in e.Vertexes)
                    continue
                projected.extend(tuple(v) for v in e.discretize(Number=33 if type(e.Curve).__name__ not in ('Line','LineSegment') else 3))
            seeds=np.asarray(projected)
        for start in range(0,len(seeds),512):
            d=ref(seeds[start:start+512])
            if not np.isfinite(d).all() or d.max()+4.1e-7>tol:raise ValueError('Final protected CAD-to-mesh deviation %.6g mm exceeds %.6g mm.'%(d.max(),tol))
            rev.extend(d+4.1e-7)
    nearest=_index_with_face(np.vstack(pp),np.vstack(ff));owners=np.asarray(owners)
    samples=_samples(source.points,source.faces);forward=[]
    for start in range(0,len(samples),512):
        tick('Checking original mesh against final protected CAD')
        q=samples[start:start+512];ds,ids=nearest(q)
        for i,k in enumerate(owners[ids]):
            if not linear[k]:ds[i]=float(part.Vertex(*map(float,q[i])).distToShape(matched[k])[0])
        if not np.isfinite(ds).all() or ds.max()+4.1e-7>tol:
            raise ValueError('Final protected mesh-to-CAD deviation %.6g mm exceeds %.6g mm.'%(ds.max(),tol))
        forward.extend(ds+4.1e-7)
    return forward,rev
