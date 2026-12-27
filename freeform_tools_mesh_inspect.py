"""Independent mesh diagnostics and conservative repair proposals (NumPy only).
No document changes; all indices refer to the supplied mesh. No global remesh.
"""
from dataclasses import dataclass
import numpy as np
from freeform_tools_mesh_ffd import edge_data

def arrays(points, faces):
    """Read-only repair arrays: independent of the FFD refinement budget."""
    p=np.asarray(points,dtype=np.float64); f=np.asarray(faces,dtype=np.int64)
    if p.ndim!=2 or p.shape[1:]!=(3,) or not len(p) or not np.isfinite(p).all():
        raise ValueError("Malla sin coordenadas válidas.")
    if f.ndim!=2 or f.shape[1:]!=(3,) or not len(f) or f.min()<0 or f.max()>=len(p):
        raise ValueError("Malla sin triángulos válidos.")
    return p,f
from freeform_tools_brep_regions import _components, _groups


@dataclass
class Inspection:
    points: np.ndarray
    faces: np.ndarray
    defects: dict  # category -> (kind, indices/edges)
    components: int
    boundary_groups: int
    euler: int
    area: float
    signed_volume: float
    intersection_status: str = 'not_checked'
    intersection_note: str = ''
    native_note: str = ''
    component_note: str = ''

    @property
    def clean_topology(self):
        return self.components == 1 and not any(len(v) for k, (_, v) in self.defects.items()
            if k not in ('intersections', 'suspected_intersections')) and self.signed_volume > 0

    @property
    def counts(self):
        return {k: len(v) for k, (_, v) in self.defects.items()}


def weld_tolerance(p):
    # Round-off scale, independent of the reconstruction tolerance; never a
    # percentage of an edge or permission to bridge real gaps.
    return min(1e-8, max(1e-10, float(np.linalg.norm(np.ptp(p, axis=0)))*1e-12))


def near_pairs(p, vertices, eps):
    """Only unambiguous pairs of boundary vertices. No transitive chains."""
    ids = np.unique(vertices)
    if len(ids) < 2: return np.empty((0,2),dtype=int)
    # Spatial hash in 3D avoids a quadratic search along planar boundaries.
    from itertools import product
    from math import floor
    origin=p[ids].min(axis=0); bins={}; cells={}
    for a in ids:
        key=tuple(floor(float(v)/eps) for v in (p[a]-origin))
        cells[int(a)]=key;bins.setdefault(key,[]).append(int(a))
    pairs=[]; ambiguous=set(); offsets=list(product((-1,0,1),repeat=3))
    for a in ids:
        a=int(a);key=cells[a]
        for off in offsets:
            bucket=bins.get(tuple(k+d for k,d in zip(key,off)),())
            if len(bucket)>64:
                ambiguous.add(a);continue
            for b in bucket:
                if b>a and np.linalg.norm(p[b]-p[a])<=eps:
                    pairs.append((a,b))
    if not pairs:return np.empty((0,2),dtype=int)
    pairs=np.asarray(pairs,dtype=int); count=np.bincount(pairs.ravel(),minlength=len(p))
    ok=(count[pairs]==1).all(axis=1)
    if ambiguous:ok &= ~np.isin(pairs,list(ambiguous)).any(axis=1)
    return np.sort(pairs[ok],axis=1)


def near_groups(p, vertices, eps):
    """Disjoint small cliques at round-off scale; never weld a transitive chain.

    Dense bins and groups with a diameter larger than eps are deferred. Only
    boundary vertices are eligible at the call site.
    """
    from itertools import product
    from math import floor
    ids=np.unique(vertices); ids=ids.astype(int)
    if len(ids)<2:return []
    origin=p[ids].min(axis=0);bins={};cells={}
    for a in ids:
        key=tuple(floor(float(v)/eps) for v in p[a]-origin)
        cells[int(a)]=key;bins.setdefault(key,[]).append(int(a))
    links={int(a):set() for a in ids};blocked=set();offsets=list(product((-1,0,1),repeat=3))
    for a in ids:
        a=int(a);key=cells[a]
        for off in offsets:
            bucket=bins.get(tuple(k+d for k,d in zip(key,off)),())
            if len(bucket)>64:
                blocked.add(a);blocked.update(bucket);continue
            for b in bucket:
                if b>a and np.linalg.norm(p[b]-p[a])<=eps:
                    links[a].add(b);links[b].add(a)
    seen=set();groups=[]
    for a in ids:
        a=int(a)
        if a in seen:continue
        stack=[a];seen.add(a);group=[]
        while stack:
            b=stack.pop();group.append(b)
            for c in links[b]-seen:seen.add(c);stack.append(c)
        if 2<=len(group)<=16 and not blocked.intersection(group) and all(len(links[b])==len(group)-1 for b in group):
            groups.append(np.asarray(sorted(group),dtype=int))
    return groups


def group_links(groups):
    return np.asarray([(int(g[0]),int(x)) for g in groups for x in g[1:]],dtype=int).reshape(-1,2)


def _incidence(f):
    d,e,idx,c=edge_data(f)
    order=np.argsort(idx.ravel(),kind='stable'); end=np.cumsum(c); first=order[end-c]
    double=c==2; i=first[double]; j=order[end[double]-1]
    return d,e,idx,c,order,first,i,j


def degenerate_mask(tri):
    longest2=np.max(np.sum((tri-np.roll(tri,1,axis=1))**2,axis=2),axis=1)
    cross=np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)
    return cross<=np.finfo(float).eps*longest2


def inspect(points,faces):
    p,f=arrays(points,faces); d,e,idx,c,order,first,i,j=_incidence(f)
    tri=p[f]; area=np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)*.5
    deg=np.flatnonzero(degenerate_mask(tri))
    _,inv,counts=np.unique(np.sort(f,axis=1),axis=0,return_inverse=True,return_counts=True)
    dup=np.flatnonzero(counts[inv]>1)
    _,vi,vc=np.unique(p,axis=0,return_inverse=True,return_counts=True)
    duplicate_vertices=np.flatnonzero(vc[vi]>1)
    used=np.unique(f); unused=np.setdiff1d(np.arange(len(p)),used)
    boundary=e[c==1]; nonmanifold=e[c>2]; inconsistent=e[np.flatnonzero(c==2)[d[i,0]==d[j,0]]]
    # Face components through ALL shared edges, including non-manifold ones.
    face_labels=_components(len(f),order//3,np.repeat(first//3,c))
    components=len(np.unique(face_labels))
    # Link the two corners that represent each endpoint of an ordinary shared edge.
    ni=i-i%3+(i+1)%3; nj=j-j%3+(j+1)%3
    reverse=d[i,0]==d[j,1]
    fans=_components(f.size,np.r_[i,ni],np.r_[np.where(reverse,nj,j),np.where(reverse,j,nj)])
    root=np.unique(fans,return_index=True)[1]
    fan_count=np.bincount(f.ravel()[root],minlength=len(p))
    fan_vertices=np.flatnonzero(fan_count>1)
    # With nonmanifold edges the ordinary-edge fan check can overcount: report separately.
    if len(nonmanifold):fan_vertices=np.setdiff1d(fan_vertices,np.unique(nonmanifold))
    b_labels=_components(len(p),boundary[:,0],boundary[:,1]) if len(boundary) else np.arange(len(p))
    b_groups=len(np.unique(b_labels[boundary.ravel()])) if len(boundary) else 0
    near=group_links(near_groups(p,boundary.ravel(),weld_tolerance(p)))
    q=tri-p.mean(axis=0); volume=float(np.einsum('ij,ij->i',q[:,0],np.cross(q[:,1],q[:,2])).sum()/6)
    defects={'open_edges':('edge',boundary),'nonmanifold_edges':('edge',nonmanifold),
             'orientation_edges':('edge',inconsistent),'duplicate_faces':('face',dup),
             'degenerate_faces':('face',deg),'duplicate_vertices':('point',duplicate_vertices),
             'unused_vertices':('point',unused),'vertex_fans':('point',fan_vertices),
             'near_boundary_pairs':('edge',near),
             'inverted_shell':('face',np.arange(len(f)) if not len(boundary) and not len(nonmanifold) and not len(inconsistent) and components==1 and volume<0 else np.empty(0,dtype=int)),
             'intersections':('face',np.empty(0,dtype=int)),
             'suspected_intersections':('face',np.empty(0,dtype=int))}
    return Inspection(p,f,defects,components,b_groups,len(used)-len(e)+len(f),float(area.sum()),volume)


def orient_single(p,f):
    """Propagate winding over a closed, edge-manifold shell; reject contradictions."""
    d,e,idx,c,order,first,i,j=_incidence(f)
    if np.any(c!=2):raise ValueError('Repair would leave open or non-manifold edges.')
    neighbours=[[] for _ in f]; flips=np.full(len(f),-1,dtype=np.int8)
    for a,b,rev in zip(i//3,j//3,d[i,0]==d[j,0]):
        neighbours[a].append((b,int(rev)));neighbours[b].append((a,int(rev)))
    flips[0]=0; stack=[0]
    while stack:
        a=stack.pop()
        for b,rev in neighbours[a]:
            want=int(flips[a])^rev
            if flips[b]<0:flips[b]=want;stack.append(b)
            elif flips[b]!=want:raise ValueError('Non-orientable shell.')
    if np.any(flips<0):raise ValueError('Multiple shells: automatic repair deferred.')
    out=f.copy(); mask=flips==1;out[mask]=out[mask][:,[0,2,1]]
    q=p[out]-p.mean(axis=0); vol=np.einsum('ij,ij->i',q[:,0],np.cross(q[:,1],q[:,2])).sum()/6
    if vol<0:out=out[:,[0,2,1]];mask=~mask
    return out,int(mask.sum())


def repair_proposal(points,faces,fill_holes=False):
    """Return a candidate and change report. Must still pass native validation.
    Only exact duplicates, round-off boundary pairs, exactly zero-area faces,
    identical triangles and winding. Optional bounded planar hole fill. Never delete components.
    """
    p,f=arrays(points,faces); before=inspect(p,f)
    q,inv=np.unique(p,axis=0,return_inverse=True); inv=inv.ravel();g=inv[f]
    unique_count=len(q); interim=inspect(q,g)
    groups=near_groups(q,interim.defects['open_edges'][1].ravel(),weld_tolerance(q))
    pairs=group_links(groups)
    mapping=np.arange(len(q)); displacement=0.
    touched=np.zeros(len(q),dtype=bool)
    if len(pairs):
        displacement=float(np.linalg.norm(q[pairs[:,0]]-q[pairs[:,1]],axis=1).max())
        touched[pairs.ravel()]=True
        mapping[pairs[:,1]]=pairs[:,0];g=mapping[g]
    tri=q[g]; area=np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)
    keep=~degenerate_mask(tri); zero=int((~keep).sum()); g=g[keep]
    if not len(g):raise ValueError('No non-degenerate triangles remain.')
    _,first=np.unique(np.sort(g,axis=1),axis=0,return_index=True)
    duplicates=len(g)-len(first);g=g[np.sort(first)]
    affected=np.flatnonzero(touched[g].any(axis=1))
    used, remap=np.unique(g,return_inverse=True);g=remap.reshape(g.shape);q=q[used]
    added=0
    if fill_holes:
        from freeform_tools_mesh_repair import fill_small_planar_holes
        g,added=fill_small_planar_holes(q,g)
        if added:affected=np.unique(np.r_[affected,np.arange(len(g)-added,len(g))])
    g,flipped=orient_single(q,g);after=inspect(q,g)
    if not after.clean_topology:raise ValueError('Conservative repair did not produce a closed, oriented, connected manifold.')
    # The only changed positions are the paired boundary vertices. Duplicate
    # faces/zero area have no unique surface area. Require same surface area
    # to round-off; reject potential geometric damage.
    scale=max(1.,before.area)
    if abs(after.area-before.area)>max(scale*1e-9,1e-10) and not duplicates and not added:
        raise ValueError('Surface area changed unexpectedly.')
    if len(affected):
        from freeform_tools_mesh_exact import audit_facets
        audit=audit_facets(q,g,affected,max_pairs=100000,max_seconds=12.,max_hits=8)
        if audit['status']!='clear':raise ValueError('Local exact audit did not confirm the welded region: '+str(audit))
    report={'exact_vertices_merged':len(p)-unique_count,'near_pairs_welded':len(pairs),
            'zero_area_faces_removed':zero,'duplicate_faces_removed':duplicates,
            'faces_reoriented':flipped,'unused_vertices_removed':unique_count-len(pairs)-len(q),
            'max_vertex_displacement_mm':displacement,'near_groups_welded':len(groups),'hole_faces_added':added}
    return q,g,report
