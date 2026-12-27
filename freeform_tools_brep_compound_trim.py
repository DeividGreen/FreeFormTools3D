"""Bounded solid-based analytic fallback for full cylindrical supports.

A family, not a feature recognizer: one full external cylindrical support,
zero or more disjoint parallel through bores, and oriented planar halfspaces.
The original mesh must support every halfspace. All output faces, incidence,
volume, BOP and bidirectional deviations must still pass the ordinary checks.
No filling of unidentified surfaces or forced topology tolerance.
"""
from dataclasses import dataclass
import numpy as np


@dataclass(frozen=True)
class ClipPlan:
    outer: int
    holes: tuple
    planes: tuple
    cylinders: tuple  # region id, base point, axis, radius, length
    extent: float


def plan(model):
    if model.volume is None or len(model.pending) or model.closed_atlas is not None:
        return None
    if any(r.surface.kind not in ('plane','cylinder') for r in model.regions):
        return None
    ids = model.cylinders
    outer = [k for k in ids if not model.regions[k].surface.inward]
    planes = tuple(k for k,r in enumerate(model.regions) if r.surface.kind == 'plane')
    if len(outer) != 1 or len(planes) < 3 or len(planes) > 24 or len(ids) > 12:
        return None
    out = model.regions[outer[0]].surface
    tol = model.settings.tolerance
    p = model.points
    extent = max(float(np.linalg.norm(np.ptp(p,axis=0))), 1.)
    normals = [model.regions[k].surface.normal for k in planes]
    if not (min(n@out.axis for n in normals)<-.01 and max(n@out.axis for n in normals)>.01):
        return None
    for k in planes:
        s = model.regions[k].surface
        if np.max((p-s.origin)@s.normal)>tol:
            return None  # non-convex plane cut is not a global halfspace
    holes = tuple(k for k in ids if k!=outer[0])
    specs = []
    for k in ids:
        s = model.regions[k].surface
        if abs(s.sweep-360.)>1e-5 or abs(s.axis@out.axis)<1.-1e-10:
            return None
        if k!=outer[0] and np.linalg.norm(out.radial(s.origin))+s.radius+tol>=out.radius:
            return None
        t = (p-s.origin)@s.axis
        low, high = float(t.min())-extent, float(t.max())+extent
        specs.append((k,s.origin+low*s.axis,s.axis,s.radius,high-low))
    for i,k in enumerate(holes):
        s = model.regions[k].surface
        for j in holes[:i]:
            other = model.regions[j].surface
            if np.linalg.norm(s.radial(other.origin)) <= s.radius+other.radius+tol:
                return None
    return ClipPlan(outer[0],holes,planes,tuple(specs),extent)


def build(model, spec, local_match=False):
    import FreeCAD as App
    import Part
    from freeform_tools_brep_cad import Result, _validate_shape
    from freeform_tools_brep_mixed import _match
    from freeform_tools_brep_quality import sample_analytic, stats
    from freeform_tools_brep_trim import _xyz
    vec = lambda p: App.Vector(*map(float,p))
    cylinders = {k:Part.makeCylinder(float(radius),float(length),vec(base),vec(axis))
                 for k,base,axis,radius,length in spec.cylinders}
    shape = cylinders[spec.outer]
    for k in spec.holes:
        shape = shape.cut(cylinders[k])
    for k in spec.planes:
        s = model.regions[k].surface
        size = 8*spec.extent
        half = Part.Plane(vec(s.origin),vec(s.normal)).toShape(-size,size,-size,size)
        shape = shape.common(half.makeHalfSpace(vec(s.origin-spec.extent*s.normal)))
        if shape.isNull():
            raise ValueError('El recorte por semiespacios no conserva un sólido.')
    shape = shape.removeSplitter()
    if len(shape.Solids)==1 and len(shape.Faces)==len(shape.Solids[0].Faces):
        shape=shape.Solids[0]
    faces = {}
    for face in shape.Faces:
        native = face.Surface
        kind = type(native).__name__
        candidates = []
        u0,u1,v0,v1 = face.ParameterRange
        u,v=(u0+u1)*.5,(v0+v1)*.5
        normal = _xyz(face.normalAt(u,v))
        for k,r in enumerate(model.regions):
            s=r.surface
            if k in faces:
                continue
            if s.kind=='plane' and kind=='Plane':
                if normal@s.normal>1.-1e-9 and abs((_xyz(face.CenterOfMass)-s.origin)@s.normal)<1e-7:
                    candidates.append(k)
            elif s.kind=='cylinder' and kind=='Cylinder':
                radial = s.radial(_xyz(face.valueAt(u,v)))
                if (abs(native.Radius-s.radius)<1e-7 and abs(_xyz(native.Axis)@s.axis)>1.-1e-9
                    and np.linalg.norm(s.radial(_xyz(native.Center)))<1e-7
                    and (normal@radial<0)==s.inward):
                    candidates.append(k)
        if local_match and len(candidates)>1:
            # Disjoint coplanar blind ends (or coaxial separate bands) share
            # an infinite support. Distinguish their actual trimmed domains.
            local=[]
            for k in candidates:
                ids=model.regions[k].indices
                triangles=model.points[model.faces[ids]]
                area=np.linalg.norm(np.cross(triangles[:,1]-triangles[:,0],triangles[:,2]-triangles[:,0]),axis=1)
                probes=triangles[np.argsort(area)[-min(5,len(area)):]].mean(axis=1)
                if all(Part.Vertex(*map(float,q)).distToShape(face)[0]<=model.settings.tolerance for q in probes):
                    local.append(k)
            candidates=local
        if len(candidates)!=1:
            raise ValueError('Correspondencia ambigua de caras después del recorte.')
        faces[candidates[0]]=face
    if len(faces)!=len(model.regions):
        raise ValueError('El recorte por semiespacios cambia las regiones reconocidas.')
    _validate_shape(model,shape,list(faces.values()),True)
    matched=_match(model,faces,shape)
    forward,reverse=[],[]
    for k,face in matched.items():
        a,b=sample_analytic(model,model.regions[k],face,Part)
        if max(stats(a).maximum,stats(b).maximum)>model.settings.tolerance:
            raise ValueError('La desviación muestreada supera la tolerancia.')
        forward.extend(a);reverse.extend(b)
    return Result('complete',shape,model.labels.copy(),coverage=1.,forward=stats(forward),
                  reverse=stats(reverse),volume=float(shape.Volume),tolerance=float(shape.getTolerance(1)),
                  notes=['Recorte analítico de cilindros intersectados y perforaciones finitas.' if local_match else 'Recorte analítico compuesto mediante semiespacios.'])
