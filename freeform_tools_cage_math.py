"""Tensor-product Bernstein free-form deformation (FFD), no CAD dependencies.

Compose the polynomial displacement field with each bilinear source patch.
The resulting Bezier control net is computed algebraically, not fitted to a mesh.
"""
import math
from itertools import product
from freeform_tools_solid_math import dot,cross,bilinear_value,planar_convex


def indices(dims):
    if len(dims)!=3 or any(n not in (2,3,4) for n in dims):
        raise ValueError('La jaula admite de 2 a 4 nodos por eje.')
    return list(product(*(range(n) for n in dims)))


def bounds_of(points):
    b=tuple((min(p[a] for p in points),max(p[a] for p in points)) for a in range(3))
    if any(not math.isfinite(x) for r in b for x in r) or any(y-x<=1e-7 for x,y in b):
        raise ValueError('La caja de referencia no tiene tres dimensiones válidas.')
    return b


def lattice(bounds,dims):
    return [tuple(lo+(hi-lo)*i/(n-1) for (lo,hi),i,n in zip(bounds,ijk,dims)) for ijk in indices(dims)]


def links(dims):
    ids=indices(dims); lookup={q:i for i,q in enumerate(ids)}
    for i,q in enumerate(ids):
        for a in range(3):
            if q[a]+1<dims[a]:
                r=list(q);r[a]+=1;yield i,lookup[tuple(r)]


def bern(n,t):
    return [math.comb(n,i)*t**i*(1-t)**(n-i) for i in range(n+1)]


def normalized(p,bounds):
    return tuple((v-lo)/(hi-lo) for v,(lo,hi) in zip(p,bounds))


def weights(p,bounds,dims):
    b=[bern(n-1,t) for n,t in zip(dims,normalized(p,bounds))]
    return tuple(x*y*z for x,y,z in product(*b))


def offsets(base,controls):
    if len(base)!=len(controls) or any(len(p)!=3 or any(not math.isfinite(v) or abs(v)>1e8 for v in p) for p in controls):
        raise ValueError('Puntos de control no válidos.')
    return [tuple(b-a for a,b in zip(p,q)) for p,q in zip(base,controls)]


def apply_weights(p,w,delta):
    return tuple(v+sum(k*d[a] for k,d in zip(w,delta)) for a,v in enumerate(p))


def deform(p,bounds,dims,delta):
    return apply_weights(p,weights(p,bounds,dims),delta)


def jacobian(t,bounds,dims,delta):
    b=[bern(n-1,x) for n,x in zip(dims,t)]
    deriv=[]
    for n,x,(lo,hi) in zip(dims,t,bounds):
        a=bern(n-2,x);deriv.append([(n-1)*((a[i-1] if i>0 else 0)-(a[i] if i<n-1 else 0))/(hi-lo) for i in range(n)])
    cols=[]
    for axis in range(3):
        w=[x*y*z for x,y,z in product(*(deriv[i] if i==axis else b[i] for i in range(3)))]
        cols.append(tuple(float(a==axis)+sum(k*d[a] for k,d in zip(w,delta)) for a in range(3)))
    return dot(cols[0],cross(cols[1],cols[2]))


def check_field(bounds,dims,delta,strict=True):
    # Conservative numerical screening, not an injectivity certificate.
    if len(delta)!=len(indices(dims)):raise ValueError('Número de nodos incompatible.')
    m=min(jacobian(t,bounds,dims,delta) for t in product((0.,.125,.25,.375,.5,.625,.75,.875,1.),repeat=3))
    if not math.isfinite(m):raise ValueError('Campo FFD no finito.')
    if strict and m<=.02:raise ValueError('La jaula se pliega o comprime demasiado. Reduce la deformación.')
    return m

# Bivariate power coefficients (u,v), then exact conversion to Bernstein.
def add(a,b,factor=1.):
    r=dict(a)
    for k,v in b.items():r[k]=r.get(k,0.)+factor*v
    return r


def mul(a,b):
    r={}
    for (i,j),v in a.items():
        for (k,l),w in b.items():
            key=i+k,j+l;r[key]=r.get(key,0.)+v*w
    return r


def power(a,n):
    r={(0,0):1.}
    for _ in range(n):r=mul(r,a)
    return r


def basis_poly(p,n,i):
    return {k:v*math.comb(n,i) for k,v in mul(power(p,i),power(add({(0,0):1.},p,-1.),n-i)).items()}


def bilinear_poly(values):
    a,b,c,d=values
    return {(0,0):a,(1,0):b-a,(0,1):d-a,(1,1):c-b-d+a}


def patch_net(corners,bounds,dims,delta):
    """Return the deformed source quad as a single polynomial Bezier patch.

    Corners have order (0,0),(1,0),(1,1),(0,1). Relative coordinates avoid
    cancellation for translated objects. Degree is at most sum(dims-1).
    """
    norm=[normalized(p,bounds) for p in corners]
    coord=[bilinear_poly([p[a] for p in norm]) for a in range(3)]
    basis=[[basis_poly(p,n-1,i) for i in range(n)] for p,n in zip(coord,dims)]
    polys=[bilinear_poly([p[a]-bounds[a][0] for p in corners]) for a in range(3)]
    for ijk,d in zip(indices(dims),delta):
        if max(map(abs,d))<=1e-14:continue
        w=mul(mul(basis[0][ijk[0]],basis[1][ijk[1]]),basis[2][ijk[2]])
        for a in range(3):polys[a]=add(polys[a],w,d[a])
    # Remove roundoff-only high powers, while preserving all meaningful terms.
    tol=max(1e-12,min(1e-9,max(hi-lo for lo,hi in bounds)*1e-12))
    polys=[{k:v for k,v in p.items() if abs(v)>tol} for p in polys]
    du=max([1]+[i for p in polys for i,j in p]);dv=max([1]+[j for p in polys for i,j in p])
    def coefficient(p,i,j):
        return sum(v*math.comb(i,k)/math.comb(du,k)*math.comb(j,l)/math.comb(dv,l) for (k,l),v in p.items() if k<=i and l<=j)
    net=[[tuple(bounds[a][0]+coefficient(p,i,j) for a,p in enumerate(polys)) for j in range(dv+1)] for i in range(du+1)]
    return net,du,dv


def sample_net(net,u,v):
    return tuple(sum(a*b*p[k] for a,row in zip(bern(len(net)-1,u),net) for b,p in zip(bern(len(net[0])-1,v),row)) for k in range(3))


def patch_points(net):return [net[0][0],net[-1][0],net[-1][-1],net[0][-1]]


def is_planar_linear(net,du,dv):
    return du==dv==1 and planar_convex(patch_points(net),(0,1,2,3))


def preview_lines(corners):
    a,b,c,d=corners;net=((a,d),(b,c))
    for k in (0.,.5,1.):
        yield [bilinear_value(net,k,i/12) for i in range(13)]
        yield [bilinear_value(net,i/12,k) for i in range(13)]
