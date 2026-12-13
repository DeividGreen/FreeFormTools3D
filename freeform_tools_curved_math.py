"""Geometry independent helpers for BRep-preserving edit operations."""
import math
from freeform_tools_solid_math import dot, sub, normal, planar_convex, edges


def extrusion_ring(points, loop, outward, distance, factor):
    if not math.isfinite(distance) or not 1e-5 <= distance <= 1e8:
        raise ValueError('La distancia exterior debe ser positiva.')
    if not math.isfinite(factor) or not .001 <= factor <= 1000:
        raise ValueError('El factor de escala debe ser positivo.')
    if not planar_convex(points,loop):
        raise ValueError('La cara seleccionada debe ser plana y convexa, sin nodos colineales.')
    length=math.sqrt(dot(outward,outward))
    if length<1e-12: raise ValueError('Normal degenerada.')
    n=tuple(x/length for x in outward)
    if abs(dot(normal(points,loop),n))<1-1e-7: raise ValueError('Normal incompatible con la cara.')
    center=tuple(sum(points[i][j] for i in loop)/len(loop) for j in range(3))
    return [tuple(center[j]+factor*(points[i][j]-center[j])+distance*n[j] for j in range(3)) for i in loop]


def greville(knots,mults,degree):
    """Normalized Greville abscissae of a clamped, non-periodic basis."""
    if degree<1 or len(knots)!=len(mults) or len(knots)<2 or any(b<=a for a,b in zip(knots,knots[1:])) or mults[0]!=degree+1 or mults[-1]!=degree+1:
        raise ValueError('Se requiere una B-spline no periódica y de extremos sujetos.')
    if any(m<1 or m>degree for m in mults[1:-1]): raise ValueError('Multiplicidades interiores no admitidas.')
    expanded=[k for k,m in zip(knots,mults) for _ in range(m)]
    return [(sum(expanded[i+1:i+degree+1])/degree-knots[0])/(knots[-1]-knots[0]) for i in range(len(expanded)-degree-1)]


def blend_delta(a,b,c,d,u,v):
    return tuple((1-u)*(1-v)*a[j]+u*(1-v)*b[j]+u*v*c[j]+(1-u)*v*d[j] for j in range(3))


def offset_net(poles,ku,kv,mu,mv,du,dv,delta):
    """Add the bilinear displacement field exactly in the existing basis."""
    us=greville(ku,mu,du); vs=greville(kv,mv,dv)
    if len(poles)!=len(us) or any(len(row)!=len(vs) for row in poles): raise ValueError('Red de polos incompatible con los nudos.')
    return [[tuple(a+b for a,b in zip(p,blend_delta(*delta,u,v))) for p,v in zip(row,vs)] for row,u in zip(poles,us)]
