"""Independent numerical volume verification for organic BRep shells.

The native mass-properties calculation can be inaccurate for high degree
periodic splines. On disagreement, integrate the actual oriented BRep faces
using two quadrature orders (only verified full rectangular UV domains and
planes), or use two fresh closed tessellations. Never enlarge the authorized
budget. The estimates are numerical, not certified interval bounds.
"""
import math
import numpy as np


def budget(model):
    limit=model.area*model.settings.tolerance
    limit+=sum(r.area*(model.settings.organic_tolerance-model.settings.tolerance)
               for r in model.regions if r.surface.kind=='bspline')
    if not model.curved:
        limit=min(.01*model.volume,limit)
    return limit


def converged(reference, allowed, coarse, fine):
    if not all(math.isfinite(x) and x>0 for x in (reference,allowed,coarse,fine)):
        return False
    gap=abs(coarse-fine)
    return (gap<=min(.1*allowed,.001*reference) and
            max(abs(coarse-reference),abs(fine-reference))+2*gap<=allowed)


def nodes(bounds,order):
    x,w=np.polynomial.legendre.leggauss(order)
    a,b=np.asarray(bounds[:-1]),np.asarray(bounds[1:])
    half=(b-a)*.5
    return ((a+b)[:,None]*.5+half[:,None]*x).ravel(),(half[:,None]*w).ravel()


def flux(evaluate,u,v,orders,reference):
    """Integrate (S-reference) dot (Su × Sv)/3 with oriented derivatives.

    evaluate returns three arrays of shape (n,3), and its derivative cross
    product must point outward. Split at every knot before quadrature.
    """
    us,uw=nodes(u,orders[0]);vs,vw=nodes(v,orders[1])
    q=np.array(np.meshgrid(us,vs,indexing='ij')).reshape(2,-1).T
    if len(q)>150000:
        raise ValueError('La integración volumétrica supera el presupuesto de muestras.')
    points,du,dv=evaluate(q)
    values=np.einsum('ij,ij->i',points-reference,np.cross(du,dv))
    if not np.isfinite(values).all():
        raise ValueError('Integración volumétrica no finita.')
    return float(values@np.outer(uw,vw).ravel()/3.)


def _full_domain(face,part):
    """Reject nonrectangular curved trims before integrating their support.

    The native builders create full parameter faces. Confirm the final face's
    boundary and area agree with that rectangle, including its seam. Both
    directions are checked; a clipped ellipse or missing hole is not eligible.
    """
    if len(face.Wires)!=1:
        return False
    support=face.Surface.toShape(*face.ParameterRange)
    if (len(support.Faces)!=1 or len(face.Edges)!=len(support.Edges)
        or abs(face.Area-support.Area)>max(1e-7,1e-6*face.Area)):
        return False
    for a,b in ((face,support),(support,face)):
        wire=b.OuterWire
        for edge in a.Edges:
            if edge.Length<=1e-9:
                continue
            for q in edge.discretize(Number=17):
                if part.Vertex(float(q.x),float(q.y),float(q.z)).distToShape(wire)[0]>2.1e-7:
                    return False
    return True


def _quadrature(shape,model,part):
    from freeform_tools_brep_trim import _xyz
    reference=model.points.mean(axis=0)
    totals=np.zeros(2)
    for face in shape.Faces:
        surf=face.Surface;kind=type(surf).__name__
        if kind=='Plane':
            value=face.Area*((_xyz(face.CenterOfMass)-reference)@_xyz(face.normalAt(0.,0.)))/3.
            totals+=value
            continue
        if kind not in ('BSplineSurface','Cylinder','Cone','Sphere') or not _full_domain(face,part):
            raise ValueError('Recorte no compatible con integración volumétrica por dominios.')
        u0,u1,v0,v1=face.ParameterRange
        if kind=='BSplineSurface':
            u=[u0]+[k for k in surf.getUKnots() if u0<k<u1]+[u1]
            v=[v0]+[k for k in surf.getVKnots() if v0<k<v1]+[v1]
            degrees=(surf.UDegree,surf.VDegree)
            orders=[tuple(max(4,d+1) for d in degrees),tuple(max(6,math.ceil(1.5*d)+1) for d in degrees)]
        else:
            u=np.linspace(u0,u1,5);v=np.linspace(v0,v1,3)
            orders=[(6,6),(10,10)]
        # Determine sign using native face orientation, not spline pole order.
        mid=((u0+u1)*.5,(v0+v1)*.5)
        a,b=map(_xyz,face.derivative1At(*mid))
        normal=_xyz(face.normalAt(*mid))
        dot=float(np.cross(a,b)@normal)
        if not math.isfinite(dot) or abs(dot)<1e-14:
            raise ValueError('Integración volumétrica no finita.')
        sign=math.copysign(1.,dot)
        def evaluate(q):
            pts=[];du=[];dv=[]
            for i,j in q:
                i,j=float(i),float(j)
                pts.append(_xyz(face.valueAt(i,j)))
                a,b=map(_xyz,face.derivative1At(i,j))
                du.append(a*sign);dv.append(b)
            return np.array(pts),np.array(du),np.array(dv)
        for i,order in enumerate(orders):
            totals[i]+=flux(evaluate,u,v,order,reference)
    return tuple(map(float,totals))


def _tessellated(shape,model):
    from freeform_tools_mesh_cad import topology
    from freeform_tools_mesh_ffd import validate
    import MeshPart
    step=min(.025,model.settings.organic_tolerance*.2)
    values=[]
    for deflection,angular in ((step,.15),(step*.5,.10)):
        fresh=shape.copy().cleaned()
        mesh=MeshPart.meshFromShape(Shape=fresh,LinearDeflection=deflection,
                                    AngularDeflection=angular,Relative=False)
        p,f=topology(mesh)
        values.append(validate(p,f))
    return tuple(values)


def verify(shape,model):
    import Part
    allowed=budget(model)
    try:
        values=_quadrature(shape,model,Part)
        if converged(model.volume,allowed,*values):
            return ('quadrature',*values)
    except (ValueError,TypeError,AttributeError,RuntimeError,ArithmeticError):
        pass
    values=_tessellated(shape,model)
    if not converged(model.volume,allowed,*values):
        raise ValueError('La variación de volumen supera el presupuesto.')
    return ('tessellation',*values)
