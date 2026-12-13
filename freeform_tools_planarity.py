"""Directional coplanarity constraints for initially planar polyhedral solids.

A translation d changes only the coordinate along d. Projecting each face
onto d-perpendicular space gives fixed barycentric weights. Therefore all
coplanarity constraints are linear in the scalar displacements, even for
large edits. Solve them jointly; the selected nodes and locks are exact.
"""
import math
from freeform_tools_solid_math import sub, dot, cross, norm, edges, planar_convex, reconstruction, MODES


def orthogonal_minimum(rows, size):
    """Minimum-norm solution to linear equalities via orthonormal row basis.

    Sparse row dictionaries, twice reorthogonalized; no NumPy/SciPy dependency.
    Rows have dimensionless coefficients and RHS in fractions of the move.
    """
    basis=[]
    for coeff, rhs in rows:
        v=[0.]*size
        for i,c in coeff.items(): v[i]=c
        scale=math.hypot(*v)
        if scale<1e-12:
            if abs(rhs)>1e-9: raise ValueError('Restricciones incompatibles: amplía el alcance o desbloquea vértices.')
            continue
        v=[c/scale for c in v]; b=rhs/scale
        for _ in range(2):
            for q,r in basis:
                k=dot(v,q)
                if abs(k)>1e-15:
                    v=[a-k*c for a,c in zip(v,q)]; b-=k*r
        length=math.hypot(*v)
        if length<1e-10:
            if abs(b)>1e-8: raise ValueError('Restricciones incompatibles: amplía el alcance o desbloquea vértices.')
            continue
        basis.append(([c/length for c in v],b/length))
    result=[0.]*size
    for q,r in basis:
        result=[a+r*c for a,c in zip(result,q)]
    for coeff,rhs in rows:
        if abs(sum(result[i]*c for i,c in coeff.items())-rhs)>1e-8*max(1.,abs(rhs),sum(abs(c) for c in coeff.values())):
            raise ValueError('No se pudo resolver la coplanaridad con la precisión requerida.')
    return result


def face_constraints(points, loop, direction):
    """Weights for the height of each remaining point relative to 3 anchors.

    Choose an anchor pair of maximum projected separation, then the third
    with maximum projected area. Faces parallel to d remain planar for any
    displacement along d, as long as they remain convex/nondegenerate.
    """
    if len(loop)<=3: return []
    a=loop[0]; origin=points[a]
    rel={i:sub(points[i],origin) for i in loop}
    def proj2(v): return dot(cross(v,direction),cross(v,direction))
    b=max(loop[1:],key=lambda i:proj2(rel[i]))
    def area(i,j): return dot(cross(rel[i],rel[j]),direction)
    c=max((i for i in loop if i not in (a,b)),key=lambda i:abs(area(b,i)))
    denominator=area(b,c)
    span=max(norm(v) for v in rel.values())
    if abs(denominator)<=1e-12*span*span: return []
    result=[]
    for i in loop:
        if i in (a,b,c): continue
        wb=area(i,c)/denominator; wc=area(b,i)/denominator
        result.append({i:1.,a:-(1.-wb-wc),b:-wb,c:-wc})
    return result


def preserve_planarity(points,loops,selected,delta,locked=(),scope='neighbors',only_initially_planar=False):
    """Return points with selected nodes translated exactly by delta.

    Unselected nodes in scope can translate only parallel to delta, with
    minimum total squared displacement. Others and explicit locks stay fixed.
    Every initially planar face remains planar and convex in partial mode.
    Otherwise every face must remain planar. Invalid edits are rejected.
    """
    n=len(points); selected=set(selected); locked=set(locked)
    if not selected or any(i<0 or i>=n for i in selected|locked) or selected&locked:
        raise ValueError('Selección o bloqueo de vértices no válido.')
    if scope not in ('neighbors','all'): raise ValueError('Alcance de planitud desconocido.')
    planar=[f for f in loops if planar_convex(points,f)]
    if not only_initially_planar and len(planar)!=len(loops):
        raise ValueError('Preservar planitud requiere que todas las caras iniciales sean planas y convexas. Usa la modalidad de caras ya planas.')
    if only_initially_planar:
        reconstruction(points,loops,MODES[1])
        if not planar: raise ValueError('No hay caras inicialmente planas y convexas que conservar.')
    if len(delta)!=3 or not all(math.isfinite(x) for x in delta): raise ValueError('Desplazamiento no válido.')
    length=norm(delta)
    if length<=1e-12: return list(points)
    direction=tuple(x/length for x in delta)
    if scope=='neighbors':
        candidates={j for f in loops for a,b in edges(f) for i,j in ((a,b),(b,a)) if i in selected}
    else: candidates=set(range(n))
    free=sorted(candidates-selected-locked); index={i:j for j,i in enumerate(free)}
    rows=[]
    for loop in planar:
        for equation in face_constraints(points,loop,direction):
            coeff={index[i]:v for i,v in equation.items() if i in index and abs(v)>1e-15}
            rhs=-sum(v for i,v in equation.items() if i in selected)
            rows.append((coeff,rhs))
    fractions=orthogonal_minimum(rows,len(free)); weights={i:1. for i in selected}
    weights.update({i:v for i,v in zip(free,fractions) if abs(v)>1e-12})
    result=[tuple(x+weights.get(i,0.)*d for x,d in zip(p,delta)) for i,p in enumerate(points)]
    if any(not planar_convex(result,f) for f in planar):
        raise ValueError('No se puede mantener todas las caras planas y convexas con este desplazamiento y bloqueo.')
    # Also validate uniqueness, orientation and positive volume using existing engine.
    plan=reconstruction(result,loops,MODES[1])
    if not only_initially_planar and any(curved for _,curved in plan): raise ValueError('La solución no conserva la planitud.')
    return result
