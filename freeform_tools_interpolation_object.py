"""Persistent interpolating B-spline, built by FreeCAD/OpenCascade."""
import FreeCAD as App
import Part
from freeform_tools_interpolation_math import TYPE, MODES, prepare, xyz, linked_interpolated


def build_edge(points,start_mode=MODES[0],end_mode=MODES[0],start=(1,0,0),end=(1,0,0)):
    pts,tangents,flags=prepare(points,start_mode,end_mode,start,end)
    curve=Part.BSplineCurve()
    kw={'Points':[App.Vector(*p) for p in pts],'PeriodicFlag':False,'Tolerance':1e-7}
    if any(flags):
        kw.update(Tangents=[App.Vector(*v) for v in tangents],TangentFlags=flags,Scale=True)
    curve.interpolate(**kw)
    edge=curve.toShape()
    if edge.isNull() or not edge.isValid() or edge.Length<=1e-8:
        raise ValueError('No se pudo construir una curva interpolada válida.')
    return edge


def settings(obj):
    return str(obj.StartMode),str(obj.EndMode),xyz(obj.StartVector),xyz(obj.EndVector)


def preview_edge(obj,points):
    # points and manual vectors are both global; preview and validation share kernel.
    return build_edge(points,*settings(obj))


def validate_interpolated(wire,points):
    for obj in linked_interpolated(wire): preview_edge(obj,points)


def sample_edge(edge):
    return [xyz(p) for p in edge.discretize(Number=100)]


class InterpolationProxy:
    Type=TYPE
    def __init__(self,obj,wire):
        group='FreeForm Tools 3D'
        obj.addProperty('App::PropertyLink','ControlPolygon',group,'Polilínea con los puntos de paso.').ControlPolygon=wire
        for name in ('Start','End'):
            prop=name+'Mode'
            obj.addProperty('App::PropertyEnumeration',prop,group,'Modo de tangencia del extremo.'); setattr(obj,prop,list(MODES)); setattr(obj,prop,MODES[0])
            prop=name+'Vector'
            obj.addProperty('App::PropertyVector',prop,group,'Dirección global XYZ, en el sentido de recorrido.'); setattr(obj,prop,App.Vector(1,0,0))
        obj.setEditorMode('ControlPolygon',1); obj.setEditorMode('Placement',1)
        obj.Proxy=self
    def execute(self,obj):
        try:
            wire=obj.ControlPolygon
            if wire is None or getattr(getattr(wire,'Proxy',None),'Type',None)!='Wire' or getattr(wire,'Closed',False):
                raise ValueError('Falta la polilínea abierta de puntos de paso.')
            if any(getattr(wire,k,None) for k in ('Base','Tool')) or any(abs(float(getattr(getattr(wire,k,0),'Value',getattr(wire,k,0))))>1e-9 for k in ('FilletRadius','ChamferSize','Subdivisions')):
                raise ValueError('La polilínea debe ser de segmentos rectos simples.')
            wp=wire.getGlobalPlacement() if hasattr(wire,'getGlobalPlacement') else wire.Placement
            own=obj.Placement; gp=obj.getGlobalPlacement() if hasattr(obj,'getGlobalPlacement') else own
            inv=gp.inverse(); points=[inv.multVec(wp.multVec(p)) for p in wire.Points]
            sm,em,s,e=settings(obj)
            # Rotate directions, never translate them.
            edge=build_edge(points,sm,em,inv.Rotation.multVec(App.Vector(*s)),inv.Rotation.multVec(App.Vector(*e)))
            edge.Placement=own; obj.Shape=edge
        except Exception:
            obj.Shape=Part.Shape(); raise
    def dumps(self): return None
    def loads(self,state): pass
