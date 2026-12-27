"""Protected axial zones: exact native slabs, fitted central boundary only."""
import math
import numpy as np
import FreeCAD as App
import Part
from freeform_tools_region_math import stations,slab_box,check_volume
from freeform_tools_local_axis_core import LocalAxisField
from freeform_tools_organic_policy import validate_basic,boundary_euler,fit_target,FIT_LEVELS,MAX_FACES,MAX_VERTICES,MAX_EDGES,bop,sewing_levels
from freeform_tools_organic_surface import open_seams,fitted_face,verify_support_partition,verify_exact_shell
from freeform_tools_sewing import sew_solid
from freeform_tools_general_edit_object import CAD as OrganicCAD


def _bounds(s):
    b=s.BoundBox
    return ((b.XMin,b.XMax),(b.YMin,b.YMax),(b.ZMin,b.ZMax))


def _caps(s,axis,at):
    # A native BRep bounding box may be inflated by existing edge tolerance.
    # Identify the actual planar support, not the inflated bounds.
    hits=[]
    for f in s.Faces:
        support=f.Surface
        if type(support).__name__!='Plane':continue
        normal=tuple(support.Axis)
        if abs(abs(normal[axis])-1.)>1e-10:continue
        if abs(tuple(support.Position)[axis]-at)<=1e-6:hits.append(f)
    if any(not f.isValid() or f.Area<=1e-9 for f in hits):
        raise ValueError('El corte no define secciones planas válidas.')
    return hits


def _match_caps(a,b):
    # Require explicit bijection of physical cut sections, not just counts.
    if len(a)!=len(b):raise ValueError('Las secciones de unión no coinciden.')
    used=set()
    for f in a:
        for i,g in enumerate(b):
            if i in used or len(f.Wires)!=len(g.Wires):continue
            if not math.isclose(f.Area,g.Area,rel_tol=2e-6,abs_tol=1e-7):continue
            try:
                if not math.isclose(f.common(g).Area,f.Area,rel_tol=2e-6,abs_tol=1e-7):continue
            except Exception:continue
            used.add(i);break
        else:raise ValueError('No coinciden los contornos reales de las secciones de unión.')


def _without(s,caps):
    return [f for f in s.Faces if not any(f.isSame(k) for k in caps)]


def _rotate(f,center,axis,angle):
    v=lambda p:App.Vector(*map(float,p))
    r=f.copy();r.rotate(v(center),v(axis),float(angle));return r


def _verify_protected(protected,result,margin):
    # Native faces were passed directly to sewing; verify each has a
    # distinct corresponding face on the same kind of support.
    targets=list(result.Faces);used=set()
    tol=max(2e-6,min(.005,2*margin))
    for f in protected:
        b=f.BoundBox
        for i,g in enumerate(targets):
            if i in used or type(f.Surface)!=type(g.Surface):continue
            if f.isSame(g):used.add(i);break
            c=g.BoundBox
            if max(abs(x-y) for x,y in zip((b.XMin,b.XMax,b.YMin,b.YMax,b.ZMin,b.ZMax),
                                          (c.XMin,c.XMax,c.YMin,c.YMax,c.ZMin,c.ZMax)))>tol:continue
            if len(f.Wires)!=len(g.Wires):continue
            try:verify_support_partition(f,[g],tol)
            except Exception:continue
            used.add(i);break
        else:raise ValueError('No se conserva una cara protegida en la unión.')


def _close(faces,protected,source,angle,error):
    if len(faces)>MAX_FACES:raise ValueError('Presupuesto de caras de secciones axiales superado.')
    failures=[]
    # Strict BOP as in the original protected-region tool. No classified
    # warning is promoted to success here.
    for margin in sewing_levels(faces,max(.1,error)):
        try:
            q=sew_solid(App,Part,faces,margin,max_margin=.05)
            validate_basic(q);bop(q)
            if len(q.Vertexes)>MAX_VERTICES or len(q.Edges)>MAX_EDGES:raise ValueError('Presupuesto topológico superado.')
            if boundary_euler(q)!=boundary_euler(source):raise ValueError('La unión altera la topología global.')
            check_volume(source.Volume,q.Volume,rel=.002 if angle else 2e-6)
            _verify_protected(protected,q,margin)
            return q,margin
        except Exception as exc:failures.append('%.6g mm: %s'%(margin,str(exc)))
    raise ValueError('No se pudo unir el tramo conservando los extremos. '+failures[-1])


def build_general_region(source,axis,low,high,angle,reverse):
    if not math.isfinite(angle) or abs(angle)>180:raise ValueError("Giro entre −180° y +180°.")
    validate_basic(source)
    from freeform_tools_cad_input_recovery import prepare_native
    source,_=prepare_native(source)
    bounds=_bounds(source);x,y=stations(bounds,axis,low,high)
    a,b=bounds[axis];pad=max(1.,b-a)
    regions=[]
    for lo,hi in ((a-pad,x),(x,y),(y,b+pad)):
        p,d=slab_box(bounds,axis,lo,hi)
        r=source.common(Part.makeBox(*d,App.Vector(*p)))
        if r.isNull() or not r.isValid() or not r.Solids:raise ValueError('Región vacía o inválida.')
        solids=list(r.Solids)
        for s in solids:validate_basic(s)
        if len(r.Faces)!=sum(len(s.Faces) for s in solids):raise ValueError('El corte contiene elementos no sólidos.')
        regions.append(solids)
    check_volume(source.Volume,sum(s.Volume for group in regions for s in group),rel=.002)
    # Components need not touch both cuts. They may terminate inside the
    # slab, but the union must contain matching interfaces across each cut.
    def at_if_touch(s,t):
        return _caps(s,axis,t)
    outer_l=[f for s in regions[0] for f in at_if_touch(s,x)]
    outer_r=[f for s in regions[2] for f in at_if_touch(s,y)]
    if not outer_l or not outer_r:raise ValueError('Los dos planos deben cortar el sólido.')
    _match_caps(outer_l,[f for s in regions[1] for f in at_if_touch(s,x)])
    _match_caps(outer_r,[f for s in regions[1] for f in at_if_touch(s,y)])
    # Axis is common to every central component, not its individual centroid.
    center=np.array([(lo+hi)/2 for lo,hi in bounds]);center[axis]=y if reverse else x
    direction=np.eye(3)[axis]*(-1 if reverse else 1)
    field=LocalAxisField(center,direction,y-x,angle,0.,1.)
    protected=[]
    for i,caps in ((0,outer_l),(2,outer_r)):
        for s in regions[i]:
            for f in _without(s,caps):
                protected.append(_rotate(f,center,direction,angle) if angle and i==(0 if reverse else 2) else f.copy())
    if not angle:
        middle=[f for s in regions[1] for f in _without(s,at_if_touch(s,x)+at_if_touch(s,y))]
        q,margin=_close(protected+middle,protected,source,0,0.)
        # Zero angle is a partition, not a geometric approximation.
        verify_exact_shell(source,q,max(2e-6,2*margin))
        return q
    cad=OrganicCAD();central=[]
    for s in regions[1]:
        p=open_seams(cad,s)
        central.extend(_without(p,at_if_touch(p,x)+at_if_touch(p,y)))
    if not central:raise ValueError('Tramo central sin superficies exteriores.')
    target=fit_target(source.BoundBox.DiagonalLength);failures=[]
    for n in (9,17,33,65):
        if len(central)*(2*n-1)**2>3_000_000:break
        try:
            fitted=[];errors=[]
            for i,f in enumerate(central):
                try:q,err=fitted_face(f,field,n,[])
                except Exception as exc:raise ValueError('Superficie central %d (%s): %s'%(i+1,type(f.Surface).__name__,exc)) from exc
                fitted.append(q);errors.append(err)
            error=max(errors)
            if error>max(FIT_LEVELS):raise ValueError('Desviación central %.6g mm.'%error)
            if error>target and n<33:continue
            q,margin=_close(protected+fitted,protected,source,angle,error)
            return q
        except Exception as exc:failures.append('n=%d: %s'%(n,str(exc)))
    raise ValueError('No se pudo reconstruir el tramo central con extremos protegidos. '+' | '.join(failures[-2:]))
