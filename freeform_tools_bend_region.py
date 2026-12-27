"""Protected-end bend: native axial cuts, rigid ends, approximate central BRep.
No changes to the previously validated total-bend or protected-twist motors.
"""
import math
import numpy as np
from freeform_tools_bend_core import BendField,minimum_jacobian,projected_limits,preview_refine


class ProtectedBendField(BendField):
    def __init__(self,base,axis,length,angle,direction,start,end):
        self.full_base=np.asarray(base,float).copy()
        self.full_length=float(length)
        self.start,self.end=float(start),float(end)
        if not (math.isfinite(self.start) and math.isfinite(self.end) and
                0<self.start<self.end<1 and
                min(self.start,self.end-self.start,1-self.end)*length>1e-5):
            raise ValueError('Define dos cortes interiores ordenados (0 < inicio < fin < 100 %).')
        a=np.asarray(axis,float);a=a/np.linalg.norm(a)
        super().__init__(self.full_base+a*length*self.start,a,length*(self.end-self.start),angle,direction)
        self.arc=BendField(self.base,self.axis,self.length,self.angle,self.direction)

    def __call__(self,points):
        p=np.asarray(points,float)
        if not self.k:return p.copy()
        q=p-self.base;s=q@self.axis
        # The central arc is analytic. At its actual boundaries the rigid
        # extensions share the same position and section orientation.
        t=np.clip(s,0.,self.length)
        ref=p-(s-t)[...,None]*self.axis
        theta=self.k*t
        tangent=np.cos(theta)[...,None]*self.axis+np.sin(theta)[...,None]*self.direction
        return self.arc(ref)+(s-t)[...,None]*tangent

    def centerline(self,count=65):
        return np.vstack((self.full_base,self.arc.centerline(count),
                          self(self.full_base+self.axis*self.full_length)))

    def levels(self):
        i=int(np.argmax(np.abs(self.axis)))
        return i,sorted((float(self.base[i]),float((self.base+self.length*self.axis)[i])))


def preview_region(points,faces,field,limit=45000):
    from freeform_tools_mesh_region_core import split_plane
    p=np.asarray(points,float);f=np.asarray(faces,np.int64).reshape(-1,3)
    i,levels=field.levels()
    # Split the display-only tessellation exactly at both endpoints before
    # mapping. This prevents a long triangle from visually bending a rigid end.
    for level in levels:p,f=split_plane(p,f,i,level,limit)
    from freeform_tools_mesh_ffd import edge_data,_split_edges
    for _ in range(8):
        _,e,inv,_=edge_data(f)
        s=(p-field.base)@field.axis
        z=s[e]
        mark=(z.min(axis=1)<field.length)&(z.max(axis=1)>0)&(np.ptp(z,axis=1)>field.length/24)
        if not mark.any() or len(f)+int(mark[inv].sum())>limit:break
        p,f=_split_edges(p,f,e,inv,mark,limit)
    return p,f


def split_regions(source,field):
    import FreeCAD as App
    import Part
    from freeform_tools_region_math import slab_box
    from freeform_tools_region_general import _caps,_match_caps,_bounds
    from freeform_tools_organic_policy import validate_basic
    i,(x,y)=field.levels()
    bounds=_bounds(source);a,b=bounds[i];pad=max(1.,b-a)
    regions=[]
    for lo,hi in ((a-pad,x),(x,y),(y,b+pad)):
        p,d=slab_box(bounds,i,lo,hi)
        r=source.common(Part.makeBox(*d,App.Vector(*p)))
        if r.isNull() or not r.isValid() or not r.Solids:raise ValueError('Región vacía o inválida.')
        solids=list(r.Solids)
        for s in solids:validate_basic(s)
        if len(r.Faces)!=sum(len(s.Faces) for s in solids):raise ValueError('El corte contiene elementos no sólidos.')
        regions.append(solids)
    left=[f for s in regions[0] for f in _caps(s,i,x)]
    right=[f for s in regions[2] for f in _caps(s,i,y)]
    if not left or not right:raise ValueError('Los dos planos deben cortar el sólido.')
    from freeform_tools_bend_recovery import match_caps_geometrically
    for a,b in ((left,[f for s in regions[1] for f in _caps(s,i,x)]),(right,[f for s in regions[1] for f in _caps(s,i,y)])):
        try:_match_caps(a,b)
        except ValueError:match_caps_geometrically(a,b)
    return regions,(left,right)


def protected_faces(regions,caps,field):
    import FreeCAD as App
    from freeform_tools_region_general import _without
    v=lambda p:App.Vector(*map(float,p))
    pivot=field.base+field.axis*field.length
    offset=field.arc(pivot)-pivot
    mobile=2 if field.axis[int(np.argmax(np.abs(field.axis)))]>0 else 0
    protected=[]
    for index,cap in zip((0,2),caps):
        for s in regions[index]:
            for f in _without(s,cap):
                q=f.copy()
                if index==mobile:
                    q.rotate(v(pivot),v(field.side),field.angle)
                    q.translate(v(offset))
                protected.append(q)
    return protected


def close_region(faces,protected,source,error):
    import FreeCAD as App
    import Part
    from freeform_tools_organic_policy import validate_basic,boundary_euler,bop,sewing_levels,MAX_FACES,MAX_EDGES,MAX_VERTICES
    from freeform_tools_region_general import _verify_protected
    from freeform_tools_sewing import sew_solid
    if len(faces)>MAX_FACES:raise ValueError('Presupuesto de caras de secciones axiales superado.')
    reasons=[]
    # Validity and geometric correspondence, not an arbitrary volume gate.
    # Same classified BOP policy as total Bend; unknown/self-intersection
    # diagnostics still reject. No tolerance inflation beyond existing policy.
    from freeform_tools_bend_recovery import additional_margins,verify_sewing
    geometric=max(.1,error)
    primary=sewing_levels(faces,geometric)
    for margin in primary+additional_margins(faces,geometric):
        try:
            q=sew_solid(App,Part,faces,margin,max_margin=.05)
            validate_basic(q);warnings=bop(q)
            if len(q.Vertexes)>MAX_VERTICES or len(q.Edges)>MAX_EDGES:raise ValueError('Presupuesto topológico superado.')
            if boundary_euler(q)!=boundary_euler(source):raise ValueError('La unión altera la topología global.')
            _verify_protected(protected,q,margin)
            if margin not in primary:
                dev=verify_sewing(faces,q,margin)
                warnings.append('Cosido de flexión alternativo verificado: margen %.6g mm, desviación %.6g mm.'%(margin,dev))
            return q,margin,warnings
        except Exception as exc:reasons.append('%.6g mm: %s'%(margin,str(exc)))
    raise ValueError('No se pudo unir el tramo conservando los extremos. '+reasons[-1])


def build_protected_bend(source,field):
    from freeform_tools_organic_policy import validate_basic,bop,fit_target,FIT_LEVELS
    from freeform_tools_organic_surface import open_seams
    from freeform_tools_bend_recovery import fit_central_face
    from freeform_tools_organic_policy import MAX_FACES
    from freeform_tools_region_general import _caps,_without
    from freeform_tools_general_edit_object import CAD
    validate_basic(source)
    if not field.angle:
        return source,dict(error=0.,warnings=[],field_mode='identity',
                           volume_error_percent=0.,expected_volume=source.Volume,expected_volume_error_percent=0.)
    from freeform_tools_cad_input_recovery import prepare_native
    source,source_notes=prepare_native(source)
    regions,caps=split_regions(source,field)
    i,(x,y)=field.levels()
    for s in regions[1]:
        if minimum_jacobian(field,projected_limits(s,field.base,field.direction))<=0:
            raise ValueError('Radio demasiado pequeño: la flexión pliega el material interior. Aumenta el radio o reduce el ángulo.')
    protected=protected_faces(regions,caps,field)
    central=[];cad=CAD()
    for s in regions[1]:
        p=open_seams(cad,s)
        central.extend(_without(p,_caps(p,i,x)+_caps(p,i,y)))
    if not central:raise ValueError('Tramo central sin superficies exteriores.')
    # The unbounded support fitter must see the analytic arc rather than the
    # piecewise clamp (outside an actual trimmed central face).
    target=fit_target(source.BoundBox.DiagonalLength);failures=[]
    expected=source.Volume+sum(field.arc.expected_volume(s.Volume,tuple(s.CenterOfMass))-s.Volume for s in regions[1])
    for n in (9,17,33,65):
        if len(central)*(2*n-1)**2>3_000_000:break
        try:
            fitted=[];errors=[];repairs=[];strategies=[]
            for j,f in enumerate(central):
                try:qs,err,strategy=fit_central_face(cad,f,field.arc,n,repairs,min(MAX_FACES-len(protected),3_000_000//(2*n-1)**2)-len(fitted))
                except Exception as exc:raise ValueError('Superficie central %d (%s): %s'%(j+1,type(f.Surface).__name__,exc)) from exc
                fitted.extend(qs);errors.append(err);strategies.append(strategy)
            error=max(errors)
            if error>max(FIT_LEVELS):raise ValueError('Desviación central %.6g mm.'%error)
            if error>target and n<33:continue
            q,margin,notes=close_region(protected+fitted,protected,source,error)
            warnings=list(dict.fromkeys(source_notes+notes))
            if error>target:warnings.append('Ajuste orgánico aproximado: %.6g mm (preferido %.6g mm).'%(error,target))
            if repairs:warnings.append('Contornos reparados localmente: %d'%len(repairs))
            if any(x!='direct' for x in strategies):warnings.append('Recuperación local de superficies centrales: %s.'%', '.join(sorted(set(x for x in strategies if x!='direct'))))
            return q,dict(error=error,margin=margin,warnings=warnings,field_mode='protected-bend',
                          protected_faces=len(protected),expected_volume=expected,
                          volume_error_percent=100*(q.Volume/source.Volume-1),
                          expected_volume_error_percent=100*(q.Volume/expected-1))
        except Exception as exc:failures.append('n=%d: %s'%(n,str(exc)))
    raise ValueError('No se pudo reconstruir el tramo central con extremos protegidos. '+' | '.join(failures[-2:]))
