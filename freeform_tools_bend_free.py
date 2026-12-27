"""Experimental independent-plane protected bend: arbitrary native cuts.
The established total and parallel fields are unchanged.
"""
import math
import numpy as np
from freeform_tools_bend_core import BendField,projected_limits


def unit(p):
    p=np.asarray(p,float)
    if p.shape!=(3,) or not np.isfinite(p).all() or np.linalg.norm(p)<1e-12:
        raise ValueError('Dirección de plano no válida.')
    return p/np.linalg.norm(p)


def inward(c0,c1,n):
    n=unit(n)
    return n if np.dot(np.asarray(c1)-c0,n)>=0 else -n


class FreePlaneField:
    def __init__(self,c0,n0,c1,n1,angle,direction):
        self.base=np.asarray(c0,float).copy()
        self.end=np.asarray(c1,float).copy()
        self.n0=inward(self.base,self.end,n0);self.n1=inward(self.end,self.base,n1)
        chord=self.end-self.base
        self.arc=BendField(self.base,chord,np.linalg.norm(chord),angle,direction)
        self.axis=self.arc.axis;self.direction=self.arc.direction;self.side=self.arc.side
        self.angle=self.arc.angle;self.length=self.arc.length;self.k=self.arc.k
        # Preview field clamps progress to the actual regions. The fitter
        # separately receives the rational extension beyond trimmed supports.
        self.floor=max(1e-10,self.length*1e-8)

    @property
    def radius(self):return self.arc.radius

    def distances(self,points):
        p=np.asarray(points,float)
        return (p-self.base)@self.n0,(p-self.end)@self.n1

    def progress(self,points):
        d0,d1=self.distances(points)
        return np.where(d0<=0,0.,np.where(d1<=0,1.,d0/np.maximum(d0+d1,self.floor)))

    def map_at(self,p,t):
        p=np.asarray(p,float)
        if not self.angle:return p.copy()
        q=p-self.base;a,b=self.axis,self.direction
        s=t*self.length;u=q@b;v=q@self.side;r=q@a-s
        th=self.k*s
        # Rotate the residual from the reference chord section, not just
        # its radial projection. The complete oblique cut follows a rigid pose.
        return (self.arc(self.base+s[...,None]*a)+
                (r*np.cos(th)-u*np.sin(th))[...,None]*a+
                (r*np.sin(th)+u*np.cos(th))[...,None]*b+v[...,None]*self.side)

    def __call__(self,p):return self.map_at(p,self.progress(p))

    def support_field(self,p):
        d0,d1=self.distances(p)
        return self.map_at(p,d0/np.maximum(d0+d1,self.floor))

    def centerline(self,count=65):return self.arc.centerline(count)

    def planes(self):return ((self.base,self.n0),(self.end,self.n1))


def split_display_plane(p,f,c,n,limit):
    from freeform_tools_mesh_ffd import edge_data,_split_edges
    _,e,inv,_=edge_data(f);d=(p-c)@n
    eps=16*np.finfo(float).eps*max(1.,float(np.max(np.abs(p))),float(np.max(np.abs(c))))
    a,b=d[e].T;mark=((a<-eps)&(b>eps))|((a>eps)&(b<-eps))
    if mark.any():
        i,j=e[mark].T;u=(d[i]/(d[i]-d[j]))[:,None];q=p[i]+u*(p[j]-p[i])
        q-=((q-c)@n)[:,None]*n
        p,f=_split_edges(p,f,e,inv,mark,limit,split_points=q)
    return p,f


def preview_free(points,faces,field,limit=45000):
    from freeform_tools_mesh_ffd import edge_data,_split_edges
    p=np.asarray(points,float);f=np.asarray(faces,np.int64).reshape(-1,3)
    for c,n in field.planes():p,f=split_display_plane(p,f,c,n,limit)
    for _ in range(8):
        _,e,inv,_=edge_data(f);t=field.progress(p)
        mark=np.ptp(t[e],axis=1)>1/24
        if not mark.any() or len(f)+int(mark[inv].sum())>limit:break
        p,f=_split_edges(p,f,e,inv,mark,limit)
    _,edges,inv,_=edge_data(f);contours=[]
    eps=1e-8*max(1.,float(np.linalg.norm(np.ptp(p,axis=0))))
    for c,n in field.planes():
        z=(p-c)@n;on=np.all(np.abs(z[edges])<=eps,axis=1)
        noncoplanar=np.any(np.abs(z[f])>eps,axis=1)
        touch=np.bincount(inv.ravel(),weights=np.repeat(noncoplanar,3),minlength=len(edges))>0
        contours.append(edges[on&touch])
    return p,f,contours


def _half(source,c,n,positive):
    import FreeCAD as App
    import Part
    v=lambda p:App.Vector(*map(float,p))
    n=n if positive else -n
    b=source.BoundBox;center=np.array(tuple(b.Center));span=max(1.,np.linalg.norm(center-c)+b.DiagonalLength*2.)
    r=Part.makeBox(2*span,2*span,span,v((-span,-span,0)))
    r.Placement=App.Placement(v(c),App.Rotation(App.Vector(0,0,1),v(n))).multiply(r.Placement)
    return r


def _caps(s,c,n):
    hits=[]
    for f in s.Faces:
        support=f.Surface
        if type(support).__name__!='Plane':continue
        if abs(np.dot(np.array(tuple(support.Axis)),n))<1-1e-10:continue
        if abs(np.dot(np.array(tuple(support.Position))-c,n))<=1e-6:hits.append(f)
    if any(not f.isValid() or f.Area<=1e-9 for f in hits):raise ValueError('El corte no define secciones planas válidas.')
    return hits


def _split_independent(source,field,geometric=False):
    from freeform_tools_organic_policy import validate_basic
    from freeform_tools_region_general import _match_caps
    if geometric:
        from freeform_tools_bend_recovery import match_caps_geometrically as _match_caps
    (c0,n0),(c1,n1)=field.planes()
    neg0,pos0=_half(source,c0,n0,False),_half(source,c0,n0,True)
    neg1,pos1=_half(source,c1,n1,False),_half(source,c1,n1,True)
    left=source.common(neg0);right=source.common(neg1);middle=source.common(pos0).common(pos1)
    overlap=left.common(right)
    # This is a conflicting assignment of the same material to two protected
    # rigid regions, not a demanded equality of deformed volume.
    if overlap.Solids and overlap.Volume>max(1e-9,source.Volume*1e-10):
        raise ValueError('Los extremos protegidos se solapan. Reorienta o desplaza los planos.')
    regions=[]
    for r in (left,middle,right):
        if r.isNull() or not r.isValid() or not r.Solids:raise ValueError('Región vacía o inválida.')
        group=list(r.Solids)
        for s in group:validate_basic(s)
        if len(r.Faces)!=sum(len(s.Faces) for s in group):raise ValueError('El corte contiene elementos no sólidos.')
        regions.append(group)
    a=[f for s in regions[0] for f in _caps(s,c0,n0)]
    b=[f for s in regions[2] for f in _caps(s,c1,n1)]
    if not a or not b:raise ValueError('Los dos planos deben cortar el sólido.')
    _match_caps(a,[f for s in regions[1] for f in _caps(s,c0,n0)])
    _match_caps(b,[f for s in regions[1] for f in _caps(s,c1,n1)])
    return regions,(a,b)


def _shared_caps(a,b):
    """Match the actual shared native faces, independent of UV integration."""
    if len(a)!=len(b) or not a:raise ValueError('Las secciones de unión no coinciden.')
    used=set()
    for f in a:
        i=next((i for i,g in enumerate(b) if i not in used and f.isSame(g)),None)
        if i is None:raise ValueError('La partición no comparte las secciones de unión.')
        used.add(i)


def _split_shared(source,field):
    """One native general-fuse partitions the source by both half-spaces.

    The provenance map identifies the material in each region and the cut
    faces really are shared between the solids. No numerical area comparison
    between independently generated parametric trimming wires is required.
    """
    from freeform_tools_organic_policy import validate_basic
    (c0,n0),(c1,n1)=field.planes()
    pos0,pos1=_half(source,c0,n0,True),_half(source,c1,n1,True)
    _,mapping=source.generalFuse([pos0,pos1])
    if len(mapping)!=3:raise ValueError('No se pudo identificar la partición de flexión.')
    def solids(parts):return [s for p in parts for s in p.Solids]
    material,inside0,inside1=map(solids,mapping)
    regions=[[],[],[]]
    unique=[]
    for s in material:
        if any(s.isSame(x) for x in unique):continue
        unique.append(s);validate_basic(s)
        a=any(s.isSame(x) for x in inside0);b=any(s.isSame(x) for x in inside1)
        if not (a or b):raise ValueError('Los extremos protegidos se solapan. Reorienta o desplaza los planos.')
        regions[1 if a and b else 2 if a else 0].append(s)
    if not all(regions):raise ValueError('Región vacía o inválida.')
    a=[f for s in regions[0] for f in _caps(s,c0,n0)]
    b=[f for s in regions[2] for f in _caps(s,c1,n1)]
    _shared_caps(a,[f for s in regions[1] for f in _caps(s,c0,n0)])
    _shared_caps(b,[f for s in regions[1] for f in _caps(s,c1,n1)])
    return regions,(a,b)


def split_free(source,field):
    # Preserve the validated .50 path when it succeeds; if its independent
    # Boolean cuts disagree, retry from a single common native partition.
    try:return _split_independent(source,field)
    except Exception as original:
        try:return _split_shared(source,field)
        except Exception as shared:
            try:return _split_independent(source,field,geometric=True)
            except Exception as geometric:
                raise ValueError('%s — %s — %s'%(original,shared,geometric)) from geometric


def rigid_faces(regions,caps,field):
    import FreeCAD as App
    from freeform_tools_region_general import _without
    v=lambda p:App.Vector(*map(float,p))
    out=[f.copy() for s in regions[0] for f in _without(s,caps[0])]
    for s in regions[2]:
        for f in _without(s,caps[1]):
            q=f.copy();q.rotate(v(field.end),v(field.side),field.angle)
            q.translate(v(field.arc(field.end)-field.end));out.append(q)
    return out


def _minimum_denominator(middle,field):
    dn=field.n0+field.n1;mag=np.linalg.norm(dn)
    offset=float((field.base-field.end)@field.n1)
    if mag<1e-12:return offset
    return min(projected_limits(s,field.base,dn/mag)[0]*mag+offset for s in middle)


def build_free_bend(source,field):
    from freeform_tools_organic_policy import validate_basic,bop,fit_target,FIT_LEVELS
    from freeform_tools_organic_surface import open_seams
    from freeform_tools_bend_recovery import fit_central_face
    from freeform_tools_organic_policy import MAX_FACES
    from freeform_tools_region_general import _without
    from freeform_tools_bend_region import close_region
    from freeform_tools_general_edit_object import CAD
    validate_basic(source)
    if not field.angle:return source,dict(error=0.,warnings=[],field_mode='identity',volume_error_percent=0.)
    from freeform_tools_cad_input_recovery import prepare_native
    source,source_notes=prepare_native(source)
    regions,caps=split_free(source,field)
    mind=_minimum_denominator(regions[1],field)
    if mind<=max(1e-8,field.length*1e-10):
        raise ValueError('Los planos se encuentran dentro del tramo central. Desplázalos o reoriéntalos.')
    field.floor=.5*mind
    protected=rigid_faces(regions,caps,field);cad=CAD();central=[]
    for s in regions[1]:
        p=open_seams(cad,s)
        central.extend(_without(p,_caps(p,field.base,field.n0)+_caps(p,field.end,field.n1)))
    if not central:raise ValueError('Tramo central sin superficies exteriores.')
    target=fit_target(source.BoundBox.DiagonalLength);failures=[]
    for n in (9,17,33,65):
        if len(central)*(2*n-1)**2>3_000_000:break
        try:
            fs=[];errors=[];repairs=[];strategies=[]
            for j,f in enumerate(central):
                try:qs,err,strategy=fit_central_face(cad,f,field.support_field,n,repairs,min(MAX_FACES-len(protected),3_000_000//(2*n-1)**2)-len(fs))
                except Exception as exc:raise ValueError('Superficie central %d (%s): %s'%(j+1,type(f.Surface).__name__,exc)) from exc
                fs.extend(qs);errors.append(err);strategies.append(strategy)
            error=max(errors)
            if error>max(FIT_LEVELS):raise ValueError('Desviación central %.6g mm.'%error)
            if error>target and n<33:continue
            q,margin,notes=close_region(protected+fs,protected,source,error)
            warnings=list(dict.fromkeys(source_notes+notes))
            if error>target:warnings.append('Ajuste orgánico aproximado: %.6g mm (preferido %.6g mm).'%(error,target))
            if repairs:warnings.append('Contornos reparados localmente: %d'%len(repairs))
            if any(x!='direct' for x in strategies):warnings.append('Recuperación local de superficies centrales: %s.'%', '.join(sorted(set(x for x in strategies if x!='direct'))))
            # The arbitrary-plane law has no circular-segment analytic volume
            # identity. Report actual change only, never a fake expected value.
            return q,dict(error=error,margin=margin,warnings=warnings,field_mode='free-plane-bend',
                          protected_faces=len(protected),volume_error_percent=100*(q.Volume/source.Volume-1))
        except Exception as exc:failures.append('n=%d: %s'%(n,str(exc)))
    raise ValueError('No se pudo reconstruir el tramo central con extremos protegidos. '+' | '.join(failures[-2:]))
