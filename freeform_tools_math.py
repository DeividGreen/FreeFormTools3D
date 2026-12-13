"""Independent numeric functions, in mm and viewport pixels."""
import math

def dot(a, b):
    return sum(x*y for x,y in zip(a,b))

def sub(a,b):
    return tuple(x-y for x,y in zip(a,b))

def axis_parameter(origin, axis, ray_a, ray_b):
    """Closest point on axis to a sight line; axis must be unit length."""
    d = sub(ray_b, ray_a)
    norm = math.sqrt(dot(d,d))
    if norm < 1e-12:
        return None
    d = tuple(x/norm for x in d)
    w = sub(ray_a, origin)
    c = dot(axis,d)
    den = 1-c*c
    if den < 0.005:
        return None
    return (dot(axis,w)-c*dot(d,w))/den

def segment_distance(p,a,b):
    v = sub(b,a)
    n = dot(v,v)
    if n < 1e-12:
        return float('inf'),0
    t = dot(sub(p,a),v)/n
    q = tuple(x+min(1,max(0,t))*y for x,y in zip(a,v))
    return math.sqrt(dot(sub(p,q),sub(p,q))),t

def chain_segments(edges, tolerance=1e-6):
    """Order straight connected segments; reject branches, cycles, disconnects."""
    nodes=[]
    links=[]
    def index(p):
        for i,q in enumerate(nodes):
            v=sub(p,q)
            if dot(v,v)<=tolerance*tolerance:
                return i
        nodes.append(tuple(p)); links.append([])
        return len(nodes)-1
    for a,b in edges:
        i,j=index(a),index(b)
        if i==j or j in links[i]:
            raise ValueError('Segmento nulo o duplicado.')
        links[i].append(j); links[j].append(i)
    ends=[i for i,n in enumerate(links) if len(n)==1]
    if len(ends)!=2 or any(len(n)>2 or not n for n in links):
        raise ValueError('Se requiere una cadena abierta, sin ramificaciones.')
    order=[]; last=None; current=ends[0]
    while current is not None:
        if current in order:
            raise ValueError('Ciclo no admitido.')
        order.append(current)
        choices=[j for j in links[current] if j!=last]
        last,current=current,choices[0] if choices else None
    if len(order)!=len(nodes):
        raise ValueError('Hay segmentos desconectados.')
    return [nodes[i] for i in order]


def arrow_rotation(index):
    """Axis-angle (radians) rotating the default +Y cone to X, Y, Z."""
    return (((0.,0.,1.), -math.pi/2),
            ((0.,1.,0.), 0.),
            ((1.,0.,0.), math.pi/2))[index]


def plane_point(ray_a, ray_b, normal_index, offset, step=0.):
    """Intersect an infinite viewport sight line with a global axis plane."""
    d = sub(ray_b, ray_a)
    norm = math.sqrt(dot(d,d))
    if norm < 1e-12 or abs(d[normal_index])/norm < .01:
        return None
    t = (offset-ray_a[normal_index])/d[normal_index]
    p = [a+t*v for a,v in zip(ray_a,d)]
    if step > 0:
        p = [round(v/step)*step if i != normal_index else v for i,v in enumerate(p)]
    p[normal_index] = offset
    return tuple(p) if all(math.isfinite(v) and abs(v)<=1e8 for v in p) else None


def absolute_point(values, last, relative):
    base = last if relative and last is not None else (0.,0.,0.)
    p = tuple(a+b for a,b in zip(values,base))
    if not all(math.isfinite(v) and abs(v)<=1e8 for v in p):
        raise ValueError('Coordenadas fuera de rango.')
    return p


def check_new_point(points, p, tolerance=1e-6):
    if any(not math.isfinite(v) or abs(v)>1e8 for v in p):
        raise ValueError('Coordenadas fuera de rango.')
    if any(dot(sub(p,q),sub(p,q)) < tolerance*tolerance for q in points):
        raise ValueError('El punto coincide con otro nodo de la trayectoria abierta.')
    return p


def view_plane(direction, previous=2, threshold=.999):
    """Use a principal plane only for a nearly axis-aligned camera."""
    length=math.sqrt(dot(direction,direction))
    if length < 1e-12: return previous
    axis=max(range(3),key=lambda i: abs(direction[i]))
    return axis if abs(direction[axis])/length >= threshold else previous


def remove_node(points,index):
    if len(points)<=2: raise ValueError('La trayectoria debe conservar al menos dos vértices.')
    if not 0<=index<len(points): raise ValueError('Vértice no válido.')
    return list(points[:index])+list(points[index+1:])


def insert_node(points,index,fraction=.5):
    if not 0<=index<len(points)-1: raise ValueError('Segmento no válido.')
    if not 0<fraction<1: raise ValueError('El porcentaje debe estar entre 0 y 100.')
    a,b=points[index:index+2]
    p=tuple(x+(y-x)*fraction for x,y in zip(a,b))
    check_new_point(points,p)
    return list(points[:index+1])+[p]+list(points[index+1:])


def group_center(points, indices):
    """Centroid of selected nodes, independent of selection order."""
    ids = sorted(set(indices))
    if not ids or any(i < 0 or i >= len(points) for i in ids):
        raise ValueError('Selección de vértices no válida.')
    return tuple(math.fsum(points[i][axis] for i in ids)/len(ids) for axis in range(3))


def translate_nodes(points, indices, delta):
    """Translate only the selected nodes; no mutation of input coordinates."""
    ids = set(indices)
    if not ids or any(i < 0 or i >= len(points) for i in ids):
        raise ValueError('Selección de vértices no válida.')
    result = [tuple(a+b for a,b in zip(p,delta)) if i in ids else tuple(p)
              for i,p in enumerate(points)]
    if any(not math.isfinite(v) or abs(v)>1e8 for p in result for v in p):
        raise ValueError('Coordenadas fuera de rango.')
    return result



def influence_weights(points, indices, radius=0., falloff='smooth'):
    """Weights from nearest selected original node, in global 3D mm."""
    ids=set(indices)
    group_center(points, ids)  # validates indices
    if not math.isfinite(radius) or radius<0 or falloff not in ('smooth','linear'):
        raise ValueError('Radio o tipo de influencia no válido.')
    weights=[]
    for i,p in enumerate(points):
        if i in ids: weights.append(1.); continue
        if radius==0: weights.append(0.); continue
        distance=min(math.dist(p,points[j]) for j in ids)
        t=max(0.,1.-distance/radius)
        weights.append(t*t*(3.-2.*t) if falloff=='smooth' else t)
    return weights


def transform_nodes(points, indices, delta=(0.,0.,0.), angles=(0.,0.,0.),
                    factors=(1.,1.,1.), radius=0., falloff='smooth'):
    """Scale about centroid, rotate around global X then Y then Z, then translate.
    For neighbors, interpolate scale, Euler angles and translation by influence.
    Input coordinates are immutable; weights always use the starting geometry.
    """
    pivot=group_center(points,indices)
    if len(delta)!=3 or len(angles)!=3 or len(factors)!=3 or not all(math.isfinite(v) for v in (*delta,*angles,*factors)) or any(v<=0 for v in factors):
        raise ValueError('Transformación no válida; los factores deben ser positivos.')
    weights=influence_weights(points,indices,radius,falloff)
    result=[]
    for p,w in zip(points,weights):
        if w==0: result.append(tuple(p)); continue
        # Preserve translation-only behavior, avoiding unnecessary roundoff.
        if angles==(0.,0.,0.) and factors==(1.,1.,1.):
            q=tuple(v+w*d for v,d in zip(p,delta))
        else:
            x,y,z=tuple((a-b)*(1.+w*(s-1.)) for a,b,s in zip(p,pivot,factors))
            a,b,c=(math.radians(v*w) for v in angles)
            y,z=y*math.cos(a)-z*math.sin(a),y*math.sin(a)+z*math.cos(a)
            x,z=x*math.cos(b)+z*math.sin(b),-x*math.sin(b)+z*math.cos(b)
            x,y=x*math.cos(c)-y*math.sin(c),x*math.sin(c)+y*math.cos(c)
            q=tuple(v+b+w*d for v,b,d in zip((x,y,z),pivot,delta))
        result.append(q)
    if any(not math.isfinite(v) or abs(v)>1e8 for p in result for v in p):
        raise ValueError('Coordenadas fuera de rango.')
    return result


def align_nodes(points, indices, screen_normal, anchor='middle'):
    """Set equal projected screen coordinate along a world-space unit normal.
    'first' and 'last' refer to trajectory order, not click order. Preserve
    both the other screen coordinate and the camera-depth coordinate.
    """
    ids=tuple(sorted(set(indices)))
    if len(ids)!=2 or ids[0]<0 or ids[-1]>=len(points):
        raise ValueError('Selecciona exactamente dos vértices de la misma trayectoria.')
    if anchor not in ('first','middle','last'):
        raise ValueError('Referencia no válida.')
    n=tuple(screen_normal)
    if len(n)!=3 or not all(math.isfinite(x) for x in n):
        raise ValueError('Orientación de vista no válida.')
    norm=math.sqrt(dot(n,n))
    if norm<1e-12: raise ValueError('Orientación de vista no válida.')
    n=tuple(x/norm for x in n)
    a,b=(dot(points[i],n) for i in ids)
    target={'first':a,'middle':(a+b)/2.,'last':b}[anchor]
    result=[tuple(p) for p in points]
    for i,c in zip(ids,(a,b)):
        result[i]=tuple(x+(target-c)*v for x,v in zip(points[i],n))
    checked=[]
    for p in result:
        check_new_point(checked,p); checked.append(p)
    return result


def resize_edge(points, index, length, anchor='middle'):
    """Change a straight segment's length, preserving its oriented 3D axis.
    Only nodes index/index+1 may move; first/last follow trajectory order.
    """
    if not isinstance(index,int) or index<0 or index+1>=len(points):
        raise ValueError('Segmento no válido.')
    if anchor not in ('first','middle','last'):
        raise ValueError('Referencia no válida.')
    if not math.isfinite(length) or length<1e-6:
        raise ValueError('La longitud debe ser positiva (mínimo 0,000001 mm).')
    a,b=points[index:index+2]
    d=sub(b,a); original=math.hypot(*d)
    if not math.isfinite(original) or original<1e-6:
        raise ValueError('La arista original es demasiado corta o no válida.')
    result=[tuple(p) for p in points]
    if length==original: return result
    change=length-original
    move=tuple(v/original*change for v in d)
    if anchor!='first':
        result[index]=tuple(x-v*(.5 if anchor=='middle' else 1.) for x,v in zip(a,move))
    if anchor!='last':
        result[index+1]=tuple(x+v*(.5 if anchor=='middle' else 1.) for x,v in zip(b,move))
    checked=[]
    for p in result:
        check_new_point(checked,p); checked.append(p)
    return result
