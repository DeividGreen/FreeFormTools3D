"""Constant-distance convex polygon inset, and topology-preserving blind recess."""
import math
from freeform_tools_solid_math import sub,dot,cross,norm,normal,planar_convex,edges
from freeform_tools_analytic_extrude_core import plane_member


def inset_ring(points, distance):
    p=list(points); loop=tuple(range(len(p)))
    if len(p)<3 or not planar_convex(p,loop): raise ValueError('Inset requiere una cara plana convexa de aristas rectas.')
    if not math.isfinite(distance) or distance<1e-5: raise ValueError('La distancia interior debe ser positiva.')
    n=normal(p,loop)
    dirs=[]; inward=[]
    for i,j in edges(loop):
        v=sub(p[j],p[i]); u=tuple(x/norm(v) for x in v); dirs.append(u); inward.append(cross(n,u))
    new=[]
    for i,a in enumerate(p):
        u,v=inward[i-1],inward[i]; den=1+dot(u,v)
        if den<1e-10: raise ValueError('Ángulo de esquina degenerado.')
        new.append(tuple(x+distance*(y+z)/den for x,y,z in zip(a,u,v)))
    tol=max(1e-8,distance*1e-8)
    if any(dot(sub(q,a),v)<distance-tol for q in new for a,v in zip(p,inward)) or any(dot(sub(new[j],new[i]),dirs[i])<=tol for i,j in edges(loop)):
        raise ValueError('Inset demasiado grande: las aristas interiores se cruzan o desaparecen.')
    if not planar_convex(new,loop): raise ValueError('El contorno interior degenera.')
    return new


def inset(cad,source,index,points,distance):
    return inset_from_contours(cad,source,index,points,inset_ring(points,distance))

def inset_from_contours(cad,source,index,points,inner):
    original=cad.faces(source)
    if not 0<=index<len(original): raise ValueError('Cara no encontrada.')
    origin,n,area=cad.cap_data(original[index]); p=list(points); q=list(inner)
    if not plane_member(p,origin,n): raise ValueError('El contorno no está en la cara seleccionada.')
    loop=tuple(range(len(p)))
    if dot(normal(p,loop),n)<0: p.reverse(); q.reverse()
    cap=cad.polygon(q)
    ring=[cad.polygon([p[i],p[j],q[j],q[i]]) for i,j in edges(loop)]
    result=cad.close(original[:index]+original[index+1:]+ring+[cap])
    if not math.isclose(cad.volume(source),cad.volume(result),rel_tol=.002,abs_tol=1e-6): raise ValueError('Inset no conserva el volumen.')
    return result


def recess(cad,source,index,depth):
    if not math.isfinite(depth) or not 1e-5<=depth<=1e8: raise ValueError('Profundidad no válida.')
    original=cad.faces(source)
    if not 0<=index<len(original): raise ValueError('Cara no encontrada.')
    face=original[index]; origin,n,area=cad.cap_data(face)
    if hasattr(cad,'local_sweep'):return cad.local_sweep(source,index,n,-depth)
    tool=cad.prism(face,tuple(-depth*x for x in n)); expected=area*depth
    if not math.isclose(cad.volume(tool),expected,rel_tol=2e-6,abs_tol=1e-6): raise ValueError('Volumen del vaciado no coherente.')
    cad.contained(source,tool,expected)
    # The cavity must not touch any original face below the entrance plane.
    for i,f in enumerate(original):
        if i!=index: cad.entrance_contact_only(f,tool,origin,n)
    new=cad.faces(tool)
    base=[i for i,f in enumerate(new) if cad.is_plane(f) and plane_member(cad.points(f),origin,n)]
    if len(base)!=1: raise ValueError('No se pudo identificar la boca del vaciado.')
    result=cad.close(original[:index]+original[index+1:]+[cad.reversed(f) for i,f in enumerate(new) if i!=base[0]])
    remaining=cad.volume(source)-expected
    if remaining<=1e-9 or not math.isclose(cad.volume(result),remaining,rel_tol=.002,abs_tol=1e-6): raise ValueError('El volumen del vaciado no coincide con el previsto.')
    return result
