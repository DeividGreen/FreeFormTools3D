"""BRep-preserving localized twist for the curved-edit family."""
import math, json
import Part
from freeform_tools_solid_object import vec, xyz, match
from freeform_tools_solid_math import dot, sub, normal, planar_convex
from freeform_tools_curved_object import face_loop, straight, close_faces
from freeform_tools_curved_edit_object import validate_source, same_keys
from freeform_tools_curved_twist_math import axial_frame, plan, hermite_net
TYPE='FFT3D_CurvedLocalTwist'


def is_curved_twist(o): return getattr(getattr(o,'Proxy',None),'Type',None)==TYPE


def source_data(s,name):
    p=[xyz(v.Point) for v in s.Vertexes]; specs=validate_source(s,p)
    f=s.getElement(name)
    if f.ShapeType!='Face' or not all(straight(e) for e in f.Edges): raise ValueError('Selecciona una cara plana convexa con aristas rectas.')
    cap=face_loop(f,p)
    if not planar_convex(p,cap): raise ValueError('La cara seleccionada no es plana y convexa.')
    axis=normal(p,cap); c=p[cap[0]]
    spec=specs[int(name[4:])-1][1]
    if spec is not None and any(abs(dot(sub(q,c),axis))>1e-7 for row in spec[0] for q in row): raise ValueError('La superficie seleccionada no es plana.')
    q=f.CenterOfMass; eps=max(1e-6,min(1e-3,s.BoundBox.DiagonalLength*1e-6))
    plus=s.isInside(q+vec(axis)*eps,eps*.1,False); minus=s.isInside(q-vec(axis)*eps,eps*.1,False)
    if plus==minus: raise ValueError('No se pudo determinar la normal exterior.')
    if plus: cap=tuple(reversed(cap)); axis=tuple(-x for x in axis)
    return p,specs,cap,axis


def build_curved_twist(s,name,angle,reach,locked=()):
    p,specs,cap,axis=source_data(s,name)
    final,modes,grid,c,axis,a=plan(p,specs,cap,axis,angle,reach,locked)
    if not angle: return s.copy()
    faces=[]
    for original,(mode,data) in zip(s.Faces,modes):
        if mode=='keep': face=original
        elif mode=='rigid':
            face=original.copy(); face.rotate(vec(c),vec(axis),math.degrees(data))
        else:
            net=hermite_net(data,grid,c,axis,reach,a); mult=[4]+[2]*(len(grid)-2)+[4]
            surf=Part.BSplineSurface(); surf.buildFromPolesMultsKnots([[vec(q) for q in row] for row in net],mult,mult,grid,grid,False,False,3,3); face=surf.toShape()
            # Planar loops are oriented by face_spec; B-spline UV follows original surface.
            if type(original.Surface).__name__!='Plane' and str(original.Orientation)=='Reversed': face.reverse()
        faces.append(face)
    result=close_faces(faces,final,len(s.Edges))
    if same_keys(s,p)!=same_keys(result,final): raise ValueError('La torsión alteró la conectividad original.')
    if not math.isclose(result.Volume,s.Volume,rel_tol=.002,abs_tol=1e-7): raise ValueError('Variación de volumen superior al 0,2 %. Reduce el giro o aumenta el alcance.')
    return result


class CurvedLocalTwistProxy:
    Type=TYPE
    def __init__(self,o,s,name,angle,reach,locked):
        g='FreeForm Tools 3D'
        o.addProperty('Part::PropertyPartShape','BaseBRep',g,'Sólido base completo.').BaseBRep=s.copy()
        o.addProperty('App::PropertyString','TwistFace',g,'Cara base giratoria.').TwistFace=name
        o.addProperty('App::PropertyFloat','TwistAngle',g,'Giro localizado en grados.').TwistAngle=angle
        o.addProperty('App::PropertyFloat','TwistReach',g,'Profundidad de influencia en mm.').TwistReach=reach
        o.addProperty('App::PropertyString','LockedNodes',g,'Índices internos bloqueados.').LockedNodes=json.dumps(sorted(locked))
        o.addProperty('App::PropertyString','Status',g)
        for k in ('BaseBRep','TwistFace','LockedNodes','Status','Placement'): o.setEditorMode(k,1)
        o.Proxy=self
    def execute(self,o):
        try:
            s=build_curved_twist(o.BaseBRep,o.TwistFace,float(o.TwistAngle),float(o.TwistReach),json.loads(o.LockedNodes)); s.Placement=o.Placement;
            from freeform_tools_organic_policy import record_solid_warnings
            record_solid_warnings(o,s);o.Shape=s; o.Status='OK'
        except Exception as exc:
            o.Shape=Part.Shape(); o.Status=str(exc); raise
    def dumps(self): return None
    def loads(self,state): pass
