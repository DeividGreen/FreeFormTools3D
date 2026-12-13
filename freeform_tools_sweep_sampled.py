"""Smooth CAD loft through explicit sections. Not an exact native pipe shell."""
import FreeCAD as App
import Part
from freeform_tools_profile_object import sample_path, ordered_path, vec, xyz
from freeform_tools_sweep_frames import station_frames,count_sections,LAWS
from freeform_tools_profile_math import dot,unit
from freeform_tools_hollow import loops_and_face

def check_smooth(path):
    chain=ordered_path(path)
    for (a,ar),(b,br) in zip(chain,chain[1:]):
        ta=xyz(a.tangentAt(a.FirstParameter if ar else a.LastParameter))
        tb=xyz(b.tangentAt(b.LastParameter if br else b.FirstParameter))
        if dot(unit(ta),unit(tb))*(-1 if ar!=br else 1)<.9999:
            raise ValueError('El método por secciones requiere una trayectoria sin esquinas vivas. Aplica redondeos.')

def build_sampled(path,records,reverse,solid,advanced,guide=None):
    if len(records)!=1:
        raise ValueError('El método por secciones de esta beta admite un único perfil inicial. Para varias secciones utiliza la guía nativa o Frenet.')
    check_smooth(path)
    _,(_,shape,_)=records[0]
    angle=0. if guide is not None else float(advanced.get('twist_angle',90.))
    kind=advanced.get('twist_law',LAWS[0]); n=count_sections(advanced.get('sample_count',41),angle,kind)
    samples=[]; guides=[]
    for i in range(n):
        t=i/(n-1); p,z,_,_=sample_path(path,'Porcentaje',100*t,reverse); samples.append((t,p,z))
        if guide is not None: guides.append(sample_path(guide,'Porcentaje',100*t,bool(advanced.get('guide_reverse',False)))[0])
    initial_x=xyz(shape.Placement.Rotation.multVec(App.Vector(1,0,0)))
    frames=station_frames(samples,initial_x,guides if guide is not None else None,angle,kind)
    def placement(f):
        p,x,y,z=f; return App.Placement(vec(p),App.Rotation(vec(x),vec(y),vec(z),'ZXY'))
    inv=placement(frames[0]).inverse()
    deltas=[placement(f).multiply(inv) for f in frames]
    loops,_=loops_and_face(Part,shape)
    if len(loops)>1 and not solid: raise ValueError('Para perfiles con agujeros activa Crear sólido cerrado.')
    def loft(w):
        sections=[]
        for delta in deltas:
            q=w.copy(); q.Placement=delta.multiply(q.Placement); sections.append(q)
        result=Part.makeLoft(sections,bool(solid),False,False,3)
        if result.isNull() or not result.isValid() or not result.Faces: raise ValueError('No se pudo interpolar las secciones de forma válida.')
        if solid and (len(result.Solids)!=1 or result.Volume<=1e-9): raise ValueError('El loft no es un sólido único válido.')
        return result
    result=loft(loops[0]); previous=[]
    for w in loops[1:]:
        tool=loft(w)
        if any(tool.distToShape(other)[0]<=1e-7 for other in previous): raise ValueError('Los canales interiores se tocan o se cruzan.')
        remaining=result.cut(tool)
        if remaining.isNull() or not remaining.isValid() or len(remaining.Solids)!=1 or remaining.Volume<=1e-9 or abs(result.Volume-remaining.Volume-tool.Volume)>max(1e-7,tool.Volume*1e-6):
            raise ValueError('Un canal no queda contenido en el barrido exterior.')
        result=remaining; previous.append(tool)
    return result
