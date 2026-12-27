"""Conservative local repair of folded/sliver triangle neighbourhoods.

Contract short edges only where confirmed intersections occur. The link
condition preserves manifold topology; every final result receives an
exhaustive global intersection audit, plus cumulative geometric comparison.
Intermediate candidates are never published.
"""
import time
import numpy as np
from freeform_tools_mesh_global_audit import audit_global
from freeform_tools_mesh_inspect import inspect
from freeform_tools_mesh_repair import face_delta,allowed_faces

def _compact(p,f):
    ids,inv=np.unique(f,return_inverse=True)
    return p[ids],inv.reshape(-1,3)

def _collapse(p,f,a,b,position):
    fa=np.flatnonzero(np.any(f==a,axis=1));fb=np.flatnonzero(np.any(f==b,axis=1))
    common=np.intersect1d(fa,fb)
    if len(common)!=2:return None
    na=set(f[fa].ravel())-{a,b};nb=set(f[fb].ravel())-{a,b}
    if na&nb != set(f[common].ravel())-{a,b}:return None
    q=p.copy();q[a]=position
    g=f.copy();g[g==b]=a
    keep=np.ones(len(f),bool);keep[common]=False
    ids=np.setdiff1d(np.union1d(fa,fb),common)
    u=p[f[ids]];v=q[g[ids]]
    old=np.cross(u[:,1]-u[:,0],u[:,2]-u[:,0]);new=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0])
    # Thin folded triangles can become regular, but cannot reverse.
    if np.any(np.einsum('ij,ij->i',old,new)<=0):return None
    return _compact(q,g[keep])

def _edges(p,f,hit,tol):
    tri=p[f[hit]]
    lengths=np.linalg.norm(tri-np.roll(tri,1,axis=1),axis=2)
    area2=np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)
    quality=2*np.sqrt(3)*area2/np.maximum(np.sum(lengths**2,axis=1),1e-30)
    edges={}
    for i,k in enumerate(hit):
        if quality[i]>.15:continue
        for a,b in zip(f[k],np.roll(f[k],1)):
            d=float(np.linalg.norm(p[a]-p[b]))
            if d<=2*tol:edges[tuple(sorted((int(a),int(b))))]=d
    return sorted(edges,key=edges.get)

def _validate(original,q,g,tol):
    from freeform_tools_brep_fallback import _distance_index
    p,f=original.points,original.faces
    m=inspect(q,g)
    if not m.clean_topology or m.euler!=original.euler or m.components!=original.components:
        raise ValueError('Fold repair changed closed topology.')
    if abs(m.area-original.area)>max(1e-10,original.area*.01) or abs(m.signed_volume-original.signed_volume)>max(1e-10,abs(original.signed_volume)*.01):
        raise ValueError('Fold repair exceeded area/volume budget.')
    removed,added=face_delta(p,f,q,g)
    if len(removed)>max(32,min(20000,int(.1*len(f)))) or np.setdiff1d(removed,allowed_faces(original)).size:
        raise ValueError('Fold repair exceeded defect neighbourhood.')
    peak=0.
    for a,b,c,d,ids in ((p,f,q,g,removed),(q,g,p,f,added)):
        if not len(ids):continue
        t=a[b[ids]]
        samples=np.vstack((t.reshape(-1,3),t.mean(1),((t+np.roll(t,1,axis=1))*.5).reshape(-1,3)))
        dev=_distance_index(c,d)(samples)
        if not np.isfinite(dev).all() or dev.max()>tol:raise ValueError('Fold repair exceeded local deviation.')
        peak=max(peak,float(dev.max()))
    return peak

def fold_candidates(report,log,max_seconds=50.,max_steps=24):
    if not report.clean_topology or not report.counts['intersections']:return
    start=time.monotonic();p,f=report.points.copy(),report.faces.copy()
    diag=float(np.linalg.norm(np.ptp(p,axis=0)))
    # Same scale-conscious magnitude as the automatic reconstruction,
    # but cap local movement more tightly than the reconstruction itself.
    tol=max(1e-6,min(.25,diag*.0015))
    def audit(p,f):
        return audit_global(p,f,max_seconds=max(.01,min(15.,max_seconds-(time.monotonic()-start))),max_hits=2048)
    current=audit(p,f)
    if current['status']!='intersection' or not current['complete']:return
    original=inspect(p,f)
    original.defects['intersections']=('face',np.unique(np.asarray(current['intersections'],dtype=int)))
    history=[]
    for step in range(max_steps):
        if time.monotonic()-start>=max_seconds:break
        hit=np.unique(np.asarray(current['intersections'],dtype=int))
        best=None
        for a,b in _edges(p,f,hit,tol)[:12]:
            if time.monotonic()-start>=max_seconds:break
            for pos in ((p[a]+p[b])*.5,p[a],p[b]):
                trial=_collapse(p,f,a,b,pos)
                if trial is None:continue
                q,g=trial
                try:peak=_validate(original,q,g,tol)
                except ValueError:continue
                outcome=audit(q,g)
                if not outcome['complete']:continue
                if outcome['status']=='clear':
                    log('Local folded-edge repair: complete global audit, %d contractions.'%(len(history)+1))
                    yield 'local folded-edge repair',q,g,dict(fold_contractions=len(history)+1,fold_deviation_mm=peak,fold_tolerance_mm=tol,global_exact_audit=outcome)
                    return
                if len(outcome['intersections'])<len(current['intersections']):
                    best=(q,g,outcome);break
            if best is not None:break
        if best is None:break
        p,f,current=best;history.append(len(current['intersections']))
        log('Local folded-edge repair: %d remaining intersecting pairs.'%history[-1])
    log('Local folded-edge repair: no fully validated candidate.')
