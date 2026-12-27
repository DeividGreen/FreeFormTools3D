"""FreeCAD adapter for local face insertion and blind recesses."""
import math
from freeform_tools_analytic_extrude import CAD as AnalyticCAD
from freeform_tools_analytic_extrude_core import plane_member
from freeform_tools_curved_object import extrusion_data,polygon
from freeform_tools_solid_object import xyz
from freeform_tools_inset_core import inset,recess

class CAD(AnalyticCAD):
    def polygon(self,p): return polygon(p)
    def contained(self,source,tool,expected):
        c=source.common(tool)
        if c.isNull() or not c.isValid() or not math.isclose(c.Volume,expected,rel_tol=2e-6,abs_tol=1e-6):
            raise ValueError('El vaciado sale del sólido o invade una cavidad existente.')
    def entrance_contact_only(self,f,tool,origin,n):
        c=f.common(tool)
        if c.isNull(): return
        if not c.isValid(): raise ValueError('No se pudo comprobar el contacto con otras caras.')
        p=[xyz(v.Point) for v in c.Vertexes]
        for e in c.Edges:
            p.extend(xyz(e.valueAt(e.FirstParameter+(e.LastParameter-e.FirstParameter)*i/8)) for i in range(9))
        if c.Faces or (p and not plane_member(p,origin,n)):
            raise ValueError('El vaciado alcanza otra cara del sólido. Reduce la profundidad o realiza un Inset interior.')
    def reversed(self,f):
        r=f.copy(); r.reverse(); return r


def inset_data(s,name):
    f,p,l,n=extrusion_data(s,name)
    return [p[i] for i in l]


def build_inset(s,name,distance):
    return inset(CAD(),s,int(name[4:])-1,inset_data(s,name),distance)


def build_recess(s,name,depth):
    return recess(CAD(),s,int(name[4:])-1,depth)


def geometry_tag(s):
    # Planar polygonal solids use the ordinary editor; compatible polynomial
    # patches use the curved editor. Other analytic faces remain intact.
    if not s.Solids:return 'OpenSurface'
    if all(type(f.Surface).__name__=='Plane' for f in s.Faces): return 'AnalyticBRep'
    try:
        from freeform_tools_curved_edit_object import validate_source
        validate_source(s,[xyz(v.Point) for v in s.Vertexes]); return 'CurvedBRep'
    except ValueError: return 'AnalyticBRep'


def save_result(doc,o,s,suffix):
    result=doc.addObject('Part::Feature','FFT3DLocalFace'); result.addProperty('App::PropertyString','FFT3DGeometry','FreeForm Tools 3D').FFT3DGeometry=geometry_tag(s); result.setEditorMode('FFT3DGeometry',1)
    result.Shape=s; result.Label=o.Label+suffix; result.ViewObject.ShapeColor=o.ViewObject.ShapeColor; result.ViewObject.DisplayMode='Flat Lines'; doc.recompute()
    if result.Shape.isNull() or not result.Shape.isValid() or len(result.Shape.Faces)!=len(s.Faces): raise ValueError('No se pudo guardar la modificación.')
    if result.Shape.Solids:
        from freeform_tools_organic_policy import record_solid_warnings
        record_solid_warnings(result,result.Shape)
    o.ViewObject.Visibility=False; result.ViewObject.Visibility=True
    return result
