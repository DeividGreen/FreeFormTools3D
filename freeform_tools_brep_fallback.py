"""Conservative planar/faceted BRep recovery (automatic last resort).

No welding, repair, gap filling, vertex movement or tolerance escalation.
Coplanar islands retain ALL original boundary segments, including holes.
Curved trims are deliberately not mixed with straight facets in this version.
"""
from types import SimpleNamespace
import numpy as np

from freeform_tools_brep_regions import Plane, Region, _topology, _components, _groups
from freeform_tools_brep_limits import _loops, signed_area
from freeform_tools_brep_general import _geometry, ProjectionTree, source_samples
from freeform_tools_brep_quality import stats

# A bounded fallback, not an attempt to build a 300k-face OCCT solid.
MAX_CAD_FACES = 6000
PLANAR_EPS = 1e-9
TOPO_EPS = 4e-7  # numerical distance margin, NOT a sewing tolerance
TARGETS = (256, 384, 500, 1024, 2048, 4096, 6000)


def planar_partition(points, faces, merge=True):
    """Return groups of triangles + oriented boundary loops on untouched points.

    Pairwise parallelism alone is insufficient: recheck the complete island
    against a single plane, area and boundary manifoldness. Reject any island
    with an ambiguous outer loop. Its triangles remain unchanged instead.
    """
    p, f, area, volume, euler = _geometry(points, faces)
    t = p[f]
    cross = np.cross(t[:,1]-t[:,0], t[:,2]-t[:,0])
    normal = cross / (2*area[:,None])
    directed, i, j, _, _, _ = _topology(p,f)
    a,b = i//3,j//3
    if merge:
        good = ((np.linalg.norm(normal[a]-normal[b],axis=1) <= 1e-7) &
                (np.max(np.abs(np.einsum('ijk,ik->ij',t[b]-t[a,0,None,:],normal[a])),axis=1)<=PLANAR_EPS) &
                (np.max(np.abs(np.einsum('ijk,ik->ij',t[a]-t[b,0,None,:],normal[b])),axis=1)<=PLANAR_EPS))
        labels = _components(len(f),a[good],b[good])
    else:
        labels = np.arange(len(f))
    # Each edge that crosses an island boundary is retained on both sides.
    cut = labels[a]!=labels[b]
    idx = np.r_[i[cut], j[cut]]
    order = np.argsort(labels[idx//3],kind='stable')
    edges_by_label = {}
    if len(idx):
        idx = idx[order]
        keys = labels[idx//3]
        for ids in np.split(np.arange(len(idx)), np.flatnonzero(np.diff(keys))+1):
            edges_by_label[int(keys[ids[0]])] = directed[idx[ids]].tolist()
    regions, rings = [], {}
    def add(ids, loops, n, err):
        k=len(regions)
        regions.append(Region(np.asarray(ids,dtype=int),float(area[ids].sum()),Plane(t[ids[0],0],n,err,0.)))
        rings[k]=loops
    for ids in _groups(labels):
        if len(ids)>1:
            try:
                root=int(ids[np.argmax(area[ids])]); n=normal[root]
                err=float(np.abs((t[ids]-t[root,0])@n).max())
                if err>PLANAR_EPS or np.any(normal[ids]@n < 1-1e-12):
                    raise ValueError('Island is not coplanar.')
                loops=list(_loops([tuple(e) for e in edges_by_label[int(labels[root])]]))
                sa=[signed_area(p[r],n) for r in loops]
                if sum(x>0 for x in sa)!=1 or any(abs(x)<=1e-14 for x in sa):
                    raise ValueError('Ambiguous planar island boundaries.')
                if not np.isclose(sum(sa),area[ids].sum(),atol=1e-9,rtol=1e-8):
                    raise ValueError('Planar island area mismatch.')
                add(ids,[r for _,r in sorted(zip(sa,loops),key=lambda x:-x[0])],n,err)
                continue
            except (ValueError, KeyError):
                pass
        for k in ids:
            add(np.array([k]),[f[k].tolist()],normal[k],0.)
    return regions,rings


def _samples(p,f):
    # All vertices, plus spatially stratified interior/edge witnesses.
    return np.vstack((p,source_samples(p,f,limit=4096)))


def _distance_index(p,f):
    try:
        from vtkmodules.vtkCommonCore import vtkPoints, reference
        from vtkmodules.vtkCommonDataModel import vtkCellArray, vtkPolyData, vtkStaticCellLocator
        from vtkmodules.util.numpy_support import numpy_to_vtk,numpy_to_vtkIdTypeArray
        pts=vtkPoints(); pts.SetData(numpy_to_vtk(np.ascontiguousarray(p,dtype=float),deep=True))
        cells=vtkCellArray(); cells.SetData(3,numpy_to_vtkIdTypeArray(np.ascontiguousarray(f.ravel(),dtype=np.int64),deep=True))
        poly=vtkPolyData(); poly.SetPoints(pts); poly.SetPolys(cells)
        locator=vtkStaticCellLocator(); locator.SetDataSet(poly); locator.BuildLocator()
        def distances(q):
            out=np.empty(len(q)); hit=[0.,0.,0.]; cid=reference(0); sub=reference(0); d2=reference(0.)
            for k,point in enumerate(q):
                locator.FindClosestPoint(point,hit,cid,sub,d2)
                if int(cid)<0: raise ValueError('No nearest triangle.')
                out[k]=float(d2)
            return np.sqrt(np.maximum(0.,out))
        return distances
    except (ImportError,AttributeError,TypeError):
        return ProjectionTree(p[f]).distances


def compare(p,f,q,g,tolerance,tick=lambda s:None):
    """Sample both actual triangle surfaces; no nearest-vertex proxy."""
    values=[]
    for a,b,c,d in ((p,f,q,g),(q,g,p,f)):
        tick('Checking bidirectional faceted distances')
        search=_distance_index(c,d); samples=_samples(a,b); ds=[]
        for start in range(0,len(samples),512):
            tick('Checking bidirectional faceted distances')
            v=search(samples[start:start+512])
            if not np.isfinite(v).all() or v.max()+TOPO_EPS+PLANAR_EPS>tolerance:
                raise ValueError('Faceted sample deviation %.6g mm exceeds %.6g mm.'%(v.max(),tolerance))
            ds.extend(v+TOPO_EPS+PLANAR_EPS)
        values.append(stats(ds))
    return tuple(values)


def _build(base,p,f,metrics,regions,rings,tick,diagnostic):
    import FreeCAD as App
    import Part
    from freeform_tools_brep_cad import Result,_face,_assemble,_match
    if len(regions)>MAX_CAD_FACES:
        raise ValueError('Faceted fallback exceeds %d CAD faces.'%MAX_CAD_FACES)
    faces=[]; pool={}; keys=[]; actual_regions=[]; actual_rings={}
    for k,region in enumerate(regions):
        if k%32==0: tick('Building planar and faceted faces')
        try:
            face=_face(Part,App,region,rings[k],p,pool)
            entries=[(region,rings[k],face)]
        except Exception:
            if len(region.indices)==1: raise
            # A native-invalid polygon does not invalidate all other islands.
            entries=[]
            for j in region.indices:
                ring=f[j].tolist(); t=p[ring]; n=np.cross(t[1]-t[0],t[2]-t[0]); area=np.linalg.norm(n)*.5
                r=Region(np.array([j]),float(area),Plane(t[0],n/(2*area),0.,0.))
                entries.append((r,[ring],_face(Part,App,r,[ring],p,pool)))
                if len(faces)+len(entries)>MAX_CAD_FACES: raise ValueError('Faceted face budget exceeded.')
        for r,loops,face in entries:
            key=len(faces); keys.append(key); faces.append(face); actual_regions.append(r); actual_rings[key]=loops
        if len(faces)>MAX_CAD_FACES: raise ValueError('Faceted face budget exceeded.')
    tick('Sewing and checking faceted solid')
    # Identical topology, strict sewing tolerance, orientation, BOP and volume
    # checks are shared with the existing planar builder.
    shape=_assemble(App,Part,base,faces,True)
    tick('Matching final faceted boundaries')
    matched=_match(SimpleNamespace(regions=actual_regions),SimpleNamespace(xyz=p,rings=actual_rings),keys,shape)
    # The topology match checks every final straight boundary and the face
    # normals. Independently sample actual native trimmed faces, including
    # the largest islands, before trusting the polygon/triangle comparison.
    from freeform_tools_brep_quality import sample_region
    witness_ids=np.unique(np.r_[np.linspace(0,len(keys)-1,min(12,len(keys)),dtype=int),
                               np.argsort([r.area for r in actual_regions])[-4:]])
    sample_model=SimpleNamespace(points=p,faces=f,settings=base.settings)
    forward=[]; reverse=[]
    for k in keys:
        if not np.isclose(matched[k].Area,actual_regions[k].area,atol=1e-9,rtol=1e-7):
            raise ValueError('Final faceted face area mismatch.')
    for k in witness_ids:
        tick('Checking final faceted metrics')
        a,b=sample_region(sample_model,actual_regions[k],matched[k],Part)
        forward.extend(a);reverse.extend(b)
    native_metrics=stats(forward),stats(reverse)
    if max(m.maximum for m in native_metrics)>TOPO_EPS:
        raise ValueError('Native faceted support changed beyond numerical margin.')
    if metrics is None: metrics=native_metrics
    if diagnostic is not None:
        diagnostic.event('fallback_native_witness',faces=len(witness_ids),forward_mm=native_metrics[0].maximum,reverse_mm=native_metrics[1].maximum)
    tick('Checking final faceted metrics')
    merged=sum(len(r.indices)>1 for r in actual_regions)
    facets=len(faces)-merged
    if len(f)==len(base.faces) and np.array_equal(p,base.points) and np.array_equal(f,base.faces):
        strategy='hybrid_planar' if merged else 'faceted_exact'
    else:
        strategy='faceted_simplified'
    if diagnostic is not None:
        diagnostic.event('faceted_complete',strategy=strategy,planar_faces=merged,faceted_faces=facets,triangles=len(f))
    return Result('complete',shape,np.zeros(len(base.faces),dtype=int),coverage=1.,forward=metrics[0],reverse=metrics[1],
                  volume=float(shape.Volume),tolerance=float(shape.getTolerance(1)),
                  general=dict(strategy=strategy,fallback_validated=True,planar_faces=merged,faceted_faces=facets,
                               candidate_triangles=len(f),patches=0,poles=0))


def reconstruct_fallback(base,checkpoint=None,diagnostic=None,analytic_model=None):
    """Try original-plane hybrid, then bounded simplification with full gates."""
    from freeform_tools_brep_auto import StopReconstruction, EffortLimit
    from time import perf_counter
    from freeform_tools_brep_cad import Result
    from freeform_tools_mesh_cad import verified_native,native_arrays
    from freeform_tools_brep_scaffold import vtk_backend,fingerprint
    tick=checkpoint or (lambda stage:None)
    p,f=base.points,base.faces; tolerance=base.settings.tolerance; attempts=[]
    def fail(tag,exc):
        msg=tag+': '+str(exc); attempts.append(msg)
        if diagnostic is not None: diagnostic.event('fallback_rejected',reason=msg)
    tick('Validating original mesh for faceted fallback')
    source,note=verified_native(p,f,allow_exact=True)
    # Native preflight validates the mesh; original partition uses original
    # coordinates, and the final BOP check independently rejects contacts.
    tick('Grouping original coplanar triangles')
    try:
        regions,rings=planar_partition(p,f)
        if diagnostic is not None: diagnostic.event('fallback_partition',triangles=len(f),faces=len(regions),merged=sum(len(r.indices)>1 for r in regions))
        if analytic_model is not None and getattr(analytic_model,'cylinders',[]):
            try:
                from freeform_tools_brep_hybrid import prepare,build
                hybrid,rim_rings=prepare(analytic_model,regions,rings)
                if hybrid is not None and len(hybrid.regions)<=min(MAX_CAD_FACES,1200):
                    started=perf_counter()
                    def hybrid_tick(stage):
                        tick(stage)
                        if perf_counter()-started>25.:raise ValueError('Cylindrical hybrid experimental time limit.')
                    if diagnostic is not None:diagnostic.event('cylindrical_hybrid_candidate',faces=len(hybrid.regions),cylinders=len(hybrid.cylinders))
                    r=build(hybrid,rim_rings,hybrid_tick,diagnostic)
                    r.notes.extend(attempts+([note] if note else []));return r
            except StopReconstruction:raise
            except Exception as exc:fail('Cylindrical hybrid',exc)
        if len(regions)<=MAX_CAD_FACES:
            # Unmoved, coplanar triangles with identical boundary loops: the
            # resulting face support differs only by numerical plane/sew margin.
            r=_build(base,p,f,None,regions,rings,tick,diagnostic)
            r.notes.extend(attempts+([note] if note else []));return r
        fail('Original planar hybrid',ValueError('%d faces exceed %d face budget.'%(len(regions),MAX_CAD_FACES)))
    except StopReconstruction: raise
    except Exception as exc: fail('Original planar hybrid',exc)
    try: quadric=vtk_backend(quadric=True)
    except Exception: quadric=None
    seen=set()
    small_start=perf_counter()
    for target in TARGETS:
        if target>=len(f):continue
        for backend in ('quadric','native'):
            if backend=='quadric' and quadric is None:continue
            if target<1024 and perf_counter()-small_start>15.:continue
            tag='%s faceted target %d'%(backend,target)
            tick('Simplifying faceted candidate')
            try:
                if backend=='quadric':q,g=quadric(p,f,target)
                else:
                    mesh=source.copy();mesh.decimate(target);q,g=native_arrays(mesh)
                if len(g)>=len(f) or len(g)>MAX_CAD_FACES: raise ValueError('Candidate exceeds face budget or fails to reduce.')
                key=fingerprint(q,g)
                if key in seen:continue
                seen.add(key)
                if _geometry(q,g)[-1]!=base.euler:raise ValueError('Simplification changed Euler topology.')
                m,_=verified_native(q,g,allow_exact=True)
                q,g=native_arrays(m)
                if _geometry(q,g)[-1]!=base.euler:raise ValueError('Native conversion changed Euler topology.')
                # Independently audit all simplified triangles at their actual
                # native storage precision; inconclusive is not a pass.
                from freeform_tools_mesh_exact import audit_facets
                audit=audit_facets(q,g,np.arange(len(g)),max_seconds=8.,max_pairs=200000)
                if diagnostic is not None:diagnostic.event('fallback_exact_audit',backend=backend,target=target,**audit)
                if audit['status']!='clear':raise ValueError('Faceted contact audit: '+audit['status'])
                metrics=compare(p,f,q,g,tolerance,tick)
                regions,rings=planar_partition(q,g)
                # Keep the original validated route available before attempting
                # optional refinements. A deadline must not discard a valid solid.
                best=None
                try:
                    best=_build(base,q,g,metrics,regions,rings,tick,diagnostic)
                except StopReconstruction:raise
                except Exception as exc:fail(tag+' baseline BRep',exc)
                if analytic_model is not None and getattr(analytic_model,'regions',[]) and len(g)<=2048:
                    try:
                        from freeform_tools_brep_plane_preserve import refit_candidate
                        tick('Refitting original planar supports on simplified mesh')
                        refit_start=perf_counter()
                        def refit_tick(stage):
                            tick(stage)
                            if perf_counter()-refit_start>14.:raise ValueError('Original planar refit effort limit reached.')
                        r=refit_candidate(analytic_model,q,g,tolerance,refit_tick,diagnostic)
                        if best is None or len(r.shape.Faces)<=len(best.shape.Faces):
                            best=r
                    except EffortLimit:
                        if best is None:raise
                        best.notes.extend(attempts);return best
                    except StopReconstruction:raise
                    except Exception as exc:fail(tag+' original planar refit',ValueError(str(exc)[:600]))
                    try:
                        from freeform_tools_brep_plane_preserve import restore_planes
                        tick('Restoring recognized planar supports')
                        restored,count=restore_planes(analytic_model,q,g,tolerance)
                        if count:
                            restored_mesh,_=verified_native(restored,g,allow_exact=True)
                            qp,gp=native_arrays(restored_mesh)
                            if _geometry(qp,gp)[-1]!=base.euler:raise ValueError('Plane recovery changed topology.')
                            rp,bp=planar_partition(qp,gp)
                            if best is None or len(rp)<len(best.shape.Faces):
                                auditp=audit_facets(qp,gp,np.arange(len(gp)),max_seconds=8.,max_pairs=200000)
                                if auditp['status']!='clear':raise ValueError('Plane recovery contact audit: '+auditp['status'])
                                mp=compare(p,f,qp,gp,tolerance,tick)
                                r=_build(base,qp,gp,mp,rp,bp,tick,diagnostic)
                                r.general['restored_planar_triangles']=count
                                best=r
                    except EffortLimit:
                        if best is None:raise
                        best.notes.extend(attempts);return best
                    except StopReconstruction:raise
                    except Exception as exc:fail(tag+' plane recovery',exc)
                if best is not None:
                    best.notes.extend(attempts);return best
                raise ValueError('No valid BRep for this simplified candidate.')
            except StopReconstruction:raise
            except Exception as exc:fail(tag,exc)
    # Original unmerged candidate is a last resort if its size is manageable.
    if len(f)<=MAX_CAD_FACES:
        try:
            tick('Building original facet fallback')
            regions,rings=planar_partition(p,f,merge=False)
            r=_build(base,p,f,None,regions,rings,tick,diagnostic)
            r.notes.extend(attempts);return r
        except StopReconstruction:raise
        except Exception as exc:fail('Original facets',exc)
    return Result('failed',None,np.full(len(f),-1,dtype=int),issues={-1:'No valid faceted fallback.'},notes=attempts)
