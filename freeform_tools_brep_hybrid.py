"""Conservative cylindrical/planar/faceted hybrid. Only complete cylindrical
bands whose rims are wholly owned by exact planar islands are substituted.
Unresolved regions retain original polygonal boundaries and coordinates.
"""
from dataclasses import replace
from collections import defaultdict
import numpy as np
from freeform_tools_brep_regions import _topology
from freeform_tools_brep_trim import _chains


def prepare(model, planar, rings):
    """Partition original faces without overlapping or dropping any triangle.
    No arbitrary curved-to-faceted transitions: a cylinder must have two
    complete circular rims, each coincident with an existing planar loop.
    """
    labels=np.full(len(model.faces),-1,dtype=int)
    for i,r in enumerate(planar): labels[r.indices]=i
    if np.any(labels<0): raise ValueError('Incomplete original partition.')
    selected=[]; removed=set(); owners=set()
    for k in model.cylinders:
        region=model.regions[k]
        try: chains=_chains(model,k)
        except ValueError: continue
        if len(chains)!=2 or any(c.axial or c.owner<0 or c.ids[0]!=c.ids[-1] for c in chains): continue
        groups=set(map(int,np.unique(labels[region.indices])))
        if groups & (removed|owners) or sum(len(planar[i].indices) for i in groups)!=len(region.indices): continue
        caps=[]
        for c in chains:
            r=model.regions[c.owner]
            if r.surface.kind!='plane': break
            cap=np.unique(labels[r.indices])
            if len(cap)!=1: break
            i=int(cap[0]); ids=set(c.ids[:-1])
            if i in groups or i in removed or not any(len(loop)==len(ids) and set(loop)==ids for loop in rings[i]): break
            # Only replace an entire loop, never an arc next to facets.
            caps.append(i)
        if len(caps)!=2 or len(set(caps))!=2: continue
        selected.append(region);removed.update(groups);owners.update(caps)
    if not selected: return None,{}
    regions=[]; out_rings={}; out=np.full(len(labels),-1,dtype=int)
    for i,r in enumerate(planar):
        if i not in removed:
            out_rings[len(regions)]=rings[i];out[r.indices]=len(regions);regions.append(r)
    for r in selected: out[r.indices]=len(regions);regions.append(r)
    if np.any(out<0): raise ValueError('Incomplete cylindrical hybrid partition.')
    directed,i,j,outer,_,_=_topology(model.points,model.faces)
    if len(outer): raise ValueError('Open hybrid source.')
    a,b=i//3,j//3; cut=out[a]!=out[b]
    borders=np.column_stack((directed[i[cut]],out[a[cut]],out[b[cut]]))
    return replace(model,regions=regions,labels=out,borders=borders,joints={}),out_rings


def build(model,rings,tick,diagnostic=None):
    import FreeCAD as App
    import Part
    from freeform_tools_brep_trim import cylinder_patch
    from freeform_tools_brep_mixed import _plane,_match
    from freeform_tools_brep_cad import Result,_assemble,_face
    from freeform_tools_brep_quality import sample_analytic,sample_region,stats
    xyz=model.points.copy(); faces={}; lookups=defaultdict(dict);pool={}
    for k in model.cylinders:
        tick('Building original cylindrical support')
        patch=cylinder_patch(model,k,App,Part,xyz)
        faces[k]=patch.face
        for ch in patch.chains:
            if ch.owner not in rings or ch.ids[0]!=ch.ids[-1] or ch.edge is None or not ch.edge.isClosed():
                raise ValueError('Non-closed cylindrical hybrid rim.')
            for v in ch.ids[1:]:
                if v in lookups[ch.owner]: raise ValueError('Overlapping cylinder rims.')
                lookups[ch.owner][v]=ch
    if not np.array_equal(xyz,model.points): raise ValueError('Hybrid moved original polygonal boundaries.')
    for k,loops in rings.items():
        if k%32==0:tick('Building hybrid planar and residual faces')
        r=model.regions[k]
        faces[k]=_plane(Part,App,r,loops,xyz,lookups[k]) if lookups[k] else _face(Part,App,r,loops,xyz,pool)
    tick('Sewing cylindrical hybrid')
    shape=_assemble(App,Part,model,list(faces.values()),True)
    tick('Checking cylindrical hybrid incidence')
    matched=_match(model,faces,shape)
    forward=[];reverse=[]
    # Every region is measured on its final native face. No relaxed gates.
    for k,face in matched.items():
        tick('Checking cylindrical hybrid distances')
        measure=sample_analytic if k in model.cylinders or lookups[k] else sample_region
        a,b=measure(model,model.regions[k],face,Part)
        if max(stats(a).maximum,stats(b).maximum)>model.settings.tolerance:
            raise ValueError('Cylindrical hybrid exceeds geometric tolerance.')
        forward.extend(a);reverse.extend(b)
    merged=sum(len(model.regions[k].indices)>1 for k in rings)
    cylinders=len(model.cylinders)
    general=dict(strategy='hybrid_cylindrical',fallback_validated=True,planar_faces=merged,
                 faceted_faces=len(rings)-merged,cylindrical_faces=cylinders,candidate_triangles=len(model.faces),patches=0,poles=0)
    if diagnostic is not None:diagnostic.event('cylindrical_hybrid_complete',faces=len(faces),cylinders=cylinders)
    return Result('complete',shape,model.labels.copy(),coverage=1.,forward=stats(forward),reverse=stats(reverse),
                  volume=float(shape.Volume),tolerance=float(shape.getTolerance(1)),general=general)
