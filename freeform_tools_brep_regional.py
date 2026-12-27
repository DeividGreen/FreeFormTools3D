"""Experimental planar/cylindrical regional BRep.

Recognize supports independently of the global solid. Use actual triangle
incidence; each shared trim is built once, then reused by both native faces.
Unresolved pieces remain planar facets. No tolerance escalation or mesh repair.
"""
from collections import defaultdict
from dataclasses import replace
from time import perf_counter
import math
import numpy as np
from freeform_tools_brep_regions import Plane, Region, _topology, _components, _groups
from freeform_tools_brep_limits import _loops, signed_area
from freeform_tools_brep_cylinder import basis

LIMIT=1200
TINY=2e-8
TAU=2*math.pi


def _borders(points,faces,labels):
    directed,i,j,outer,_,_=_topology(points,faces)
    if len(outer):raise ValueError('Regional reconstruction requires a closed source.')
    a,b=i//3,j//3
    mask=labels[a]!=labels[b]
    return np.column_stack((directed[i[mask]],labels[a[mask]],labels[b[mask]]))


def _angle_groups(model,region):
    """Split periodic patches on *existing* mesh generators, not a cut
    through triangles. A contractible angular chart requires no split.
    """
    s=region.surface;p=model.points;f=model.faces[region.indices]
    axis=s.axis;x,y=basis(axis)
    uv=s.radial(p)@np.column_stack((x,y))
    theta=np.mod(np.arctan2(uv[:,1],uv[:,0]),TAU)
    val=theta[f]
    local=val[:,0,None]+(val-val[:,0,None]+math.pi)%TAU-math.pi
    low,high=local.min(1),local.max(1)
    if np.max(high-low)>math.pi/2:raise ValueError('Ambiguous cylindrical angular chart.')
    midpoint=(high+low)*.5
    def admissible(a,eps=5e-7):
        a=a+TAU*np.round((midpoint-a)/TAU)
        return not np.any((low+eps<a)&(a<high-eps))
    angles=np.sort(theta[np.unique(f)])
    gaps=np.diff(np.r_[angles,angles[0]+TAU])
    for k in np.argsort(gaps)[-4:][::-1]:
        a=angles[k]+gaps[k]*.5
        if gaps[k]>1e-6 and admissible(a):
            return [region.indices]
    # Axial source edges supply candidate separators. Prefer distinct,
    # approximately opposed angles, allowing a few floating point ulps.
    edges=np.unique(np.sort(f[:,[0,1,1,2,2,0]].reshape(-1,2),axis=1),axis=0)
    d=(theta[edges[:,1]]-theta[edges[:,0]]+math.pi)%TAU-math.pi
    valid=np.abs(d)<5e-7
    angles=np.unique(np.round(theta[edges[valid,0]],7))
    if len(angles)>96:angles=angles[np.linspace(0,len(angles)-1,96,dtype=int)]
    cuts=[a for a in angles if admissible(a)]
    if not cuts:raise ValueError('Periodic region has no supported generator cut.')
    order=sorted(((abs(((b-a)%TAU)-math.pi),a,b) for a in cuts for b in cuts
                  if math.pi/2<(b-a)%TAU<3*math.pi/2))
    for _,a,b in order[:32]:
        group=(midpoint-a)%TAU < (b-a)%TAU
        if not group.any() or group.all():continue
        return [region.indices[group],region.indices[~group]]
    raise ValueError('Periodic region needs two supported generator cuts.')


def _recognize_extra(model,tick):
    """When a broad smooth band mixed several supports, retry connected
    subsets tangent to axes evidenced by source planar regions.
    """
    from freeform_tools_brep_cylinder import fit_cylinder
    p,f=model.points,model.faces
    t=p[f];n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);area=np.linalg.norm(n,axis=1)*.5
    n/=2*area[:,None]
    directed,i,j,_,_,_=_topology(p,f);a,b=i//3,j//3
    taken=np.zeros(len(f),bool)
    for k in model.cylinders:taken[model.regions[k].indices]=True
    directions=[]
    for r in sorted(model.regions,key=lambda r:-r.area):
        s=r.surface
        if s.kind!='plane' or len(r.indices)<2:continue
        if any(abs(s.normal@v)>1-1e-6 for v in directions):continue
        directions.append(s.normal.copy())
        if len(directions)>=6:break
    extra=[]
    for axis in directions:
        tick('Screening regional cylindrical supports')
        eligible=(np.abs(n@axis)<.002)&~taken
        good=eligible[a]&eligible[b]&(np.einsum('ij,ij->i',n[a],n[b])>math.cos(math.radians(35)))
        labels=_components(len(f),a[good],b[good])
        ids=np.flatnonzero(eligible)
        for group in _groups(labels[ids]):
            ix=ids[group]
            if len(ix)<8 or taken[ix].any():continue
            s=fit_cylinder(p,f,area,n,ix,model.settings,fixed_axis=axis)
            if s is not None and s.facet<=model.settings.tolerance:
                extra.append(Region(ix,float(area[ix].sum()),s));taken[ix]=True
        if len(extra)>=12:break
    return extra[:12]


def partition(model, chosen, tick):
    """Keep the original triangle indices and exact incidence. Prefer
    recognized planes where their fit is tight; keep exact residual islands
    and individual facets where no support is justified.
    """
    p,f=model.points,model.faces
    t=p[f];cross=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);area=np.linalg.norm(cross,axis=1)*.5
    normals=cross/(2*area[:,None])
    labels=np.full(len(f),-1,dtype=int);regions=[];siblings={}
    def add(ids,s):
        k=len(regions);regions.append(Region(np.asarray(ids,dtype=int),float(area[ids].sum()),s));labels[ids]=k
        return k
    for j,r in enumerate(chosen):
        if np.any(labels[r.indices]>=0):raise ValueError('Overlapping cylinder candidates.')
        try:
            groups=_angle_groups(model,r)
        except ValueError:
            groups=[r.indices]
        for ids in groups:
            k=add(ids,r.surface);siblings[k]=j
    # Prefer reliable recognized planes rather than a float32-dependent
    # exact-coplanar test at every STL triangle.
    for r in sorted(model.regions,key=lambda r:-r.area):
        s=r.surface
        if s.kind!='plane' or len(r.indices)<2 or np.any(labels[r.indices]>=0):continue
        if s.residual>min(model.settings.tolerance*.1,1e-4):continue
        add(r.indices,s)
    initial=replace(model,regions=regions,labels=labels)
    return finish_partition(initial,siblings,tick),siblings


def finish_partition(model,siblings,tick,limit=LIMIT,merge_residual=True):
    """Complete an existing protected partition using residual planar faces."""
    p,f=model.points,model.faces
    t=p[f];cross=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);area=np.linalg.norm(cross,axis=1)*.5
    normals=cross/(2*area[:,None])
    labels=model.labels.copy();regions=list(model.regions)
    def add(ids,s):
        k=len(regions);regions.append(Region(np.asarray(ids,dtype=int),float(area[ids].sum()),s));labels[ids]=k
    tick('Grouping residual planar facets')
    # Residual coplanar islands: restrict grouping to as-yet uncovered
    # triangles, rather than materialising every planar strip on the cylinder.
    directed,i,j,_,_,_=_topology(p,f);a,b=i//3,j//3
    good=((labels[a]<0)&(labels[b]<0)&
          (np.linalg.norm(normals[a]-normals[b],axis=1)<=1e-7)&
          (np.max(np.abs(np.einsum('ijk,ik->ij',t[b]-t[a,0,None,:],normals[a])),axis=1)<=1e-9)&
          (np.max(np.abs(np.einsum('ijk,ik->ij',t[a]-t[b,0,None,:],normals[b])),axis=1)<=1e-9))
    components=_components(len(f),a[good],b[good]) if merge_residual else np.arange(len(f))
    remaining=np.flatnonzero(labels<0)
    if len(regions)+len(np.unique(components[remaining]))>limit:
        raise ValueError('Regional residual exceeds %d face budget.'%limit)
    for group in (_groups(components[remaining]) if len(remaining) else ()):
        ids=remaining[group];root=int(ids[np.argmax(area[ids])]);n=normals[root]
        err=float(np.abs((t[ids]-t[root,0])@n).max())
        if err<=1e-9 and np.all(normals[ids]@n>=1-1e-12):
            add(ids,Plane(t[root,0],n,err,0.))
        else:
            for i in ids:add(np.array([i]),Plane(t[i,0],normals[i],0.,0.))
        if len(regions)>limit:raise ValueError('Regional residual exceeds %d face budget.'%limit)
    if np.any(labels<0):raise ValueError('Regional partition incomplete.')
    out=replace(model,regions=regions,labels=labels,borders=_borders(p,f,labels),joints={},closed_atlas=None)
    return out


def _closest_on_constraints(point,planes,cylinder=None):
    """Closest point on exact plane constraints, optionally on a single
    cylindrical support. No approximate sewing of mismatched boundaries.
    """
    if planes:
        normal=np.array([s.normal for s in planes]);rhs=np.array([(s.origin-point)@s.normal for s in planes])
        _,sv,vt=np.linalg.svd(normal,full_matrices=True)
        rank=int(np.count_nonzero(sv>1e-9))
        q=point+np.linalg.pinv(normal,rcond=1e-9)@rhs
        if np.max(np.abs(normal@(q-point)-rhs))>TINY:raise ValueError('Incompatible regional plane junction.')
        null=vt[rank:].T
    else:
        normal=np.empty((0,3));rhs=np.empty(0);q=point.copy();rank=0;null=np.eye(3)
    if cylinder is not None:
        c=cylinder;axis=c.axis;r=c.radius
        rad=c.radial(q);rr=np.linalg.norm(rad)
        if abs(rr-r)<=1e-10:pass
        elif rank==0:
            if rr<1e-12:raise ValueError('Point on rotation axis.')
            q+=rad*(r/rr-1.)
        elif rank==1:
            n=normal[0];dot=float(n@axis)
            if abs(dot)>1e-5:
                rad0=c.radial(point);nr=np.linalg.norm(rad0)
                if nr<1e-12:raise ValueError('Point on rotation axis.')
                radial=rad0*(r/nr)
                q=c.origin+radial+axis*((planes[0].origin-c.origin-radial)@n/dot)
            else:
                # A plane parallel to the axis intersects along generators.
                if abs(dot)>1e-9:raise ValueError('Near-tangent regional plane.')
                offset=(planes[0].origin-c.origin)@n
                if abs(offset)>r+TINY:raise ValueError('Plane misses cylinder.')
                tangent=np.cross(axis,n);tangent/=np.linalg.norm(tangent)
                radial=offset*n+math.copysign(math.sqrt(max(0.,r*r-offset*offset)),c.radial(point)@tangent)*tangent
                q=c.origin+radial+axis*((point-c.origin)@axis)
        elif rank==2:
            d=null[:,0];v=d-axis*(d@axis)
            aa=float(v@v);bb=2*float(rad@v);cc=float(rad@rad-r*r)
            if aa<1e-16:
                if abs(rr-r)>TINY:raise ValueError('Plane junction misses cylinder.')
            else:
                det=bb*bb-4*aa*cc
                if det<-1e-12:raise ValueError('Plane junction misses cylinder.')
                roots=[(-bb+sign*math.sqrt(max(0.,det)))/(2*aa) for sign in (-1,1)]
                q=min((q+t*d for t in roots),key=lambda x:np.linalg.norm(x-point))
        if abs(np.linalg.norm(c.radial(q))-r)>TINY:raise ValueError('Regional corner misses cylinder.')
    if len(normal) and np.max(np.abs(normal@(q-point)-rhs))>TINY:raise ValueError('Regional corner misses plane.')
    if not np.isfinite(q).all():raise ValueError('Invalid regional corner.')
    return q


def _chain_map(model):
    """Each maximal shared chain gets a canonical ID (including cyclic runs).
    Use source junctions so both incident regions have identical endpoints.
    """
    by=defaultdict(dict);owners=defaultdict(set)
    for a,b,i,j in model.borders.tolist():
        by[i][a,b]=j;by[j][b,a]=i
        owners[a].update((i,j));owners[b].update((i,j))
    regions={};shared={}
    for k,edges in by.items():
        loops=[]
        for loop in _loops(list(edges)):
            keys=[edges[a,b] for a,b in zip(loop,loop[1:]+loop[:1])]
            cuts=[i for i in range(len(loop)) if keys[i-1]!=keys[i] or len(owners[loop[i]])>2]
            if len(cuts)<2:
                # Deterministic two anchors for a closed ring. Native circle
                # arcs then have unambiguous endpoints and can be shared.
                a=cuts[0] if cuts else loop.index(min(loop));p=model.points[loop]
                d=np.linalg.norm(p-p[a],axis=1);far=float(d.max())
                b=min(np.flatnonzero(d>=far-1e-10),key=lambda j:loop[j]);cuts=sorted((a,int(b)))
            entries=[]
            for a,b in zip(cuts,cuts[1:]+[cuts[0]+len(loop)]):
                chain=tuple((loop+loop)[a:b+1]);other=keys[a]
                key=min(chain,chain[::-1])
                entries.append((key,chain==key))
                if key not in shared:shared[key]=(k,other)
                elif set(shared[key])!={k,other}:raise ValueError('Ambiguous shared chain.')
            loops.append(entries)
        regions[k]=loops
    # Every boundary edge must appear once on each region.
    used=defaultdict(list)
    for k,loops in regions.items():
        for loop in loops:
            for key,forward in loop:used[key].append((k,forward))
    if any(len(v)!=2 or v[0][1]==v[1][1] for v in used.values()):raise ValueError('Inconsistent regional chain incidence.')
    return regions,shared,owners


def _native_cylinder(part,app,s):
    c=part.Cylinder();c.Center=app.Vector(*s.origin.tolist());c.Axis=app.Vector(*s.axis.tolist());c.Radius=float(s.radius)
    return c


def _curved_edge(app,part,s,support,plane,points,tol):
    vec=lambda q:app.Vector(*q.tolist())
    p=points
    radial=s.radial(p)
    x,y=basis(s.axis);theta=np.unwrap(np.arctan2(radial@y,radial@x))
    span=float(theta[-1]-theta[0])
    if np.ptp(theta)*s.radius<1e-7:
        d=p[-1]-p[0];length=np.linalg.norm(d)
        if length<1e-9 or np.max(np.linalg.norm(np.cross(p-p[0],d/length),axis=1))>TINY:
            raise ValueError('Invalid regional generator.')
        return part.makeLine(vec(p[0]),vec(p[-1]))
    if plane is None or abs(plane.normal@s.axis)<1e-7:
        raise ValueError('Non-axial chain lacks a transverse planar support.')
    curves=support.intersect(part.Plane(vec(plane.origin),vec(plane.normal)))
    curve=next((x for x in curves if hasattr(x,'Circle') or hasattr(x,'Ellipse')),None)
    if curve is None:raise ValueError('Cannot intersect cylinder and regional plane.')
    geom=curve.Circle if hasattr(curve,'Circle') else curve.Ellipse
    angles=np.unwrap(np.asarray([geom.parameter(vec(q)) for q in p]))
    if abs(angles[-1]-angles[0])<1e-8 or np.sum(abs(np.diff(angles)))>abs(angles[-1]-angles[0])+1e-6:
        raise ValueError('Regional trim backtracks.')
    lo,hi=sorted((float(angles[0]),float(angles[-1])))
    edge=geom.toShape(lo,hi)
    if angles[-1]<angles[0]:edge.reverse()
    if not edge.isValid():raise ValueError('Invalid regional intersection edge.')
    # Check every original chain point on the *trimmed* conic, not just
    # on the infinite support; additional midpoint samples follow below.
    for q in p:
        if part.Vertex(vec(q)).distToShape(edge)[0]>max(TINY,1e-7):
            raise ValueError('Regional edge misses a shared boundary vertex.')
    return edge


def _wire_from_edges(part,edges):
    wire=part.Wire(edges)
    if not wire.isClosed() or not wire.isValid():raise ValueError('Regional wire does not close.')
    return wire


def _directed_edges(pool,row):
    edges=[]
    for key,forward in row:
        seq=[e.copy() for e in pool[key]]
        if not forward:
            seq.reverse()
            for e in seq:e.reverse()
        edges.extend(seq)
    return edges


def _ordered_pieces(app,parts,key,xyz):
    """Sort native seam-split edges by endpoint connectivity. Preserve the
    canonical shared source direction rather than relying on OCCT list order.
    """
    p=app.Vector(*xyz[key[0]].tolist());end=app.Vector(*xyz[key[-1]].tolist())
    remaining=list(parts);out=[]
    while remaining:
        options=[]
        for i,e in enumerate(remaining):
            a=e.valueAt(e.FirstParameter);b=e.valueAt(e.LastParameter)
            options.append(((a-p).Length,i,False,b));options.append(((b-p).Length,i,True,a))
        distance,i,reverse,nxt=min(options,key=lambda v:v[0])
        if distance>1e-7:raise ValueError('Native split does not match regional trim endpoints.')
        e=remaining.pop(i).copy()
        if reverse!=(e.Orientation=='Reversed'):e.reverse()
        out.append(e);p=nxt
    if (p-end).Length>1e-7:raise ValueError('Native regional edge chain did not reach its endpoint.')
    return out


def _trim_cylinder(app,part,model,k,support,entries,pool,xyz):
    """Native projection attaches OCCT pcurves. Use bounded surface splitting
    for periodic winding boundaries or holes; otherwise an ordinary wire
    trim. Native seam-split edges become the shared edges of neighboring
    planes, so no artificial sewing gap is introduced.
    """
    c=model.regions[k].surface
    verts=np.unique(model.faces[model.regions[k].indices]);points=xyz[verts]
    z=(points-c.origin)@c.axis
    margin=max(c.radius,float(np.ptp(z)),1.)
    # Rotate the support seam into the largest angular gap (if any).
    x,y=basis(c.axis);d=c.radial(points)
    theta=np.sort(np.mod(np.arctan2(d@y,d@x),TAU));gap=np.diff(np.r_[theta,theta[0]+TAU]);i=int(np.argmax(gap))
    cut=theta[i]+gap[i]*.5
    x0=np.asarray(tuple(support.value(0.,0.)))-c.origin
    angle=cut-math.atan2(x0@y,x0@x)
    base=support.toShape(float(angle),float(angle+TAU),float(z.min()-margin),float(z.max()+margin))
    projected=[]
    for row in entries:
        wire=_wire_from_edges(part,_directed_edges(pool,row))
        # Axial and transverse trims have exact straight pcurves on the
        # cylindrical support. Avoid approximate projection tolerances.
        es=[]
        exact=True
        for e in _directed_edges(pool,row):
            a=e.FirstParameter;b=e.LastParameter
            if e.Orientation=='Reversed':a,b=b,a
            pts=[e.valueAt(a+(b-a)*t) for t in (0.,.25,.5,.75,1.)]
            uv=np.array([support.parameter(p) for p in pts])
            uv[:,0]=np.unwrap(uv[:,0])
            if np.ptp(uv[:,0])*c.radius<1e-7:
                uv[:,0]=uv[0,0]
            elif np.ptp(uv[:,1])<1e-7:
                uv[:,1]=uv[0,1]
            else:
                exact=False;break
            v=app.Base.Vector2d
            es.append(part.Geom2d.Line2dSegment(v(*uv[0]),v(*uv[-1])).toShape(support))
        if exact:
            projected.append(_wire_from_edges(part,es))
        else:
            p=base.project([wire])
            if not p.Edges:raise ValueError('Native projection returned no regional pcurves.')
            projected.append(_wire_from_edges(part,p.Edges))
    # Exact surface points matched to spatially spread source witnesses
    # (triangle centers, not ambiguous points on the trim boundary).
    ids=model.regions[k].indices
    t=model.points[model.faces[ids[np.linspace(0,len(ids)-1,min(48,len(ids)),dtype=int)]]].mean(axis=1)
    rad=c.radial(t);r=np.linalg.norm(rad,axis=1)
    if np.min(r)<1e-12:raise ValueError('Invalid cylindrical source witness.')
    t=t+rad*(c.radius/r-1.)[:,None]
    witness=[app.Vector(*q.tolist()) for q in t]
    def eligible(f):
        return (type(f.Surface).__name__=='Cylinder' and f.isValid() and np.isfinite(f.Area) and f.Area>0
                and all(f.isInside(q,1e-7,True) for q in witness))
    face=None
    if len(projected)==1:
        try:
            candidate=part.Face(support,projected[0])
            if eligible(candidate):face=candidate
        except Exception:pass
    if face is None:
        candidates=[]
        for rev in (False,True):
            ws=[w.copy() for w in projected]
            if rev:
                for w in ws:w.reverse()
            try:
                pair=part.makeSplitShape(base,[(w,base) for w in ws])
                for group in pair:
                    for shape in group:
                        for f in shape.Faces:
                            if eligible(f) and not any(g.isSame(f) or
                                   (abs(g.Area-f.Area)<1e-8 and (g.CenterOfMass-f.CenterOfMass).Length<1e-8)
                                   for g in candidates):
                                candidates.append(f)
            except Exception:continue
            if candidates:break
        if len(candidates)!=1:raise ValueError('Native cylindrical split did not identify one regional face.')
        face=candidates[0]
    # Match the actual curved trim, including native seam subdivisions,
    # to the original shared boundary chains. Reject any unexpected edge.
    keys=[key for row in entries for key,_ in row]
    mapping={key:[] for key in keys}
    old={key:pool[key][0] for key in keys}
    for e in face.Edges:
        if e.isSeam(face):continue
        samples=[e.valueAt(e.FirstParameter+(e.LastParameter-e.FirstParameter)*a) for a in (0.,.25,.5,.75,1.)]
        ids=[]
        for key in keys:
            if all(part.Vertex(q).distToShape(old[key])[0]<1e-7 for q in samples):ids.append(key)
        if len(ids)!=1:raise ValueError('Native cylinder generated an unmatched regional boundary.')
        mapping[ids[0]].append(e)
    for key,parts in mapping.items():
        if not parts:raise ValueError('Native cylinder lost a regional trim.')
        total=sum(e.Length for e in parts)
        if abs(total-old[key].Length)>max(1e-7,1e-8*total):raise ValueError('Regional native trim length changed.')
        pool[key]=_ordered_pieces(app,parts,key,xyz)
    u0,u1,v0,v1=face.ParameterRange;u,v=(u0+u1)/2,(v0+v1)/2
    d=c.radial(np.array(tuple(face.valueAt(u,v))))
    if (np.array(tuple(face.normalAt(u,v)))@d<0)!=c.inward:face.reverse()
    return face


def build(model,siblings,tick,diagnostic=None,source_model=None,protected_meta=None):
    import FreeCAD as App
    import Part
    from freeform_tools_brep_cad import Result,_assemble
    from freeform_tools_brep_mixed import _match
    from freeform_tools_brep_quality import sample_analytic,sample_region,stats
    tol=model.settings.tolerance
    loops,shared,owners=_chain_map(model)
    if len(loops)!=len(model.regions):raise ValueError('Region without boundary.')
    xyz=model.points.copy()
    # Long planar islands are fixed supports; residual triangles can move
    # their own vertices by a bounded amount and are refitted afterwards.
    fixed={k:r.surface for k,r in enumerate(model.regions) if k not in siblings and len(r.indices)>1}
    supports={k:_native_cylinder(Part,App,model.regions[k].surface) for k in siblings}
    for v,ids in owners.items():
        cs=[k for k in ids if k in siblings]
        if len({siblings[k] for k in cs})>1:raise ValueError('Independent cylinder intersections not yet supported.')
        c=model.regions[cs[0]].surface if cs else None
        xyz[v]=_closest_on_constraints(xyz[v],[fixed[k] for k in sorted(ids) if k in fixed],c)
    move=float(np.linalg.norm(xyz-model.points,axis=1).max())
    if not np.isfinite(move) or move>tol*.5+TINY:raise ValueError('Regional vertex displacement exceeds fitting budget.')
    regions=list(model.regions)
    for k,r in enumerate(regions):
        if k in siblings or k in fixed:continue
        t=xyz[model.faces[r.indices[0]]];n=np.cross(t[1]-t[0],t[2]-t[0]);mag=np.linalg.norm(n)
        if mag<1e-12 or n@r.surface.normal<=0:raise ValueError('Residual triangle flipped or collapsed.')
        regions[k]=replace(r,surface=Plane(t[0],n/mag,0.,0.))
    model=replace(model,regions=regions)
    tick('Constructing common regional trim curves')
    pool={};vec=lambda p:App.Vector(*p.tolist())
    curved=set()
    for i,(key,(a,b)) in enumerate(shared.items()):
        if i%64==0:tick('Constructing common regional trim curves')
        cs=[k for k in (a,b) if k in siblings]
        if cs:
            k=cs[0];other=b if a==k else a
            plane=None if other in siblings else model.regions[other].surface
            edge=_curved_edge(App,Part,model.regions[k].surface,supports[k],plane,xyz[list(key)],tol)
            pool[key]=[edge];curved.update((a,b))
        else:
            pool[key]=[Part.makeLine(vec(xyz[v]),vec(xyz[w])) for v,w in zip(key,key[1:])]
    native={}
    for k in siblings:
        tick('Trimming regional cylindrical supports')
        native[k]=_trim_cylinder(App,Part,model,k,supports[k],loops[k],pool,xyz)
    for k,entries in loops.items():
        if k in siblings:continue
        if k%16==0:tick('Building regional CAD faces')
        wires=[_wire_from_edges(Part,_directed_edges(pool,row)) for row in entries]
        r=model.regions[k]
        areas=[]
        for row in entries:
            ids=[v for key,fw in row for v in (key if fw else key[::-1])[:-1]]
            areas.append(signed_area(xyz[ids],r.surface.normal))
        oi=int(np.argmax(areas))
        if sum(a>0 for a in areas)!=1:raise ValueError('Invalid regional planar outer wire.')
        ws=[wires[oi]]+[w for i,w in enumerate(wires) if i!=oi]
        face=Part.Face(ws[0]) if len(ws)==1 else Part.makeFace(ws,'Part::FaceMakerBullseye')
        if type(face.Surface).__name__!='Plane' or len(face.Wires)!=len(ws):raise ValueError('Native planar trim failed.')
        if np.array(tuple(face.normalAt(0,0)))@r.surface.normal<0:face.reverse()
        if not face.isValid() or not np.isfinite(face.Area) or face.Area<=0:raise ValueError('Invalid regional face %d (%s; wires %d; area %.6g; range %s).'%(k,r.surface.kind,len(face.Wires),face.Area,face.ParameterRange))
        native[k]=face
    tick('Sewing regional hybrid and checking BOP')
    shape=_assemble(App,Part,model,list(native.values()),True)
    matched=_match(model,native,shape)
    forward=[];reverse=[]
    for k,face in matched.items():
        # Residual faces in the protected path are measured in the final
        # actual CAD, against the original source below. Keep separate
        # native measurements of every original protected support.
        if source_model is not None and k>=protected_meta['protected_regions']:continue
        tick('Checking regional bidirectional distances')
        measure=sample_analytic if k in curved else sample_region
        a,b=measure(model,model.regions[k],face,Part)
        if max(stats(a).maximum,stats(b).maximum)>tol:raise ValueError('Regional face %d exceeds geometric tolerance.'%k)
        forward.extend(a);reverse.extend(b)
    if source_model is not None:
        from freeform_tools_brep_protected import validate_final
        a,b=validate_final(source_model,matched,Part,tick)
        forward.extend(a);reverse.extend(b)
    reference=model if source_model is None else source_model
    if len(shape.Faces)>=len(reference.faces):raise ValueError('Regional hybrid does not reduce face count.')
    merged=sum(k not in siblings and len(r.indices)>1 for k,r in enumerate(model.regions))
    general=dict(strategy='hybrid_regional',fallback_validated=True,planar_faces=merged,
                 faceted_faces=len(regions)-len(siblings)-merged,cylindrical_faces=len(siblings),
                 cylindrical_supports=len(set(siblings.values())),regional_boundary_move_mm=move,patches=0,poles=0)
    if protected_meta is not None:
        general.update(protected_meta)
        general['strategy']=protected_meta.get('strategy','hybrid_protected')
    if diagnostic is not None:diagnostic.event('regional_complete',**general)
    labels=model.labels.copy() if source_model is None else np.zeros(len(reference.faces),dtype=int)
    return Result('complete',shape,labels,coverage=1.,forward=stats(forward),reverse=stats(reverse),
                  volume=float(shape.Volume),tolerance=float(shape.getTolerance(1)),move=move,general=general)


def reconstruct_regional(model,checkpoint=None,diagnostic=None,seconds=28.):
    from freeform_tools_brep_cad import Result
    from freeform_tools_brep_auto import StopReconstruction
    from freeform_tools_mesh_cad import verified_native
    tick0=checkpoint or (lambda stage:None);start=perf_counter();attempts=[]
    def tick(stage):
        tick0(stage)
        if perf_counter()-start>seconds:raise ValueError('Regional experimental effort limit reached.')
    result=Result('failed',None,np.full(len(model.faces),-1,dtype=int),general={'attempts':attempts})
    def fail(e):
        attempts.append(str(e) or type(e).__name__)
        if diagnostic is not None:diagnostic.event('regional_rejected',reason=attempts[-1])
    try:
        if model.volume is None:return result
        candidates=[model.regions[k] for k in model.cylinders]
        candidates+=_recognize_extra(model,tick)
        candidates=sorted(candidates,key=lambda r:-r.area)[:8]
        if not candidates:raise ValueError('No verified regional cylindrical support.')
        tick('Validating source for regional reconstruction')
        _,note=verified_native(model.points,model.faces,allow_exact=True)
        batches=[candidates]+[[r] for r in candidates[:4]] if len(candidates)>1 else [candidates]
        for chosen in batches:
            tick('Preparing regional hybrid')
            try:
                m,siblings=partition(model,chosen,tick)
                if diagnostic is not None:diagnostic.event('regional_candidate',supports=len(chosen),charts=len(siblings),regions=len(m.regions))
                r=build(m,siblings,tick,diagnostic)
                r.notes.extend(attempts+([note] if note else []));r.seconds=perf_counter()-start
                return r
            except StopReconstruction:raise
            except Exception as e:fail(e)
    except StopReconstruction:raise
    except Exception as e:fail(e)
    result.issues[-1]='No regional cylindrical hybrid passed all validation gates.'
    result.seconds=perf_counter()-start
    return result
