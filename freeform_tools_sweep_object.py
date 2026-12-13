"""Parametric real pipe shell with explicit stations and no GUI imports."""
import FreeCAD as App
import Part
from freeform_tools_profile_object import is_profile, settings, calculate, sample_path, ordered_path, root_coordinates, vec
from freeform_tools_sweep_math import ordered_sections, mixed_topology, ORIENTATIONS, TRANSITIONS
from freeform_tools_sweep_api import build_pipe
from freeform_tools_hollow import hollow_sweep
from freeform_tools_sweep_advanced import ADVANCED_MODES, direction, ensure_properties, object_options
from functools import partial
TYPE='FFT3D_ComplexSweep'
def is_sweep(obj): return getattr(getattr(obj,'Proxy',None),'Type',None)==TYPE

def sections(path,profiles):
    if not profiles: raise ValueError('Selecciona al menos un perfil creado con FreeForm Tools 3D.')
    if any(not is_profile(p) or p.Path!=path or p.Document!=path.Document for p in profiles): raise ValueError('Todos los perfiles deben estar vinculados a la misma trayectoria y documento.')
    reverse=bool(profiles[0].Reverse)
    if any(bool(p.Reverse)!=reverse for p in profiles): raise ValueError('Todos los perfiles deben usar el mismo sentido de recorrido.')
    records=[]; total=sum(e.Length for e,_ in ordered_path(path))
    for p in profiles:
        root_coordinates(p)
        vals=settings(p); shape,pl,d,_,_,_=calculate(*vals)
        shape.Placement=pl
        point,_,_,_=sample_path(path,vals[3],vals[4],reverse)
        records.append((d,(p,shape,point)))
    records=ordered_sections(records,total)
    mixed_topology([len(s.Edges) for _,(_,s,_) in records])
    return records,total,reverse

def make_spine(path,reverse):
    chain=ordered_path(path)
    if reverse: chain=[(e,not rev) for e,rev in reversed(chain)]
    edges=[]
    for edge,rev in chain:
        edge=edge.copy()
        if (str(edge.Orientation)=='Reversed')!=rev: edge.reverse()
        edges.append(edge)
    spine=Part.Wire(edges)
    if spine.isNull() or not spine.isValid() or spine.isClosed(): raise ValueError('No se pudo construir una trayectoria abierta válida.')
    return spine

def build(path,profiles,solid,orientation,transition,advanced=None):
    records,total,reverse=sections(path,profiles)
    spine=make_spine(path,reverse)
    # Explicit stations, no automatic contact or correction: preserves section offsets/roll.
    mixed=mixed_topology([len(s.Edges) for _,(_,s,_) in records])
    hollow=any(getattr(s,'ShapeType','Wire')!='Wire' for _,(_,s,_) in records)
    pipe_builder=build_pipe
    orders={}
    if advanced:
        mode=advanced.get('mode',ADVANCED_MODES[0]); orders=advanced.get('orders',{})
        if mode==ADVANCED_MODES[1]:
            axis=direction(advanced.get('binormal',(0,0,1)))
            # Singular at parallel tangents. Check endpoints/stations plus regular samples.
            from freeform_tools_profile_math import dot, unit
            for i in range(101):
                _,t,_,_=sample_path(path,'Porcentaje',i,reverse)
                if abs(dot(unit(t),axis))>1-1e-9:
                    raise ValueError('La binormal es paralela a la tangente en algún punto. Elige otra dirección.')
            pipe_builder=partial(build_pipe,frame=('binormal',vec(axis)))
        elif mode in (ADVANCED_MODES[2],ADVANCED_MODES[3]):
            guide=advanced.get('guide')
            if guide is None or guide==path or guide.Document!=path.Document:
                raise ValueError('Selecciona una guía auxiliar distinta de la trayectoria, del mismo documento.')
            guide_wire=make_spine(guide,bool(advanced.get('guide_reverse',False)))
            # OCCT uses curvilinear correspondence; ensure the guide does not intersect the spine.
            if spine.distToShape(guide_wire)[0]<=1e-7:
                raise ValueError('La guía auxiliar toca o cruza la trayectoria principal.')
            if mode==ADVANCED_MODES[3]:
                from freeform_tools_sweep_sampled import build_sampled
                return build_sampled(path,records,reverse,solid,advanced,guide),records,total
            pipe_builder=partial(build_pipe,frame=('guide',guide_wire))
        elif mode==ADVANCED_MODES[4]:
            from freeform_tools_sweep_sampled import build_sampled
            return build_sampled(path,records,reverse,solid,advanced),records,total
        elif mode!=ADVANCED_MODES[0]: raise ValueError('Modo avanzado desconocido.')
    try:
        if hollow:
            result=hollow_sweep(Part,spine,records,solid,orientation==ORIENTATIONS[1],
                                TRANSITIONS.index(transition),lambda point: Part.Vertex(vec(point)),pipe_builder,**({'channel_orders':orders} if orders else {}))
        else:
            result=pipe_builder(Part,spine,records,solid,orientation==ORIENTATIONS[1],
                              TRANSITIONS.index(transition),lambda point: Part.Vertex(vec(point)))
        if result.isNull() or not result.isValid() or not result.Faces:
            raise ValueError('El barrido no es válido. Comprueba radios, secciones, giros y esquinas.')
        if solid and (len(result.Solids)!=1 or result.Volume<=1e-9):
            raise ValueError('El resultado no es un único sólido de volumen positivo.')
    except Exception as exc:
        if hollow:
            raise ValueError('Barrido hueco: '+str(exc)) from exc
        if mixed:
            raise ValueError('No se pudo resolver el barrido entre contornos de distinta topología. '
                             'Prueba a reducir el giro, suavizar la trayectoria o añadir una sección intermedia. '
                             'Detalle del núcleo: '+str(exc)) from exc
        raise
    return result,records,total

class SweepProxy:
    Type=TYPE
    def __init__(self,obj,path):
        g='FreeForm Tools 3D'
        obj.addProperty('App::PropertyLink','Path',g,'Trayectoria vinculada.').Path=path
        obj.addProperty('App::PropertyLinkList','Profiles',g,'Perfiles vinculados, ordenados por distancia.')
        obj.addProperty('App::PropertyBool','Solid',g,'Cerrar extremos para crear un sólido.').Solid=True
        for name,options,default in [('OrientationMode',ORIENTATIONS,ORIENTATIONS[0]),('TransitionMode',TRANSITIONS,TRANSITIONS[1])]:
            obj.addProperty('App::PropertyEnumeration',name,g); setattr(obj,name,list(options)); setattr(obj,name,default)
        obj.addProperty('App::PropertyLength','PathLength',g); obj.setEditorMode('PathLength',1)
        obj.addProperty('App::PropertyString','Status',g); obj.setEditorMode('Status',1)
        obj.setEditorMode('Path',1); obj.setEditorMode('Placement',1); ensure_properties(obj); obj.Proxy=self
    def onDocumentRestored(self,obj): ensure_properties(obj)
    def execute(self,obj):
        try:
            root_coordinates(obj)
            result,_,total=build(obj.Path,list(obj.Profiles),bool(obj.Solid),str(obj.OrientationMode),str(obj.TransitionMode),object_options(obj))
            obj.Shape=result; obj.PathLength=total; obj.Status='OK'
        except Exception as exc:
            obj.Shape=Part.Shape(); obj.Status=str(exc); raise
    def dumps(self): return None
    def loads(self,state): pass
