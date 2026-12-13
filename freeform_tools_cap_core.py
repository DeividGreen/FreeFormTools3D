"""Local end edit for a simple loft-like solid. Only the end band is refitted.
The retained region is preserved BRep; cross-sections are sampled, not an exact
free-form deformation of the original lateral surfaces.
"""
import math
from freeform_tools_region_math import slab_box,on_station
from freeform_tools_solid_math import dot

def cap_axis(cad,source,index):
    faces=cad.faces(source)
    if not 0<=index<len(faces): raise ValueError('Cara no encontrada.')
    face=faces[index]; center,n,area=cad.cap_data(face)
    cad.simple_cap(face)
    axis=max(range(3),key=lambda i:abs(n[i])); sign=1 if n[axis]>0 else -1
    if abs(n[axis])<1-1e-10: raise ValueError('Edición de extremo: la tapa debe ser perpendicular a X, Y o Z global.')
    bounds=cad.bounds(source); lo,hi=bounds[axis]; end=hi if sign==1 else lo
    tol=max(1e-6,(hi-lo)*1e-7)
    if abs(center[axis]-end)>tol or hi-lo<1e-5: raise ValueError('Selecciona una tapa plana extrema del sólido.')
    if sum(on_station(cad.bounds(f),axis,end,tol) and cad.is_plane(f) for f in faces)!=1: raise ValueError('El extremo debe tener una única cara plana.')
    return face,center,axis,sign,bounds

def edit_cap(cad,source,index,reach,shift=(0.,0.,0.),rotation=(0.,0.,0.),scale=1.):
    face,center,axis,sign,bounds=cap_axis(cad,source,index)
    if not all(math.isfinite(x) for x in (*shift,*rotation,scale,reach)) or not 1<=reach<=95 or not .1<=scale<=5 or any(abs(x)>90 for x in rotation):
        raise ValueError('Alcance 1–95 %, escala 0,1–5 y giros XYZ de hasta 90° por eje.')
    if max(abs(x) for x in (*shift,*rotation,scale-1))<1e-12: return cad.copy(source)
    lo,hi=bounds[axis]; end=hi if sign==1 else lo; span=(hi-lo)*reach/100; start=end-sign*span; pad=max(1.,hi-lo)
    def cut(at):
        a,b=(lo-pad,at) if sign==1 else (at,hi+pad)
        origin,size=slab_box(bounds,axis,a,b)
        piece=cad.single(cad.common(source,cad.box(origin,size)))
        hits=[f for f in cad.faces(piece) if cad.is_plane(f) and on_station(cad.bounds(f),axis,at,max(1e-6,(hi-lo)*1e-7))]
        if len(hits)!=1: raise ValueError('Cada sección debe ser única, plana y conectada. Reduce el alcance.')
        cad.simple_cap(hits[0]); return piece,hits[0]
    kept,base=cut(start)
    tol=max(1e-6,(hi-lo)*1e-7)
    def join(band):
        cad.no_volume_overlap(kept,band)
        bf=[f for f in cad.faces(band) if cad.is_plane(f) and on_station(cad.bounds(f),axis,start,tol)]
        if len(bf)!=1: raise ValueError('No se pudo identificar la unión del tramo reconstruido.')
        result=cad.close([f for f in cad.faces(kept) if not cad.same(f,base)]+[f for f in cad.faces(band) if not cad.same(f,bf[0])])
        expected=cad.volume(kept)+cad.volume(band)
        if not math.isclose(cad.volume(result),expected,rel_tol=.002,abs_tol=1e-6):
            if not math.isclose(cad.volume(result),expected,rel_tol=.01,abs_tol=1e-6) or not hasattr(cad,'confirm_union'):
                raise ValueError('El volumen de la unión no coincide.')
            cad.confirm_union(kept,band,result)
        return result
    failures=[]
    is_translation=abs(scale-1)<1e-12 and max(abs(x) for x in rotation)<1e-12
    if is_translation and 1+sign*shift[axis]/span<=1e-6:
        raise ValueError('El desplazamiento invierte o colapsa el tramo protegido.')
    def loft(count):
        wires=[]
        for i in range(count):
            t=i/(count-1); f=base if i==0 else face if i==count-1 else cut(start+sign*span*t)[1]
            w=t*t*t*(10-15*t+6*t*t)
            wires.append(cad.transform_wire(f,cad.cap_data(f)[0],tuple(w*x for x in shift),tuple(w*x for x in rotation),1+w*(scale-1)))
        return join(cad.loft_solid(wires))
    # Preserve the previously validated smooth reconstruction first.
    try: return loft(5)
    except Exception as exc: failures.append('Loft de 5 secciones: '+str(exc))
    # Pure translation: exact affine deformation of the original end band.
    # The cut plane remains pointwise fixed; no profile interpolation needed.
    # The linear field may introduce a tangent break at the protected join.
    if is_translation and hasattr(cad,'affine_band'):
        try:
            a,b=(start,hi+pad) if sign==1 else (lo-pad,start)
            origin,size=slab_box(bounds,axis,a,b)
            moving=cad.single(cad.common(source,cad.box(origin,size)))
            return join(cad.affine_band(moving,axis,start,sign/span,shift))
        except Exception as exc: failures.append('Transformación afín: '+str(exc))
    # Alternate sampling only on failure, still with cubic smooth lofts and
    # complete BRep/BOP checks.
    for count in (7,3):
        try: return loft(count)
        except Exception as exc: failures.append('Loft de %d secciones: %s'%(count,exc))
    raise ValueError('No se pudo reconstruir el extremo sin errores.\n'+'\n'.join(failures))

def inset_scaled(cad,source,index,factor):
    """Homothetic inset on a simple closed planar wire, with an annular face."""
    if not math.isfinite(factor) or not .001<=factor<=.999: raise ValueError('Escala interior entre 0,001 y 0,999.')
    fs=cad.faces(source)
    if not 0<=index<len(fs): raise ValueError('Cara no encontrada.')
    f=fs[index]; center,n,area=cad.cap_data(f); cad.simple_cap(f)
    inner=cad.transform_wire(f,center,(0.,0.,0.),(0.,0.,0.),factor)
    ring,cap=cad.inset_faces(f,inner)
    result=cad.close(fs[:index]+fs[index+1:]+[ring,cap])
    if not math.isclose(cad.volume(source),cad.volume(result),rel_tol=.002,abs_tol=1e-6): raise ValueError('Inset no conserva el volumen.')
    return result


def inset_offset(cad,source,index,distance):
    """True inward planar offset; reject split/empty contours and invalid rings."""
    if not math.isfinite(distance) or not 1e-5<=distance<=1e8:raise ValueError('Margen interior positivo en mm.')
    fs=cad.faces(source)
    if not 0<=index<len(fs):raise ValueError('Cara no encontrada.')
    f=fs[index];cad.cap_data(f);cad.simple_cap(f)
    w=cad.offset_wire(f,distance);ring,cap=cad.inset_faces(f,w)
    result=cad.close(fs[:index]+fs[index+1:]+[ring,cap])
    if not math.isclose(cad.volume(source),cad.volume(result),rel_tol=.002,abs_tol=1e-6):raise ValueError('Inset no conserva el volumen.')
    return result
