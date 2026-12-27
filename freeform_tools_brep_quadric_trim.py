"""Native conical and spherical faces with existing, oriented boundary chains."""
import math
import numpy as np

from freeform_tools_brep_limits import _loops
from freeform_tools_brep_trim import Chain, Patch, _angles, _xyz
from freeform_tools_brep_regions import Plane


def _chains(model, k):
    graph = {}
    for a,b,i,j in model.borders.tolist():
        if i == k:
            graph[a,b] = j
        if j == k:
            graph[b,a] = i
    if not graph:
        return []
    result = []
    for loop in _loops(list(graph)):
        owners = [graph[a,b] for a,b in zip(loop,loop[1:]+loop[:1])]
        cuts = [i for i in range(len(loop)) if owners[i-1] != owners[i]] or [0]
        for a,b in zip(cuts,cuts[1:]+[cuts[0]+len(loop)]):
            chain = (loop+loop)[a:b+1]
            owner = owners[a]
            if owner >= 0:
                plane = model.joints.get((k,owner),model.regions[owner].surface)
                if plane.kind != 'plane':
                    raise ValueError('Las superficies no comparten una sección circular compatible.')
            else:
                # A planar rim against a pending area trims the support only.
                pts = model.points[chain]
                center = pts.mean(axis=0)
                _,sv,axes = np.linalg.svd(pts-center,full_matrices=False)
                if len(sv) < 3 or sv[1] < 1e-8:
                    raise ValueError('No se pudo determinar el plano del borde.')
                normal = axes[-1]
                err = float(abs((pts-center) @ normal).max())
                if err > model.settings.tolerance:
                    raise ValueError('El borde pendiente no es circular.')
                plane = Plane(center,normal,err,0.)
            result.append(Chain(chain,owner,False,plane))
    return result


def _sphere_axis(s, chains):
    if not chains:
        return np.array([0.,0.,1.])
    # Full circles or small circles define a parallel directly.
    for ch in chains:
        n = ch.plane.normal
        if ch.ids[0] == ch.ids[-1] or abs((ch.plane.origin-s.origin)@n) > 1e-6:
            return n.copy()
    # Two meridians define a polar direction for a spherical lune.
    cross = np.cross(chains[0].plane.normal,chains[-1].plane.normal)
    if np.linalg.norm(cross) < 1e-8:
        raise ValueError('Eje polar ambiguo.')
    return cross/np.linalg.norm(cross)


def _trim_arc(points, s, axis, x, y, height, radius):
    d = points-s.origin
    v = d - (d@axis)[:,None]*axis
    lengths = np.linalg.norm(v,axis=1)
    if lengths.min() < 1e-10:
        raise ValueError('Un arco atraviesa el polo.')
    angles = _angles(v,x,y)
    span = angles[-1]-angles[0]
    if abs(span) < .01 or np.sum(abs(np.diff(angles))) > abs(span)+1e-4:
        raise ValueError('El recorte circular retrocede o está incompleto.')
    q = s.origin+height*axis+v*(radius/lengths)[:,None]
    return angles, float(np.linalg.norm(points-q,axis=1).max())


def quadric_patch(model,k,app,part,xyz):
    s = model.regions[k].surface
    chains = _chains(model,k)
    cone = s.kind == 'cone'
    points = model.points[np.unique(model.faces[model.regions[k].indices])]
    axis = s.axis if cone else _sphere_axis(s,chains)
    height = (points-s.origin) @ axis
    vec = lambda p: app.Vector(*p.tolist())
    support = part.Cone() if cone else part.Sphere()
    support.Center = vec(s.origin)
    support.Axis = vec(axis)
    support.Radius = float(s.radius)
    if cone:
        support.SemiAngle = math.atan(s.slope)
    x = (_xyz(support.value(0.,0.))-s.origin)/s.radius
    y = np.cross(axis,x)
    ends, sides = [], []
    move = 0.
    for ch in chains:
        dot = float(axis @ ch.plane.normal)
        if abs(dot) < 1e-6:
            ch.axial = True
            sides.append(ch)
            continue
        if 1.-abs(dot) > 1e-12:
            raise ValueError('Este recorte requiere secciones circulares paralelas.')
        h = float((ch.plane.origin-s.origin) @ ch.plane.normal/dot)
        radius = s.radius_at(h) if cone else math.sqrt(max(0.,s.radius**2-h*h))
        if radius <= 1e-9:
            raise ValueError('El recorte coincide con una singularidad.')
        angles, shift = _trim_arc(model.points[ch.ids],s,axis,x,y,h,radius)
        move = max(move,shift)
        ends.append((h,ch,angles))
    ends.sort(key=lambda t:t[0])
    if len(ends) > 2 or len(sides) not in (0,2):
        raise ValueError('Topología de recorte cónico o esférico no admitida.')
    if any((e.ids[0] == e.ids[-1]) == bool(sides) for e in chains):
        raise ValueError('Contorno incompatible con la periodicidad.')
    bounds = [h for h,_,_ in ends]
    # Only use a pole if the mesh actually reaches it. No extrapolated caps.
    tol = model.settings.tolerance
    if len(bounds) < 2:
        poles = [-s.radius/s.slope] if cone else [-s.radius,s.radius]
        for z in poles:
            if len(bounds) == 2:
                break
            if bounds and abs(bounds[0]-z) < 1e-8:
                continue
            pole = s.origin+axis*z
            distance = np.linalg.norm(points-pole,axis=1).min()
            if distance > tol and chains:
                from freeform_tools_brep_quality import TriangleSearch
                triangles = model.points[model.faces[model.regions[k].indices]]
                distance = TriangleSearch(triangles).distance(pole)
            # A closed sphere need not have a mesh vertex exactly at either pole.
            if (not chains and not cone and s.coverage > .95) or distance <= tol:
                bounds.append(z)
        bounds.sort()
    if len(bounds) != 2 or bounds[1]-bounds[0] <= 1e-8:
        raise ValueError('El recorte no acredita los extremos de la superficie.')
    if height.min() < bounds[0]-tol or height.max() > bounds[1]+tol:
        raise ValueError('La malla excede los límites del recorte.')
    if cone:
        parameters = [v/math.cos(s.semiangle) for v in bounds]
    else:
        parameters = [math.asin(float(np.clip(v/s.radius,-1.,1.))) for v in bounds]
    start, span = 0., 2*math.pi
    if sides:
        if not ends:
            raise ValueError('Sector sin arco de referencia.')
        _,rim,angles = ends[0]
        targets = []
        for ch in sides:
            pts = model.points[ch.ids]-s.origin
            radial = pts - (pts@axis)[:,None]*axis
            direction = np.cross(ch.plane.normal,axis)
            direction /= np.linalg.norm(direction)
            if direction @ radial.mean(axis=0) < 0:
                direction = -direction
            targets.append(math.atan2(direction@y,direction@x))
            move = max(move,float(abs(pts @ ch.plane.normal).max()))
            for vertex in (ch.ids[0],ch.ids[-1]):
                z = min(bounds,key=lambda v:abs(v-(model.points[vertex]-s.origin)@axis))
                radius = max(0.,s.radius_at(z)) if cone else math.sqrt(max(0.,s.radius**2-z*z))
                xyz[vertex] = s.origin+z*axis+radius*direction
                move = max(move,float(np.linalg.norm(xyz[vertex]-model.points[vertex])))
        first_id = rim.ids[0 if angles[0] < angles[-1] else -1]
        first = next(i for i,ch in enumerate(sides) if first_id in (ch.ids[0],ch.ids[-1]))
        start, span = targets[first], (targets[1-first]-targets[first])%(2*math.pi)
    for h,ch,angles in ends:
        if abs(span-abs(angles[-1]-angles[0]))*s.radius > 3*tol:
            raise ValueError('El arco no cubre el sector observado.')
    if move > tol:
        raise ValueError('Los extremos analíticos superan la tolerancia.')
    face = support.toShape(float(start),float(start+span),*parameters)
    if face.isNull() or not face.isValid() or type(face.Surface).__name__.lower() != s.kind:
        raise ValueError('El soporte analítico recortado no es válido.')
    u,v = start+.5*span, sum(parameters)*.5
    radial = _xyz(face.valueAt(u,v))-s.origin
    if cone:
        radial -= axis*(axis@radial)
    if (face.normalAt(u,v).dot(vec(radial)) < 0) != s.inward:
        face.reverse()
    effective = [e for e in face.Edges if e.Length > 1e-9]
    if len(effective) != len(chains)+(0 if sides else 1):
        raise ValueError('El número de aristas analíticas no coincide.')
    for h,ch,_ in ends:
        # Parallel arcs have constant axial coordinate, unlike meridians.
        def error(e):
            return max(abs((_xyz(v)-s.origin)@axis-h) for v in e.discretize(Number=5))
        edge = min(effective,key=error)
        if error(edge) > 1e-7:
            raise ValueError('El arco recuperado no coincide con su paralelo.')
        ch.edge = edge
        effective.remove(edge)
    for ch in sides:
        def distance(e):
            return max(abs((_xyz(v)-ch.plane.origin)@ch.plane.normal) for v in e.discretize(Number=5))
        edge = min(effective,key=distance)
        if distance(edge) > 1e-7:
            raise ValueError('El borde lateral no coincide con su plano.')
        ch.edge = edge
        effective.remove(edge)
    return Patch(face,chains,move)
