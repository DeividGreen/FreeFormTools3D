"""Experimental shared analytic surface arrangement (FreeCAD/OCCT).

Regional topology: extend detected supports, split together with OCCT General
Fuse, select only fragments with spatial and oriented evidence on the original
mesh, then assemble using the actual shared native edges. No modeling history,
CSG template, reference STEP, model name or preferred axis. A failure returns
no candidate, leaving existing engines available.

Principles: Beniere et al. (2013), doi:10.1016/j.cad.2013.06.004;
shared topology and extend/intersect/trim approaches described in
docs/BREP_ARQUITECTURA_Y_CRITERIOS.md. Independent implementation using
FreeCAD's native generalFuse; no third-party code incorporated.
"""
from collections import Counter, defaultdict
from time import perf_counter
import math
import numpy as np

KINDS = frozenset(('plane', 'cylinder', 'cone', 'sphere', 'torus'))
MAX_SUPPORTS = 48
MAX_FRAGMENTS = 900
TAU = math.tau


def _extended(model, region, app, part, pad):
    """Finite working domains around measured region, not unbounded geometry.
    Nonplanar periodic supports include their full azimuth; end caps are never
    introduced by this operation. The original source alone supplies bounds.
    """
    from freeform_tools_brep_meridian_cad import _surface
    s = region.surface
    vec = lambda p: app.Vector(*map(float, p))
    points = model.points[np.unique(model.faces[region.indices])]
    if s.kind == 'plane':
        surf = part.Plane(vec(s.origin), vec(s.normal))
        uv = np.asarray([surf.parameter(vec(q)) for q in points])
        lo, hi = uv.min(0)-pad, uv.max(0)+pad
        return surf.toShape(float(lo[0]), float(hi[0]), float(lo[1]), float(hi[1]))
    if s.kind == 'sphere':
        surf = part.Sphere()
        surf.Center = vec(s.origin)
        surf.Radius = float(s.radius)
        return surf.toShape(0., TAU, -math.pi/2, math.pi/2)
    surf = _surface(s, app, part)
    if s.kind == 'torus':
        return surf.toShape(0., TAU, 0., TAU)
    low, high = math.inf, -math.inf
    for q in points:
        _, v = surf.parameter(vec(q))
        low, high = min(low, v), max(high, v)
    low -= pad
    high += pad
    if s.kind == 'cone':
        # Do not extend through the cone apex onto the opposite nappe.
        apex = -surf.Radius/math.sin(surf.SemiAngle)
        if surf.SemiAngle > 0:
            low = max(low, apex)
        else:
            high = min(high, apex)
    if not math.isfinite(low+high) or high<=low:
        raise ValueError('Arrangement: degenerate axial working domain.')
    return surf.toShape(0., TAU, float(low), float(high))


def _interior(face, app, tol):
    """Actual points on the trimmed parametric face. Triangle tessellation
    provides interior seeds only; native UV classification checks each seed.
    For mesher failures use a bounded UV-grid secondary sampler. A fragment
    without usable witnesses is not eligible.
    """
    vertices, triangles = face.tessellate(max(1e-5, tol*.09))
    xyz = np.asarray([tuple(v) for v in vertices], dtype=float).reshape(-1, 3)
    ids = np.asarray(triangles, dtype=int).reshape(-1, 3)
    surf = face.Surface
    uv = []
    if len(ids):
        t = xyz[ids]
        w = np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]), axis=1)*.5
        if w.sum()>1e-15:
            n = min(192, max(24,3*len(ids)))
            ix = np.searchsorted(np.cumsum(w), (np.arange(n)+.5)*w.sum()/n)
            # Multiple different interior barycentric probes in coarse facets.
            b = np.array([[1/3,1/3,1/3],[.6,.2,.2],[.2,.6,.2],[.2,.2,.6]])
            for q in np.einsum('ni,nij->nj',b[np.arange(n)%len(b)],t[ix]):
                try:
                    x = surf.parameter(app.Vector(*map(float,q)))
                    # Some periodic parameter implementations normalize to a
                    # different chart. Recover the actual face's UV branch.
                    a,c,d,e=face.ParameterRange
                    if surf.isUPeriodic():
                        period=surf.UPeriod()
                        x=(x[0]+period*round(((a+c)*.5-x[0])/period),x[1])
                    if surf.isVPeriodic():
                        period=surf.VPeriod()
                        x=(x[0],x[1]+period*round(((d+e)*.5-x[1])/period))
                    if face.isPartOfDomain(*x):uv.append(x)
                except (ValueError,RuntimeError,AttributeError,TypeError):
                    continue
    if len(uv)<12:
        a,b,c,d=face.ParameterRange
        if not all(map(math.isfinite,(a,b,c,d))):return None
        grid=(np.arange(48)+.5)/48.
        candidates=[(u,v) for u in a+(b-a)*grid for v in c+(d-c)*grid
                    if face.isPartOfDomain(float(u),float(v))]
        if not candidates:return None
        uv=[candidates[i] for i in np.linspace(0,len(candidates)-1,min(250,len(candidates)),dtype=int)]
    points=np.array([tuple(face.valueAt(float(u),float(v))) for u,v in uv])
    normals=np.array([tuple(face.normalAt(float(u),float(v))) for u,v in uv])
    return points,normals


def _unique_fragments(mapping):
    """OCCT returns a common fragment under each of its argument supports.
    Preserve the shared native topology; never duplicate a face per argument.
    """
    buckets=defaultdict(list)
    for k,items in enumerate(mapping):
        for item in items:
            for face in item.Faces:
                group=buckets[face.hashCode()]
                for record in group:
                    if face.isSame(record[0]):
                        record[1].add(k)
                        break
                else:
                    group.append((face,{k}))
    return [record for group in buckets.values() for record in group]


def _strip_internal(face):
    """General Fuse can imprint auxiliary edges and isolated vertices INTERNAL
    to a face, even when they do not bound any retained material. Remove only
    wires consisting entirely of INTERNAL edges, never an actual hole or trim.
    Verify no significant change of face area or boundary-wire count.
    """
    wires=[w for w in face.Wires if w.Edges and all(e.Orientation=='Internal' for e in w.Edges)]
    if not wires:return face
    before=face.Area
    original=len(face.Wires)
    out=face.removeShape(wires)
    if (out.ShapeType!='Face' or not out.isValid() or len(out.Wires)!=original-len(wires)
            or abs(out.Area-before)>max(1e-9,1e-8*before)):
        raise ValueError('Arrangement: non-bounding imprint removal altered face.')
    return out


def _select(model, mapping, app, tick):
    from freeform_tools_brep_protected import _index_with_face
    fragments=_unique_fragments(mapping)
    if len(fragments)>MAX_FRAGMENTS:raise ValueError('Arrangement: fragment budget exceeded.')
    tri=model.points[model.faces]
    cross=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
    normals=cross/np.linalg.norm(cross,axis=1)[:,None]
    nearest=_index_with_face(model.points,model.faces)
    selected=[]
    witnessed=set()
    for i,(face,owners) in enumerate(fragments):
        if i%16==0:tick('Classifying shared analytic fragments')
        if not face.isValid() or face.Area<=1e-12:continue
        samples=_interior(face,app,model.settings.tolerance)
        if samples is None:continue
        p,n=samples
        ds,ids=nearest(p)
        labs=model.labels[ids]
        dot=np.einsum('ij,ij->i',n,normals[ids])
        good=np.isin(labs,list(owners))&(ds<=model.settings.tolerance)&(abs(dot)>.8)
        # An independently extended surface is not itself material. Strong
        # regional evidence is required across the actual finite fragment.
        # Ambiguous fragments are left out; closure and two-way verification
        # are strict and catch a missing or spuriously retained fragment.
        if good.mean()<.8:continue
        sgn=1 if float(np.mean(dot[good]))>0 else -1
        if np.mean(sgn*dot[good]>.8)<.98:continue
        if sgn<0:face.reverse()
        face=_strip_internal(face)
        selected.append(face)
        witnessed.update(int(x) for x in labs[good])
    if len(witnessed)!=len(model.regions):
        raise ValueError('Arrangement: %d of %d regions have no selected fragments.'%
                         (len(model.regions)-len(witnessed),len(model.regions)))
    if not selected or len(selected)>=len(model.faces):
        raise ValueError('Arrangement: no reduced supported shell.')
    return selected,len(fragments)


def _assemble(model, selected, app, part, margin):
    from freeform_tools_brep_validation import topology_budget
    from freeform_tools_sewing import _solid, _native
    make_compound=getattr(part,'makeCompound',None) or part.Compound
    shell=part.makeShell(selected)
    if shell.isClosed() and shell.isValid():
        shape=part.makeSolid(shell)
        if shape.Volume<0:shape.reverse()
        return shape
    source=make_compound(selected)
    limit=topology_budget(source,model.settings.tolerance)
    # Strictly bounded secondary sewing; no tolerance forcing.
    for m in sorted(set((1e-7,min(limit*.25,max(1e-7,margin))))):
        try:
            candidate=source.copy()
            candidate.sewShape(m)
            return _solid(part,candidate,len(selected),limit)
        except Exception:
            pass
    raise ValueError('Arrangement: shared fragments do not make a closed shell.')


def _validated(model, shape, part, tick):
    from freeform_tools_brep_cad import _validate_shape
    from freeform_tools_brep_protected import validate_final
    from freeform_tools_brep_quality import stats
    from freeform_tools_brep_validation import check_topology
    # Candidate must be a SINGLE native solid. Existing shared strict gates:
    # validity, Euler, BOP, volume and local topology budget.
    if len(shape.Solids)==1:shape=shape.Solids[0]
    _validate_shape(model,shape,shape.Faces,True)
    kinds=Counter(type(f.Surface).__name__ for f in shape.Faces)
    if any(x not in ('Plane','Cylinder','Cone','Sphere','Toroid') for x in kinds):
        raise ValueError('Arrangement: retained face lost its analytic support.')
    tick('Checking bidirectional original mesh deviation')
    a,b=validate_final(model,dict(enumerate(shape.Faces)),part,tick,allow_native_projection=True)
    observed,budget=check_topology(shape,model.settings.tolerance)
    return shape,kinds,stats(a),stats(b),observed,budget


def reconstruct_arrangement(model, checkpoint=None, diagnostic=None, seconds=45.):
    from freeform_tools_brep_cad import Result
    from freeform_tools_brep_auto import StopReconstruction
    from freeform_tools_brep_meridian import recognize
    from freeform_tools_mesh_cad import verified_native
    import FreeCAD as app
    import Part as part
    start=perf_counter()
    tick0=checkpoint or (lambda stage:None)
    def tick(stage):
        tick0(stage)
        if perf_counter()-start>seconds:raise ValueError('Arrangement effort limit reached.')
    failed=Result('failed',None,np.full(len(model.faces),-1,dtype=int),general={'attempts':[]})
    try:
        if model.volume is None or model.closed_atlas is not None:return failed
        # Use the recognizers already present. If a local meridian pass
        # completes the partition, use that evidence; it is not mandatory
        # for cylinders with different axes or for arbitrary planar models.
        source=model
        if len(model.pending) or any(r.surface.kind not in KINDS for r in model.regions):
            if not model.cylinders:return failed
            tick('Completing analytic region evidence')
            source=recognize(model,tick)
        if len(source.pending) or not 2<=len(source.regions)<=MAX_SUPPORTS:
            failed.notes.append('Arrangement: incomplete analytic partition or support budget.')
            return failed
        if any(r.surface.kind not in KINDS or max(float(getattr(r.surface,'residual',0.)),
                float(getattr(r.surface,'facet',0.)))>source.settings.tolerance for r in source.regions):return failed
        extent=float(np.linalg.norm(np.ptp(source.points,axis=0)))
        pad=max(3*source.settings.tolerance,.035*extent)
        tick('Extending recognized analytic supports')
        supports=[_extended(source,r,app,part,pad) for r in source.regions]
        if any(x.isNull() or not x.isValid() for x in supports):
            raise ValueError('Arrangement: invalid extended support.')
        # Low numerical interference tolerance independent of the mesh error;
        # never use the user's geometric tolerance as a Boolean fuzzy value.
        fuzzy=min(1e-6,max(1e-7,extent*2e-8))
        tick('Partitioning all extended supports with shared native edges')
        obj,mapping=supports[0].generalFuse(supports[1:],fuzzy)
        if obj.isNull() or len(obj.Faces)>MAX_FRAGMENTS:
            raise ValueError('Arrangement: empty or excessive native partition.')
        selected,total=_select(source,mapping,app,tick)
        tick('Assembling common native boundaries')
        shape=_assemble(source,selected,app,part,fuzzy)
        if not shape.isClosed() or not shape.isValid():
            raise ValueError('Arrangement: invalid common-boundary solid.')
        tick('Verifying original closed mesh')
        _,note=verified_native(source.points,source.faces,allow_exact=True)
        # Removing redundant division edges is optional: never sacrifice
        # valid topology to a smaller face count. Validate each actual result.
        attempts=[]
        candidates=[]
        try:
            reduced=shape.removeSplitter()
            if len(reduced.Faces)<len(shape.Faces):candidates.append(reduced)
        except Exception:pass
        candidates.append(shape)
        for candidate in candidates:
            tick('Validating selected analytic shell')
            try:
                final,counts,a,b,observed,budget=_validated(source,candidate,part,tick)
                info=dict(strategy='hybrid_arrangement',fallback_validated=True,
                    planar_faces=counts['Plane'],cylindrical_faces=counts['Cylinder'],
                    conical_faces=counts['Cone'],spherical_faces=counts['Sphere'],toroidal_faces=counts['Toroid'],
                    faceted_faces=0,patches=0,poles=0,analytic_regions=len(source.regions),
                    partition_fragments=total,retained_fragments=len(selected),fuzzy_mm=fuzzy,
                    topological_budget_mm=budget,bop_status='passed',surface_types=dict(counts))
                if diagnostic is not None:diagnostic.event('analytic_arrangement_complete',**info)
                return Result('complete',final,source.labels.copy(),coverage=1.,forward=a,reverse=b,
                    volume=float(final.Volume),tolerance=observed,general=info,
                    notes=[note] if note else [],seconds=perf_counter()-start)
            except StopReconstruction:raise
            except Exception as e:attempts.append(str(e))
        raise ValueError('; '.join(attempts))
    except StopReconstruction:raise
    except Exception as e:
        failed.general['attempts'].append(str(e) or type(e).__name__)
        if diagnostic is not None:diagnostic.event('analytic_arrangement_rejected',reason=str(e))
    failed.seconds=perf_counter()-start
    return failed
