"""Automatic selected-face unification. Local policy; other editors untouched.

Geometric fidelity is sampled on trimmed BRep boundaries, in both directions.
No mesh conversion, global removeSplitter, forced tolerances or implicit
modification of unselected faces.
"""
import math
from time import perf_counter
import Part
from freeform_tools_brep_validation import check_bop, topology_budget
from freeform_tools_reconstruct_grid import fit_grid, IncompleteGridError
from freeform_tools_reconstruct_irregular import complete_region
from freeform_tools_simplify_core import face_candidates

ANALYTIC = {'Plane', 'Cylinder', 'Cone', 'Sphere', 'Toroid', 'Torus'}
DEFAULT_TOLERANCE = .1
# Cooperative effort limit: individual native/fit operations cannot be interrupted.
FIT_SECONDS = 180.
MAX_FITS = 64
MAX_TOLERANCE = 5.


def basic(s):
    if (s.isNull() or len(s.Solids) != 1 or len(s.Shells) != 1
            or not s.isClosed() or not s.Shells[0].isClosed()
            or not s.isValid() or not math.isfinite(s.Volume) or s.Volume <= 0):
        raise ValueError('Se requiere un sólido BRep cerrado, válido y de volumen positivo.')
    if s.check(False):
        raise ValueError('El sólido no supera la comprobación topológica básica.')


def selection(s, names):
    if not names or any(not n.startswith('Face') or not n[4:].isdigit()
                        or not 1 <= int(n[4:]) <= len(s.Faces) for n in names):
        raise ValueError('Selecciona únicamente caras de un mismo sólido.')
    return set(int(n[4:])-1 for n in names)


def topology(cad, s, ids):
    fs, es = list(s.Faces), list(s.Edges)
    buckets = {}
    for j,e in enumerate(es):
        buckets.setdefault(cad.topology_key(e), []).append(j)
    owners = [set() for e in es]
    for i,f in enumerate(fs):
        for e in f.Edges:
            hits = [j for j in buckets.get(cad.topology_key(e), ()) if e.isSame(es[j])]
            if not hits:  # version-dependent hash implementations
                hits = [j for j,x in enumerate(es) if e.isSame(x)]
            if not hits: raise ValueError('Arista sin correspondencia topológica.')
            owners[hits[0]].add(i)
    internal = [j for j,o in enumerate(owners) if len(o)==2 and o <= ids]
    return fs,es,owners,internal


def samples(f, dense=False):
    """Sample actual trim: boundary, UV interior and knot spans."""
    n = 17 if dense else 7
    for e in f.Edges:
        if e.Length > 1e-10:
            for p in e.discretize(Number=n): yield p
        else:
            for v in e.Vertexes: yield v.Point
    a,b,c,d = f.ParameterRange
    surf=f.Surface
    def axis(lo,hi,knots):
        q=[lo+(hi-lo)*(i+.5)/(9 if dense else 4) for i in range(9 if dense else 4)]
        if dense:
            k=sorted({lo,hi}|{x for x in knots if lo<x<hi})
            mids=[(x+y)/2 for x,y in zip(k,k[1:])]
            q+=mids[::max(1,math.ceil(len(mids)/16))]
        return sorted(set(q))
    us=axis(a,b,surf.getUKnots() if hasattr(surf,'getUKnots') else [])
    vs=axis(c,d,surf.getVKnots() if hasattr(surf,'getVKnots') else [])
    for u in us:
        for v in vs:
            if f.isPartOfDomain(u,v): yield f.valueAt(u,v)


def distance(fs, targets, limit, dense=True):
    if not fs:return 0.
    if not targets:raise ValueError('No hay superficie correspondiente.')
    target=targets[0] if len(targets)==1 else Part.Compound(targets)
    worst=0.
    for f in fs:
        count=0
        for p in samples(f,dense):
            count+=1
            d=Part.Vertex(p).distToShape(target)[0]
            if not math.isfinite(d) or d>limit+1e-10:
                raise ValueError('Desviación muestreada %.6g mm supera %.6g mm.'%(d,limit))
            worst=max(worst,d)
        if not count:raise ValueError('No se pudo muestrear una cara.')
    return worst


def two_way(a,b,limit,dense=True):
    return distance(a,b,limit,dense),distance(b,a,limit,dense)


def bounds(f):
    b=f.BoundBox
    return (b.XMin,b.YMin,b.ZMin,b.XMax,b.YMax,b.ZMax)


def mapping(cad, old, new, old_ids, margin):
    """One-to-one geometry matching, independent of edge resegmentation."""
    buckets={}
    for j,f in enumerate(new):
        buckets.setdefault(cad.topology_key(f),[]).append(j)
    free=set(range(len(new))); matched={}
    for i in old_ids:
        hits=[j for j in buckets.get(cad.topology_key(old[i]),()) if j in free and old[i].isSame(new[j])]
        if hits:
            matched[i]=hits[0];free.remove(hits[0])
    # A sewing/merge operation may copy an untouched support and split edges.
    boxes={j:bounds(new[j]) for j in free}
    for i in old_ids:
        if i in matched:continue
        f=old[i]; bb=bounds(f)
        possible=[j for j in free if max(abs(x-y) for x,y in zip(bb,boxes[j]))<=2*margin
                  and abs(f.Area-new[j].Area)<=max(.1,margin*(f.OuterWire.Length+new[j].OuterWire.Length))]
        for j in sorted(possible,key=lambda j:abs(f.Area-new[j].Area)):
            if len(f.Wires)!=len(new[j].Wires) or type(f.Surface).__name__!=type(new[j].Surface).__name__:continue
            try:two_way([f],[new[j]],margin,True)
            except Exception:continue
            matched[i]=j;free.remove(j);break
        else:raise ValueError('No se pudo conservar una cara no incluida en la operación.')
    return matched,free


def euler(s):
    return len(s.Vertexes)-sum(e.Length>1e-9 for e in s.Edges)+sum(2-len(f.Wires) for f in s.Faces)


def margin(s,tol):
    # Independent from fidelity: keep neighboring small features distinct.
    return min(.01,.1*tol,max(.001,topology_budget(s,tol)))


def validate(cad,source,result,ids,tol,sew_margin=None):
    basic(result)
    if euler(source)!=euler(result):raise ValueError('Ha cambiado la topología global (Euler).')
    limit=margin(source,tol) if sew_margin is None else min(tol,sew_margin)
    observed=cad.max_tolerance(result)
    if not math.isfinite(observed) or observed>max(cad.max_tolerance(source),2*limit):
        raise ValueError('Tolerancia topológica excesiva: %.6g mm.'%observed)
    fs,gs=list(source.Faces),list(result.Faces)
    matched,remaining=mapping(cad,fs,gs,set(range(len(fs)))-ids,min(tol,limit))
    # Skip only genuinely identical selected faces; compare all changed
    # regions together (a merged surface can replace many old faces).
    buckets={}
    for j in remaining:buckets.setdefault(cad.topology_key(gs[j]),[]).append(j)
    changed=[]
    for i in sorted(ids):
        same=next((j for j in buckets.get(cad.topology_key(fs[i]),()) if j in remaining and fs[i].isSame(gs[j])),None)
        if same is None:changed.append(fs[i])
        else:remaining.remove(same)
    d1,d2=two_way(changed,[gs[j] for j in sorted(remaining)],tol)
    delta=abs(result.Volume-source.Volume)
    # Swept-area reference instead of zero volume difference or parts-per-billion.
    vol_limit=max(.1,sum(f.Area for f in changed)*tol)
    if not math.isfinite(delta) or delta>vol_limit+1e-9:
        raise ValueError('Variación de volumen %.6g mm³ supera la referencia %.6g mm³.'%(delta,vol_limit))
    warnings=check_bop(result,advisory=True,organic=True)
    return dict(error_forward=d1,error_backward=d2,volume_delta=delta,volume_reference=vol_limit,
                topological_tolerance=observed,warnings=list(warnings)), set(range(len(gs)))-set(matched.values())


def native_sewing(faces,tolerance):
    import FreeCAD as App
    import Surface
    old=App.ActiveDocument; oldname=old.Name if old is not None else None
    doc=None
    try:
        try:doc=App.newDocument('FFT3DUnificationSewing',hidden=True,temporary=True)
        except TypeError:doc=App.newDocument('FFT3DUnificationSewing',hidden=True)
        src=doc.addObject('Part::Feature','InputFaces');src.Shape=Part.Compound(faces).copy()
        feature=doc.addObject('Surface::Sewing','Sewing')
        feature.ShapeList=[(src,['Face%d'%(i+1) for i in range(len(src.Shape.Faces))])]
        feature.Tolerance=float(tolerance);feature.Nonmanifold=False
        feature.SewingOption=True;feature.DegenerateShape=True;feature.CutFreeEdges=True
        doc.recompute()
        if 'Invalid' in getattr(feature,'State',[]):raise ValueError('Surface::Sewing no pudo calcular la geometría.')
        return feature.Shape.copy()
    finally:
        try:
            if doc is not None:App.closeDocument(doc.Name)
        finally:
            if oldname is not None and (App.ActiveDocument is None or App.ActiveDocument.Name!=oldname):App.setActiveDocument(oldname)


def sew(cad,faces,limit,validate_result=None,deadline=float("inf")):
    errors=[]
    for m in sorted(set(min(limit,x) for x in (1e-7,1e-5,1e-4,.001,.01,.05,.1,.25,limit))):
        for native in (False,True) if m==limit else (False,):
            if perf_counter()>deadline:raise ValueError("Cosido: presupuesto de cálculo agotado.")
            try:
                if native:
                    c=native_sewing(faces,m)
                else:
                    c=Part.Compound(faces).copy();c.sewShape(m)
                if len(c.Shells)!=1 or not c.Shells[0].isClosed() or len(c.Faces)!=len(faces):
                    raise ValueError('El cosido no conserva una única envolvente cerrada.')
                out=Part.makeSolid(c.Shells[0])
                if out.Volume<0:out.reverse()
                basic(out)
                if validate_result is not None:validate_result(out,m)
                return out
            except Exception as exc:errors.append(str(exc))
    raise ValueError('Cosido: '+errors[-1])


def components(ids,owners,internal,predicate=lambda j,a,b:True):
    graph={i:set() for i in ids}
    for j in internal:
        a,b=sorted(owners[j])
        if predicate(j,a,b):graph[a].add(b);graph[b].add(a)
    out=[];remaining=set(ids)
    while remaining:
        group={min(remaining)};queue=list(group)
        while queue:
            unseen=graph[queue.pop()]-group
            group.update(unseen);queue.extend(unseen)
        remaining-=group
        if len(group)>1:out.append(group)
    return sorted(out,key=lambda g:(-len(g),min(g)))


def seam_angle(fs,e,a,b):
    # Orientation-aware outward normals; do not identify inverted normals.
    try:
        values=[]
        for t in (.08,.2,.35,.5,.65,.8,.92):
            p=e.valueAt(e.FirstParameter+(e.LastParameter-e.FirstParameter)*t)
            n=fs[a].normalAt(*fs[a].Surface.parameter(p));m=fs[b].normalAt(*fs[b].Surface.parameter(p))
            values.append(math.degrees(n.getAngle(m)))
        return max(values) if all(math.isfinite(x) for x in values) else float('inf')
    except Exception:return float('inf')


def stages(tol):
    # A geometric tolerance is not a request to inflate OCCT's topology.
    # Start conservatively, then allow actual small boundary displacement.
    # No tolerance is written into edges/vertices; sewing must truly close.
    return [
        dict(crest=5.,tangent=1.,seam=1.,rim=min(.01,.1*tol),mixed=False,reparam=False,uv_eps=1e-7,max_cells=36),
        dict(crest=10.,tangent=3.,seam=2.,rim=min(.05,.25*tol),mixed=False,reparam=True,uv_eps=1e-5,max_cells=48),
        dict(crest=15.,tangent=5.,seam=3.,rim=min(.15,.5*tol),mixed=True,reparam=True,uv_eps=1e-4,max_cells=64),
        dict(crest=25.,tangent=10.,seam=5.,rim=min(.5,tol),mixed=True,reparam=True,uv_eps=5e-4,max_cells=64),
    ]


def group_options(ids,owners,inner,qualifies,cap):
    # Large regions are split into connected chunks rather than immediately
    # reducing the entire selection to arbitrary pairs. Failed groups are
    # further subdivided independently. Geometry and topology determine links.
    graph={i:set() for i in ids}
    for j in inner:
        a,b=sorted(owners[j])
        if qualifies(j,a,b):graph[a].add(b);graph[b].add(a)
    def chunk(g,n,seed=None):
        if not g:return set()
        visited=set();queue=[min(g) if seed is None else seed]
        while queue and len(visited)<n:
            x=queue.pop(0)
            if x in visited or x not in g:continue
            visited.add(x);queue.extend(sorted(graph[x]&g-visited))
        return visited
    options=[];known=set()
    def add(g):
        key=tuple(sorted(g))
        if len(g)>1 and key not in known:known.add(key);options.append(g)
    groups=components(ids,owners,inner,qualifies)
    for group in groups:
        if len(group)<=cap:add(group)
        else:
            remaining=set(group)
            while remaining:
                g=chunk(remaining,cap);remaining-=g;add(g)
            # Alternative window across the partition (different seed).
            add(chunk(group,cap,max(group)))
    # Different-sized connected windows, favour independent groups before pairs.
    for group in groups:
        for n in (max(4,min(cap//2,len(group)//2)),max(3,min(12,len(group)//3))):
            if n>=len(group):continue
            remaining=set(group)
            while remaining:
                g=chunk(remaining,n);remaining-=g;add(g)
    for j in inner:
        a,b=sorted(owners[j])
        if qualifies(j,a,b):add({a,b})
    return options


def automatic(cad,source,names,tol=DEFAULT_TOLERANCE,effort=FIT_SECONDS):
    from freeform_tools_reconstruct_chart import candidates as chart_candidates
    start=perf_counter();deadline=start+effort
    source=source.copy();basic(source)
    if not math.isfinite(tol) or not .001<=tol<=MAX_TOLERANCE:
        raise ValueError('Tolerancia geométrica: 0,001 a 5 mm.')
    original_ids=selection(source,names);ids=set(original_ids);s=source
    details=[];steps=[];info=None;simplified=0;attempts=0;analytic_losses={};limited=False
    def note(message):
        details.append(message[:800])
        if len(details)>160:del details[0]
    def adopt(out,group,label,reduce=True,rim=None,strategy=None,policy=None,lost=None):
        nonlocal s,ids,info
        if reduce and len(out.Faces)>=len(s.Faces):raise ValueError('No reduce el número de caras.')
        if not reduce and len(out.Faces)!=len(s.Faces):raise ValueError('La simplificación altera la topología de caras.')
        local,local_ids=validate(cad,s,out,group,tol,rim)
        cumulative,newids=validate(cad,source,out,original_ids,tol,rim) if s is not source else (local,local_ids)
        step=dict(method=label,before=len(s.Faces),after=len(out.Faces))
        if strategy:step['strategy']=strategy
        if policy:
            step.update(crest_limit=policy['crest'],tangent_limit=policy['tangent'],rim_limit=rim)
        if lost:
            step['analytic_replaced']=dict(lost)
            for k,v in lost.items():analytic_losses[k]=analytic_losses.get(k,0)+v
        steps.append(step);s,ids,info=out,newids,cumulative
    def exact(group):
        fs,es,owners,inner=topology(cad,s,group)
        if not inner:return False
        for lin,ang in ((1e-7,1e-7),(margin(s,tol),1e-3),(min(.05,.25*tol),.003)):
            try:
                out=cad.unify_selected(s,[e for j,e in enumerate(es) if j not in inner],lin,ang)
                adopt(out,group,'Dominio común' if lin==1e-7 else 'Dominio común (margen local)',rim=max(margin(s,tol),lin));return True
            except Exception as exc:note('Dominio común: '+str(exc))
        return False

    # Native common-domain priority, regardless of type/number of regions.
    if len(ids)>1:
        if not exact(ids):
            fs,es,owners,inner=topology(cad,s,ids)
            groups=components(ids,owners,inner,lambda j,a,b:seam_angle(fs,es[j],a,b)<=5)
            original_groups=[[fs[i] for i in g] for g in groups]
            for group in original_groups:
                if perf_counter()>deadline:break
                current={i for i,f in enumerate(s.Faces) if any(f.isSame(x) for x in group)}
                if len(current)>1 and current!=ids:exact(current)

    for level,policy0 in enumerate(stages(tol)):
        if len(ids)<2 or perf_counter()>deadline or attempts>=MAX_FITS:break
        tried=set()
        # Allocate attempts to all stages; avoid spending the entire budget
        # on hundreds of failing pairs in the conservative first pass.
        quota=(10,14,18,24)[level];used=0
        # Cooperative wall budget per stage; a native operation may overrun.
        stage_deadline=min(deadline,perf_counter()+max(8,(deadline-perf_counter())/(4-level)))
        while len(ids)>1 and attempts<MAX_FITS and used<quota and perf_counter()<stage_deadline:
            fs,es,owners,inner=topology(cad,s,ids)
            angles={j:seam_angle(fs,es[j],*sorted(owners[j])) for j in inner}
            def qualifies(j,a,b):
                ka,kb=type(fs[a].Surface).__name__,type(fs[b].Surface).__name__
                if not policy0['mixed'] and ka in ANALYTIC and kb in ANALYTIC and ka!=kb:return False
                return angles[j]<=policy0['crest']
            options=group_options(ids,owners,inner,qualifies,policy0['max_cells'])
            group=next((g for g in options if tuple(sorted(cad.topology_key(fs[i]) for i in g)) not in tried),None)
            if group is None:break
            tried.add(tuple(sorted(cad.topology_key(fs[i]) for i in group)));attempts+=1;used+=1
            gfs=[fs[i] for i in sorted(group)];ging=[j for j in inner if owners[j]<=group]
            if any(angles[j]>policy0['crest'] for j in ging):
                note('Región descartada: cresta interna supera el margen angular de la fase.');continue
            rim=policy0['rim'];policy=dict(policy0,deadline=min(stage_deadline,perf_counter()+max(8,min(30.,stage_deadline-perf_counter()))),candidate_failures=5)
            loss={}
            for f in gfs:
                k=type(f.Surface).__name__
                if k in ANALYTIC:loss[k]=loss.get(k,0)+1
            # Preserve analytic faces through native exact attempts. If two
            # different native analytic faces still require a freeform fit,
            # only the final two passes permit replacing them by a spline.
            if loss and level<2 and len(loss)>1:continue
            def accept(candidate,strategy=None):
                patch=candidate[0]
                def checked(out,actual):
                    if len(out.Faces)!=len(fs)-len(group)+1:raise ValueError('El cosido no conserva las caras restantes.')
                    adopt(out,group,'Ajuste B-spline',rim=rim,strategy=strategy or str(candidate[5]),policy=policy,lost=loss if type(patch.Surface).__name__ not in ANALYTIC else None)
                # A merely closed tentative shell is not enough: retry sewing
                # at the next actual margin if validation fails.
                return sew(cad,[f for i,f in enumerate(fs) if i not in group]+[patch],rim,validate_result=checked,deadline=policy["deadline"])
            accepted=False
            try:
                try:fit_grid(cad,gfs,[es[j] for j in ging],tol,policy['crest'],accept,organic=True,rim_limit=rim,policy=policy)
                except IncompleteGridError:
                    layout,mask=complete_region(cad,fs,sorted(group),es,ging,tol,policy['crest'],rim,policy)
                    fit_grid(cad,gfs,[es[j] for j in ging],tol,policy['crest'],accept,organic=True,rim_limit=rim,layout=layout,trim_cells=mask,policy=policy)
                accepted=True
            except Exception as exc:note('Ajuste %d caras, fase %d: '%(len(group),level+1)+str(exc))
            # General trimmed chart, not contingent on four UV sides. Only
            # attempt after the exact route/lattice and only in relaxed stages.
            if not accepted and level>=1 and perf_counter()<policy['deadline']:
                if loss and level<2:continue
                try:
                    boundary=[e for j,e in enumerate(es) if len(owners[j]&group)==1 and j not in ging]
                    for patch,err,edge_error in chart_candidates(gfs,boundary,tol,rim,policy['deadline'],policy['tangent']):
                        try:
                            accept((patch,err,edge_error),strategy='Carta física recortada');accepted=True;break
                        except Exception as exc:note('Carta/validación: '+str(exc))
                    if not accepted:note('Carta: ningún candidato aceptado.')
                except Exception as exc:note('Carta: '+str(exc))

        if used>=quota or perf_counter()>=stage_deadline:limited=True

    # Optional pole reduction only when there is time and a genuine reduction.
    if perf_counter()<deadline:
        pending=[s.Faces[i] for i in ids if type(s.Faces[i].Surface).__name__=='BSplineSurface'
                 and s.Faces[i].Surface.NbUPoles*s.Faces[i].Surface.NbVPoles>=25]
        # Size/time-derived budget rather than a fixed 12-face selection gate.
        for face in pending:
            if perf_counter()>deadline:break
            try:
                fs=list(s.Faces);i=next(i for i,f in enumerate(fs) if f.isSame(face))
                rim=stages(tol)[-1]['rim'];candidates,failures=face_candidates(cad,face,tol,rim,tangent_limit=5.,uv_eps=1e-4)
                for _,patch,data in candidates:
                    try:
                        if not cad.boundary_matches(face,patch,rim):continue
                        def checked(out,actual):adopt(out,{i},'Reducción de polos',False,rim=rim)
                        sew(cad,[f for j,f in enumerate(fs) if j!=i]+[patch],rim,validate_result=checked,deadline=deadline);simplified+=1;break
                    except Exception as exc:note('Polos: '+str(exc))
            except Exception as exc:note('Polos: '+str(exc))
    if not steps:
        raise ValueError('No se encontró una unificación compatible. El sólido original permanece intacto.\n'+'\n'.join(details[-3:]))
    info.update(before=len(source.Faces),after=len(s.Faces),selected=len(original_ids),
                selected_after=len(ids),simplified=simplified,steps=steps,attempts=attempts,
                details=details,effort_limited=limited or perf_counter()-start>=effort or attempts>=MAX_FITS,
                seconds=perf_counter()-start,tolerance=tol,analytic_replaced=analytic_losses)
    return s,info
