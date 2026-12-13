"""Topology and deterministic faceting for editable polyhedral solids (no CAD imports)."""
import math
from collections import defaultdict, deque
from freeform_tools_math import check_new_point

def sub(a,b): return tuple(x-y for x,y in zip(a,b))
def dot(a,b): return sum(x*y for x,y in zip(a,b))
def cross(a,b): return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def norm(a): return math.hypot(*a)
def fan(loop): return [(loop[0],loop[i],loop[i+1]) for i in range(1,len(loop)-1)]
def edges(loop): return list(zip(loop,loop[1:]+loop[:1]))

def loop_from_edges(pairs):
    links=defaultdict(list)
    for a,b in pairs:
        if a==b: raise ValueError('Arista degenerada.')
        links[a].append(b); links[b].append(a)
    if len(links)<3 or any(len(v)!=2 or v[0]==v[1] for v in links.values()): raise ValueError('Contorno no simple.')
    start=min(links); loop=[start]; prev=start; curr=min(links[start])
    while curr!=start:
        if curr in loop: raise ValueError('Contorno no simple.')
        loop.append(curr); nxt=next(v for v in links[curr] if v!=prev); prev,curr=curr,nxt
    if len(loop)!=len(links): raise ValueError('Varios contornos en una cara.')
    return tuple(loop)

def normal(points,loop):
    a,b,c=(points[i] for i in loop[:3]); n=cross(sub(b,a),sub(c,a)); l=norm(n)
    if l<1e-10: raise ValueError('Cara degenerada o vértices consecutivos alineados.')
    return tuple(v/l for v in n)

def planar_convex(points,loop):
    n=normal(points,loop); a=points[loop[0]]
    if any(abs(dot(sub(points[i],a),n))>1e-7 for i in loop): return False
    for i,j,k in zip(loop,loop[1:]+loop[:1],loop[2:]+loop[:2]):
        if dot(cross(sub(points[j],points[i]),sub(points[k],points[j])),n)<=1e-10: return False
    return True

def volume(points,loops):
    origin=points[0]
    return sum(dot(sub(points[a],origin),cross(sub(points[b],origin),sub(points[c],origin))) for loop in loops for a,b,c in fan(loop))/6.

def orient(points,loops,volume_fn=volume):
    loops=[tuple(f) for f in loops]; uses=defaultdict(list)
    for i,f in enumerate(loops):
        if len(f)<3 or len(set(f))!=len(f) or any(j<0 or j>=len(points) for j in f): raise ValueError('Topología de cara no válida.')
        for a,b in edges(f): uses[tuple(sorted((a,b)))].append((i,a<b))
    if not loops or any(len(v)!=2 for v in uses.values()) or set(j for f in loops for j in f)!=set(range(len(points))): raise ValueError('Se requiere una envolvente cerrada y conexa.')
    adj=defaultdict(list)
    for (i,a),(j,b) in uses.values():
        adj[i].append((j,a==b)); adj[j].append((i,a==b))
    flips={0:False}; q=deque([0])
    while q:
        i=q.popleft()
        for j,flip in adj[i]:
            v=flips[i]^flip
            if j in flips:
                if flips[j]!=v: raise ValueError('Envolvente no orientable.')
            else: flips[j]=v; q.append(j)
    if len(flips)!=len(loops): raise ValueError('No se admiten envolventes interiores o separadas.')
    result=[tuple(reversed(f)) if flips[i] else f for i,f in enumerate(loops)]
    v=volume_fn(points,result)
    if abs(v)<=1e-9: raise ValueError('Volumen nulo.')
    return [tuple(reversed(f)) for f in result] if v<0 else result

def validate_base(points,loops,allow_ruled=False):
    checked=[]
    for p in points: check_new_point(checked,p); checked.append(p)
    if allow_ruled:
        result=orient(points,loops,lambda p,f: reconstruction_volume(p,ruled_plan(p,f)))
        reconstruction(points,result,MODES[1])
        return result
    result=orient(points,loops)
    if any(not planar_convex(points,f) for f in result): raise ValueError('Esta beta admite caras planas convexas sin agujeros ni vértices colineales.')
    return result

def facets(points,loops):
    checked=[]
    for p in points: check_new_point(checked,p); checked.append(p)
    result=[]
    for loop in loops:
        loop=tuple(loop)
        if planar_convex(points,loop): result.append(loop)
        else:
            # Fixed fan from the original polygon. Never move or insert vertices.
            for tri in fan(loop): normal(points,tri); result.append(tri)
    if volume(points,result)<=1e-9: raise ValueError('El volumen se ha anulado o invertido.')
    return result

# A quadrilateral is a tensor-product degree-(1,1) surface with exact
# straight boundary edges. Its UV order follows the oriented base loop.
MODES=('Triangulacion','Superficies regladas')

def bilinear_poles(points,loop):
    a,b,c,d=(points[i] for i in loop)
    return ((a,d),(b,c))

def bilinear_value(poles,u,v):
    a,d=poles[0]; b,c=poles[1]
    return tuple((1-u)*(1-v)*a[i]+u*(1-v)*b[i]+u*v*c[i]+(1-u)*v*d[i] for i in range(3))

def bilinear_normal(poles,u,v):
    a,d=poles[0]; b,c=poles[1]
    du=tuple((1-v)*(b[i]-a[i])+v*(c[i]-d[i]) for i in range(3))
    dv=tuple((1-u)*(d[i]-a[i])+u*(c[i]-b[i]) for i in range(3))
    return cross(du,dv)

def check_patch(poles):
    # Normal is affine in UV; positive projection at all four corners
    # guarantees a regular surface and a consistent projected orientation.
    n=bilinear_normal(poles,.5,.5); size=norm(n)
    if size<=1e-10: raise ValueError('Superficie cuadrangular degenerada.')
    unit=tuple(x/size for x in n)
    if any(dot(bilinear_normal(poles,u,v),unit)<=max(1e-10,size*1e-10) for u in (0.,1.) for v in (0.,1.)):
        raise ValueError('La cara cuadrangular se pliega o degenera. Reduce la deformación.')

def ruled_plan(points,loops):
    result=[]
    for i,loop in enumerate(loops):
        loop=tuple(loop)
        if planar_convex(points,loop): result.append((loop,False))
        elif len(loop)==4:
            check_patch(bilinear_poles(points,loop)); result.append((loop,True))
        else: raise ValueError('Cara %d: el modo reglado requiere cuatro vértices en las caras deformadas. Usa triangulación o reduce la deformación.'%(i+1))
    return result

def reconstruction(points,loops,mode=MODES[0]):
    if mode==MODES[0]: return [(f,False) for f in facets(points,loops)]
    if mode!=MODES[1]: raise ValueError('Modo de reconstrucción desconocido.')
    checked=[]
    for p in points: check_new_point(checked,p); checked.append(p)
    result=ruled_plan(points,loops)
    if reconstruction_volume(points,result)<=1e-9: raise ValueError('El volumen se ha anulado o invertido.')
    return result

def reconstruction_volume(points,plan):
    # Exact flux integral for planar polygons and bilinear patches.
    # Two-point Gauss in each parameter integrates the polynomial exactly.
    origin=points[0]; shifted=[sub(p,origin) for p in points]
    g=(.5-.5/math.sqrt(3),.5+.5/math.sqrt(3)); total=0.
    for loop,curved in plan:
        if not curved: total+=volume(shifted,[loop]); continue
        poles=bilinear_poles(shifted,loop)
        total+=sum(dot(bilinear_value(poles,u,v),bilinear_normal(poles,u,v)) for u in g for v in g)/12.
    return total
