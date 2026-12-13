"""Shared UV boundary checks independent of 3D area integration."""
import numpy as np

def rectangular_boundary(cad,f):
    """Independent UV trim check for a valid nonperiodic rectangular face.

    3-D surface area integration can depend on the trim segmentation. This
    fallback is limited to one wire covering each UV side exactly once, with
    no poles, duplicated edges or backtracking (sampled pcurves).
    """
    try:
        wires=cad.wires(f);edges=cad.face_edges(f)
        if len(wires)!=1 or len(wires[0])!=len(edges) or len(edges)<4:return False
        a,b,c,d=map(float,cad.bounds_uv(f));width=np.array([b-a,d-c]);lo=np.array([a,c]);eps=1e-7
        if not np.isfinite(np.r_[width,lo]).all() or min(width)<=1e-14:return False
        sides=[[] for _ in range(4)]
        for e in wires[0]:
            t=np.linspace(0,1,65);q=(np.asarray(cad.edge_uv(f,e,t),float)-lo)/width
            if q.shape!=(len(t),2) or not np.isfinite(q).all() or q.min()<-eps or q.max()>1+eps:return False
            hits=[k for k in range(4) if np.max(abs(q[:,k//2]-k%2))<=eps]
            if len(hits)!=1:return False
            k=hits[0];r=q[:,1-k//2];delta=np.diff(r)
            if r[-1]<r[0]:delta=-delta
            if min(delta)<-eps or abs(r[-1]-r[0])<=eps:return False
            if abs(r.min()-min(r[0],r[-1]))>eps or abs(r.max()-max(r[0],r[-1]))>eps:return False
            pts=np.asarray(cad.edge_samples(e,t),float)
            if not np.isfinite(pts).all() or np.linalg.norm(pts[-1]-pts[0])<=1e-10:return False
            sides[k].append((float(min(r[0],r[-1])),float(max(r[0],r[-1]))))
        for segments in sides:
            end=0.
            for low,high in sorted(segments):
                if abs(low-end)>eps:return False
                end=high
            if not segments or abs(end-1.)>eps:return False
        return True
    except Exception:return False


