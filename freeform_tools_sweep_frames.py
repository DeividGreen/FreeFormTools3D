"""Deterministic sampled section frames, independent of FreeCAD."""
import math
from freeform_tools_profile_math import add,sub,mul,dot,cross,norm,unit
LAWS=('Lineal','Suave','Progresiva')

def law(t,kind):
    if kind==LAWS[0]: return t
    if kind==LAWS[1]: return t*t*(3-2*t)
    if kind==LAWS[2]: return t*t
    raise ValueError('Ley de torsión desconocida.')

def project(v,z):
    q=sub(v,mul(z,dot(v,z)))
    if norm(q)<1e-7: raise ValueError('La dirección auxiliar es nula o paralela a la tangente.')
    return unit(q)

def rotate(v,axis,a):
    c,s=math.cos(a),math.sin(a)
    return add(add(mul(v,c),mul(cross(axis,v),s)),mul(axis,dot(axis,v)*(1-c)))

def transport(x,z0,z):
    d=max(-1.,min(1.,dot(z0,z))); axis=cross(z0,z); n=norm(axis)
    if d<-.999999: raise ValueError('Cambio de sentido de la tangente: suaviza la trayectoria.')
    return project(rotate(x,mul(axis,1/n),math.atan2(n,d)) if n>1e-10 else x,z)

def station_frames(samples,initial_x,guide_points=None,angle=0.,kind=LAWS[0]):
    """Samples: (fraction, point, tangent); return point and orthonormal XYZ frames.
    Initial X is independent of guide direction. Relative guide orientation is preserved.
    """
    if len(samples)<2 or not math.isfinite(angle) or abs(angle)>720: raise ValueError('Torsión fuera del intervalo ±720°.')
    z0=unit(samples[0][2]); x0=project(initial_x,z0); base=x0
    if guide_points is not None:
        if len(guide_points)!=len(samples): raise ValueError('Muestreo de guía incompleto.')
        g=project(sub(guide_points[0],samples[0][1]),z0)
        offset=math.atan2(dot(cross(g,x0),z0),dot(g,x0))
    result=[]
    for i,(t,p,tangent) in enumerate(samples):
        z=unit(tangent)
        if i and dot(z0,z)<math.cos(math.radians(25)):
            raise ValueError('Cambio brusco de tangente entre secciones. Suaviza la trayectoria o aumenta las secciones.')
        if guide_points is None:
            base=transport(base,z0,z)
            x=rotate(base,z,math.radians(angle*law(t,kind)))
        else:
            g=project(sub(guide_points[i],p),z)
            x=rotate(g,z,offset)
        x=project(x,z); y=cross(z,x)
        if result and dot(transport(result[-1][1],z0,z),x)<math.cos(math.radians(25)):
            raise ValueError('Giro excesivo entre secciones. Aumenta las secciones o suaviza la guía.')
        result.append((p,x,y,z)); z0=z
    return result

def count_sections(requested,angle=0.,kind=LAWS[0]):
    n=int(requested)
    if not 9<=n<=241: raise ValueError('Número de secciones: entre 9 y 241.')
    if not math.isfinite(angle) or abs(angle)>720: raise ValueError('Torsión fuera del intervalo ±720°.')
    # At most 6 degrees per interval even for progressive law (max derivative 2).
    return max(n,1+math.ceil(abs(angle)*(1 if kind==LAWS[0] else 2)/6))
