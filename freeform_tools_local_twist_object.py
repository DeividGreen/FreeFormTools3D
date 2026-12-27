"""Parametric local twist, independently stored from its source."""
import json, math
import Part
from freeform_tools_solid_object import vec, xyz, match
from freeform_tools_solid_math import edges, reconstruction, reconstruction_volume, MODES
from freeform_tools_solid_twist_math import cad_knots
from freeform_tools_local_twist_math import deformation, frame, reach_limit
TYPE='FFT3D_LocalTwist'


def is_local(o): return getattr(getattr(o,'Proxy',None),'Type',None)==TYPE


def stored_local(o):
    return ([xyz(p) for p in o.BaseVertices], [tuple(f) for f in json.loads(o.FaceTopology)], tuple(json.loads(o.TwistCap)))



def build_local(points,loops,ids,angle,reach,locked=()):
    if reach>reach_limit(points,loops,ids,locked)+1e-8: raise ValueError('El alcance invade un vértice bloqueado.')
    final,patches=deformation(points,loops,ids,angle,reach)
    faces=[]
    for f,net,n in patches:
        if net is None:
            vs=[vec(final[i]) for i in f]; face=Part.Face(Part.makePolygon(vs+[vs[0]]))
        else:
            k,m=cad_knots(n) if n>1 else ([0.,1.],[2,2]); degree=3 if n>1 else 1
            surf=Part.BSplineSurface(); surf.buildFromPolesMultsKnots([[vec(p) for p in row] for row in net],m,m,k,k,False,False,degree,degree)
            face=surf.toShape()
        if face.isNull() or face.ShapeType!='Face' or not face.isValid(): raise ValueError('Una superficie de la torsión no es válida.')
        faces.append(face)
    shell=Part.makeShell(faces)
    if shell.isNull() or not shell.isClosed() or not shell.isValid(): raise ValueError('No se pudo cerrar la envolvente de la torsión localizada.')
    s=Part.makeSolid(shell)
    if s.isNull() or not s.isValid() or s.Volume<=1e-9 or len(s.Solids)!=1: raise ValueError('No se obtuvo un sólido cerrado válido.')
    expected={tuple(sorted(e)) for f in loops for e in edges(f)}
    actual={tuple(sorted(match(final,xyz(v.Point)) for v in e.Vertexes)) for e in s.Edges}
    if len(s.Faces)!=len(loops) or len(s.Edges)!=len(expected) or len(s.Vertexes)!=len(points) or actual!=expected:
        raise ValueError('La torsión no conserva la topología original.')
    for v in s.Vertexes: match(final,xyz(v.Point))
    # The analytic mapping has unit Jacobian. Reject large approximation errors.
    v0=reconstruction_volume(points,reconstruction(points,loops,MODES[1]))
    if not math.isclose(s.Volume,v0,rel_tol=.002,abs_tol=1e-7): raise ValueError('La aproximación de torsión supera el 0,2 % de variación de volumen. Reduce el giro o aumenta el alcance.')
    from freeform_tools_organic_policy import solid_bop
    solid_bop(s)
    return s


class LocalTwistProxy:
    Type=TYPE
    def __init__(self,o,p,f,ids,angle,reach,locked=()):
        g='FreeForm Tools 3D'
        o.addProperty('App::PropertyVectorList','BaseVertices',g,'Copia base en mm.').BaseVertices=[vec(x) for x in p]
        o.addProperty('App::PropertyString','FaceTopology',g,'Contornos de la copia base.').FaceTopology=json.dumps(f)
        o.addProperty('App::PropertyString','TwistCap',g,'Nodos de la cara giratoria.').TwistCap=json.dumps(list(ids))
        o.addProperty('App::PropertyFloat','TwistAngle',g,'Giro localizado en grados.').TwistAngle=angle
        o.addProperty('App::PropertyFloat','TwistReach',g,'Profundidad de influencia en mm.').TwistReach=reach
        o.addProperty('App::PropertyString','LockedNodes',g,'Nodos fijos (índices internos).').LockedNodes=json.dumps(sorted(locked))
        o.addProperty('App::PropertyString','Status',g)
        for name in ('BaseVertices','FaceTopology','TwistCap','LockedNodes','Status','Placement'): o.setEditorMode(name,1)
        o.Proxy=self
    def execute(self,o):
        try:
            p,f,ids=stored_local(o); s=build_local(p,f,ids,float(o.TwistAngle),float(o.TwistReach),json.loads(o.LockedNodes)); s.Placement=o.Placement;
            from freeform_tools_organic_policy import record_solid_warnings
            record_solid_warnings(o,s);o.Shape=s; o.Status='OK'
        except Exception as exc:
            o.Shape=Part.Shape(); o.Status=str(exc); raise
    def dumps(self): return None
    def loads(self,state): pass
