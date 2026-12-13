"""Conservative geometry recognition, independent of BRep provenance."""
import numpy as np


def coplanar(points,tol=1e-7):
    p=np.asarray(points,float).reshape(-1,3)
    if len(p)<3 or not np.isfinite(p).all():return False
    q=p-p.mean(0);_,s,v=np.linalg.svd(q,full_matrices=False)
    return s[1]>tol and float(np.max(np.abs(q@v[-1])))<=tol


def surface_planar(face,tol=1e-7):
    s=face.Surface;kind=type(s).__name__
    if kind=='Plane':return True
    if kind not in ('BSplineSurface','BezierSurface'):return False
    try:
        s=s.copy()
        if kind=='BSplineSurface':s.segment(*face.ParameterRange)
        return coplanar([(p.x,p.y,p.z) for row in s.getPoles() for p in row],tol)
    except Exception:return False


def open_component(s):
    kind=getattr(s,'ShapeType',None)
    if getattr(s,'Solids',()):return None
    if kind in ('Face','Shell'):return s
    if kind!='Compound':return None
    shells=getattr(s,'Shells',());faces=getattr(s,'Faces',())
    q=shells[0] if len(shells)==1 else faces[0] if not shells and len(faces)==1 else None
    if q is None:return None
    for attr in ('Faces','Edges','Vertexes'):
        a,b=getattr(s,attr),getattr(q,attr)
        if len(a)!=len(b) or any(not x.isSame(y) for x,y in zip(a,b)):return None
    return q


def is_open_surface(s):return open_component(s) is not None


def planar_polygonal(s):
    if not getattr(s,'Faces',None):return False
    from freeform_tools_curved_object import straight
    return all(surface_planar(f) and len(f.Wires)==1 for f in s.Faces) and all(straight(e) for e in s.Edges)
