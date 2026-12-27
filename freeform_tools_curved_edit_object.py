"""Direct editing of the untrimmed polynomial patches created by FFT3D.

The original BRep is stored as a document property. Corner displacements are
added as a bilinear field in UV, represented exactly by Greville coefficients.
"""
import math
import FreeCAD as App
import Part
from freeform_tools_solid_object import vec, xyz, match
from freeform_tools_solid_math import edges, planar_convex, bilinear_poles, check_patch, normal, dot
from freeform_tools_curved_object import face_loop, polygon, close_faces, straight
from freeform_tools_curved_math import offset_net
from freeform_tools_math import check_new_point
TYPE='FFT3D_CurvedEdit'


def is_curved_edit(o): return getattr(getattr(o,'Proxy',None),'Type',None)==TYPE


def copy_local(s):
    s=s.copy(); s.Placement=App.Placement(); return s


def same_keys(shape,points):
    return {tuple(sorted(match(points,xyz(v.Point)) for v in e.Vertexes)) for e in shape.Edges}


def face_spec(face,points):
    loop=face_loop(face,points); surf=face.Surface; kind=type(surf).__name__
    if kind=='Plane':
        if not all(straight(e) for e in face.Edges) or not planar_convex(points,loop): raise ValueError('Solo polígonos planos convexos de aristas rectas.')
        u0,u1,v0,v1=face.ParameterRange
        if dot(normal(points,loop),xyz(face.normalAt((u0+u1)/2,(v0+v1)/2)))<0: loop=tuple(reversed(loop))
        return loop,None
    if kind!='BSplineSurface' or len(loop)!=4 or surf.isUPeriodic() or surf.isVPeriodic() or surf.isURational() or surf.isVRational():
        raise ValueError('Solo superficies B-spline cuadrangulares no racionales y no periódicas.')
    ku,kv=list(surf.getUKnots()),list(surf.getVKnots()); mu,mv=list(surf.getUMultiplicities()),list(surf.getVMultiplicities()); du,dv=int(surf.UDegree),int(surf.VDegree)
    if du>3 or dv>3: raise ValueError('Solo superficies de grado máximo 3 en esta beta.')
    expected=(ku[0],ku[-1],kv[0],kv[-1]); bounds=tuple(face.ParameterRange)
    if any(not math.isclose(a,b,abs_tol=1e-8,rel_tol=1e-8) for a,b in zip(expected,bounds)): raise ValueError('No se admiten superficies B-spline recortadas.')
    poles=[[xyz(p) for p in row] for row in surf.getPoles()]
    uv=(poles[0][0],poles[-1][0],poles[-1][-1],poles[0][-1]); ids=tuple(match(points,p) for p in uv)
    if len(set(ids))!=4 or {tuple(sorted(e)) for e in edges(ids)}!={tuple(sorted(e)) for e in edges(loop)}: raise ValueError('La cara no coincide con los límites de su superficie B-spline.')
    # Validate the basis before entering the editor, including clamping.
    offset_net(poles,ku,kv,mu,mv,du,dv,[(0.,0.,0.)]*4)
    return ids,(poles,ku,kv,mu,mv,du,dv)


def validate_source(shape,points):
    if shape.isNull() or shape.ShapeType!='Solid' or len(shape.Shells)!=1 or not shape.isValid() or len(shape.Vertexes)!=len(points): raise ValueError('Sólido base no válido.')
    if len(points)>500 or len(shape.Faces)>500: raise ValueError('Límite: 500 vértices y 500 caras.')
    checked=[]
    for p in points: check_new_point(checked,p); checked.append(p)
    for v in shape.Vertexes: match(points,xyz(v.Point))
    for e in shape.Edges:
        if len(e.Vertexes)!=2: raise ValueError('No se admiten aristas cerradas o degeneradas.')
    return [face_spec(f,points) for f in shape.Faces]


def build_curved(shape,base,target):
    shape=shape.copy()
    specs=validate_source(shape,base)
    if len(target)!=len(base): raise ValueError('Número de nodos incompatible.')
    checked=[]
    for p in target: check_new_point(checked,p); checked.append(p)
    delta=[tuple(b-a for a,b in zip(p,q)) for p,q in zip(base,target)]
    if not any(math.hypot(*d)>1e-10 for d in delta): return shape.copy()
    faces=[]
    for original,(loop,spec) in zip(shape.Faces,specs):
        if not any(math.hypot(*delta[i])>1e-10 for i in loop): faces.append(original); continue
        if spec is None:
            if planar_convex(target,loop): f=polygon([target[i] for i in loop])
            elif len(loop)==4:
                poles=bilinear_poles(target,loop); check_patch(poles)
                surf=Part.BSplineSurface(); surf.buildFromPolesMultsKnots([[vec(p) for p in row] for row in poles],[2,2],[2,2],[0.,1.],[0.,1.],False,False,1,1); f=surf.toShape()
            else: raise ValueError('Una cara poligonal deja de ser plana. En este modo solo se deforman caras de cuatro vértices.')
        else:
            poles,ku,kv,mu,mv,du,dv=spec
            net=offset_net(poles,ku,kv,mu,mv,du,dv,[delta[i] for i in loop]); surf=Part.BSplineSurface()
            surf.buildFromPolesMultsKnots([[vec(p) for p in row] for row in net],mu,mv,ku,kv,False,False,du,dv); f=surf.toShape()
            if str(original.Orientation)=='Reversed': f.reverse()
        faces.append(f)
    s=close_faces(faces,target,len(shape.Edges))
    if same_keys(shape,base)!=same_keys(s,target): raise ValueError('Se ha alterado la conectividad de las aristas.')
    return s


def stored_curved(o):
    base=[xyz(v) for v in o.BaseVertices]; offsets=[xyz(v) for v in o.VertexOffsets]
    if len(base)!=len(offsets): raise ValueError('Datos de desplazamiento incorrectos.')
    return base,[tuple(a+b for a,b in zip(p,d)) for p,d in zip(base,offsets)]


class CurvedEditProxy:
    Type=TYPE
    def __init__(self,o,shape,base):
        g='FreeForm Tools 3D'
        o.addProperty('Part::PropertyPartShape','BaseBRep',g,'Geometría base completa, con sus superficies originales.').BaseBRep=shape.copy()
        o.addProperty('App::PropertyVectorList','BaseVertices',g,'Nodos de referencia.').BaseVertices=[vec(p) for p in base]
        o.addProperty('App::PropertyVectorList','VertexOffsets',g,'Desplazamientos respecto a la geometría base.').VertexOffsets=[vec((0.,0.,0.)) for _ in base]
        o.addProperty('App::PropertyString','Status',g)
        for name in ('BaseBRep','BaseVertices','Status','Placement'): o.setEditorMode(name,1)
        o.Proxy=self
    def execute(self,o):
        try:
            base,target=stored_curved(o); s=build_curved(o.BaseBRep,base,target); s.Placement=o.Placement;
            from freeform_tools_organic_policy import record_solid_warnings
            record_solid_warnings(o,s);o.Shape=s; o.Status='OK'
        except Exception as exc:
            o.Shape=Part.Shape(); o.Status=str(exc); raise
    def dumps(self): return None
    def loads(self,state): pass
