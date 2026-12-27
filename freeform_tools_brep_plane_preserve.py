"""Conservative planar support recovery on an already simplified candidate.
Bounded proximity to finite plane footprints, no tolerance increase. The caller must
revalidate the entire candidate (native mesh, contact audit, fidelity, CAD).
"""
import numpy as np


def restore_planes(model,q,g,tolerance):
    from freeform_tools_brep_fallback import _distance_index
    q=np.asarray(q,dtype=float);g=np.asarray(g,dtype=int)
    t=q[g];n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);length=np.linalg.norm(n,axis=1)
    if np.any(length<=0):return q.copy(),0
    n/=length[:,None]
    margin=.25*float(tolerance)
    if margin<=1e-7:return q.copy(),0
    claims={}; conflict=set(); count=0
    for region in model.regions:
        plane=region.surface
        if plane.kind!='plane' or len(region.indices)<4 or plane.residual>1e-7:continue
        h=(q-plane.origin)@plane.normal
        eligible=np.flatnonzero((n@plane.normal>np.cos(np.deg2rad(12.))) & (np.max(np.abs(h[g]),axis=1)<=margin))
        if len(eligible)<2:continue
        ids=np.unique(g[eligible]);proposed=q[ids]-h[ids,None]*plane.normal
        search=_distance_index(model.points,model.faces[region.indices])
        # Require proximity to the finite original support, not just
        # the infinite mathematical plane. Include face centroids as well.
        valid=np.zeros(len(q),dtype=bool)
        valid[ids]=search(proposed)<=2*margin
        eligible=eligible[np.all(valid[g[eligible]],axis=1)]
        if len(eligible)<2:continue
        centers=t[eligible].mean(axis=1);hc=(centers-plane.origin)@plane.normal
        eligible=eligible[search(centers-hc[:,None]*plane.normal)<=2*margin]
        if len(eligible)<2:continue
        for i in np.unique(g[eligible]):
            i=int(i);p=q[i]-h[i]*plane.normal
            if i in claims and np.linalg.norm(p-claims[i])>1e-9:conflict.add(i)
            else:claims[i]=p
        count+=len(eligible)
    if not claims or conflict:return q.copy(),0
    out=q.copy()
    for i,p in claims.items():out[i]=p
    if np.max(np.linalg.norm(out-q,axis=1))<=1e-10:return q.copy(),0
    return out,count


def refit_candidate(model,q,g,tolerance,tick,diagnostic=None):
    """Second opinion for an independently validated simplified mesh.

    Keep the plane fits from the ORIGINAL mesh. Map only connected triangles
    near the finite support, then build exact double-precision native plane
    trims. Avoid re-quantizing the fitted plane to float32 before sewing.
    The actual final BRep is compared directly to the original source.
    """
    from dataclasses import replace
    from freeform_tools_brep_regions import Region,_topology,_components,_groups
    from freeform_tools_brep_fallback import _distance_index
    from freeform_tools_brep_regional import finish_partition,build
    q=np.asarray(q,dtype=float);g=np.asarray(g,dtype=int)
    t=q[g];n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);area=np.linalg.norm(n,axis=1)*.5
    if np.any(area<=0):raise ValueError('Degenerate simplified candidate.')
    n/=2*area[:,None]
    margin=tolerance*.25
    assigned=np.full(len(g),-1,dtype=int);score=np.full(len(g),np.inf)
    supports=[]
    for r in sorted(model.regions,key=lambda r:-r.area):
        s=r.surface
        if s.kind!='plane' or len(r.indices)<2 or s.residual>tolerance*.05:continue
        tick('Mapping finite original planar supports')
        height=(q-s.origin)@s.normal
        eligible=np.flatnonzero((n@s.normal>np.cos(np.deg2rad(12.))) & (np.max(np.abs(height[g]),axis=1)<=margin))
        if len(eligible)<2:continue
        ids=np.unique(g[eligible]);proposed=q[ids]-height[ids,None]*s.normal
        search=_distance_index(model.points,model.faces[r.indices])
        dist=np.full(len(q),np.inf);dist[ids]=search(proposed)
        eligible=eligible[np.all(dist[g[eligible]]<=2*margin,axis=1)]
        if len(eligible)<2:continue
        centers=t[eligible].mean(axis=1);hc=(centers-s.origin)@s.normal
        foot=search(centers-hc[:,None]*s.normal)
        metric=np.max(np.abs(height[g[eligible]]),axis=1)+foot
        k=len(supports);supports.append(s)
        good=(foot<=2*margin)&(metric<score[eligible])
        chosen=eligible[good];assigned[chosen]=k;score[chosen]=metric[good]
    directed,i,j,_,_,_=_topology(q,g);a,b=i//3,j//3
    mask=(assigned[a]>=0)&(assigned[a]==assigned[b])
    cc=_components(len(g),a[mask],b[mask])
    ids=np.flatnonzero(assigned>=0);labels=np.full(len(g),-1,dtype=int);regions=[];used=set()
    if not len(ids):raise ValueError('No finite original planar support matched.')
    for group in _groups(cc[ids]):
        j=ids[group]
        if len(j)<2:continue
        k=int(assigned[j[0]]);labels[j]=len(regions);regions.append(Region(j,float(area[j].sum()),supports[k]));used.add(k)
    if not regions:raise ValueError('No connected original plane matched.')
    count=len(regions)
    work=replace(model,points=q,faces=g,regions=regions,labels=labels,
                 joints={},closed_atlas=None,borders=np.empty((0,4),dtype=int))
    work=finish_partition(work,{},tick,limit=2200,merge_residual=False)
    meta=dict(strategy='hybrid_plane_refit',protected_regions=count,recovered_original_planes=len(used),
              planar_triangles_assigned=int(np.count_nonzero(labels>=0)),candidate_triangles=len(g))
    result=build(work,{},tick,diagnostic,source_model=model,protected_meta=meta)
    return result
