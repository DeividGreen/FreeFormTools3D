"""One-shot endpoint tangent editing for open clamped B-splines."""
import math
from freeform_tools_interpolation_math import xyz, normalized, TOL
from freeform_tools_math import check_new_point


def endpoint_data(points):
    p=[xyz(q) for q in points]
    if len(p)<3: raise ValueError('Se necesitan al menos tres polos para cambiar tangencias sin mover los extremos.')
    result=[]
    for a,b in ((p[0],p[1]),(p[-2],p[-1])):
        v=tuple(y-x for x,y in zip(a,b))
        result.append((normalized(v),math.dist(a,b)))
    return result


def adjust_poles(points,start=None,end=None):
    """Each optional setting is (forward direction, handle length in mm)."""
    p=[xyz(q) for q in points]
    endpoint_data(p)
    q=p[:]; updates={}
    for index,anchor,sign,setting in ((1,p[0],1,start),(len(p)-2,p[-1],-1,end)):
        if setting is None: continue
        direction,length=setting
        u=normalized(direction); length=float(length)
        if not math.isfinite(length) or length<=TOL: raise ValueError('La distancia entre polos debe ser mayor que 0,000001 mm.')
        target=tuple(a+sign*length*b for a,b in zip(anchor,u))
        if index in updates and math.dist(updates[index],target)>TOL:
            raise ValueError('Con tres polos, las dos tangentes comparten el polo central. Modifica un extremo cada vez o indica direcciones y distancias compatibles.')
        updates[index]=target
    for i,target in updates.items():
        if math.dist(p[i],target)>1e-10: q[i]=target
    validated=[]
    for point in q:
        check_new_point(validated,point); validated.append(point)
    return q
