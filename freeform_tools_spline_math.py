"""Open clamped uniform B-spline utilities, independent of FreeCAD."""
import math

def knot_data(count, requested=3):
    if not isinstance(count,int) or count<2: raise ValueError('Se necesitan al menos dos polos.')
    if requested not in (2,3,4,5): raise ValueError('El grado debe estar entre 2 y 5.')
    degree=min(requested,count-1)
    spans=count-degree
    return degree,[degree+1]+[1]*(spans-1)+[degree+1],[i/spans for i in range(spans+1)]

def sample_curve(points, requested=3, steps=96):
    """de Boor evaluation: display only; the CAD edge is built by OCC."""
    pts=[tuple(map(float,p)) for p in points]
    if any(len(p)!=3 or not all(math.isfinite(x) for x in p) for p in pts): raise ValueError('Polos XYZ no válidos.')
    degree,mults,knots=knot_data(len(pts),requested)
    u=[k for k,m in zip(knots,mults) for _ in range(m)]
    result=[]
    for i in range(steps+1):
        t=i/steps
        if i==0: result.append(pts[0]); continue
        if i==steps: result.append(pts[-1]); continue
        k=next(j for j in range(degree,len(pts)) if u[j]<=t<u[j+1])
        d=[list(p) for p in pts[k-degree:k+1]]
        for r in range(1,degree+1):
            for j in range(degree,r-1,-1):
                index=k-degree+j
                den=u[index+degree-r+1]-u[index]
                alpha=(t-u[index])/den if den else 0.
                d[j]=[(1-alpha)*a+alpha*b for a,b in zip(d[j-1],d[j])]
        result.append(tuple(d[degree]))
    return result
