"""Chain locally validated repairs; publish only a globally validated result."""
import time
import numpy as np
from freeform_tools_mesh_inspect import inspect
from freeform_tools_mesh_planar_repair import planar_candidates
from freeform_tools_mesh_global_audit import audit_global
from freeform_tools_mesh_repair import face_delta


def _check_cumulative(original,q,g):
    from freeform_tools_brep_fallback import _distance_index
    p,f=original.points,original.faces;after=inspect(q,g)
    if not after.clean_topology or after.euler!=original.euler:raise ValueError('Iterative repair changed closed topology.')
    if abs(after.area-original.area)>max(1e-10,original.area*.01):raise ValueError('Cumulative area change exceeds 1%.')
    if abs(after.signed_volume-original.signed_volume)>max(1e-10,abs(original.signed_volume)*.01):raise ValueError('Cumulative volume change exceeds 1%.')
    removed,added=face_delta(p,f,q,g)
    limit=min(20000,max(64,int(.1*len(f))))
    if max(len(removed),len(added))>limit:raise ValueError('Cumulative local facet budget exceeded.')
    tol=min(.05,max(1e-6,float(np.linalg.norm(np.ptp(p,axis=0)))*.001));err=0.
    for a,b,c,d,ids in ((p,f,q,g,removed),(q,g,p,f,added)):
        if not len(ids):continue
        t=a[b[ids]];samples=np.vstack((t.reshape(-1,3),t.mean(1),((t+np.roll(t,1,axis=1))*.5).reshape(-1,3)))
        distance=_distance_index(c,d)(samples);e=float(distance.max())
        if not np.isfinite(distance).all() or e>tol:raise ValueError('Cumulative sampled deviation %.6g exceeds %.6g mm.'%(e,tol))
        err=max(err,e)
    return err


def iterative_planar(report,log,use_shapely=True,max_steps=8,max_seconds=180.):
    # Preserve the existing single/open-region repairs. This path addresses
    # multiple independent geometric defects on an otherwise closed shell.
    if not report.clean_topology or not report.counts['intersections']:return
    current=report;start=time.monotonic();history=[]
    for step in range(max_steps):
        if time.monotonic()-start>=max_seconds:break
        accepted=None
        for q,g,changes in planar_candidates(current,log,use_shapely=use_shapely):
            removed,_=face_delta(current.points,current.faces,q,g)
            # A local exact audit has already checked every replacement face
            # against the entire current mesh. Require removal of an actual
            # confirmed participant, not merely a different triangulation.
            if not np.intersect1d(removed,current.defects['intersections'][1]).size:
                log('Iterative planar: no confirmed contact participant removed.');continue
            try:err=_check_cumulative(report,q,g)
            except ValueError as exc:log('Iterative planar: '+str(exc));continue
            accepted=q,g,changes,err;break
        if accepted is None:log('Iterative planar: no further safe local repair.');return
        q,g,changes,err=accepted
        history.append(dict(changes))
        remaining=max_seconds-(time.monotonic()-start)
        if remaining<=0:break
        outcome=audit_global(q,g,max_seconds=min(90.,remaining),use_shapely=use_shapely)
        log('Iterative planar step %d: %s'%(step+1,outcome))
        if outcome['status']=='clear' and outcome['complete']:
            yield 'iterative planar repair',q,g,{'iterative_steps':len(history),'iterative_history':history,'global_exact_audit':outcome,'cumulative_max_sample_deviation_mm':err}
            return
        if outcome['status']!='intersection':log('Iterative planar: global audit inconclusive.');return
        current=inspect(q,g)
        current.defects['intersections']=('face',np.unique(np.asarray(outcome['intersections'],dtype=int)))
    log('Iterative planar: effort limit reached; no intermediate mesh published.')
