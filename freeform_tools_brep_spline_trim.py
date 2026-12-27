"""Native cubic graph faces with straight G0 trim edges shared with planes."""
import numpy as np

from freeform_tools_brep_trim import Chain, Patch, _xyz
from freeform_tools_spline_math import knot_data


def spline_patch(model, k, app, part, xyz):
    s = model.regions[k].surface
    if getattr(s,'periodic',False):
        from freeform_tools_brep_periodic import build_band
        return build_band(model,k,app,part)
    degree,mults,_ = knot_data(len(s.net))
    surface = part.BSplineSurface()
    surface.buildFromPolesMultsKnots([[app.Vector(*p) for p in row] for row in s.net.tolist()],
                                    mults,mults,*s.knots,False,False,degree,degree)
    face = surface.toShape()
    if face.isNull() or not face.isValid() or len(face.Edges) != 4:
        raise ValueError('Cara B-spline inválida.')
    owners = {}
    for a,b,i,j in model.borders.tolist():
        if i == k:
            owners[a,b] = j
        if j == k:
            owners[b,a] = i
    edges = list(face.Edges)
    chains = []
    displacement = 0.
    corners = [s.net[i,j] for i,j in ((0,0),(-1,0),(-1,-1),(0,-1))]
    for i,side in enumerate(s.sides):
        adjacent = {owners[a,b] for a,b in zip(side,side[1:])}
        if len(adjacent)!=1:
            raise ValueError('Límite compartido incompatible.')
        owner = adjacent.pop()
        start,end = corners[i],corners[(i+1)%4]
        vec = end-start
        unit = vec/np.linalg.norm(vec)
        def error(e):
            ends = np.array([_xyz(v.Point) for v in e.Vertexes])
            return max(np.linalg.norm(ends-p,axis=1).min() for p in (start,end))
        edge = min(edges,key=error)
        if error(edge)>1e-7:
            raise ValueError('Límite compartido incompatible.')
        edges.remove(edge)
        q = np.array([_xyz(p) for p in edge.discretize(Number=17)])
        if np.max(np.linalg.norm(np.cross(q-start,unit),axis=1)) > 1e-7:
            raise ValueError('Límite compartido incompatible.')
        if owner>=0:
            plane = model.regions[owner].surface
            if plane.kind!='plane' or np.max(abs((q-plane.origin)@plane.normal))>1e-8:
                raise ValueError('Límite compartido incompatible.')
        pts = model.points[side]
        along = np.clip((pts-start)@unit,0.,np.linalg.norm(vec))
        targets = start+along[:,None]*unit
        targets[0],targets[-1] = start,end
        move = np.linalg.norm(targets-pts,axis=1).max()
        limit = model.settings.organic_tolerance
        if owner>=0:
            limit = min(limit,model.settings.tolerance)
        if move > limit:
            raise ValueError('Límite compartido incompatible.')
        displacement = max(displacement,float(move))
        xyz[side] = targets
        chains.append(Chain(side,owner,False,edge=edge))
    return Patch(face,chains,displacement)


def verify_spline(s, face):
    if getattr(s,'periodic',False):
        from freeform_tools_brep_periodic import verify_band
        return verify_band(s,face)
    native = face.Surface
    if (type(native).__name__ != 'BSplineSurface' or native.UDegree != 3 or native.VDegree != 3
            or native.NbUPoles != len(s.net) or native.NbVPoles != len(s.net)):
        raise ValueError('El cosido ha cambiado la superficie libre.')
    poles = np.array([[_xyz(v) for v in row] for row in native.getPoles()])
    if np.max(abs(poles-s.net)) > 1e-7:
        raise ValueError('El cosido ha cambiado la superficie libre.')
    for side in s.tangent:
        for t in np.linspace(0.,1.,13):
            u,v = ((t,0.),(1.,t),(t,1.),(0.,t))[side]
            if not _xyz(face.normalAt(float(u),float(v)))@s.normal > 1.-1e-9:
                raise ValueError('Orientación B-spline incorrecta.')
    for u in np.linspace(0.,1.,7):
        for v in np.linspace(0.,1.,7):
            if not _xyz(face.normalAt(float(u),float(v)))@s.normal > 1e-4:
                raise ValueError('Orientación B-spline incorrecta.')
