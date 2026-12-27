"""Trim-preserving deformation using a common spatial field on CAD supports.

Independent tensor-product fits retain the original parametric trimming wires.
No mesh-to-solid reconstruction. Periodic seams are opened by exact partition
only when necessary; approximation is checked against the requested field.
"""
import math
import numpy as np
import FreeCAD as App
import Part
from freeform_tools_organic_policy import (
    DEFAULT_FIT, FIT_LEVELS, fit_target, validate_basic, bop, MAX_FACES)
from freeform_tools_general_edit_core import fit_surface,interp
from freeform_tools_sewing import sew_adaptive

def vec(p):return App.Vector(*map(float,p))
def xyz(p):return (p.x,p.y,p.z)

def on_face(f,p,tol):
    # For exact-support splits, OCCT extrema on a curved trim may miss an
    # ellipse endpoint. Check parameter-domain membership independently.
    try:
        u,v=f.Surface.parameter(p)
        d=(f.valueAt(u,v)-p).Length
        if d<=tol and f.isPartOfDomain(u,v):return float(d)
    except Exception:pass
    return float(Part.Vertex(p).distToShape(f)[0])

def verify_support_partition(f,parts,tol):
    from freeform_tools_reconstruct_auto import samples
    worst=0.
    for a,targets in [(f,parts)]+[(p,[f]) for p in parts]:
        for q in samples(a,True):
            d=min(on_face(t,q,tol) for t in targets)
            if not math.isfinite(d) or d>tol:
                raise ValueError('Cobertura real del recorte insuficiente: %.6g mm (objetivo %.6g mm).'%(d,tol))
            worst=max(worst,d)
    return worst

def verify_exact_shell(source,result,tol):
    from freeform_tools_reconstruct_auto import samples
    worst=0.
    for left,right in ((source.Faces,result.Faces),(result.Faces,source.Faces)):
        bounds=[f.BoundBox for f in right]
        for face in left:
            for p in samples(face,False):
                near=[f for f,b in zip(right,bounds) if b.XMin-tol<=p.x<=b.XMax+tol and b.YMin-tol<=p.y<=b.YMax+tol and b.ZMin-tol<=p.z<=b.ZMax+tol]
                if not near:raise ValueError('Falta cobertura en la envolvente subdividida.')
                d=min(on_face(f,p,tol) for f in near)
                if d>tol or not math.isfinite(d):raise ValueError('Desviación de la envolvente %.6g mm.'%d)
                worst=max(worst,d)
    return worst

def grids(f,n):
    a,b,c,d=f.ParameterRange
    u=np.linspace(a,b,2*n-1);v=np.linspace(c,d,2*n-1)
    return np.asarray([[xyz(f.valueAt(float(x),float(y))) for y in v] for x in u])

def close_trim_wire(edges,support,repairs=None):
    """Repair real endpoint gaps on a copied wire, not by inserting bridges.

    Source pcurves can disagree at shared vertices by their original kernel
    tolerance. After deformation those discrepancies may be amplified.
    Keep the number of edges and check both the new endpoint tolerance and
    actual original edge coverage. Never force stored tolerances.
    """
    wire=Part.Wire(edges)
    if wire.isClosed() and wire.isValid():return wire
    lengths=[float(e.Length) for e in edges if e.Length>1e-8]
    cap=min(.05,.1*min(lengths,default=0.))
    if cap<1e-7:raise ValueError('Contorno abierto: aristas demasiado pequeñas para reparar sin fusionarlas.')
    # Compare ordered endpoint pairs. For a curve with no meaningful
    # orientation this path is deliberately not attempted.
    ends=[]
    for e in edges:
        a,b=e.valueAt(e.FirstParameter),e.valueAt(e.LastParameter)
        ends.append((b,a) if str(e.Orientation)=='Reversed' else (a,b))
    gap=max((ends[i][1]-ends[(i+1)%len(ends)][0]).Length for i in range(len(ends)))
    if gap>cap:raise ValueError('Contorno abierto: separación %.6g mm, margen local %.6g mm.'%(gap,cap))
    for tol in sorted(set(x for x in (max(1e-7,1.5*gap),.001,.005,.01,.025,cap) if 1e-7<=x<=cap)):
        try:
            q=wire.copy();q.fixWire(support.toShape(),tol)
            if not q.isClosed() or not q.isValid() or len(q.Edges)!=len(edges):continue
            if float(q.getTolerance(1))>cap:continue
            # Check both directions: the fix must retain the actual curves.
            for left,right in ((edges,q.Edges),(q.Edges,edges)):
                for e in left:
                    for p in e.discretize(Number=7):
                        if min(Part.Vertex(p).distToShape(t)[0] for t in right)>tol:raise ValueError('Reparación modifica el contorno.')
            if repairs is not None:repairs.append((float(gap),float(q.getTolerance(1))))
            return q
        except Exception:continue
    raise ValueError('Contorno abierto tras reparación local (separación %.6g mm, margen %.6g mm).'%(gap,cap))

def _edge_points(edge,count=13):
    return [edge.valueAt(float(t)) for t in np.linspace(edge.FirstParameter,edge.LastParameter,count)]


def _edge_coverage(left,right,cap):
    """Bidirectional coverage, including edges too short for discretize()."""
    worst=0.
    for a,b in ((left,right),(right,left)):
        for edge in a:
            for point in _edge_points(edge):
                d=min(float(Part.Vertex(point).distToShape(t)[0]) for t in b)
                if not math.isfinite(d) or d>cap:raise ValueError('La reparación cambia el contorno (%.6g mm).'%d)
                worst=max(worst,d)
    return worst


def snap_trim_wire(curves,edges,support,repairs=None):
    """Fallback in UV: reconcile adjacent endpoints, without adding bridges.
    Bound physical movement, edge length and coverage, not just stored tolerance.
    """
    cap=.005
    splines=[]
    for pc,a,b,rev in curves:
        q=pc.toBSpline(a,b)
        if rev:q.reverse()
        if q.Periodic:raise ValueError('Contorno paramétrico periódico.')
        splines.append(q)
    ends=[(q.value(q.FirstParameter),q.value(q.LastParameter)) for q in splines]
    peak=0.
    for i,(_,b) in enumerate(ends):
        j=(i+1)%len(ends);c=ends[j][0]
        gap=(support.value(b.x,b.y)-support.value(c.x,c.y)).Length
        if gap>cap:raise ValueError('Separación supera el margen UV.')
        peak=max(peak,gap)
        mid=(b+c)*.5
        splines[i].setPole(splines[i].NbPoles,mid)
        splines[j].setPole(1,mid)
    out=[q.toShape(support,q.FirstParameter,q.LastParameter) for q in splines]
    # Even sub-micrometre edges must not disappear or inflate.
    for old,new in zip(edges,out):
        if old.Length>1e-8 and not .5*old.Length<new.Length<2*old.Length:
            raise ValueError('La reparación UV altera una arista corta.')
        _edge_coverage([old],[new],cap)
    w=Part.Wire(out)
    if not w.isClosed() or not w.isValid() or len(w.Edges)!=len(edges) or w.getTolerance(1)>cap:
        raise ValueError('Contorno UV reconciliado inválido.')
    if repairs is not None:repairs.append((peak,float(w.getTolerance(1))))
    return w


def repair_trim_face(q,wires,repairs=None):
    """Native local fix, only if the physical trim and edge count survive."""
    if q.ShapeType!='Face' or len(q.Wires)!=len(wires):raise ValueError('No se conserva el contorno recortado.')
    cap=.005
    fixed=q.copy()
    fixed.fix(1e-7,1e-7,cap)
    if not fixed.isValid() or len(fixed.Wires)!=len(wires) or len(fixed.Edges)!=len(q.Edges) or fixed.getTolerance(1)>cap:
        raise ValueError('No se conserva el contorno recortado.')
    used=set()
    for wire in wires:
        found=None
        for i,new in enumerate(fixed.Wires):
            if i in used or len(wire.Edges)!=len(new.Edges):continue
            try:
                dev=_edge_coverage(wire.Edges,new.Edges,cap)
                # A tiny real edge must survive the fix, not merely its position.
                for e in wire.Edges:
                    if e.Length<=cap and e.Length>1e-8:
                        if not any(.5*e.Length<t.Length<2*e.Length and
                                   Part.Vertex(e.CenterOfMass).distToShape(t)[0]<=cap for t in new.Edges):
                            raise ValueError('Arista corta perdida.')
                found=(i,dev);break
            except Exception:continue
        if found is None:raise ValueError('No se conserva el contorno recortado.')
        used.add(found[0])
        if repairs is not None:repairs.append((found[1],float(fixed.getTolerance(1))))
    if str(fixed.Orientation)!=str(q.Orientation):fixed.reverse()
    return fixed


def guarded_sew(prepared,faces,field,geometric):
    """Last resort only for the organic engine, with stricter topology checks.
    Short edges in distant regions must not veto an otherwise safe sewing.
    """
    from freeform_tools_sewing import sew_solid
    from freeform_tools_organic_policy import sewing_levels,boundary_euler
    cap=min(.005,.5*geometric)
    previous=max(sewing_levels(faces,geometric))
    failures=[]
    for margin in (1e-5,.0001,.001,.005):
        if not previous<margin<=cap:continue
        try:
            methods=[]
            result=sew_solid(App,Part,faces,margin,max_margin=.005,report=methods.append)
            validate_basic(result);warnings=bop(result)
            if (len(result.Vertexes),len(result.Edges),len(result.Faces),boundary_euler(result)) != (
                    len(prepared.Vertexes),len(prepared.Edges),len(prepared.Faces),boundary_euler(prepared)):
                raise ValueError('El cosido alternativo altera la conectividad.')
            # Validate the actual sewn shell against fitted faces, both ways.
            dev=verify_exact_shell(Part.Compound(faces),result,cap)
            # One-to-one edge correspondence, including microscopic edges.
            # Frame candidates by sampled field image, length and distance.
            targets=list(result.Edges); choices=[]
            for e in prepared.Edges:
                pts=field(np.asarray([xyz(x) for x in _edge_points(e)]))
                length=float(np.linalg.norm(np.diff(pts,axis=0),axis=1).sum())
                candidates=[]
                for i,t in enumerate(targets):
                    if length>1e-8 and not .5*length<t.Length<2*length:continue
                    if length<=1e-8 and t.Length>1e-7:continue
                    bb=t.BoundBox
                    if any(not (bb.XMin-cap<=x<=bb.XMax+cap and bb.YMin-cap<=y<=bb.YMax+cap and bb.ZMin-cap<=z<=bb.ZMax+cap) for x,y,z in pts):continue
                    d=max(float(Part.Vertex(vec(x)).distToShape(t)[0]) for x in pts)
                    if d<=cap:candidates.append((d,i))
                if not candidates:raise ValueError('El cosido alternativo pierde una arista.')
                choices.append([i for d,i in sorted(candidates)])
            assigned={}
            def assign(i,seen):
                for j in choices[i]:
                    if j in seen:continue
                    seen.add(j)
                    if j not in assigned or assign(assigned[j],seen):assigned[j]=i;return True
                return False
            if not all(assign(i,set()) for i in sorted(range(len(choices)),key=lambda i:len(choices[i]))):
                raise ValueError('El cosido alternativo no conserva aristas distintas.')
            warnings.append('Cosido orgánico alternativo verificado: margen %.6g mm, desviación de envolvente %.6g mm.'%(margin,dev))
            return result,dict(sew_margin=margin,topological_tolerance=float(result.getTolerance(1)),warnings=warnings,sew_method=methods[0],guarded_sewing=True,guarded_deviation=dev)
        except Exception as exc:failures.append(str(exc))
    raise ValueError('Cosido alternativo no admisible. '+(failures[-1] if failures else 'Sin margen adicional.'))


def trimmed_face(f,s,repairs=None):
    ff=f.copy()
    if str(ff.Orientation)=='Reversed':ff.reverse()
    wires=[]
    for w in [ff.OuterWire]+[w for w in ff.Wires if not w.isSame(ff.OuterWire)]:
        es=[];curves=[]
        for e in w.OrderedEdges:
            pc,a,b=ff.curveOnSurface(e)
            if pc is None:raise ValueError('Arista sin curva paramétrica.')
            q=pc.toShape(s,a,b)
            if str(e.Orientation)=='Reversed':q.reverse()
            es.append(q)
            curves.append((pc,a,b,str(e.Orientation)=='Reversed'))
        try:wire=close_trim_wire(es,s,repairs)
        except ValueError as exc:
            try:wire=snap_trim_wire(curves,es,s,repairs)
            except Exception:raise exc
        wires.append(wire)
    q=Part.Face(s,wires[0])
    for wire in wires[1:]:
        # Inner loops must cut the same curved support; never cap/fill holes.
        hole=Part.Face(s,wire)
        q=q.cut(hole)
        if len(q.Faces)!=1:raise ValueError('No se pudo conservar un agujero del recorte.')
        q=q.Faces[0]
    if str(q.Orientation)!=str(f.Orientation):q.reverse()
    if q.ShapeType!='Face' or not q.isValid() or len(q.Wires)!=len(f.Wires):
        q=repair_trim_face(q,wires,repairs)
    return q

def fitted_face(f,field,n,repairs=None):
    samples=grids(f,n); target=field(samples)
    if target.shape!=samples.shape or not np.isfinite(target).all():raise ValueError('Campo de deformación no finito.')
    if float(np.linalg.norm(target-samples,axis=-1).max())<=1e-8:
        return f.copy(),0.
    p,error=fit_surface(target,n)
    k,m=interp(n)[:2]
    a,b,c,d=f.ParameterRange
    s=Part.BSplineSurface()
    s.buildFromPolesMultsKnots([[vec(x) for x in row] for row in p],m,m,[a+(b-a)*t for t in k],[c+(d-c)*t for t in k],False,False,3,3)
    q=trimmed_face(f,s,repairs)
    # Independent curved-boundary samples, using the original 3D source
    # rather than interpolation nodes. Detect trim mistakes as well as fit.
    for e in f.Edges:
        pts=np.asarray([xyz(x) for x in e.discretize(Number=19)]) if e.Length>1e-10 else np.asarray([xyz(v.Point) for v in e.Vertexes])
        if len(pts):
            for t in field(pts):
                error=max(error,min(float(Part.Vertex(vec(t)).distToShape(edge)[0]) for edge in q.Edges))
    # Reverse trim check: every emitted edge lies on the field image of
    # the original support and original trim, independently of grid fitting.
    from freeform_tools_reconstruct_auto import samples as sample_face
    for z in sample_face(q,False):
        try:
            u,v=q.Surface.parameter(z)
            old=f.valueAt(u,v)
            d=on_face(f,old,.00001)
            if d>.01:raise ValueError('El contorno deformado invade una región recortada.')
            error=max(error,float(np.linalg.norm(np.asarray(xyz(z))-field(np.array([xyz(old)]))[0])))
        except ValueError:raise
        except Exception as exc:raise ValueError('No se pudo contrastar el recorte deformado.') from exc
    if type(f.Surface).__name__=='Plane':
        try:
            from freeform_tools_geometry_kind import surface_planar
            if surface_planar(q,tol=1e-6):
                candidate=Part.Face(q.OuterWire) if len(q.Wires)==1 else Part.makeFace(q.Wires,'Part::FaceMakerBullseye')
                if candidate.ShapeType!='Face' and len(candidate.Faces)==1:candidate=candidate.Faces[0]
                if candidate.ShapeType=='Face' and candidate.isValid() and len(candidate.Wires)==len(q.Wires):
                    dev=verify_support_partition(q,[candidate],.001)
                    # Compare oriented normals where defined.
                    a,b,c,d=q.ParameterRange;ref=q.valueAt((a+b)/2,(c+d)/2)
                    if candidate.normalAt(*candidate.Surface.parameter(ref)).dot(q.normalAt((a+b)/2,(c+d)/2))<0:candidate.reverse()
                    q=candidate;error=max(error,dev)
        except Exception:pass
    return q,error

def affine_candidate(source,field,tol):
    """Recognize an affine field independently instead of fitting a known affine map."""
    b=source.optimalBoundingBox(False,False)
    origin=np.array([b.XMin,b.YMin,b.ZMin]);span=np.array([b.XLength,b.YLength,b.ZLength])
    if np.min(span)<=1e-12:return None
    t=np.array([[a,b,c] for a in (0.,.29,.67,1.) for b in (0.,.37,1.) for c in (0.,.41,1.)])
    pts=origin+t*span
    dst=field(pts);A=np.column_stack([t,np.ones(len(t))])
    coef=np.linalg.lstsq(A,dst,rcond=None)[0]
    error=float(np.max(np.linalg.norm(A@coef-dst,axis=1)))
    # Exact-path recognition is deliberately numerical, not a physical limit.
    # An almost-affine non-linear edit still goes to the ordinary fitter.
    if error>1e-8:return None
    from freeform_tools_reconstruct_auto import samples
    for f in source.Faces:
        pts=np.asarray([xyz(x) for x in samples(f,False)])
        test=np.column_stack(((pts-origin)/span,np.ones(len(pts))))
        if len(pts) and np.linalg.norm(test@coef-field(pts),axis=1).max()>1e-8:return None
    linear=coef[:3].T/span;offset=coef[3]-linear@origin
    if np.linalg.det(linear)<=0:return None
    m=App.Matrix()
    for i in range(3):
        for j in range(3):setattr(m,'A%d%d'%(i+1,j+1),float(linear[i,j]))
        setattr(m,'A%d4'%(i+1),float(offset[i]))
    q=source.transformGeometry(m);validate_basic(q)
    from freeform_tools_organic_policy import boundary_euler as euler
    if euler(q)!=euler(source):return None
    warnings=bop(q)
    # Independent geometry check in the deformed coordinate system.
    from freeform_tools_reconstruct_auto import samples
    target=Part.Compound(q.Faces);worst=0.
    for f in source.Faces:
        for x in samples(f,False):
            p=vec(field(np.array([xyz(x)]))[0]);d=Part.Vertex(p).distToShape(target)[0]
            if d>tol:d=min(on_face(f,p,tol) for f in q.Faces)
            if d>tol: return None
            worst=max(worst,d)
    return q,dict(error=max(error,worst),samples=0,tolerance=tol,warnings=warnings,field_mode='affine')

def open_seams(cad,source):
    from freeform_tools_uv_core import partition
    shape=source
    # Split only actual closed parametric seams, including intersected cylinders.
    # A periodic support can have an ordinary bounded trim, which needs no cut.
    for axis in (0,1):
        ids=[]
        for i,f in enumerate(shape.Faces):
            s=f.Surface; a,b,c,d=f.ParameterRange
            try:
                periodic=s.isUPeriodic() if axis==0 else s.isVPeriodic()
                period=s.UPeriod() if axis==0 else s.VPeriod()
            except Exception:
                periodic=False
            if periodic and (b-a if axis==0 else d-c)>=float(period)*.999999:ids.append(i)
        if ids:
            shape,_=partition(cad,shape,ids,4 if axis==0 else 1,4 if axis==1 else 1)
    return shape

class OrganicDeformationError(ValueError):
    """All ordinary fitting/sewing attempts failed; input checks are separate."""

def deform_solid(cad,source,field,recovery=None):
    """Optional local reconstruction strategy; default motor unchanged."""
    from freeform_tools_organic_policy import boundary_euler as euler
    validate_basic(source)
    try:source_warnings=bop(source)
    except ValueError as exc:
        from freeform_tools_cad_input_recovery import seam_diagnostic,prepare_source
        if not seam_diagnostic(exc):raise
        source,source_warnings=prepare_source(cad,source)
    tol=fit_target(source.BoundBox.DiagonalLength)
    try:
        direct=affine_candidate(source,field,tol)
        if direct:
            direct[1]['warnings']=list(dict.fromkeys(source_warnings+direct[1]['warnings']))
            return direct
    except Exception:pass
    prepared=open_seams(cad,source)
    if len(prepared.Faces)>MAX_FACES:raise ValueError('Presupuesto de caras de deformación superado.')
    failures=[]
    # Fit fine first, then offer a valid coarser fit instead of forcing
    # an ever-denser grid. Do not approve a shape with unmeasured deviation.
    for n in (9,17,33,65):
        if len(prepared.Faces)*(2*n-1)**2>3_000_000:break
        try:
            fits=[];repairs=[];strategies=[]
            for i,f in enumerate(prepared.Faces):
                try:
                    if recovery is None:
                        fits.append(fitted_face(f,field,n,repairs))
                    else:
                        remaining=min(MAX_FACES,3_000_000//(2*n-1)**2)-len(fits)-(len(prepared.Faces)-i-1)
                        qs,e,method=recovery.fit_central_face(cad,f,field,n,repairs,remaining)
                        fits.extend((q,e) for q in qs)
                        if method!='direct':strategies.append((i+1,method,len(qs)))
                except Exception as exc:raise ValueError('Face%d (%s): %s'%(i+1,type(f.Surface).__name__,exc)) from exc
            error=max(x[1] for x in fits)
            if error>max(FIT_LEVELS):raise ValueError('Error muestreado %.6g mm.'%error)
            if error>tol and n<33:continue
            try:result,info=sew_adaptive(App,Part,[q for q,_ in fits],max(DEFAULT_FIT,error))
            except ValueError as exc:
                try:result,info=guarded_sew(prepared,[q for q,_ in fits],field,max(DEFAULT_FIT,error))
                except Exception as fallback:
                    if recovery is None:raise ValueError(str(exc)+' '+str(fallback)) from fallback
                    try:result,info=recovery.sew_total([q for q,_ in fits],source,error)
                    except Exception as last:raise ValueError(str(exc)+' '+str(fallback)+' '+str(last)) from last
            if euler(result)!=euler(source):raise ValueError('La deformación modifica la topología global.')
            # Verify transformed original vertices against the resulting
            # boundary and verify BOP before exposing the candidate.
            boundary=Part.Compound(result.Edges)
            shell=Part.Compound(result.Faces)
            for v,x in zip(source.Vertexes,field(np.asarray([xyz(v.Point) for v in source.Vertexes]))):
                # Isolated internal markers are geometric samples, not
                # vertices on trim curves. Do not demand creation of an edge.
                target=shell if str(v.Orientation) in ('Internal','External') else boundary
                error=max(error,float(Part.Vertex(vec(x)).distToShape(target)[0]))
            if error>max(FIT_LEVELS):raise ValueError('Desviación de nodos/ajuste %.6g mm.'%error)
            warnings=source_warnings+info.get('warnings',[])
            if strategies:
                warnings.append(getattr(recovery,'label','Recuperación local de flexión')+': '+', '.join('Face%d: %s (%d)'%x for x in strategies))
            if repairs:warnings.append('Contornos reparados localmente: %d; separación máxima %.6g mm; tolerancia real máxima %.6g mm.'%(len(repairs),max(x[0] for x in repairs),max(x[1] for x in repairs)))
            if error>tol:warnings.append('Ajuste orgánico aproximado: %.6g mm (preferido %.6g mm).'%(error,tol))
            info.update(error=error,samples=n,tolerance=max(tol,error),warnings=list(dict.fromkeys(warnings)),field_mode='organic-trimmed',prepared_faces=len(prepared.Faces),trim_repairs=len(repairs))
            return result,info
        except Exception as exc:failures.append('n=%d: %s'%(n,str(exc)))
    raise OrganicDeformationError('No se obtuvo una deformación CAD recortada válida. '+(' | '.join(failures[-3:]) or 'Presupuesto de cálculo superado.'))

class NodalField:
    """Common smooth displacement; selected nodes are interpolation constraints.

    For rotations/scales use the weighted local affine increments in addition
    to nodal translations, while keeping node positions exactly interpolated.
    """
    def __init__(self,points,delta,linear=None):
        self.p=np.asarray(points,float);self.d=np.asarray(delta,float)
        self.linear=np.zeros((len(self.p),3,3)) if linear is None else np.asarray(linear,float)
        self.base=None
        if 2<len(self.p)<=500:
            from freeform_tools_smooth_field import LocalSmoothField
            try:self.base=LocalSmoothField(self.p,self.d)
            except ValueError:pass
        self.scale=max(.01,float(np.linalg.norm(np.ptp(self.p,axis=0))))
    def __call__(self,q):
        q=np.asarray(q,float);flat=q.reshape(-1,3);out=np.empty_like(flat)
        for i in range(0,len(flat),256):
            x=flat[i:i+256];v=x[:,None,:]-self.p
            d2=np.sum(v*v,axis=-1);weights=1./np.maximum(d2/self.scale**2,1e-20)**2
            weights/=weights.sum(axis=1,keepdims=True)
            disp=weights@self.d if self.base is None else self.base(x)-x
            if np.any(self.linear):
                disp+=np.einsum('ij,jab,ijb->ia',weights,self.linear,v,optimize=True)
            out[i:i+len(x)]=x+disp
        return out.reshape(q.shape)

class OrganicModel:
    """Editor protocol for solids that cannot be converted into a quad grid."""
    organic=True
    def __init__(self,cad,source):
        validate_basic(source);bop(source)
        self.cad=cad;self.source=source;self.faces=cad.faces(source);self.edges=cad.edges(source)
        self.points=np.asarray(cad.nodes(source),float);self.tol=fit_target(source.BoundBox.DiagonalLength)
        self.ends=[];self.face_ids=[];self.pole_edges=set();self.sample_hits=0
        self.specs=[('organic',) for f in self.faces]
        if not len(self.points):raise ValueError('El sólido no dispone de vértices editables.')
        for e in self.edges:
            verts=e.Vertexes
            if not verts:raise ValueError('Arista sin vértices editables.')
            ids=[]
            for v in verts:
                hits=[i for i,x in enumerate(source.Vertexes) if x.isSame(v)]
                if len(hits)!=1:raise ValueError('Correspondencia topológica ambigua.')
                ids.append(hits[0])
            self.ends.append((ids[0],ids[-1]))
        for f in self.faces:self.face_ids.append([i for i,e in enumerate(self.edges) if any(e.isSame(j) for j in f.Edges)])
    def _edge_grid(self,i,n):
        return self.cad.edge_samples(self.edges[i],np.linspace(0,1,2*n-1))
    def samples(self,n):
        t=np.linspace(0,1,2*n-1)
        edges=[self._edge_grid(i,n) for i in range(len(self.edges))]
        faces=[]
        for f in self.faces:
            a,b,c,d=f.ParameterRange
            q=[xyz(f.valueAt(u,v)) for u in np.linspace(a,b,n) for v in np.linspace(c,d,n) if f.isPartOfDomain(u,v)]
            faces.append(np.asarray(q,float).reshape(-1,3) if q else None)
        return t,edges,faces
    def protect_axial_caps(self,field,selected):
        # General trimmed supports are allowed to curve. Only the explicit
        # element mask (if requested) imposes a mandatory constraint.
        return field
    def smooth_field(self,delta,linear=None):
        return NodalField(self.points,delta,linear),'organic-trimmed'
    def build(self,target,linear=None,smooth=False):
        target=np.asarray(target,float)
        if target.shape!=self.points.shape or not np.isfinite(target).all():raise ValueError('Coordenadas no válidas.')
        delta=target-self.points
        if np.max(np.abs(delta))<1e-10 and (linear is None or np.max(np.abs(linear))<1e-10):
            return self.source,dict(error=0.,samples=0,tolerance=self.tol,warnings=[])
        for i,p in enumerate(target):
            if np.any(np.linalg.norm(target[:i]-p,axis=1)<1e-7):raise ValueError('La operación hace coincidir vértices; usa fusión explícita.')
        result,info=self.build_modifier(NodalField(self.points,delta,linear),'organic-trimmed')
        # For individual edits, verify actual vertices, not only proximity to
        # any curve. Distinct nodal identities must survive the operation.
        actual=np.asarray([xyz(v.Point) for v in result.Vertexes])
        used=set();peak=0.
        for i,p in enumerate(target):
            dist=np.linalg.norm(actual-p,axis=1);j=int(np.argmin(dist));d=float(dist[j])
            local=np.linalg.norm(target-p,axis=1);local[i]=np.inf
            cap=min(.5,float(local.min())*.25,max(.01,info['error']+float(result.getTolerance(1))))
            if j in used or d>cap:raise ValueError('No se conserva un vértice editado de forma inequívoca (%.6g mm).'%d)
            used.add(j);peak=max(peak,d)
        info['node_error']=peak;info['error']=max(peak,info['error'])
        return result,info
    def build_modifier(self,field,mode='organic-trimmed'):
        try:
            return deform_solid(self.cad,self.source,field)
        except OrganicDeformationError as original:
            # Only direct CAD editing opts in. Other organic consumers
            # (cage, twist, axial, relaxation) retain their validated routes.
            if mode not in ('organic-trimmed','restricted'):raise
            import freeform_tools_edit_recovery as recovery
            try:
                result,info=deform_solid(self.cad,self.source,field,recovery)
            except OrganicDeformationError as exc:
                raise OrganicDeformationError(
                    str(original)+' | Recuperación de edición CAD: '+str(exc)) from exc
            info['edit_recovery']=True
            info['edit_recovery_reason']=str(original)
            info.setdefault('warnings',[]).append('Recuperación alternativa de edición CAD aplicada.')
            return result,info

def smooth_trimmed(cad,shape,ids,nu,nv,strength,protect,angle,manual=()):
    """Fallback Laplacian relaxation on the actual subdivided CAD graph.
    A crease mask is a genuine constraint, not merely an angle diagnostic.
    This is distinct from the original Catmull-Clark-like quad smoother.
    """
    from freeform_tools_uv_core import partition
    from freeform_tools_constraints_object import make_mask,verify
    from freeform_tools_reconstruct_auto import seam_angle
    from freeform_tools_organic_policy import fit_target
    base,info=partition(cad,shape,ids,nu,nv)
    def exact_notice(reason):
        info.update(mode='smooth',method='exact-fallback',movement=0.,error=0.,protected=0,
                    requested_uv=(nu,nv),actual_uv=(nu,nv))
        info.setdefault('warnings',[]).append('Solo subdivisión exacta: no se pudo aplicar el suavizado solicitado. '+str(reason))
        return base,info
    try:
        m=OrganicModel(cad,base)
        adj=[set() for _ in m.points]
        for a,b in m.ends:
            if a!=b:adj[a].add(b);adj[b].add(a)
        # Work only in the selected original regions. For an entire solid
        # all vertices participate; selected region edges can be stationary.
        if len(set(ids))==len(shape.Faces):active=set(range(len(m.points)))
        else:
            active={i for i,p in enumerate(m.points) if any(on_face(shape.Faces[j],vec(p),.001)<=.001 for j in ids)}
        fixed=set();names=[]
        if protect:
            for j,e in enumerate(m.edges):
                owners=[i for i,ls in enumerate(m.face_ids) if j in ls]
                if len(owners)==2:
                    th=seam_angle(m.faces,e,*owners)
                    if th>=angle:fixed.update(m.ends[j]);names.append('Edge%d'%(j+1))
        # Manual selections are defined on the original shape. Locate their
        # split segments by multiple boundary samples before freezing them.
        for j in manual:
            old=shape.Edges[j];found=False
            for k,e in enumerate(m.edges):
                if all(Part.Vertex(x).distToShape(old)[0]<=.001 for x in e.discretize(Number=7)):
                    fixed.update(m.ends[k]);names.append('Edge%d'%(k+1));found=True
            if not found:raise ValueError('No se pudo identificar una arista protegida.')
        delta=np.zeros_like(m.points)
        for i in active-fixed:
            if adj[i]:delta[i]=(m.points[sorted(adj[i])].mean(0)-m.points[i])*(strength*.5)
        movement=float(np.linalg.norm(delta,axis=1).max())
        if movement<=1e-10:return exact_notice('No queda desplazamiento libre con las protecciones actuales.')
        field=NodalField(m.points,delta)
        names=tuple(dict.fromkeys(names))
        if names:
            width=max(.01,float(np.median([e.Length for e in m.edges if e.Length>1e-8]))*.4)
            field=make_mask(base,names,width).wrap(field)
        movement=float(np.linalg.norm(field(m.points)-m.points,axis=1).max())
        if movement<=1e-10:return exact_notice('No queda desplazamiento libre con las protecciones actuales.')
        result,details=deform_solid(cad,base,field)
        deviation=verify(base,result,names,fit_target(base.BoundBox.DiagonalLength),field)
        info['warnings']=list(dict.fromkeys(info.get('warnings',[])+details.get('warnings',[])))
        info.update({k:v for k,v in details.items() if k!='warnings'})
        info.update(mode='smooth',method='organic-relax',movement=movement,protected=len(names),protected_error=deviation,
                    after=len(result.Faces),volume_after=result.Volume,requested_uv=(nu,nv),actual_uv=(nu,nv))
        return result,info
    except Exception as exc:return exact_notice(str(exc))


def save_organic_edit(doc,obj,source,world,target,reason):
    """Last resort for the existing specialized editors; always a new copy."""
    from freeform_tools_general_edit_object import CAD
    from freeform_tools_solid_object import match
    from freeform_tools_inset_object import save_result
    m=OrganicModel(CAD(),source)
    ordered=[target[match(world,tuple(p))] for p in m.points]
    result,info=m.build(ordered)
    warnings=list(info.get('warnings',[]))+['El método CAD especializado no pudo cerrar la edición. Se creó una copia orgánica. '+str(reason)]
    doc.openTransaction('FreeForm Tools 3D: edición orgánica alternativa')
    try:
        out=save_result(doc,obj,result,' — Edición orgánica')
        out.addProperty('App::PropertyBool','FFT3DUVEditable','FreeForm Tools 3D').FFT3DUVEditable=True;out.setEditorMode('FFT3DUVEditable',1)
        out.addProperty('App::PropertyFloat','FFT3DSampledError','FreeForm Tools 3D').FFT3DSampledError=info['error'];out.setEditorMode('FFT3DSampledError',1)
        from freeform_tools_organic_policy import store_warnings
        store_warnings(out,warnings,merge=True)
        doc.recompute();doc.commitTransaction()
    except Exception:doc.abortTransaction();doc.recompute();raise
    App.Console.PrintWarning('FreeForm Tools 3D: '+'; '.join(warnings)+'\n')
    return out
