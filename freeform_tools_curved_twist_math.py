"""Axial twist of existing polynomial B-spline patches, without flattening.

Shared normalized, reversal-symmetric knot grid contains the original knots.
Tensor Hermite interpolation retains C1 and reproduces any unchanged cubic
boundary exactly (up to floating point precision).
"""
import math
from functools import lru_cache
from freeform_tools_solid_math import dot, sub, bilinear_poles, planar_convex, normal
from freeform_tools_local_twist_math import mapping, law
from freeform_tools_solid_twist_math import add, mul, center


def basis(knots,mults,degree,t):
    start,end=knots[0],knots[-1]
    K=tuple((k-start)/(end-start) for k,m in zip(knots,mults) for _ in range(m))
    n=len(K)-degree-1
    if not 0<=t<=1 or any(m>=degree for m in mults[1:-1]):
        raise ValueError('La torsión encadenada requiere superficies base con continuidad C1 interior.')
    last=max(i for i in range(len(K)-1) if K[i]<K[i+1])
    @lru_cache(None)
    def b(i,d):
        if d==0: return float(K[i]<=t<K[i+1] or (t==1 and i==last))
        a=K[i+d]-K[i]; c=K[i+d+1]-K[i+1]
        return ((t-K[i])/a*b(i,d-1) if a else 0.)+((K[i+d+1]-t)/c*b(i+1,d-1) if c else 0.)
    out=[]
    for i in range(n):
        w=b(i,degree); a=K[i+degree]-K[i]; c=K[i+degree+1]-K[i+1]
        dw=degree*((b(i,degree-1)/a if a else 0.)-(b(i+1,degree-1)/c if c else 0.))
        if w or dw: out.append((i,w,dw))
    return out


def patch_spec(points,loop,spec):
    if spec is not None: return spec
    if len(loop)!=4: raise ValueError('Las caras de giro variable deben tener cuatro vértices.')
    return (bilinear_poles(points,loop),[0.,1.],[0.,1.],[2,2],[2,2],1,1)


def evaluate(net,bu,bv):
    out=[[0.,0.,0.] for _ in range(4)]
    for i,u,du in bu:
        for j,v,dv in bv:
            p=net[i][j]; weights=(u*v,du*v,u*dv,du*dv)
            for k,w in enumerate(weights):
                for d in range(3): out[k][d]+=p[d]*w
    return tuple(tuple(p) for p in out)


def axial_frame(points,specs,cap,axis):
    if not planar_convex(points,cap): raise ValueError('La cara giratoria debe ser plana y convexa.')
    c=center([points[i] for i in cap]); depth=max(dot(sub(c,p),axis) for p in points)
    # The control hull is a conservative bound on the depth of curved faces.
    for _,spec in specs:
        if spec is not None: depth=max(depth,max(dot(sub(c,p),axis) for row in spec[0] for p in row))
    if depth<=1e-7: raise ValueError('No hay profundidad interior respecto a la cara.')
    return c,axis,depth


def limit(points,c,axis,depth,locked):
    for i in locked:
        if not isinstance(i,int) or not 0<=i<len(points): raise ValueError('Índice de bloqueo no válido.')
        d=dot(sub(c,points[i]),axis)
        if d<=1e-7: raise ValueError('No se puede bloquear un nodo en el plano de giro o por delante.')
        depth=min(depth,d)
    return depth


def plan(points,specs,cap,axis,angle,reach,locked=()):
    c,axis,depth=axial_frame(points,specs,cap,axis)
    if not math.isfinite(angle) or abs(angle)>180: raise ValueError('Giro localizado entre −180° y +180°.')
    if not math.isfinite(reach) or reach<=1e-7 or reach>limit(points,c,axis,depth,locked)+1e-8: raise ValueError('Alcance incompatible con la profundidad o los bloqueos.')
    a=math.radians(angle); final=[mapping(p,c,axis,reach,a)[0] for p in points] if angle else list(points)
    modes=[]; span=0.; knots={0.,1.}
    for loop,spec in specs:
        pp=[points[i] for i in loop] if spec is None else [p for row in spec[0] for p in row]
        ds=[dot(sub(c,p),axis) for p in pp]; lo,hi=min(ds),max(ds)
        if not angle or lo>=reach-1e-10: modes.append(('keep',0.)); continue
        if hi<=1e-10: modes.append(('rigid',a)); continue
        if hi-lo<=1e-10: modes.append(('rigid',law((hi+lo)/2,reach,a)[0])); continue
        s=patch_spec(points,loop,spec)
        for k,m,d in [(s[1],s[3],s[5]),(s[2],s[4],s[6])]:
            if any(x>=d for x in m[1:-1]): raise ValueError('Se requiere continuidad C1 en las superficies afectadas.')
            for x in k:
                t=round((x-k[0])/(k[-1]-k[0]),12); knots.update((t,round(1-t,12)))
        span=max(span,hi-lo); modes.append(('patch',s))
    if not any(k=='patch' for k,_ in modes): return final,modes,[0.,1.],c,axis,a
    n=max(12,math.ceil(span/reach*max(12,abs(angle)/8)))
    if n>64: raise ValueError('Alcance demasiado corto para la resolución disponible. Auméntalo.')
    # Keep original breakpoints and a symmetric regular refinement. Avoid
    # near-coincident knots by subdividing each existing interval instead.
    # Canonicalize mirrored knot pairs. After several torsions the same
    # knot can differ by rounding noise (~1e-12) when seen from opposite UV.
    left=[]
    for t in sorted(min(x,1-x) for x in knots):
        if not left or t-left[-1]>1e-10: left.append(t)
    if left[-1]<.5-1e-10: left.append(.5)
    else: left[-1]=.5
    old=left+[1-x for x in reversed(left[:-1])]; grid=[old[0]]
    for l,r in zip(old,old[1:]):
        if r-l<1e-7: raise ValueError('Nudos base demasiado próximos para una torsión segura.')
        count=max(1,math.ceil((r-l)*n-1e-8))
        grid.extend(l+(r-l)*i/count for i in range(1,count+1))
    if len(grid)>81 or sum(k=='patch' for k,_ in modes)*(2*len(grid))**2>600000: raise ValueError('Resolución acumulada demasiado alta; aumenta el alcance o reduce el giro.')
    return final,modes,grid,c,axis,a


def hermite_net(spec,grid,c,axis,reach,a):
    poles,ku,kv,mu,mv,du,dv=spec; n=len(grid)-1
    us=[basis(ku,mu,du,t) for t in grid]; vs=[basis(kv,mv,dv,t) for t in grid]
    size=3*n+1; net=[[None]*size for _ in range(size)]
    for i,u in enumerate(us):
        for j,v in enumerate(vs):
            p,pu,pv,puv=evaluate(poles,u,v); q,qu,qv,quv=mapping(p,c,axis,reach,a,pu,pv,puv)
            for k in (-1,0,1):
                if not 0<=3*i+k<size: continue
                h=(grid[i]-grid[i-1])/3 if k<0 else (grid[i+1]-grid[i])/3 if k>0 else 0.
                for l in (-1,0,1):
                    if not 0<=3*j+l<size: continue
                    g=(grid[j]-grid[j-1])/3 if l<0 else (grid[j+1]-grid[j])/3 if l>0 else 0.
                    net[3*i+k][3*j+l]=add(add(q,mul(qu,k*h)),add(mul(qv,l*g),mul(quv,k*l*h*g)))
    keep=[i for i in range(size) if i in (0,size-1) or i%3]
    return [[net[i][j] for j in keep] for i in keep]
