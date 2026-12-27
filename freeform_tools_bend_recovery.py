"""Local recovery for CAD Bend, total and protected.

Use native, trim-preserving support alternatives; no part-specific parameters.
The common organic motor opts in only for total Bend.
"""
import math
import numpy as np


def _valid_partition(face,parts):
    from freeform_tools_organic_surface import verify_support_partition
    if not parts or any(f.ShapeType!='Face' or not f.isValid() or f.Area<=0 for f in parts):
        raise ValueError('Partición de superficie central inválida.')
    # Exact support operations: check actual trim coverage, not area equality.
    verify_support_partition(face,parts,.005)
    return parts


def _nurbs(face):
    q=face.toNurbs()
    parts=list(q.Faces)
    if len(parts)!=1 or len(parts[0].Wires)!=len(face.Wires):
        raise ValueError('Conversión NURBS no conserva el recorte.')
    if str(parts[0].Orientation)!=str(face.Orientation):parts[0].reverse()
    return _valid_partition(face,parts)


def _patches(cad,face,nu,nv):
    from freeform_tools_uv_core import grid
    cells=grid(cad.bounds_uv(face),nu,nv)
    full=cad.rectangular(face)
    parts=[]
    for cell in cells:parts.extend(cad.patch(face,cell,full))
    if len(parts)<2:raise ValueError('No se obtuvo una subdivisión local.')
    return _valid_partition(face,parts)


def _rectangular_fit(cad,face,field,n):
    """Build the fitted bounded UV rectangle directly if its trim really is
    rectangular. Independent physical samples also check the source boundary.
    No recut of an analytical support, no filling of holes.
    """
    import Part
    from freeform_tools_organic_surface import grids,vec,xyz
    from freeform_tools_general_edit_core import fit_surface,interp
    from freeform_tools_reconstruct_auto import samples
    if not cad.rectangular(face):raise ValueError('Contorno no rectangular.')
    p0=grids(face,n);p,error=fit_surface(field(p0),n)
    k,m=interp(n)[:2];a,b,c,d=face.ParameterRange
    surf=Part.BSplineSurface()
    surf.buildFromPolesMultsKnots([[vec(x) for x in row] for row in p],m,m,[a+(b-a)*t for t in k],[c+(d-c)*t for t in k],False,False,3,3)
    q=surf.toShape()
    if str(q.Orientation)!=str(face.Orientation):q.reverse()
    if q.ShapeType!='Face' or not q.isValid() or len(q.Wires)!=1:raise ValueError('Parche rectangular inválido.')
    for e in face.Edges:
        pts=[e.valueAt(float(t)) for t in np.linspace(e.FirstParameter,e.LastParameter,19)]
        for p in field(np.asarray([xyz(x) for x in pts])):
            error=max(error,min(float(Part.Vertex(vec(p)).distToShape(x)[0]) for x in q.Edges))
    for point in samples(face,True):
        v=vec(field(np.asarray([xyz(point)]))[0])
        error=max(error,float(Part.Vertex(v).distToShape(q)[0]))
    return q,error


def fit_central_face(cad,face,field,n,repairs,remaining):
    """Return one or more fitted faces. Original route preferred at every n."""
    from freeform_tools_organic_surface import fitted_face
    from freeform_tools_organic_policy import FIT_LEVELS
    traces=[]
    def attempt(parts,method,rect=False):
        if not parts or len(parts)>remaining:raise ValueError('Presupuesto de parches centrales superado.')
        fs=[];errors=[];local=[]
        for p in parts:
            try:q,e=fitted_face(p,field,n,local)
            except Exception:
                if not rect:raise
                q,e=_rectangular_fit(cad,p,field,n)
            if not math.isfinite(e) or e>max(FIT_LEVELS):
                raise ValueError('Desviación central %.6g mm.'%e)
            fs.append(q);errors.append(e)
        repairs.extend(local)
        return fs,max(errors),method
    try:return attempt([face],'direct')
    except Exception as exc:traces.append(str(exc))
    # Direct rectangular bounded support avoids a fragile rebuild of an
    # already rectangular trim on the fitted surface.
    try:
        if remaining<1:raise ValueError('Presupuesto de parches centrales superado.')
        q,e=_rectangular_fit(cad,face,field,n)
        if not math.isfinite(e) or e>max(FIT_LEVELS):raise ValueError('Desviación central %.6g mm.'%e)
        return [q],e,'rectangular'
    except Exception as exc:traces.append('rectangular: '+str(exc))
    nurbs=None
    try:
        # Converting an already B-spline face is redundant.
        if type(face.Surface).__name__!='BSplineSurface':
            nurbs=_nurbs(face)
            return attempt(nurbs,'nurbs',True)
    except Exception as exc:traces.append('NURBS: '+str(exc))
    for src in [face]+(nurbs or []):
        for nu,nv in ((2,1),(1,2),(2,2)):
            try:return attempt(_patches(cad,src,nu,nv),'multipatch',True)
            except Exception as exc:traces.append('%dx%d: %s'%(nu,nv,str(exc)))
    raise ValueError(' | '.join(traces[-3:]))


def verify_sewing(faces,result,margin):
    """Verify physical coverage of the attempted sewn shell and its edges.
    Short edges may be resegmented but may not leave uncovered geometry.
    Native sewing additionally preserves the input face count.
    """
    import Part
    from freeform_tools_organic_surface import verify_exact_shell
    tol=max(2e-6,min(.01,2*margin))
    compound=Part.Compound(faces)
    dev=verify_exact_shell(compound,result,tol)
    for left,right in ((compound.Edges,result.Edges),(result.Edges,compound.Edges)):
        boundary=Part.Compound(right)
        for e in left:
            pts=[v.Point for v in e.Vertexes] if e.Length<=1e-10 else [e.valueAt(float(t)) for t in np.linspace(e.FirstParameter,e.LastParameter,9)]
            for p in pts:
                d=float(Part.Vertex(p).distToShape(boundary)[0])
                if not math.isfinite(d) or d>tol:
                    raise ValueError('El cosido alternativo pierde cobertura de aristas.')
                dev=max(dev,d)
    return dev


def additional_margins(faces,geometric):
    from freeform_tools_organic_policy import sewing_levels
    # Same upper margin as the guarded general organic engine. Do not let a
    # microscopic segment elsewhere in the shell veto all meaningful levels.
    previous=max(sewing_levels(faces,geometric));cap=min(.005,.5*geometric)
    return [t for t in (1e-5,.0001,.001,.005) if previous<t<=cap]


def match_caps_geometrically(a,b,tol=.001):
    """Last resort if independent Boolean integration disagrees and common
    partition is unavailable. Match every closed loop both ways, plus actual
    trimmed face coverage. No area/perimeter equality or edge-count gate.
    """
    import Part
    from freeform_tools_organic_surface import verify_support_partition
    if not a or len(a)!=len(b):raise ValueError('Las secciones de unión no coinciden.')
    def loops_match(x,y):
        if not x.isClosed() or not y.isClosed():return False
        for left,right in ((x,y),(y,x)):
            for e in left.Edges:
                pts=[e.valueAt(float(t)) for t in np.linspace(e.FirstParameter,e.LastParameter,25)]
                if any(not math.isfinite(d) or d>tol
                       for d in (float(Part.Vertex(p).distToShape(right)[0]) for p in pts)):return False
        return True
    def pairs(xs,ys,predicate):
        choices=[[j for j,y in enumerate(ys) if predicate(x,y)] for x in xs]
        assigned={}
        def assign(i,seen):
            for j in choices[i]:
                if j in seen:continue
                seen.add(j)
                if j not in assigned or assign(assigned[j],seen):assigned[j]=i;return True
            return False
        return len(xs)==len(ys) and all(assign(i,set()) for i in sorted(range(len(xs)),key=lambda i:len(choices[i])))
    def face_match(f,g):
        if not pairs([f.OuterWire],[g.OuterWire],loops_match):return False
        fw=[w for w in f.Wires if not w.isSame(f.OuterWire)]
        gw=[w for w in g.Wires if not w.isSame(g.OuterWire)]
        if not pairs(fw,gw,loops_match):return False
        try:verify_support_partition(f,[g],tol);return True
        except Exception:return False
    if not pairs(a,b,face_match):raise ValueError('No coinciden geométricamente los contornos de las secciones.')


def sew_total(faces,source,error):
    """Reuse the protected Bend closure with no rigid faces to preserve.
    Unlike the generic guarded route, local patches need not keep the original
    number of edges or faces. Check coverage of the attempted fitted shell.
    """
    from freeform_tools_bend_region import close_region
    q,margin,warnings=close_region(faces,[],source,error)
    dev=verify_sewing(faces,q,margin)
    return q,dict(sew_margin=margin,topological_tolerance=float(q.getTolerance(1)),
                  warnings=warnings+['Cosido alternativo de flexión total: cobertura %.6g mm.'%dev],
                  sew_method='bend-recovery',guarded_sewing=True,guarded_deviation=dev)
