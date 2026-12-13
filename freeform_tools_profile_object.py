"""Parametric normal profile: exact OCC section geometry; no GUI imports."""
import FreeCAD as App
import Part
from freeform_tools_hollow import loops_and_face
from freeform_tools_profile_math import MODES, REFERENCES, frame, station, chain_directions, mul, ANCHORS, anchor_xy, profile_origin
TYPE='FFT3D_PathProfile'
KINDS=('Círculo','Rectángulo','Sketch cerrado')

def xyz(p): return (float(p.x),float(p.y),float(p.z))
def vec(p): return App.Vector(*p)
def is_profile(o): return getattr(getattr(o,'Proxy',None),'Type',None)==TYPE

def root_coordinates(obj):
    # Scope: objects without a transformed parent container. Shape already includes its own Placement.
    if hasattr(obj,'getGlobalPlacement') and hasattr(obj,'Placement'):
        a,b=obj.getGlobalPlacement(),obj.Placement
        if (a.Base-b.Base).Length>1e-7 or any((a.Rotation.multVec(v)-b.Rotation.multVec(v)).Length>1e-7 for v in (App.Vector(1,0,0),App.Vector(0,1,0))):
            raise ValueError('No se admite la edición directa dentro de contenedores transformados. Para un sólido individual, usa FreeForm Tools 3D > Copia CAD independiente (coordenadas globales).')

def ordered_path(obj):
    if obj is None or not hasattr(obj,'Shape'): raise ValueError('Falta una trayectoria válida.')
    root_coordinates(obj); s=obj.Shape
    if s.isNull() or not s.isValid() or s.Faces or s.Solids: raise ValueError('Selecciona una trayectoria abierta, no una cara o un sólido.')
    if s.ShapeType=='Edge': edges=[s]
    elif len(s.Wires)==1 and len(s.Wires[0].Edges)==len(s.Edges): edges=list(s.Wires[0].OrderedEdges)
    elif len(s.Edges)==1: edges=list(s.Edges)
    else: raise ValueError('Se necesita una única cadena continua de aristas.')
    ends=[(xyz(e.valueAt(e.FirstParameter)),xyz(e.valueAt(e.LastParameter))) for e in edges]
    flags=chain_directions(ends,str(edges[0].Orientation)=='Reversed')
    return list(zip(edges,flags))

def sample_path(obj,mode,value,reverse=False):
    edges=ordered_path(obj)
    if reverse: edges=[(e,not rev) for e,rev in reversed(edges)]
    i,local,d,total=station([e.Length for e,_ in edges],mode,value)
    e,rev=edges[i]; length=e.Length; at=length-local if rev else local
    if at<=1e-8: u=e.FirstParameter
    elif at>=length-1e-8: u=e.LastParameter
    else: u=e.getParameterByLength(at)
    t=e.tangentAt(u)
    return xyz(e.valueAt(u)),mul(xyz(t),-1 if rev else 1),d,total

def section_shape(kind,source,radius,width,height):
    if kind==KINDS[0]:
        if radius<=1e-7: raise ValueError('El radio debe ser positivo.')
        shape=Part.Wire([Part.makeCircle(radius)])
    elif kind==KINDS[1]:
        if min(width,height)<=1e-7: raise ValueError('Anchura y altura deben ser positivas.')
        a,b=width/2,height/2; p=[(-a,-b,0),(a,-b,0),(a,b,0),(-a,b,0),(-a,-b,0)]
        shape=Part.makePolygon([vec(q) for q in p])
    elif kind==KINDS[2]:
        if source is None or not source.isDerivedFrom('Sketcher::SketchObject'): raise ValueError('Selecciona un sketch cerrado como perfil.')
        root_coordinates(source)
        shape=source.Shape.copy()
        if shape.isNull(): raise ValueError('El sketch no contiene geometría válida.')
        # Sketch geometry is defined in its own XY; remove its document placement.
        shape.Placement=App.Placement()
        wires,_=loops_and_face(Part,shape)
        return wires[0] if len(wires)==1 else Part.makeCompound(wires)
    else: raise ValueError('Tipo de perfil no válido.')
    if shape.isNull() or not shape.isValid() or not shape.isClosed(): raise ValueError('El contorno de perfil no es válido.')
    # A valid face confirms that the planar loop is usable as a solid sweep section.
    face=Part.Face(shape)
    if face.isNull() or not face.isValid() or face.Area<=1e-10: raise ValueError('El perfil no delimita una cara plana válida.')
    return shape

def sketch_vertices(source):
    if source is None: return []
    shape=source.Shape.copy(); shape.Placement=App.Placement()
    return [xyz(v.Point) for v in shape.Vertexes]

def section_anchor(shape,source,mode,ax,ay,vertex_index):
    bounds=centroid=vertex=None
    if mode==ANCHORS[1]:
        b=shape.BoundBox; bounds=(b.XMin,b.XMax,b.YMin,b.YMax)
    elif mode==ANCHORS[2]:
        c=(Part.Face(shape) if getattr(shape,'ShapeType','Wire')=='Wire' else loops_and_face(Part,shape)[1]).CenterOfMass; centroid=(c.x,c.y)
    elif mode==ANCHORS[4]:
        vertices=sketch_vertices(source)
        if not 1<=vertex_index<=len(vertices): raise ValueError('El vértice de anclaje ya no existe; elige otro.')
        vertex=vertices[vertex_index-1][:2]
    return anchor_xy(mode,bounds,centroid,(ax,ay),vertex)

def calculate(path,kind,source,mode,value,reverse,reference,roll,radius,width,height,anchor=ANCHORS[0],ax=0.,ay=0.,vertex_index=1,dx=0.,dy=0.):
    point,tangent,d,total=sample_path(path,mode,value,reverse)
    x,y,z,fallback=frame(tangent,reference,roll)
    shape=section_shape(kind,source,radius,width,height)
    rot=App.Rotation(vec(x),vec(y),vec(z),'ZXY')
    a=section_anchor(shape,source,anchor,ax,ay,vertex_index)
    placement=App.Placement(vec(profile_origin(point,x,y,a,(dx,dy))),rot)
    return shape,placement,d,total,z,fallback

def settings(obj):
    mode=str(obj.PositionMode); value=float(obj.Percent if mode==MODES[0] else obj.Distance.Value)
    return (obj.Path,str(obj.Kind),obj.SourceSketch,mode,value,bool(obj.Reverse),str(obj.ReferenceAxis),float(obj.Roll.Value),float(obj.Radius.Value),float(obj.Width.Value),float(obj.Height.Value),str(getattr(obj,'AnchorMode',ANCHORS[0])),float(getattr(obj,'AnchorX',0.)),float(getattr(obj,'AnchorY',0.)),int(getattr(obj,'AnchorVertex',1)),float(getattr(obj,'OffsetX',0.)),float(getattr(obj,'OffsetY',0.)))

def ensure_anchor_properties(obj):
    g='FreeForm Tools 3D'
    if 'AnchorMode' not in obj.PropertiesList:
        obj.addProperty('App::PropertyEnumeration','AnchorMode',g,'Punto local del perfil que se coloca sobre la ruta.'); obj.AnchorMode=list(ANCHORS); obj.AnchorMode=ANCHORS[0]
    for name in ('AnchorX','AnchorY','OffsetX','OffsetY'):
        if name not in obj.PropertiesList:
            obj.addProperty('App::PropertyFloat',name,g,'Coordenada o desplazamiento local firmado, en mm.'); setattr(obj,name,0.)
    if 'AnchorVertex' not in obj.PropertiesList:
        obj.addProperty('App::PropertyInteger','AnchorVertex',g,'Índice VertexN del sketch original (puede cambiar al editar su topología).'); obj.AnchorVertex=1

class ProfileProxy:
    Type=TYPE
    def __init__(self,obj,path,kind,source=None):
        g='FreeForm Tools 3D'; obj.addProperty('App::PropertyLink','Path',g,'Trayectoria abierta vinculada.').Path=path
        obj.addProperty('App::PropertyLink','SourceSketch',g,'Sketch original; el anclaje local se sitúa sobre la trayectoria.').SourceSketch=source
        for name,options,default in [('Kind',KINDS,kind),('PositionMode',MODES,MODES[0]),('ReferenceAxis',REFERENCES,REFERENCES[0])]:
            obj.addProperty('App::PropertyEnumeration',name,g); setattr(obj,name,list(options)); setattr(obj,name,default)
        obj.addProperty('App::PropertyFloatConstraint','Percent',g,'Porcentaje de longitud de arco.').Percent=(0.,0.,100.,1.)
        for name,default in [('Distance',0.),('Radius',5.),('Width',10.),('Height',6.)]: obj.addProperty('App::PropertyLength',name,g); setattr(obj,name,default)
        obj.addProperty('App::PropertyAngle','Roll',g,'Giro alrededor de la tangente local.').Roll=0.
        obj.addProperty('App::PropertyBool','Reverse',g,'Invertir sentido de recorrido.').Reverse=False
        for name in ('Station','PathLength'): obj.addProperty('App::PropertyLength',name,g); obj.setEditorMode(name,1)
        obj.addProperty('App::PropertyVector','Tangent',g); obj.setEditorMode('Tangent',1)
        obj.addProperty('App::PropertyString','Status',g); obj.setEditorMode('Status',1)
        for name in ('Path','SourceSketch','Kind','Placement'): obj.setEditorMode(name,1)
        ensure_anchor_properties(obj)
        obj.Proxy=self
    def onDocumentRestored(self,obj):
        ensure_anchor_properties(obj)
    def execute(self,obj):
        try:
            root_coordinates(obj)
            shape,pl,d,total,z,fb=calculate(*settings(obj))
            obj.Shape=shape; obj.Placement=pl
            obj.Station=d; obj.PathLength=total; obj.Tangent=vec(z)
            obj.Status='Referencia alternativa: tangente paralela al eje de referencia.' if fb else 'OK'
        except Exception as exc:
            obj.Shape=Part.Shape(); obj.Status=str(exc); raise
    def dumps(self): return None
    def loads(self,state): pass
