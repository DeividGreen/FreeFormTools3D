"""Outward extrusion of a single convex planar face; retain the base ring."""
import math
from freeform_tools_solid_math import validate_base, normal, edges, cross, sub, dot, planar_convex, reconstruction, reconstruction_volume, MODES

def face_loop(loops, ids):
    candidates=[f for f in loops if set(f)==set(ids)]
    if len(candidates)!=1:
        raise ValueError('Selecciona una cara poligonal completa del sólido, no una parte triangulada.')
    return candidates[0]

def check_extrude_source(points,loops,ids,allow_ruled=False):
    loops=validate_base(points,loops,allow_ruled=allow_ruled)
    face=face_loop(loops,ids)
    if not planar_convex(points,face):
        raise ValueError('La cara seleccionada debe ser plana y convexa, sin vértices colineales. Las otras caras pueden ser regladas.')
    return loops,face


def extrude_face(points, loops, ids, distance, scale=1., allow_ruled=False):
    if not math.isfinite(distance) or not 1e-5<=distance<=1e8:
        raise ValueError('La distancia de extrusión exterior debe ser positiva.')
    if not math.isfinite(scale) or not .001<=scale<=1000.:
        raise ValueError('El factor de escala debe ser positivo.')
    points=list(points); loops,face=check_extrude_source(points,loops,ids,allow_ruled)
    n=normal(points,face)
    if len(points)+len(face)>500 or len(loops)+len(face)>500:
        raise ValueError('La extrusión supera el límite de 500 vértices o caras.')
    center=tuple(sum(points[i][j] for i in face)/len(face) for j in range(3))
    new=tuple(range(len(points),len(points)+len(face)))
    for i in face:
        points.append(tuple(center[j]+scale*(points[i][j]-center[j])+distance*n[j] for j in range(3)))
    mapping=dict(zip(face,new)); result=[f for f in loops if f!=face]+[new]
    result += [(a,b,mapping[b],mapping[a]) for a,b in edges(face)]
    result=validate_base(points,result,allow_ruled=allow_ruled)
    # Frustum volume (homothetic cap) is exact. Reject orientation mistakes.
    old=points[:new[0]]; a=old[face[0]]
    area=sum(dot(cross(sub(old[face[i]],a),sub(old[face[i+1]],a)),n)/2 for i in range(1,len(face)-1))
    expected=editable_volume(old,loops)+area*distance*(1+scale+scale*scale)/3
    if not math.isclose(editable_volume(points,result),expected,rel_tol=1e-8,abs_tol=1e-6):
        raise ValueError('El volumen de la extrusión no es coherente.')
    return points,result,new


def editable_volume(points,loops):
    return reconstruction_volume(points,reconstruction(points,loops,MODES[1]))
