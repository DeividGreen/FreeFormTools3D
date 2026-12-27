"""Bounded coplanar retriangulation, seeded exclusively by mesh defects.

No new vertices, coordinate projection or movement. The retained mesh's
boundary determines the replacement; exact auditing and native validation
remain mandatory. Optional Shapely CDT; NumPy ear clipping for a single loop.
"""
import numpy as np
from freeform_tools_mesh_exact import audit_facets
from freeform_tools_mesh_inspect import inspect, orient_single, weld_tolerance


def _plane_seeds(report):
    p,f=report.points,report.faces
    b=report.defects['open_edges'][1]
    confirmed=report.defects['intersections'][1]
    ids=np.unique(np.r_[confirmed,report.defects['suspected_intersections'][1]])
    if len(b):
        xyz=p[np.unique(b)]; x=xyz-xyz.mean(0)
        if len(x)>=3:
            _,s,v=np.linalg.svd(x,full_matrices=False)
            if s[1]>weld_tolerance(p):yield xyz.mean(0),v[-1]
        # Also seed axis planes from the boundary, even when there are several loops.
        for k in range(3):
            if np.ptp(xyz[:,k])<=weld_tolerance(p):yield xyz[0],np.eye(3)[k]
        ids=np.unique(np.r_[ids,np.flatnonzero(np.isin(f,np.unique(b)).sum(axis=1)>=2)])
    if not len(ids):return
    tri=p[f[ids]]; n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]); a=np.linalg.norm(n,axis=1)
    # Largest triangles give numerically better plane estimates. Limit distinct planes.
    for i in np.lexsort((-a,~np.isin(ids,confirmed)))[:512]:
        if a[i]>1e-14:yield tri[i,0],n[i]/a[i]


def _region(report,origin,normal,eps):
    p,f=report.points,report.faces
    # Drop only faces with ALL vertices on this support plane.
    on=np.abs((p-origin)@normal)<=eps
    ids=np.flatnonzero(on[f].all(1))
    if not len(ids):raise ValueError('No coplanar source faces on candidate support.')
    # A vertex-connected island must meet a reported defect. Unrelated coplanar
    # islands are not removed, even if they share the same infinite plane.
    from freeform_tools_brep_regions import _components
    a=f[ids]; labels=_components(len(p),a[:,[0,1,2]].ravel(),a[:,[1,2,0]].ravel())
    seed=np.unique(np.r_[report.defects['open_edges'][1].ravel(),f[report.defects['intersections'][1]].ravel(),f[report.defects['suspected_intersections'][1]].ravel()])
    seed=seed[on[seed]]; wanted=np.unique(labels[seed]); selected=ids[np.isin(labels[a[:,0]],wanted)]
    if not len(selected):raise ValueError('Coplanar island does not touch a reported defect.')
    if len(selected)>min(10000,max(32,int(.05*len(f)))):raise ValueError('Planar island exceeds bounded facet budget.')
    return selected


def _ear_clip_fast(uv,ids):
    """Single simple ring. Collinear boundary vertices are never discarded."""
    uv=np.asarray(uv,float); ids=np.asarray(ids,int);left=np.arange(len(ids)); out=[]
    def cross(a,b,c):
        u=b-a;v=c-a;return u[...,0]*v[...,1]-u[...,1]*v[...,0]
    area=np.sum(uv[:,0]*np.roll(uv[:,1],-1)-uv[:,1]*np.roll(uv[:,0],-1)); sign=np.sign(area)
    if not sign:raise ValueError('Zero projected ring area.')
    eps=max(1e-30,np.ptp(uv,axis=0).max()**2*1e-15)
    while len(left)>3:
        x=uv[left]; prev=np.roll(x,1,axis=0); nex=np.roll(x,-1,axis=0)
        convex=np.flatnonzero(sign*cross(prev,x,nex)>eps); found=False
        for i in convex:
            j=(i-1)%len(left);k=(i+1)%len(left);a,b,c=x[j],x[i],x[k]
            inside=(sign*cross(a,b,x)>=-eps)&(sign*cross(b,c,x)>=-eps)&(sign*cross(c,a,x)>=-eps)
            inside[[j,i,k]]=False
            if inside.any():continue
            out.append(ids[left[[j,i,k]]]);left=np.delete(left,i);found=True;break
        if not found:raise ValueError('No valid ear; constrained triangulation unavailable.')
    if sign*cross(*uv[left])<=eps:raise ValueError('Degenerate last ear.')
    out.append(ids[left]);return np.asarray(out,int)


def _triangulate(uv,loops,use_shapely=True):
    if use_shapely:
        try:
            import shapely
            from shapely.geometry import Polygon
            cdt=shapely.constrained_delaunay_triangles
        except (ImportError,AttributeError):pass
        else:
            polys=[Polygon(uv[l]) for l in loops]
            if not all(x.is_valid and x.area>0 for x in polys):raise ValueError('Invalid projected boundary ring.')
            poly=polys[0]
            for x in polys[1:]:poly=poly.symmetric_difference(x)
            if not poly.is_valid or poly.geom_type not in ('Polygon','MultiPolygon'):raise ValueError('Ambiguous planar domain.')
            ids=np.unique(np.concatenate(loops)); lookup={tuple(uv[i]):int(i) for i in ids}
            if len(lookup)!=len(ids):raise ValueError('Coincident projected boundary vertices.')
            triangles=cdt(poly)
            try:g=np.asarray([[lookup[tuple(x)] for x in list(t.exterior.coords)[:3]] for t in triangles.geoms],int)
            except KeyError:raise ValueError('Triangulation would create a new vertex.')
            if not len(g) or not np.isclose(sum(t.area for t in triangles.geoms),poly.area,rtol=1e-9,atol=1e-12):raise ValueError('Incomplete constrained triangulation.')
            return g,'Shapely constrained Delaunay'
    if len(loops)!=1:raise ValueError('Multiple boundary rings require optional Shapely >= 2.1 / GEOS >= 3.10.')
    l=loops[0];return _ear_clip_fast(uv[l],l),'NumPy ear clipping'


def _replace(report,ids,origin,normal,eps,use_shapely):
    from freeform_tools_mesh_repair import _loops
    from freeform_tools_brep_fallback import _distance_index
    p,f=report.points,report.faces
    keep=np.delete(f,ids,axis=0)
    raw=keep[:,[[0,1],[1,2],[2,0]]].reshape(-1,2)
    e,c=np.unique(np.sort(raw,axis=1),axis=0,return_counts=True)
    if np.any(c>2):raise ValueError('Retained region is not edge-manifold.')
    border=e[c==1]
    if not len(border) or np.any(np.abs((p[np.unique(border)]-origin)@normal)>eps):raise ValueError('Remaining open edges are not on this plane.')
    if len(border)>4096:raise ValueError('Planar boundary exceeds 4096 edges.')
    loops=_loops(border)
    k=int(np.argmax(np.abs(normal)));uv=np.delete(p,k,axis=1)
    g,method=_triangulate(uv,loops,use_shapely)
    if len(g)>10000:raise ValueError('Replacement exceeds local facet budget.')
    # All original interface segments must survive exactly; no Steiner points
    # or implicit boundary simplification. orient_single handles winding.
    out=np.vstack((keep,g));used,inv=np.unique(out,return_inverse=True);q=p[used];out=inv.reshape(-1,3)
    out,flipped=orient_single(q,out);after=inspect(q,out)
    if not after.clean_topology:raise ValueError('Planar candidate has invalid topology.')
    if report.clean_topology and after.euler!=report.euler:raise ValueError('Planar candidate changed Euler topology.')
    if abs(after.area-report.area)>max(1e-10,.01*report.area):raise ValueError('Planar candidate changed surface area by more than 1%.')
    if report.clean_topology and abs(after.signed_volume-report.signed_volume)>max(1e-10,.01*abs(report.signed_volume)):raise ValueError('Planar candidate changed volume by more than 1%.')
    # Same geometric fidelity envelope as native repairs. Distances are sampled.
    tol=min(.05,max(1e-6,float(np.linalg.norm(np.ptp(p,axis=0)))*.001));err=0.
    for t,target_p,target_f in ((p[f[ids]],q,out),(p[g],p,f)):
        samples=np.vstack((t.reshape(-1,3),t.mean(1),((t+np.roll(t,1,axis=1))*.5).reshape(-1,3)))
        d=_distance_index(target_p,target_f)(samples)
        if not np.isfinite(d).all() or float(d.max())>tol:raise ValueError('Planar sample deviation %.6g exceeds %.6g mm.'%(float(d.max()),tol))
        err=max(err,float(d.max()))
    audit=audit_facets(q,out,np.arange(len(keep),len(out)),max_pairs=150000,max_seconds=20.,max_hits=8)
    if audit['status']!='clear':raise ValueError('Planar local exact audit did not pass: '+str(audit))
    return q,out,{'planar_faces_removed':len(ids),'planar_faces_added':len(g),'planar_method':method,'planar_max_sample_deviation_mm':err,'planar_deviation_limit_mm':tol,'planar_audited_pairs':audit['pairs'],'faces_reoriented':flipped}


def planar_candidates(report,log,use_shapely=True):
    """Try a bounded set of distinct defect-supported planes, independently."""
    if not (report.counts['open_edges'] or report.counts['intersections'] or report.counts['suspected_intersections']):return
    p=report.points;eps=weld_tolerance(p);seen=[];regions=set();attempts=0
    for origin,n in _plane_seeds(report):
        n=np.asarray(n,float);n/=np.linalg.norm(n)
        if n[np.argmax(np.abs(n))]<0:n=-n
        if any(np.linalg.norm(n-v)<1e-8 and abs((origin-o)@v)<=eps for o,v in seen):continue
        seen.append((origin,n));
        if len(seen)>16:break
        try:
            ids=_region(report,origin,n,eps);key=ids.tobytes()
            if key in regions:continue
            regions.add(key);attempts+=1
            yield _replace(report,ids,origin,n,eps,use_shapely)
        except Exception as exc:log('Planar region retriangulation: '+str(exc))
        if attempts>=4:break
