"""Transactional local mesh hygiene and boundary repair.

T-junction strategy adapted from Untessellator, meshRepair.js
(commit dd3a027f7b097d0aed57362896f95ad6dac9cf25).
Copyright (c) 2026 Derek Van Allen and the Untessellator contributors;
Copyright (c) 2026 CNCKitchen (Stefan Elitz). MIT, vendor/LICENSE_Untessellator.
No external runtime; never globally remesh. Only publish a closed candidate.
"""
import numpy as np
from freeform_tools_mesh_inspect import inspect, _incidence, orient_single, near_pairs, weld_tolerance, degenerate_mask
from freeform_tools_mesh_exact import audit_facets
from freeform_tools_mesh_repair import _loops, _ear_clip, face_delta
import time

def compact(p,f):
    used,inv=np.unique(f,return_inverse=True)
    return p[used],inv.reshape(-1,3)

def defect_score(r):
    return sum(r.counts[k] for k in ('open_edges','nonmanifold_edges','duplicate_faces','degenerate_faces','vertex_fans','orientation_edges','duplicate_vertices','unused_vertices'))

def hygiene(p,f):
    q,inv=np.unique(p,axis=0,return_inverse=True);g=inv.ravel()[f]
    g=g[~degenerate_mask(q[g])]
    if not len(g):raise ValueError('No nondegenerate faces.')
    # Same-winding duplicates only. Opposite-winding walls are ambiguous.
    k=np.argmin(g,axis=1); cyc=np.take_along_axis(g,(k[:,None]+np.arange(3))%3,axis=1)
    _,keep=np.unique(cyc,axis=0,return_index=True)
    return compact(q,g[np.sort(keep)])

def orient_partial(p,f):
    d,e,idx,c,order,first,i,j=_incidence(f)
    adj=[[] for _ in f]; flips=np.full(len(f),-1,np.int8)
    for a,b,rev in zip(i//3,j//3,d[i,0]==d[j,0]):
        adj[a].append((b,int(rev)));adj[b].append((a,int(rev)))
    for seed in range(len(f)):
        if flips[seed]>=0:continue
        flips[seed]=0;stack=[seed]
        while stack:
            a=stack.pop()
            for b,rev in adj[a]:
                want=int(flips[a])^rev
                if flips[b]<0:flips[b]=want;stack.append(b)
                elif flips[b]!=want:raise ValueError('Non-orientable region.')
    g=f.copy();g[flips==1]=g[flips==1][:,[0,2,1]]
    return p,g

def simple_loops(edges):
    """Handle independent boundary components separately; a branched rim
    must not prevent processing another simple rim on the same piece."""
    adj={}
    for a,b in edges:
        adj.setdefault(int(a),set()).add(int(b));adj.setdefault(int(b),set()).add(int(a))
    pending=set(adj);out=[]
    while pending:
        seed=pending.pop();stack=[seed];group=[seed]
        while stack:
            a=stack.pop()
            for b in adj[a]&pending:
                pending.remove(b);stack.append(b);group.append(b)
        if any(len(adj[a])!=2 for a in group):continue
        ee=[(a,b) for a in group for b in adj[a] if a<b]
        out.extend(_loops(ee))
    return out

def zipper(p,f,r,deadline):
    """Split only open edges against their own boundary chain, closest unique match.
    A matching two-edge chain provides evidence of a seam, not a missing patch.
    """
    edges=r.defects['open_edges'][1]; d,e,idx,c,order,first,_,_=_incidence(f)
    owners={tuple(x):int(y//3) for x,y in zip(e[c==1],first[c==1])}
    splits={};eps=weld_tolerance(p);diag=np.linalg.norm(np.ptp(p,axis=0))
    for loop in simple_loops(edges):
        if time.monotonic()>deadline:raise TimeoutError('Boundary zipper time budget.')
        # Only degree-two simple cycles. Candidate chain must connect endpoints
        # along opposite boundary and stay within a narrow strip of its chord.
        L=len(loop)
        if L<3:continue
        for i in range(L):
            if time.monotonic()>deadline:raise TimeoutError('Boundary zipper time budget.')
            a,b=int(loop[i]),int(loop[(i+1)%L]); ab=p[b]-p[a]; l2=float(ab@ab)
            if l2<=0:continue
            # Find contiguous vertices on the other side of a T-seam, from a.
            chain=[];last=0.;j=(i-1)%L
            # Conservative local sag (not global weld); only whole alternate path
            # between the same endpoints can qualify.
            tol=max(eps,min(.05*np.sqrt(l2),.01*diag))
            while j!=(i+1)%L and j!=i:
                x=int(loop[j]);t=float((p[x]-p[a])@ab/l2)
                if t<=last or t>=1 or np.linalg.norm(p[x]-p[a]-t*ab)>tol:break
                chain.append(x);last=t;j=(j-1)%L
            full=bool(chain) and j==(i+1)%L
            if full:
                seam=[a]+chain+[b]
            else:
                # A T-junction can share a boundary with a real hole. Only
                # snap a partial chain when its points lie on the chord to
                # storage precision, and there is a matching rim edge.
                partial_tol=max(eps,min(.01,2*np.finfo(np.float32).eps*max(np.max(np.abs(p[[a,b]])),np.sqrt(l2))))
                left=[]
                for x in chain:
                    t=float((p[x]-p[a])@ab/l2)
                    if np.linalg.norm(p[x]-p[a]-t*ab)>partial_tol:break
                    left.append(x)
                right=[];last=1.;j=(i+2)%L
                while j!=i and j!=(i+1)%L:
                    x=int(loop[j]);t=float((p[x]-p[a])@ab/l2)
                    if t>=last or t<=0 or np.linalg.norm(p[x]-p[a]-t*ab)>partial_tol:break
                    right.append(x);last=t;j=(j+1)%L
                if set(left)&set(right):continue
                chain=left+right[::-1]
                if not chain:continue
                ts=[float((p[x]-p[a])@ab/l2) for x in chain]
                if any(y<=x for x,y in zip(ts,ts[1:])):continue
                seam=None
            fi=owners[tuple(sorted((a,b)))]; tri=f[fi]
            # Test only actual rim segments, not the new edge across a hole.
            if full:segments=list(zip(seam,seam[1:]))
            else:
                l=[a]+left;rr=[b]+right
                segments=list(zip(l,l[1:]))+list(zip(rr,rr[1:]))
            others=[owners[tuple(sorted((int(x),int(y))))] for x,y in segments]
            if not others or fi in others:continue
            n=np.cross(p[tri[1]]-p[tri[0]],p[tri[2]]-p[tri[0]])
            ot=p[f[others]]; nn=np.cross(ot[:,1]-ot[:,0],ot[:,2]-ot[:,0])
            # Permit sharp edge seams too, but reject opposed thin skins.
            if np.any(nn@n<-.5*np.linalg.norm(n)*np.linalg.norm(nn,axis=1)):continue
            if fi in splits:continue
            splits[fi]=(a,b,chain)
    if not splits:return p,f,0
    out=[]
    for i,tri in enumerate(f):
        if i not in splits:out.append(tri);continue
        a,b,chain=splits[i]
        j=next(j for j in range(3) if {int(tri[j]),int(tri[(j+1)%3])}=={a,b})
        x,y,z=map(int,(tri[j],tri[(j+1)%3],tri[(j+2)%3]))
        seq=[x]+(chain if x==a else chain[::-1])+[y]
        out.extend((u,v,z) for u,v in zip(seq,seq[1:]))
    return p,np.asarray(out,dtype=int),sum(len(s[2]) for s in splits.values())

def peel_flaps(p,f,r):
    # A single dangling triangle sharing an over-owned edge, with the other
    # two edges free. Removing it restores that edge to exactly two owners.
    d,e,idx,c,*_=_incidence(f); counts=c[idx]
    ids=np.flatnonzero(((counts==1).sum(1)==2)&((counts==3).sum(1)==1))
    if not len(ids):return p,f
    # One per offending edge; ambiguous competing flaps are not deleted.
    key=idx[ids,np.argmax(counts[ids],axis=1)]
    _,inv,ct=np.unique(key,return_inverse=True,return_counts=True)
    ids=ids[ct[inv.ravel()]==1]
    return compact(p,np.delete(f,ids,axis=0)) if len(ids) else (p,f)

def cap_planar(p,f,r,deadline):
    # Independent loops, no face-count percentage or absolute hole diameter.
    # Do not fill nested coplanar loops independently (annuli may be missing).
    loops=simple_loops(r.defects['open_edges'][1]);candidates=[]
    for ids in loops:
        if time.monotonic()>deadline:raise TimeoutError('Planar fill time budget.')
        xyz=p[ids];x=xyz-xyz.mean(axis=0);_,s,v=np.linalg.svd(x,full_matrices=False)
        diam=np.linalg.norm(np.ptp(xyz,axis=0))
        if s[1]<=np.finfo(float).eps*s[0] or np.max(np.abs(x@v[2]))>max(weld_tolerance(p),min(.01,diam*.001)):continue
        candidates.append((ids,xyz.mean(0),v,diam))
    out=f.copy();filled=0
    for ids,center,v,diam in candidates:
        if time.monotonic()>deadline:break
        # A second rim on this plane may represent a hole in the missing face.
        # Overlapping AABBs in plane -> defer to native tessellation, not disks.
        x=(p[ids]-center)@v[:2].T
        ambiguous=False
        for other in loops:
            if other is ids:continue
            q=p[other]-center
            if np.max(np.abs(q@v[2]))>max(.01,diam*.001):continue
            uv=q@v[:2].T
            if np.all(uv.min(0)<=x.max(0)) and np.all(uv.max(0)>=x.min(0)):ambiguous=True;break
        if ambiguous:continue
        try:
            # use the existing planar ear clipping (no Steiner point).
            if len(ids)>64:
                from freeform_tools_mesh_planar_repair import _ear_clip_fast
                add=_ear_clip_fast(x,ids)
            else:add=_ear_clip(x,ids)
            trial=np.vstack((out,add))
            # The missing patch is allowed to be far from absent material.
            proof=audit_facets(p,trial,np.arange(len(out),len(trial)),max_pairs=150000,max_seconds=max(.1,min(15,deadline-time.monotonic())))
            if proof['status']=='clear':out=trial;filled+=len(add)
        except (ValueError,RuntimeError):continue
    return p,out,filled

def progressive_candidate(report,mesh,native_arrays,log,progress=None):
    """Commit only improving local stages internally; no partial mesh published.
    Preserve multi-body/cavity semantics: existing dedicated union path handles
    multiple shells; do not silently invert a cavity or merge separate bodies.
    """
    progress=progress or (lambda _:None)
    if report.components!=1 or not defect_score(report):return None
    p,f=report.points.copy(),report.faces.copy();r=report;steps=[];deadline=time.monotonic()+60
    def accept(q,g,label,known_safe=False):
        nonlocal p,f,r
        a=inspect(q,g)
        if a.components!=1 or defect_score(a)>=defect_score(r):return False
        # Never exchange a topological defect for a new non-manifold/degenerate one.
        if any(a.counts[k]>r.counts[k] for k in ('nonmanifold_edges','degenerate_faces','duplicate_faces','vertex_fans')):return False
        removed,added=face_delta(p,f,q,g)
        if len(added) and not known_safe:
            proof=audit_facets(q,g,added,max_pairs=150000,max_seconds=max(.1,min(15,deadline-time.monotonic())),max_hits=8)
            if proof['status']!='clear':return False
        p,f,r=q,g,a;steps.append(label);log('Progressive: '+label);return True
    # Reuse hygiene even when it cannot close the mesh immediately.
    progress('Limpieza y orientación')
    if any(r.counts[k] for k in ('duplicate_faces','degenerate_faces','duplicate_vertices','unused_vertices')):
        q,g=hygiene(p,f);accept(q,g,'numerical hygiene')
    if r.counts['orientation_edges']:
        try:q,g=orient_partial(p,f);accept(q,g,'orientation')
        except ValueError:pass
    if r.counts['nonmanifold_edges']:
        q,g=peel_flaps(p,f,r);accept(q,g,'remove unambiguous dangling facet')
    progress('Cosido de fronteras')
    while time.monotonic()<deadline and r.counts['open_edges'] and not r.counts['nonmanifold_edges']:
        progress("Cosido de fronteras")
        # A boundary pair is eligible only if it is mutually unique and welding
        # reduces open edges; audit the changed facets before commit.
        diag=np.linalg.norm(np.ptp(p,axis=0))
        pairs=near_pairs(p,r.defects['open_edges'][1].ravel(),min(.05,diag*1e-4))
        if len(pairs):
            m=np.arange(len(p));m[pairs[:,1]]=pairs[:,0]
            q,g=compact(p,m[f])
            if accept(q,g,'boundary seam weld'):continue
        try:
            q,g,n=zipper(p,f,r,deadline)
            if n and accept(q,g,'T-junction zipper (%d splits)'%n):continue
        except ValueError:pass
        break
    progress('Cierre planar')
    if r.counts['open_edges'] and not r.counts['nonmanifold_edges']:
        try:
            q,g,n=cap_planar(p,f,r,deadline)
            if n:
                q,g=orient_partial(q,g)
                accept(q,g,'planar boundary fill (%d facets)'%n,known_safe=True)
        except ValueError:pass
    progress('Cierre nativo')
    if r.counts['open_edges'] and not r.counts['nonmanifold_edges'] and time.monotonic()<deadline:
        # Native closure on accumulated topology. Strictly add material only:
        # all existing triangles must remain, each added patch must attach to
        # the previous boundary and must pass complete local intersection audit.
        try:
            import Mesh
            m=Mesh.Mesh([tuple(x) for x in p[f].reshape(-1,3)])
            n=max(map(len,simple_loops(r.defects['open_edges'][1])))
            m.fillupHoles(int(n+1),0);m.harmonizeNormals();q,g=native_arrays(m)
            from freeform_tools_mesh_repair import validate_boundary_additions
            validate_boundary_additions(r,q,g)
            accept(q,g,'native boundary fill',known_safe=True)
        except Exception as exc:log('Progressive native fill: '+str(exc))
    progress('Cierre de contornos espaciales')
    if r.counts['open_edges'] and not r.counts['nonmanifold_edges'] and time.monotonic()<deadline:
        from freeform_tools_mesh_spatial_cap import close_spatial_rims
        try:
            q,g,n=close_spatial_rims(p,f,r,deadline,log,progress)
            if n:accept(q,g,'spatial boundary fill (%d facets)'%n,known_safe=True)
        except ValueError as exc:log('Spatial boundary fill: '+str(exc))
    if not steps:return None
    if r.counts['open_edges'] or r.counts['nonmanifold_edges']:return None
    f,_=orient_single(p,f);r=inspect(p,f)
    if not r.clean_topology:return None
    return p,f,{'progressive_steps':steps,'progressive_step_count':len(steps)}
