"""Optional exact planar editing for straight-edged planar UV solids.
Concave rings are supported; CAD validates the final shell, not a triangle fan.
"""
import numpy as np
from freeform_tools_solid_math import loop_from_edges, norm
from freeform_tools_planarity import face_constraints, orthogonal_minimum


def eligible_rings(model):
    """Find initially planar, straight-edged faces independently."""
    cad=model.cad;straight={}
    def straight_edge(j):
        if j not in straight:
            e=model.edges[j];i,k=model.ends[j];a,b=model.points[[i,k]]
            if not cad.straight(e):straight[j]=False
            else:
                q=cad.edge_samples(e,np.linspace(0,1,17))
                straight[j]=np.max(np.linalg.norm(np.cross(q-a,b-a),axis=1))/max(np.linalg.norm(b-a),1e-12)<=1e-7
        return straight[j]
    planar=getattr(cad,'geometric_planar',cad.planar);out={}
    for k,(f,ids) in enumerate(zip(model.faces,model.face_ids)):
        if not planar(f) or len(cad.wires(f))!=1 or not all(straight_edge(j) for j in ids):continue
        try:out[k]=tuple(loop_from_edges([model.ends[j] for j in ids]))
        except ValueError:continue
    return out


def rings_for(model):
    out=eligible_rings(model)
    return list(out.values()) if len(out)==len(model.faces) else None


def build_partial(model,target,eligible):
    """Retain curved neighbours; independently verify each protected face."""
    from freeform_tools_general_edit_core import nearest
    cad=model.cad;target=np.asarray(target,float);result,info=model.build(target)
    if result is model.source:return result,info
    keys={frozenset(ring) for ring in eligible.values()};found=set()
    planar=getattr(cad,'geometric_planar',cad.planar)
    for f in cad.faces(result):
        ids=frozenset(nearest(target,p,2e-6) for e in cad.face_edges(f) for p in cad.edge_samples(e,np.array([0.,1.])))
        if ids in keys:
            if not planar(f):raise ValueError('Una cara protegida ha perdido la planitud. Se conserva el original.')
            found.add(ids)
    if found!=keys:raise ValueError('No se pudieron verificar todas las caras planas protegidas.')
    info['planarity_partial']=len(found);return result,info


def contour_error(points,rings,tol=1e-7):
    """Detect crossed/overlapping rings before attempting CAD construction.
    Collinear consecutive segments are permitted unless they backtrack.
    """
    for number,ring in enumerate(rings,1):
        q=np.asarray(points)[list(ring)];center=q.mean(0);_,sv,vh=np.linalg.svd(q-center,full_matrices=False)
        if sv[1]<tol or np.max(np.abs((q-center)@vh[-1]))>tol:return 'Cara %d: contorno degenerado o no plano.'%number
        p=(q-center)@vh[:2].T;n=len(p)
        def cross(a,b):return float(a[0]*b[1]-a[1]*b[0])
        def sign(a,b,c):
            v=cross(b-a,c-a);eps=tol*max(np.linalg.norm(b-a),tol)
            return 1 if v>eps else -1 if v<-eps else 0
        def on(a,b,c):return sign(a,b,c)==0 and np.all(c>=np.minimum(a,b)-tol) and np.all(c<=np.maximum(a,b)+tol)
        for i in range(n):
            a,b,c=p[i],p[(i+1)%n],p[(i+2)%n]
            if np.linalg.norm(b-a)<=tol:return 'Cara %d: arista degenerada.'%number
            if sign(a,b,c)==0 and np.dot(b-a,c-b)<0:return 'Cara %d: aristas consecutivas solapadas.'%number
            for j in range(i+2,n):
                if i==0 and j==n-1:continue
                c,d=p[j],p[(j+1)%n]
                if (sign(a,b,c)*sign(a,b,d)<0 and sign(c,d,a)*sign(c,d,b)<0) or any((on(a,b,c),on(a,b,d),on(c,d,a),on(c,d,b))):return 'Cara %d: el contorno se cruza o se toca.'%number
        if abs(sum(cross(a,b) for a,b in zip(p,np.roll(p,-1,axis=0))))<=tol**2:return 'Cara %d: área nula.'%number
    return None


def solve(points,rings,selected,delta,scope='all',locked=(),merge_pair=None):
    points=np.asarray(points,float);delta=np.asarray(delta,float);selected=set(selected);locked=set(locked)
    if selected & locked:raise ValueError('El nodo de referencia no puede estar seleccionado para mover.')
    if not np.isfinite(delta).all():raise ValueError('Desplazamiento no válido.')
    length=np.linalg.norm(delta)
    if length<=1e-12:return points.copy()
    if merge_pair is not None:
        # Protect all connected targets predicted by the rigid translation, not
        # just the reference picked in the visor. Otherwise the solver could
        # move the other corners away from a face snap.
        from freeform_tools_solid_math import edges
        for ring in rings:
            for i,j in edges(ring):
                if i not in selected and j in selected:i,j=j,i
                if i in selected and j not in selected and np.linalg.norm(points[i]+delta-points[j])<1e-6:
                    locked.add(j)
    direction=delta/length
    if scope=='neighbors':
        from freeform_tools_solid_math import edges
        candidates={j for f in rings for a,b in edges(f) for i,j in ((a,b),(b,a)) if i in selected}
    else:candidates=set(range(len(points)))
    free=sorted(candidates-selected-locked);index={i:j for j,i in enumerate(free)};rows=[]
    for ring in rings:
        for equation in face_constraints(points,ring,direction):
            rows.append(({index[i]:v for i,v in equation.items() if i in index},-sum(v for i,v in equation.items() if i in selected)))
    weights=np.zeros(len(points));weights[list(selected)]=1.;weights[free]=orthogonal_minimum(rows,len(free))
    result=points+weights[:,None]*delta
    err=contour_error(result,rings)
    if err and merge_pair is not None:
        from freeform_tools_merge import collapse
        try:collapse(result,rings,*merge_pair,selected=selected)
        except ValueError:pass
        else:return result
    if err and scope=='all' and not locked:
        # A global translation is another exact solution of the same linear
        # constraints. Blend toward it, retaining the requested selected nodes.
        # Never substitute a pure translation or change the requested delta.
        for mix in (.125,.25,.5,.75,.875):
            candidate=points+((1-mix)*weights+mix)[:,None]*delta
            if not contour_error(candidate,rings):return candidate
    if err:raise ValueError(err+' Reduce el desplazamiento o amplía el alcance.')
    return result


def build(model,target):
    cad=model.cad;target=np.asarray(target,float)
    if np.max(np.linalg.norm(target-model.points,axis=1))<1e-10:return model.source,{'error':0.,'samples':0,'tolerance':model.tol}
    from freeform_tools_organic_policy import operation_bop
    source_warnings=operation_bop(cad,model.source)
    curves=[cad.make_line(target[i],target[j]) for i,j in model.ends];faces=[]
    for number,f in enumerate(model.faces,1):
        from freeform_tools_general_edit_core import _index
        rings=[[(curves[_index(model.edges,e,cad.same)],cad.reversed(e)) for e in w] for w in cad.wires(f)]
        try:faces.append(cad.make_planar(f,rings))
        except Exception as exc:raise ValueError('Face%d: no se pudo reconstruir el contorno plano: %s'%(number,exc)) from exc
    result=cad.sew(faces);model.validate_assembled(result,target)
    if not all(cad.planar(f) for f in cad.faces(result)):raise ValueError('No se han conservado las superficies planas.')
    return result,{'warnings':getattr(model,'_assembly_warnings',[]),'source_warnings':source_warnings,'error':0.,'samples':0,'tolerance':model.tol,'planarity':True}
