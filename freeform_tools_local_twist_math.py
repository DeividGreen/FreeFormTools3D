"""Local axial twist of planar/bilinear BRep boundaries. No CAD dependencies."""
import math
from freeform_tools_solid_math import (validate_base, planar_convex, normal, dot, cross,
    norm, sub, bilinear_poles, bilinear_value, edges, reconstruction)
from freeform_tools_solid_twist_math import add, mul, center, rotate, cad_knots, bezier_value


def frame(points, loops, ids):
    loops=validate_base(points,loops,allow_ruled=True)
    caps=[f for f in loops if set(f)==set(ids)]
    if len(caps)!=1 or not planar_convex(points,caps[0]):
        raise ValueError('Selecciona una cara plana convexa completa de la topología original.')
    cap=caps[0]; c=center([points[i] for i in cap]); axis=normal(points,cap)
    depth=max(dot(sub(c,p),axis) for p in points)
    if depth<=1e-7: raise ValueError('No hay profundidad interior respecto al plano de la cara.')
    return loops,cap,c,axis,depth


def law(depth,reach,angle):
    t=1-depth/reach
    if t<=0: return 0.,0.,0.
    if t>=1: return angle,0.,0.
    return (angle*t**3*(10+t*(-15+6*t)), -angle*30*t*t*(1-t)**2/reach,
            angle*60*t*(1-t)*(1-2*t)/reach**2)


def mapping(p,c,axis,reach,angle,du=(0.,0.,0.),dv=(0.,0.,0.),duv=(0.,0.,0.)):
    r=sub(p,c); a,ad,add_=law(-dot(r,axis),reach,angle)
    au=-ad*dot(du,axis); av=-ad*dot(dv,axis)
    auv=add_*dot(du,axis)*dot(dv,axis)-ad*dot(duv,axis)
    q=rotate(r,axis,a); ru=rotate(du,axis,a); rv=rotate(dv,axis,a)
    qu=add(ru,mul(cross(axis,q),au)); qv=add(rv,mul(cross(axis,q),av))
    quv=add(rotate(duv,axis,a),add(mul(cross(axis,ru),av),add(mul(cross(axis,rv),au),add(mul(cross(axis,cross(axis,q)),au*av),mul(cross(axis,q),auv)))))
    return add(c,q),qu,qv,quv


def patch_derivatives(poles,u,v):
    a,d=poles[0]; b,c=poles[1]
    return (bilinear_value(poles,u,v),add(mul(sub(b,a),1-v),mul(sub(c,d),v)),
            add(mul(sub(d,a),1-u),mul(sub(c,b),u)),sub(sub(c,b),sub(d,a)))


def surface_poles(poles,c,axis,reach,angle,n):
    # Tensor product uniform Hermite. Shared edge restrictions are identical,
    # independent of the interior of either incident face or UV orientation.
    size=3*n+1; net=[[None]*size for _ in range(size)]; h=1/(3*n)
    for i in range(n+1):
        for j in range(n+1):
            p,du,dv,duv=patch_derivatives(poles,i/n,j/n)
            q,qu,qv,quv=mapping(p,c,axis,reach,angle,du,dv,duv)
            for k in (-1,0,1):
                if not 0<=3*i+k<size: continue
                for l in (-1,0,1):
                    if not 0<=3*j+l<size: continue
                    net[3*i+k][3*j+l]=add(add(q,mul(qu,k*h)),add(mul(qv,l*h),mul(quv,k*l*h*h)))
    # Inverse insertion of redundant C1 joins in both directions.
    keep=[i for i in range(size) if i in (0,size-1) or i%3]
    return [[net[i][j] for j in keep] for i in keep]


def setup(points,loops,ids,angle,reach):
    loops,cap,c,axis,depth=frame(points,loops,ids)
    if not math.isfinite(angle) or abs(angle)>180: raise ValueError('Giro localizado entre −180° y +180°.')
    if not math.isfinite(reach) or reach<=1e-7 or reach>depth*(1+1e-8): raise ValueError('Alcance positivo, no superior a la profundidad del sólido.')
    a=math.radians(angle)
    final=[mapping(p,c,axis,reach,a)[0] for p in points] if angle else list(points)
    depths=[dot(sub(c,p),axis) for p in points]
    modes=[]; maxspan=0.
    for f in loops:
        lo=min(depths[i] for i in f); hi=max(depths[i] for i in f)
        if not angle or lo>=reach-1e-10 or hi<=1e-10 or hi-lo<=1e-10:
            modes.append(False); continue
        if len(f)!=4: raise ValueError('La torsión variable requiere caras cuadrangulares en la zona afectada. Las demás pueden ser polígonos planos.')
        modes.append(True); maxspan=max(maxspan,hi-lo)
    # Bound polynomial resolution by axial span and angle; reject excessive
    # reach ratios rather than silently produce a badly approximated transition.
    n=max(6,math.ceil(maxspan/reach*max(8,abs(angle)/12))) if any(modes) else 1
    if n>32: raise ValueError('Alcance demasiado corto para las caras actuales. Auméntalo o subdivide la región.')
    return loops,cap,c,axis,depth,a,final,modes,n


def deformation(points,loops,ids,angle,reach):
    loops,cap,c,axis,depth,a,final,modes,n=setup(points,loops,ids,angle,reach)
    patches=[]
    for f,active in zip(loops,modes):
        if active:
            patches.append((f,surface_poles(bilinear_poles(points,f),c,axis,reach,a,n),n))
        elif planar_convex(final,f): patches.append((f,None,0))
        else: patches.append((f,bilinear_poles(final,f),1))
    return final,patches


def edge_samples(points,loops,ids,angle,reach,steps=32):
    loops,cap,c,axis,depth,a,final,modes,n=setup(points,loops,ids,angle,reach)
    unique={tuple(sorted(e)) for f in loops for e in edges(f)}
    return final,[(i,j,[mapping(add(points[i],mul(sub(points[j],points[i]),k/steps)),c,axis,reach,a)[0] for k in range(steps+1)]) for i,j in sorted(unique)],n

def reach_limit(points,loops,ids,locked):
    from freeform_tools_solid_math import dot, sub
    _,_,c,axis,depth=frame(points,loops,ids)
    if any(not isinstance(i,int) or i<0 or i>=len(points) for i in locked): raise ValueError('Índice de bloqueo no válido.')
    for i in locked:
        d=dot(sub(c,points[i]),axis)
        if d<=1e-7: raise ValueError('No se puede bloquear un vértice situado en el plano de giro o por delante de él.')
        depth=min(depth,d)
    return depth

