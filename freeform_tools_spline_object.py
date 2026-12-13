"""Persistent parametric OCC spline. No GUI dependencies in the proxy."""
import FreeCAD as App
import Part
from freeform_tools_spline_math import knot_data

TYPE='FFT3D_BSpline'

def is_spline(obj):
    return getattr(getattr(obj,'Proxy',None),'Type',None)in (TYPE,'FFT3D_InterpolatedSpline') and 'ControlPolygon' in getattr(obj,'PropertiesList',())

def linked_splines(wire):
    return [o for o in wire.InList if is_spline(o) and o.ControlPolygon==wire]

def build_edge(points,requested):
    degree,mults,knots=knot_data(len(points),requested)
    curve=Part.BSplineCurve()
    curve.buildFromPolesMultsKnots(points,mults,knots,False,degree)
    edge=curve.toShape()
    if edge.isNull() or not edge.isValid() or edge.Length<=1e-8:
        raise ValueError('No se pudo construir una B-spline válida.')
    return edge,degree

class SplineProxy:
    Type=TYPE
    def __init__(self,obj,wire,degree):
        obj.addProperty('App::PropertyLink','ControlPolygon','FreeForm Tools 3D','Polígono Draft que contiene los polos de control.').ControlPolygon=wire
        obj.addProperty('App::PropertyIntegerConstraint','Degree','FreeForm Tools 3D','Grado solicitado (se limita al número de polos menos uno).').Degree=(degree,2,5,1)
        obj.addProperty('App::PropertyInteger','EffectiveDegree','FreeForm Tools 3D','Grado efectivo de la curva.')
        obj.setEditorMode('EffectiveDegree',1)
        obj.setEditorMode('ControlPolygon',1)
        obj.setEditorMode('Placement',1)
        obj.Proxy=self

    def execute(self,obj):
        try:
            wire=obj.ControlPolygon
            if wire is None or getattr(getattr(wire,'Proxy',None),'Type',None)!='Wire' or getattr(wire,'Closed',False):
                raise ValueError('Falta el polígono de control Draft abierto.')
            if any(getattr(wire,k,None) for k in ('Base','Tool')) or any(abs(float(getattr(getattr(wire,k,0),'Value',getattr(wire,k,0))))>1e-9 for k in ('FilletRadius','ChamferSize','Subdivisions')):
                raise ValueError('El polígono de control debe ser una cadena simple sin redondeos ni subdivisiones.')
            # Use coordinates in the same global frame as the control polygon.
            wp=wire.getGlobalPlacement() if hasattr(wire,'getGlobalPlacement') else wire.Placement
            own=obj.Placement
            gp=obj.getGlobalPlacement() if hasattr(obj,'getGlobalPlacement') else own
            inv=gp.inverse()
            points=[inv.multVec(wp.multVec(p)) for p in wire.Points]
            edge,degree=build_edge(points,int(obj.Degree))
            edge.Placement=own
            obj.Shape=edge
            if obj.EffectiveDegree!=degree: obj.EffectiveDegree=degree
        except Exception:
            # Never keep displaying a stale curve if recalculation fails.
            obj.Shape=Part.Shape()
            raise

    def dumps(self): return None
    def loads(self,state): pass
