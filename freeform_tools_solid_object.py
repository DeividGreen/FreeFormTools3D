"""Independent, repeatably editable polyhedral Part::FeaturePython."""
import json, math
import FreeCAD as App
import Part
from freeform_tools_solid_math import loop_from_edges, validate_base, facets, volume, MODES, reconstruction, reconstruction_volume, bilinear_poles, edges
from freeform_tools_profile_object import root_coordinates
TYPE='FFT3D_EditableSolid'
def xyz(v): return (float(v.x),float(v.y),float(v.z))
def vec(p): return App.Vector(*p)
def is_editable(o): return getattr(getattr(o,'Proxy',None),'Type',None)==TYPE

def match(points,p):
    ids=[i for i,q in enumerate(points) if math.dist(p,q)<1e-6]
    if len(ids)!=1: raise ValueError('No se puede asociar el vértice a un nodo único.')
    return ids[0]

def extract(o):
    root_coordinates(o); s=o.Shape
    if s.isNull() or not s.isValid() or s.ShapeType!='Solid' or len(s.Solids)!=1 or len(s.Shells)!=1:
        raise ValueError('Selecciona un único sólido válido, sin cavidades cerradas.')
    if len(s.Vertexes)>500 or len(s.Faces)>500: raise ValueError('Límite inicial: 500 vértices y 500 caras.')
    points=[xyz(v.Point) for v in s.Vertexes]
    loops=[]
    for f in s.Faces:
        if type(f.Surface).__name__!='Plane' or len(f.Wires)!=1: raise ValueError('Solo caras planas de un contorno; no cilindros, redondeos ni agujeros en caras.')
        pairs=[]
        for e in f.Edges:
            if type(e.Curve).__name__ not in ('Line','LineSegment') or len(e.Vertexes)!=2: raise ValueError('Solo aristas rectas.')
            pairs.append(tuple(match(points,xyz(v.Point)) for v in e.Vertexes))
        loops.append(loop_from_edges(pairs))
    loops=validate_base(points,loops)
    if not math.isclose(volume(points,loops),s.Volume,rel_tol=1e-7,abs_tol=1e-6): raise ValueError('La topología extraída no reproduce el volumen del sólido.')
    return points,loops

def build(points,loops,thorough=True,mode=MODES[0]):
    plan=reconstruction(points,loops,mode); faces=[]
    for loop,curved in plan:
        if curved:
            poles=[[vec(p) for p in row] for row in bilinear_poles(points,loop)]
            surface=Part.BSplineSurface()
            surface.buildFromPolesMultsKnots(poles,[2,2],[2,2],[0.,1.],[0.,1.],False,False,1,1)
            f=surface.toShape()
        else:
            vs=[vec(points[i]) for i in loop]; f=Part.Face(Part.makePolygon(vs+[vs[0]]))
        if f.isNull() or f.ShapeType!='Face' or not f.isValid(): raise ValueError('Una cara reconstruida no es válida.')
        faces.append(f)
    shell=Part.makeShell(faces)
    if shell.isNull() or not shell.isClosed() or not shell.isValid(): raise ValueError('No se ha podido cerrar la envolvente.')
    solid=Part.makeSolid(shell)
    if solid.isNull() or not solid.isValid() or len(solid.Solids)!=1 or solid.Volume<=1e-9:
        raise ValueError('No se ha obtenido un sólido cerrado válido.')
    if not math.isclose(solid.Volume,reconstruction_volume(points,plan),rel_tol=1e-7,abs_tol=1e-6): raise ValueError('El volumen reconstruido no coincide con la envolvente.')
    if len(solid.Vertexes)!=len(points) or any(not any(math.dist(p,xyz(v.Point))<1e-6 for v in solid.Vertexes) for p in points): raise ValueError('La reconstrucción no conserva los vértices.')
    expected_edges={tuple(sorted(e)) for loop,_ in plan for e in edges(loop)}
    actual_edges=set()
    for e in solid.Edges:
        if len(e.Vertexes)!=2: raise ValueError('Arista reconstruida inesperada.')
        pair=tuple(sorted(match(points,xyz(v.Point)) for v in e.Vertexes)); actual_edges.add(pair)
        if pair not in expected_edges or not math.isclose(e.Length,math.dist(points[pair[0]],points[pair[1]]),rel_tol=1e-7,abs_tol=1e-6):
            raise ValueError('La reconstrucción no conserva las aristas rectas.')
    if actual_edges!=expected_edges or len(solid.Edges)!=len(expected_edges) or len(solid.Faces)!=len(plan):
        raise ValueError('La reconstrucción no conserva la topología esperada.')
    if thorough:
        # BOPCheck detects geometric self-intersections beyond basic BRep validity.
        try: errors=solid.check(True)
        except Exception as exc: raise ValueError('Comprobación geométrica del sólido: '+str(exc)) from exc
        if errors: raise ValueError('La comprobación geométrica detectó errores o autointersecciones.')
    return solid,len(plan)-len(loops)

def stored(o):
    base=[xyz(v) for v in o.BaseVertices]; offsets=[xyz(v) for v in o.VertexOffsets]
    loops=[tuple(f) for f in json.loads(o.FaceTopology)]
    if len(base)!=len(offsets): raise ValueError('Número de desplazamientos incorrecto.')
    loops=validate_base(base,loops,allow_ruled=bool(getattr(o,'BaseAllowsRuled',False)))
    points=[tuple(a+b for a,b in zip(p,d)) for p,d in zip(base,offsets)]
    return base,loops,points

def reconstruction_mode(o):
    return str(getattr(o,'ReconstructionMode',MODES[0]))

def ensure_properties(o):
    g='FreeForm Tools 3D'
    if not hasattr(o,'ReconstructionMode'):
        o.addProperty('App::PropertyEnumeration','ReconstructionMode',g,'Método de reconstrucción de caras.'); o.ReconstructionMode=list(MODES); o.ReconstructionMode=MODES[0]
    if not hasattr(o,'CurvedFaces'):
        o.addProperty('App::PropertyInteger','CurvedFaces',g,'Caras reconstruidas como superficies regladas.'); o.setEditorMode('CurvedFaces',1)

class SolidProxy:
    Type=TYPE
    def __init__(self,o,base,loops,mode=MODES[1],allow_ruled_base=False):
        g='FreeForm Tools 3D'
        o.addProperty('App::PropertyVectorList','BaseVertices',g,'Coordenadas de la copia base, en mm.').BaseVertices=[vec(p) for p in base]
        o.addProperty('App::PropertyVectorList','VertexOffsets',g,'Desplazamientos XYZ respecto a la base, en mm.').VertexOffsets=[vec((0,0,0)) for p in base]
        o.addProperty('App::PropertyString','FaceTopology',g,'Contornos de la copia base.').FaceTopology=json.dumps(loops)
        o.addProperty('App::PropertyBool','BaseAllowsRuled',g,'La copia base admite caras regladas.').BaseAllowsRuled=bool(allow_ruled_base)
        o.setEditorMode('BaseAllowsRuled',1)
        o.addProperty('App::PropertyInteger','ExtraFaces',g,'Caras adicionales por triangulación.')
        o.addProperty('App::PropertyString','Status',g)
        for n in ('BaseVertices','FaceTopology','ExtraFaces','Status','Placement'): o.setEditorMode(n,1)
        ensure_properties(o); o.ReconstructionMode=mode
        o.Proxy=self
    def onDocumentRestored(self,o): ensure_properties(o)
    def execute(self,o):
        try:
            ensure_properties(o); _,loops,points=stored(o); mode=reconstruction_mode(o); s,n=build(points,loops,mode=mode)
            # Stored coordinates are local to this new independent object.
            s.Placement=o.Placement; o.Shape=s; o.ExtraFaces=n; o.CurvedFaces=sum(curved for _,curved in reconstruction(points,loops,mode)); o.Status='OK'
        except Exception as exc:
            o.Shape=Part.Shape(); o.Status=str(exc); raise
    def dumps(self): return None
    def loads(self,state): pass
