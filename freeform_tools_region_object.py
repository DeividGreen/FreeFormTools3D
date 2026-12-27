"""FreeCAD backend for region subdivision and protected-end torsion."""
from types import SimpleNamespace
import FreeCAD as App
import Part
from freeform_tools_region_core import region_build
from freeform_tools_region_math import on_station
from freeform_tools_solid_object import extract,match,xyz,vec
from freeform_tools_solid_twist_math import prism
from freeform_tools_local_twist_object import build_local
from freeform_tools_profile_object import root_coordinates

class CAD:
    def bounds(self,s):
        b=s.BoundBox; return ((b.XMin,b.XMax),(b.YMin,b.YMax),(b.ZMin,b.ZMax))
    def box(self,p,size): return Part.makeBox(*size,vec(p))
    def common(self,a,b): return a.common(b)
    def single(self,s):
        if s.isNull() or not s.isValid() or len(s.Solids)!=1: raise ValueError('Cada región debe contener un único sólido válido.')
        r=s.Solids[0]
        if len(r.Shells)!=1 or r.Volume<=1e-9: raise ValueError('Región vacía o con cavidades cerradas.')
        return r
    def volume(self,s): return s.Volume
    def equivalent(self,a,b):
        for x,y in ((a,b),(b,a)):
            diff=x.cut(y)
            if diff.isNull() or not diff.isValid() or diff.Solids:
                raise ValueError('No se pudo confirmar la equivalencia geométrica de los cortes.')
    def faces(self,s): return list(s.Faces)
    def same(self,a,b): return a.isSame(b)
    def check_cap(self,f,allow_holes=False):
        if type(f.Surface).__name__!='Plane' or f.Area<=1e-9 or not f.Wires:
            raise ValueError('La sección debe ser una cara plana válida.')
        if not allow_holes and len(f.Wires)!=1:
            raise ValueError('Para torsionar, los planos de corte deben quedar fuera de los agujeros. Con giro 0° se admiten secciones perforadas.')
    def twist(self,s,axis,at,angle):
        p,l=extract(SimpleNamespace(Shape=s)); caps=[f for f in s.Faces if on_station(self.bounds(f),axis,at)]
        if len(caps)!=1: raise ValueError('Base giratoria no identificada.')
        ids=tuple(match(p,xyz(v.Point)) for v in caps[0].Vertexes)
        _,_,_,_,c,n,h=prism(p,l,ids)
        # The local law has zero angular derivative at both joins. Its axis
        # goes through the centroid of the congruent end sections.
        return build_local(p,l,ids,angle,h),c,n
    def rotate(self,s,c,n,a):
        r=s.copy(); r.rotate(vec(c),vec(n),a); return r
    def close(self,faces):
        shell=Part.makeShell(faces)
        if shell.isNull() or not shell.isValid() or not shell.isClosed(): raise ValueError('No se pudo cerrar el sólido en los planos de unión.')
        s=Part.makeSolid(shell)
        if s.isNull() or not s.isValid() or len(s.Solids)!=1 or len(s.Shells)!=1 or s.Volume<=1e-9: raise ValueError('La unión no forma un sólido válido.')
        if len(s.Faces)>500 or len(s.Vertexes)>500: raise ValueError('La operación supera el límite de 500 caras o vértices.')
        if len(s.Faces)!=len(faces): raise ValueError('La unión no conserva las caras de las tres regiones.')
        from freeform_tools_organic_policy import solid_bop
        solid_bop(s)
        return s

def source_shape(o):
    from freeform_tools_curved_object import checked_shape
    return checked_shape(o,organic=True)

def build_region(s,axis,low,high,angle,reverse):
    try:return region_build(CAD(),s,axis,low,high,angle,reverse)
    except ValueError as legacy:
        from freeform_tools_region_general import build_general_region
        try:return build_general_region(s,axis,low,high,angle,reverse)
        except Exception as exc:raise ValueError('Secciones axiales: '+str(exc)+'\nRuta especializada: '+str(legacy)) from exc

class RegionProxy:
    Type='FFT3D_ProtectedRegion'
    def __init__(self,o,s,axis,low,high,angle,reverse):
        g='FreeForm Tools 3D'
        o.addProperty('Part::PropertyPartShape','BaseBRep',g).BaseBRep=s.copy()
        o.addProperty('App::PropertyEnumeration','RegionAxis',g); o.RegionAxis=['X','Y','Z']; o.RegionAxis='XYZ'[axis]
        o.addProperty('App::PropertyFloat','RegionStart',g,'Primer corte en porcentaje axial.').RegionStart=low
        o.addProperty('App::PropertyFloat','RegionEnd',g,'Segundo corte en porcentaje axial.').RegionEnd=high
        o.addProperty('App::PropertyFloat','RegionAngle',g,'Giro del extremo móvil en grados. Cero solo subdivide.').RegionAngle=angle
        o.addProperty('App::PropertyBool','ReverseEnd',g,'Girar el extremo de coordenada menor.').ReverseEnd=reverse
        o.addProperty('App::PropertyString','Status',g)
        for k in ('BaseBRep','Status','Placement'): o.setEditorMode(k,1)
        o.Proxy=self
    @staticmethod
    def key(o):
        return (o.BaseBRep.exportBrepToString(),'XYZ'.index(str(o.RegionAxis)),float(o.RegionStart),float(o.RegionEnd),float(o.RegionAngle),bool(o.ReverseEnd))
    def stage_validated(self,o,base_key,values,shape):
        # The panel captured the stored BaseBRep before computing, or just
        # created it from the exact frozen source used for the calculation.
        key=self.key(o)
        if key==(base_key,*values):
            self._pending=(key,shape.copy())
    def execute(self,o):
        try:
            key=self.key(o);pending=getattr(self,'_pending',None);self._pending=None
            s=pending[1] if pending and pending[0]==key else build_region(o.BaseBRep,*key[1:])
            from freeform_tools_organic_policy import record_solid_warnings
            record_solid_warnings(o,s);o.Shape=s; o.Status='OK'
        except Exception as exc:
            o.Status=str(exc); raise
    def dumps(self): return None
    def loads(self,state): pass
