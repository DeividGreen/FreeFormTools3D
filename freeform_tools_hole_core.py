"""Conservative direct editing of a single, complete cylindrical through hole."""
import math
from dataclasses import dataclass

def add(a,b): return tuple(x+y for x,y in zip(a,b))
def sub(a,b): return tuple(x-y for x,y in zip(a,b))
def mul(a,k): return tuple(x*k for x in a)
def dot(a,b): return sum(x*y for x,y in zip(a,b))
def norm(a): return math.sqrt(dot(a,a))
def unit(a):
    n=norm(a)
    if n<1e-12 or not math.isfinite(n): raise ValueError('Dirección no válida.')
    return mul(a,1/n)
def near(a,b,tol=1e-6): return norm(sub(a,b))<=tol

def tangent_basis(axis):
    a=unit(axis); v=min(((1.,0.,0.),(0.,1.,0.),(0.,0.,1.)),key=lambda v:abs(dot(a,v)))
    u=unit(sub(v,mul(a,dot(v,a))))
    w=(a[1]*u[2]-a[2]*u[1],a[2]*u[0]-a[0]*u[2],a[0]*u[1]-a[1]*u[0])
    return u,w

@dataclass(frozen=True)
class Hole:
    side:int
    caps:tuple
    wires:tuple
    centers:tuple
    axis:tuple
    radius:float
    height:float


def inspect(cad,source,kind,index):
    faces=cad.faces(source)
    if kind=='edge':
        edges=cad.edges(source)
        if not 0<=index<len(edges) or cad.circle(edges[index]) is None: raise ValueError('Selecciona una arista circular completa.')
        e=edges[index]
        candidates=[i for i,f in enumerate(faces) if cad.cylinder(f) is not None and any(cad.same(e,q) for q in cad.edges(f))]
        if len(candidates)!=1: raise ValueError('La arista no identifica un único taladro cilíndrico.')
        index=candidates[0]
    if not 0<=index<len(faces): raise ValueError('Cara no encontrada.')
    side=faces[index]; data=cad.cylinder(side)
    if data is None: raise ValueError('Selecciona la cara cilíndrica interior de un taladro pasante.')
    origin,axis,r=data; axis=unit(axis)
    if not cad.inward(side,origin,axis): raise ValueError('La superficie es exterior; esta herramienta edita taladros interiores.')
    rings=[(e,cad.circle(e)) for e in cad.edges(side) if cad.circle(e) is not None]
    if len(rings)!=2: raise ValueError('Se requieren dos bordes circulares completos; no se admiten taladros partidos, ciegos o inclinados.')
    rings.sort(key=lambda q:dot(sub(q[1][0],origin),axis))
    centers=tuple(c[0] for _,c in rings); height=dot(sub(centers[1],centers[0]),axis)
    if height<=1e-6 or not near(sub(centers[1],centers[0]),mul(axis,height)) or any(abs(c[1]-r)>1e-6 for _,c in rings): raise ValueError('Los bordes no son coaxiales.')
    if abs(cad.area(side)-2*math.pi*r*height)>max(1e-6,2*math.pi*r*height*1e-7): raise ValueError('La pared no es un cilindro completo.')
    caps=[]; wires=[]
    for e,_ in rings:
        adj=[i for i,f in enumerate(faces) if i!=index and any(cad.same(e,q) for q in cad.edges(f))]
        if len(adj)!=1: raise ValueError('Cada boca debe pertenecer a una única cara plana.')
        j=adj[0]; f=faces[j]; n=cad.plane_normal(f)
        if n is None or abs(dot(unit(n),axis))<1-1e-8: raise ValueError('Las bocas deben estar en planos perpendiculares al eje.')
        ws=cad.wires(f); matches=[k for k,w in enumerate(ws) if len(cad.edges(w))==1 and cad.same(cad.edges(w)[0],e)]
        if len(matches)!=1 or cad.same(ws[matches[0]],cad.outer(f)): raise ValueError('La boca debe ser un contorno interior completo.')
        caps.append(j); wires.append(matches[0])
    if caps[0]==caps[1]: raise ValueError('Se necesitan dos caras extremas distintas.')
    return Hole(index,tuple(caps),tuple(wires),centers,axis,r,height)


def check_values(h,delta,r):
    if len(delta)!=3 or not all(math.isfinite(x) and abs(x)<=1e8 for x in delta) or not math.isfinite(r) or not 1e-5<=r<=1e8: raise ValueError('Desplazamiento o radio no válido.')
    if abs(dot(delta,h.axis))>1e-6: raise ValueError('El desplazamiento debe ser perpendicular al eje del taladro.')


def edit(cad,source,h,delta,r):
    check_values(h,delta,r)
    if norm(delta)<1e-10 and abs(r-h.radius)<1e-10: return source
    faces=cad.faces(source); keep=[f for i,f in enumerate(faces) if i not in (h.side,*h.caps)]
    filled=[]; modified=[]; new_centers=[add(c,delta) for c in h.centers]
    for j,k,c in zip(h.caps,h.wires,new_centers):
        f=faces[j]; ws=[w for i,w in enumerate(cad.wires(f)) if i!=k]
        cap=cad.make_cap(f,ws); filled.append(cap)
        if not math.isclose(cad.area(cap),cad.area(f)+math.pi*h.radius**2,rel_tol=1e-7,abs_tol=1e-6): raise ValueError('No se pudo cerrar el agujero original sin modificar los demás contornos.')
        ring=cad.ring(c,h.axis,r); disk=cad.make_cap(f,[ring])
        if not cad.contains_disk(cap,disk,ring): raise ValueError('El nuevo taladro invade otro agujero o el borde de la pieza.')
        cap2=cad.make_cap(f,ws+[ring]); modified.append(cap2)
        if not math.isclose(cad.area(cap2),cad.area(cap)-math.pi*r*r,rel_tol=1e-7,abs_tol=1e-6): raise ValueError('El nuevo contorno no es un agujero válido.')
    healed=cad.close(keep+filled)
    cylinder=cad.make_cylinder(new_centers[0],h.axis,r,h.height)
    expected=math.pi*r*r*h.height
    if not cad.contains_cylinder(healed,cylinder,expected): raise ValueError('El nuevo taladro atraviesa una cavidad o una pared lateral de la pieza.')
    result=cad.close(keep+modified+[cad.inner_side(cylinder)])
    before=cad.volume(source); after=cad.volume(result); target=before+math.pi*(h.radius*h.radius-r*r)*h.height
    if not math.isclose(after,target,rel_tol=2e-5,abs_tol=1e-5): raise ValueError('La variación de volumen no coincide con el nuevo diámetro.')
    return result
