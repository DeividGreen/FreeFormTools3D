"""Part backend for circular section editing."""
import math,json
import FreeCAD as App
import Part
from freeform_tools_solid_object import xyz,vec
from freeform_tools_region_object import source_shape,CAD as RegionCAD
from freeform_tools_tube_math import extract_circles,build_tube,validate
TYPE='FFT3D_CircularSections'
class CAD(RegionCAD):
    def circle(self,c,n,r): return Part.Wire([Part.makeCircle(r,vec(c),vec(n))])
    def loft(self,wires):
        s=Part.makeLoft(wires,False,False,False,3)
        if s.isNull() or not s.isValid() or not s.Faces:raise ValueError('No se pudo reconstruir el tramo circular.')
        return list(s.Faces)
    def cap(self,outer,inner):
        f=Part.Face(outer)
        if inner is not None:
            fs=f.cut(Part.Face(inner)).Faces
            if len(fs)!=1:raise ValueError('No se pudo crear el extremo anular.')
            f=fs[0]
        return f

def extract(o):
    s=source_shape(o); circles=[]
    if any(type(f.Surface).__name__ not in ('Plane','Cylinder') for f in s.Faces):raise ValueError('Selecciona un cilindro recto o tubo coaxial, con o sin cortes axiales.')
    for e in s.Edges:
        g=e.Curve
        if type(g).__name__=='Circle' and e.isClosed() and abs(e.Length-2*math.pi*g.Radius)<1e-5:
            circles.append((xyz(g.Center),xyz(g.Axis),float(g.Radius)))
        elif type(g).__name__ not in ('Line','LineSegment'):raise ValueError('Solo círculos completos y generatrices rectas en el cilindro inicial.')
    rows=extract_circles(circles); expected=math.pi*(rows[0][2]**2-rows[0][3]**2)*math.dist(rows[0][0],rows[-1][0])
    if not math.isclose(s.Volume,expected,rel_tol=1e-6,abs_tol=1e-6):raise ValueError('La geometría no corresponde a un tubo o cilindro recto de sección constante.')
    return rows

def build(rows):return build_tube(CAD(),rows)
class TubeProxy:
    Type=TYPE
    def __init__(self,o,rows):
        g='FreeForm Tools 3D'; o.addProperty('App::PropertyString','Sections',g,'Centros, normales y radios de las secciones circulares.').Sections=json.dumps(rows)
        o.addProperty('App::PropertyString','Status',g); o.setEditorMode('Status',1); o.setEditorMode('Placement',1); o.setEditorMode('Sections',1); o.Proxy=self
    def execute(self,o):
        try:
            s=build(json.loads(o.Sections))
            from freeform_tools_organic_policy import record_solid_warnings
            record_solid_warnings(o,s);o.Shape=s; o.Status='OK'
        except Exception as e: o.Status=str(e); raise
    def dumps(self):return None
    def loads(self,state):pass
