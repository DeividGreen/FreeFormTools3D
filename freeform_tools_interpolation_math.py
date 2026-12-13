"""Validation and direction selection for interpolating curves (no FreeCAD dependency)."""
import math

TYPE='FFT3D_InterpolatedSpline'
MODES=('Automática','Según segmento','Vector XYZ')
TOL=1e-6

def xyz(p):
    return (float(p.x),float(p.y),float(p.z)) if hasattr(p,'x') else tuple(map(float,p))

def normalized(p):
    p=xyz(p)
    if len(p)!=3 or not all(math.isfinite(x) for x in p): raise ValueError('Vector de tangencia no válido.')
    n=math.hypot(*p)
    if n<=TOL: raise ValueError('El vector de tangencia debe ser distinto de cero.')
    return tuple(x/n for x in p)

def prepare(points,start_mode=MODES[0],end_mode=MODES[0],start=(1,0,0),end=(1,0,0)):
    pts=[xyz(p) for p in points]
    if len(pts)<3: raise ValueError('Se necesitan al menos tres puntos de paso.')
    for i,p in enumerate(pts):
        if len(p)!=3 or not all(math.isfinite(x) for x in p): raise ValueError('Coordenadas XYZ no válidas.')
        if any(math.dist(p,q)<=TOL for q in pts[:i]): raise ValueError('Los puntos de paso deben ser distintos.')
    dirs=[]
    for mode,manual,a,b in ((start_mode,start,pts[0],pts[1]),(end_mode,end,pts[-2],pts[-1])):
        if mode not in MODES: raise ValueError('Modo de tangencia desconocido.')
        if mode==MODES[0]: dirs.append(None)
        elif mode==MODES[1]: dirs.append(normalized(tuple(y-x for x,y in zip(a,b))))
        else: dirs.append(normalized(manual))
    flags=[False]*len(pts); tangents=[(0.,0.,0.)]*len(pts)
    for i,d in zip((0,len(pts)-1),dirs):
        if d is not None: flags[i]=True; tangents[i]=d
    return pts,tangents,flags

def is_interpolated(obj):
    return getattr(getattr(obj,'Proxy',None),'Type',None)==TYPE and 'ControlPolygon' in getattr(obj,'PropertiesList',())

def linked_interpolated(wire):
    return [o for o in getattr(wire,'InList',()) if is_interpolated(o) and o.ControlPolygon==wire]
