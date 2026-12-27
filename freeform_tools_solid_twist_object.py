"""Independent parametric twist of a straight prism; same side boundaries shared."""
import json, math
import FreeCAD as App
import Part
from freeform_tools_solid_math import volume
from freeform_tools_solid_twist_math import twist_data, cad_curve_poles, cad_knots
from freeform_tools_solid_object import vec, xyz, match, build, MODES
TYPE='FFT3D_TwistedSolid'

def is_twisted(o): return getattr(getattr(o,'Proxy',None),'Type',None)==TYPE

def stored_twist(o):
    return [xyz(p) for p in o.BaseVertices], [tuple(f) for f in json.loads(o.FaceTopology)], tuple(json.loads(o.TwistCap))

def build_twist(points,loops,selected,angle):
    bottom,top,sides,curves,final,n=twist_data(points,loops,selected,angle)
    if abs(angle)<1e-12: return build(points,loops,mode=MODES[1])[0]
    faces=[]
    for f in (bottom,top):
        ps=[vec(final[i]) for i in f]; faces.append(Part.Face(Part.makePolygon(ps+[ps[0]])))
    knots,mults=cad_knots(n)
    for i,j in sides:
        surf=Part.BSplineSurface()
        surf.buildFromPolesMultsKnots([[vec(p) for p in cad_curve_poles(curves[k])] for k in (i,j)], [2,2], mults, [0.,1.], knots, False,False,1,3)
        f=surf.toShape()
        if f.isNull() or not f.isValid() or f.ShapeType!='Face': raise ValueError('Cara lateral de torsión no válida.')
        faces.append(f)
    shell=Part.makeShell(faces)
    if shell.isNull() or not shell.isClosed() or not shell.isValid(): raise ValueError('La envolvente de torsión no se ha cerrado.')
    s=Part.makeSolid(shell)
    if s.isNull() or not s.isValid() or len(s.Solids)!=1 or s.Volume<=0: raise ValueError('No se ha obtenido un sólido de torsión válido.')
    if len(s.Faces)!=len(loops) or len(s.Vertexes)!=len(points) or len(s.Edges)!=3*len(bottom): raise ValueError('La torsión no conserva la topología del prisma.')
    for v in s.Vertexes: match(final,xyz(v.Point))
    if not math.isclose(s.Volume,abs(volume(points,loops)),rel_tol=2e-5,abs_tol=1e-7): raise ValueError('El volumen de torsión se desvía del prisma original.')
    from freeform_tools_organic_policy import solid_bop
    solid_bop(s)
    return s

class TwistProxy:
    Type=TYPE
    def __init__(self,o,points,loops,selected,angle):
        g='FreeForm Tools 3D'
        o.addProperty('App::PropertyVectorList','BaseVertices',g,'Vértices de la copia prismática original.').BaseVertices=[vec(p) for p in points]
        o.addProperty('App::PropertyString','FaceTopology',g,'Topología original.').FaceTopology=json.dumps(loops)
        o.addProperty('App::PropertyString','TwistCap',g,'Nodos de la base giratoria.').TwistCap=json.dumps(list(selected))
        o.addProperty('App::PropertyFloat','TwistAngle',g,'Giro total en grados, −720 a +720.').TwistAngle=angle
        o.addProperty('App::PropertyString','Status',g)
        for name in ('BaseVertices','FaceTopology','TwistCap','Status','Placement'): o.setEditorMode(name,1)
        o.Proxy=self
    def execute(self,o):
        try:
            p,f,ids=stored_twist(o); s=build_twist(p,f,ids,float(o.TwistAngle)); s.Placement=o.Placement;
            from freeform_tools_organic_policy import record_solid_warnings
            record_solid_warnings(o,s);o.Shape=s; o.Status='OK'
        except Exception as exc:
            o.Shape=Part.Shape(); o.Status=str(exc); raise
    def dumps(self): return None
    def loads(self,state): pass
