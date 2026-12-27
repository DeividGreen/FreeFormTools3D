"""NumPy adaptation of Untessellator js/knit/geometry.js projectOnto (MIT).
Copyright (c) 2026 Derek Van Allen and the Untessellator contributors;
Copyright (c) 2026 CNCKitchen (Stefan Elitz).
See vendor/LICENSE_Untessellator. Numerical convergence is not a CAD acceptance threshold.
"""
import numpy as np

def project_onto(x0, supports, allowed):
    x=np.array(x0,dtype=float);best=x.copy();best_off=np.inf
    for _ in range(30):
        d=np.array([p.dist(x[None])[0] for p in supports])
        J=np.array([p.normal(x[None])[0] for p in supports])
        off=np.max(np.abs(d))
        if off<best_off and np.linalg.norm(x-x0)<=allowed:
            best,best_off=x.copy(),off
        if not np.isfinite(J).all() or not np.isfinite(d).all():break
        # Damped minimum-norm Newton step, equivalent to upstream J^T (JJ^T + λ I)^-1 d.
        step=J.T@np.linalg.solve(J@J.T+1e-10*np.eye(len(J)),d)
        if np.linalg.norm(step)<=1e-12*max(1.,allowed):break
        x=x-step
        if np.linalg.norm(x-x0)>2*allowed:break
    return best

def shared_vertices(points,faces,regions,allowed):
    # No movement in unresolved/freeform patches or inside analytic regions.
    incident={}
    for i,r in enumerate(regions):
        for v in np.unique(faces[r.tris]):
            incident.setdefault(int(v),[]).append(i)
    for v,ids in incident.items():
        if len(ids)<2 or any(regions[i].kind=='bspline' or regions[i].unresolved for i in ids):continue
        points[v]=project_onto(points[v], [regions[i].prim for i in ids],allowed)
    return points
