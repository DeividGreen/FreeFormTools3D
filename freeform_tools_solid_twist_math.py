"""Prismatic twist with cubic Hermite B-spline boundary curves (no CAD imports)."""
import math
from freeform_tools_solid_math import validate_base, sub, dot, cross, norm, normal, edges, volume

def add(a,b): return tuple(x+y for x,y in zip(a,b))
def mul(a,k): return tuple(x*k for x in a)
def center(ps): return tuple(sum(p[i] for p in ps)/len(ps) for i in range(3))

def prism(points,loops,selected):
    loops=validate_base(points,loops); chosen=set(selected)
    tops=[f for f in loops if set(f)==chosen]
    if len(tops)!=1: raise ValueError('Selecciona todos los vértices de una cara extrema, o la cara completa.')
    top=tops[0]; n=len(top)
    if len(points)!=2*n or len(loops)!=n+2: raise ValueError('La torsión suave requiere un prisma recto de dos bases congruentes.')
    bottoms=[f for f in loops if not chosen.intersection(f) and len(f)==n]
    if len(bottoms)!=1: raise ValueError('No se encuentra la base opuesta del prisma.')
    bottom=bottoms[0]; low=set(bottom); c0=center([points[i] for i in bottom]); c1=center([points[i] for i in top]); d=sub(c1,c0); h=norm(d)
    if h<1e-7: raise ValueError('Altura del prisma nula.')
    axis=mul(d,1/h); tol=1e-7
    if dot(normal(points,top),axis)<1-1e-9 or dot(normal(points,bottom),axis)>-1+1e-9: raise ValueError('Las bases deben ser paralelas y perpendiculares al eje del prisma.')
    mapping={}
    for i in bottom:
        hits=[j for j in top if norm(sub(add(points[i],d),points[j]))<tol]
        if len(hits)!=1: raise ValueError('Las bases del prisma deben coincidir por traslación.')
        mapping[i]=hits[0]
    if len(set(mapping.values()))!=n: raise ValueError('Correspondencia de bases no válida.')
    sides=[]
    for f in loops:
        if f in (top,bottom): continue
        if len(f)!=4: raise ValueError('Las caras laterales deben ser cuadrangulares.')
        for k in range(4):
            a,b,c,e=f[k:]+f[:k]
            if a in low and b in low and mapping[b]==c and mapping[a]==e:
                sides.append((a,b)); break
        else: raise ValueError('La topología no corresponde a un prisma recto.')
    return bottom,top,mapping,sides,c0,axis,h

def rotate(r,axis,a):
    return add(add(mul(r,math.cos(a)),mul(cross(axis,r),math.sin(a))),mul(axis,dot(axis,r)*(1-math.cos(a))))

def point_derivative(p,c,axis,h,a,t):
    r=rotate(sub(p,c),axis,a*t)
    return add(add(c,r),mul(axis,h*t)),add(mul(axis,h),mul(cross(axis,r),a))

def curve_poles(p,c,axis,h,a,n):
    result=[]
    for k in range(n):
        p0,d0=point_derivative(p,c,axis,h,a,k/n); p1,d1=point_derivative(p,c,axis,h,a,(k+1)/n)
        if not result: result.append(p0)
        result.extend((add(p0,mul(d0,1/(3*n))),sub(p1,mul(d1,1/(3*n))),p1))
    return result

def twist_data(points,loops,selected,angle):
    if not math.isfinite(angle) or abs(angle)>720: raise ValueError('Ángulo de torsión entre −720° y +720°.')
    bottom,top,mapping,sides,c,axis,h=prism(points,loops,selected)
    a=math.radians(angle); n=max(1,math.ceil(abs(angle)/10))
    curves={i:curve_poles(points[i],c,axis,h,a,n) for i in bottom}
    result=list(points)
    for i,j in mapping.items(): result[j]=curves[i][-1]
    return bottom,top,sides,curves,result,n

def bezier_value(poles,t):
    n=(len(poles)-1)//3; u=max(0.,min(1.,t))*n; k=min(n-1,int(u)); u-=k
    return tuple(sum(w*poles[3*k+j][i] for j,w in enumerate(((1-u)**3,3*u*(1-u)**2,3*u*u*(1-u),u**3))) for i in range(3))


def cad_curve_poles(poles):
    """Convert uniform C1 cubic Bezier spans to a single cubic B-spline.

    At every interior break the join is the midpoint of the incoming and
    outgoing control poles (equal knot intervals and equal derivatives).
    Omitting that redundant pole is exact inverse knot insertion, reducing
    interior multiplicity from 3 (formal C0) to 2 (formal C1).
    The preview keeps using the original Bezier representation.
    """
    if len(poles)<4 or (len(poles)-1)%3:
        raise ValueError('Número de polos de torsión no válido.')
    n=(len(poles)-1)//3
    for k in range(1,n):
        i=3*k
        midpoint=mul(add(poles[i-1],poles[i+1]),.5)
        if norm(sub(midpoint,poles[i]))>1e-8:
            raise ValueError('La torsión no tiene continuidad tangencial en un nudo interno.')
    return [p for i,p in enumerate(poles) if i==0 or i==len(poles)-1 or i%3!=0]


def cad_knots(n):
    if n<1: raise ValueError('Número de tramos de torsión no válido.')
    return [k/n for k in range(n+1)], [4]+[2]*(n-1)+[4]
