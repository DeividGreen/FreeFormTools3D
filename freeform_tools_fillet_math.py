"""Exact circular fillet geometry for an open 3D polyline (no FreeCAD dependency)."""
import math
from freeform_tools_math import dot, sub

EPS=1e-6

def add(a,b): return tuple(x+y for x,y in zip(a,b))
def mul(a,k): return tuple(x*k for x in a)
def norm(a): return math.sqrt(dot(a,a))
def unit(a):
    n=norm(a)
    if n<=EPS: raise ValueError('Segmento demasiado corto.')
    return mul(a,1/n)

def corner(a,b,c,r):
    """Return entry, arc midpoint, exit, center and tangent setback."""
    if not math.isfinite(r) or r<=0: raise ValueError('El radio debe ser positivo.')
    u,v=unit(sub(a,b)),unit(sub(c,b))
    s=norm(add(u,v))/2; q=norm(sub(u,v))/2  # cos(theta/2), sin(theta/2)
    if s<1e-7: raise ValueError('Los segmentos están alineados: no hay esquina que redondear.')
    if q<1e-7: raise ValueError('La trayectoria vuelve sobre sí misma: no se puede redondear.')
    t=r*s/q
    bis=unit(add(u,v))
    center=add(b,mul(bis,r/q))
    # 1/q - 1 = s²/(q*(1+q)); avoids cancellation for nearly straight corners.
    mid=add(b,mul(bis,r*s*s/(q*(1+q))))
    return add(b,mul(u,t)),mid,add(b,mul(v,t)),center,t

def plan(points,radii):
    """Ordered exact line and arc specifications. Reject overlapping trims."""
    pts=[tuple(map(float,p)) for p in points]; rs=list(map(float,radii)); n=len(pts)
    if n<3 or len(rs)!=n: raise ValueError('Ha cambiado el número de nodos de la trayectoria de control.')
    if any(len(p)!=3 or not all(map(math.isfinite,p)) for p in pts): raise ValueError('Coordenadas no válidas.')
    if any(not math.isfinite(r) or r<0 for r in rs) or rs[0]!=0 or rs[-1]!=0: raise ValueError('Solo los nodos interiores admiten radios positivos.')
    corners={}; trims=[0.]*n
    for i,r in enumerate(rs):
        if r:
            try: corners[i]=corner(pts[i-1],pts[i],pts[i+1],r)
            except ValueError as e: raise ValueError(f'Nodo {i+1}: {e}') from e
            trims[i]=corners[i][-1]
    for i in range(n-1):
        length=norm(sub(pts[i+1],pts[i]))
        if length-trims[i]-trims[i+1]<=EPS:
            raise ValueError(f'Radio excesivo en segmento {i+1}–{i+2}: los redondeos necesitan más longitud disponible. Reduce el radio.')
    result=[]; start=pts[0]
    for i in range(1,n):
        if i in corners:
            a,m,b,_,_=corners[i]
            result.append(('line',start,a)); result.append(('arc',a,m,b)); start=b
        else:
            result.append(('line',start,pts[i])); start=pts[i]
    return result

def radius_limit(points,radii,i):
    if not 0<i<len(points)-1: raise ValueError('Selecciona un vértice intermedio.')
    rs=list(radii); rs[i]=0.; plan(points,rs)
    def trim(j):
        return corner(points[j-1],points[j],points[j+1],rs[j])[-1] if rs[j] else 0.
    k=corner(points[i-1],points[i],points[i+1],1.)[-1]
    available=min(norm(sub(points[i],points[i-1]))-trim(i-1),norm(sub(points[i+1],points[i]))-trim(i+1))
    return max(0.,(available-2*EPS)/k)

# Keep dependency checks usable independently of the FreeCAD runtime.
TYPE='FFT3D_RoundedWire'
def is_rounded(o):
    return getattr(getattr(o,'Proxy',None),'Type',None)==TYPE and 'ControlPolygon' in getattr(o,'PropertiesList',())
def linked_rounds(wire):
    return [o for o in getattr(wire,'InList',()) if is_rounded(o) and o.ControlPolygon==wire]
def validate_rounds(wire,points):
    for obj in linked_rounds(wire): plan(points,obj.Radii)

def arc_node(points,radii,samples,tol=1e-5):
    """Associate an actual circular edge to its source corner by three points.

    Endpoints may be reversed by the CAD kernel. Never guess from edge numbering.
    All coordinates must be expressed in the same frame.
    """
    if len(samples)!=3: raise ValueError('Se necesitan tres puntos del arco.')
    plan(points,radii)
    a,m,b=samples
    def close(p,q): return norm(sub(p,q))<=tol
    found=[]
    for i,r in enumerate(radii):
        if not r: continue
        x,y,z,_,_=corner(points[i-1],points[i],points[i+1],r)
        if close(m,y) and ((close(a,x) and close(b,z)) or (close(a,z) and close(b,x))): found.append(i)
    if len(found)!=1:
        raise ValueError('No se puede asociar el arco a un único nodo. Selecciona la trayectoria en el árbol para elegir el radio por nodo.')
    return found[0]


def radius_entries(radii):
    return [f'Nodo {i+1} — R {r:.6f} mm' if r else f'Nodo {i+1} — sin redondeo' for i,r in enumerate(radii) if 0<i<len(radii)-1]
