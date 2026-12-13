"""Parametric mixed straight/circular 3D wire."""
import FreeCAD as App
import Part
from freeform_tools_fillet_math import plan, TYPE, is_rounded, linked_rounds, validate_rounds

def build_wire(points,radii):
    edges=[]
    for kind,*p in plan(points,radii):
        v=[App.Vector(*q) for q in p]
        edges.append(Part.makeLine(*v) if kind=='line' else Part.Arc(*v).toShape())
    result=Part.Wire(edges)
    if result.isNull() or not result.isValid() or len(result.Edges)!=len(edges):
        raise ValueError('FreeCAD no pudo construir una trayectoria mixta válida.')
    return result

class RoundedProxy:
    Type=TYPE
    def __init__(self,obj,wire,radii):
        obj.addProperty('App::PropertyLink','ControlPolygon','FreeForm Tools 3D','Polilínea original editable.').ControlPolygon=wire
        obj.addProperty('App::PropertyFloatList','Radii','FreeForm Tools 3D','Radio en mm por nodo, en orden; 0 = sin redondeo.').Radii=radii
        obj.setEditorMode('ControlPolygon',1); obj.setEditorMode('Placement',1)
        obj.Proxy=self
    def execute(self,obj):
        try:
            wire=obj.ControlPolygon
            if wire is None or getattr(getattr(wire,'Proxy',None),'Type',None)!='Wire' or getattr(wire,'Closed',False): raise ValueError('Falta la polilínea Draft abierta de control.')
            if any(getattr(wire,k,None) for k in ('Base','Tool')) or any(abs(float(getattr(getattr(wire,k,0),'Value',getattr(wire,k,0))))>1e-9 for k in ('FilletRadius','ChamferSize','Subdivisions')): raise ValueError('La polilínea de control debe ser de segmentos rectos simples.')
            wp=wire.getGlobalPlacement() if hasattr(wire,'getGlobalPlacement') else wire.Placement
            own=obj.Placement; gp=obj.getGlobalPlacement() if hasattr(obj,'getGlobalPlacement') else own
            inv=gp.inverse(); p=[inv.multVec(wp.multVec(v)) for v in wire.Points]
            shape=build_wire([(v.x,v.y,v.z) for v in p],obj.Radii); shape.Placement=own; obj.Shape=shape
        except Exception:
            obj.Shape=Part.Shape(); raise
    def dumps(self): return None
    def loads(self,state): pass
