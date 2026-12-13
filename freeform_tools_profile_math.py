"""Pure geometry for normal sections along a spatial path."""
import math
EPS=1e-8
MODES=('Porcentaje','Distancia')
REFERENCES=('Z global','Y global','X global')
AXES=((0.,0.,1.),(0.,1.,0.),(1.,0.,0.))

def add(a,b): return tuple(x+y for x,y in zip(a,b))
def sub(a,b): return tuple(x-y for x,y in zip(a,b))
def mul(a,k): return tuple(x*k for x in a)
def dot(a,b): return sum(x*y for x,y in zip(a,b))
def cross(a,b): return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def norm(a): return math.sqrt(dot(a,a))
def unit(a):
    n=norm(a)
    if not math.isfinite(n) or n<EPS: raise ValueError('Tangente nula o indefinida.')
    return mul(a,1/n)

def frame(tangent,reference=REFERENCES[0],roll=0.):
    """Right-handed section frame, local Z tangent, local Y projected reference."""
    z=unit(tangent); ref=AXES[REFERENCES.index(reference)]
    y=sub(ref,mul(z,dot(ref,z))); fallback=norm(y)<1e-6
    if fallback:
        ref=min(AXES,key=lambda a:abs(dot(a,z))); y=sub(ref,mul(z,dot(ref,z)))
    y=unit(y); x=unit(cross(y,z)); y=cross(z,x)
    r=math.radians(roll); c,s=math.cos(r),math.sin(r)
    return add(mul(x,c),mul(y,s)),add(mul(y,c),mul(x,-s)),z,fallback

def station(lengths,mode,value):
    if not lengths or any(not math.isfinite(v) or v<=EPS for v in lengths): raise ValueError('Trayectoria vacía o con aristas degeneradas.')
    total=sum(lengths)
    if mode not in MODES or not math.isfinite(value): raise ValueError('Posición no válida.')
    d=total*value/100. if mode==MODES[0] else value
    if d < -EPS or d > total+EPS: raise ValueError('La posición está fuera de la longitud de la trayectoria.')
    d=min(total,max(0.,d)); remain=d
    for i,L in enumerate(lengths):
        if remain < L-EPS or i==len(lengths)-1: return i,min(L,max(0.,remain)),d,total
        remain=max(0.,remain-L)
    raise AssertionError('station')

def chain_directions(ends,first_reversed=False,tolerance=1e-6):
    """Follow ordered edge endpoints, resolving parameter direction by connectivity."""
    if not ends: raise ValueError('No hay aristas.')
    for first in (bool(first_reversed),not bool(first_reversed)):
        flags=[first]; prev=ends[0][0 if first else 1]
        for a,b in ends[1:]:
            if norm(sub(prev,a))<=tolerance: flags.append(False); prev=b
            elif norm(sub(prev,b))<=tolerance: flags.append(True); prev=a
            else: break
        if len(flags)==len(ends):
            start=ends[0][1 if first else 0]
            if norm(sub(start,prev))<=tolerance: raise ValueError('Esta beta admite trayectorias abiertas, no cerradas.')
            return flags
    raise ValueError('Las aristas no forman una cadena continua ordenada.')

ANCHORS=('Origen local','Centro de caja envolvente','Centroide de área','Coordenadas XY','Vértice del sketch')

def anchor_xy(mode, bounds=None, centroid=None, custom=(0.,0.), vertex=None):
    if mode==ANCHORS[0]: p=(0.,0.)
    elif mode==ANCHORS[1]:
        if bounds is None: raise ValueError('Falta la caja envolvente.')
        xmin,xmax,ymin,ymax=bounds; p=((xmin+xmax)/2,(ymin+ymax)/2)
    elif mode==ANCHORS[2]: p=centroid
    elif mode==ANCHORS[3]: p=custom
    elif mode==ANCHORS[4]: p=vertex
    else: raise ValueError('Modo de anclaje desconocido.')
    if p is None or len(p)!=2 or not all(math.isfinite(v) for v in p): raise ValueError('Punto de anclaje no válido.')
    return tuple(p)

def profile_origin(point,x,y,anchor,offset):
    """World origin of original local XY geometry; offset follows rolled axes."""
    if not all(math.isfinite(v) for v in (*anchor,*offset)): raise ValueError('Desplazamiento no válido.')
    return add(point,add(mul(x,offset[0]-anchor[0]),mul(y,offset[1]-anchor[1])))
