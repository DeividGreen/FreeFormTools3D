"""Advanced sweep settings, kept separate from existing geometry and GUI."""
import json
import math

from freeform_tools_sweep_frames import LAWS
ADVANCED_MODES=('Automático anterior','Binormal fija','Guía auxiliar','Guía auxiliar suave','Torsión angular')
ORIENTATION_CHOICES=('Frenet corregido','Frenet','Binormal fija','Guía auxiliar','Guía auxiliar suave','Torsión angular')

def parse_order(text,count):
    """One-based channel order: channel i uses hole number order[i]."""
    if not text.strip(): return tuple(range(1,count+1))
    try: order=tuple(int(v.strip()) for v in text.split(','))
    except (ValueError,TypeError): raise ValueError('Introduce índices enteros separados por comas (por ejemplo 2,1).')
    if sorted(order)!=list(range(1,count+1)):
        raise ValueError('La correspondencia debe contener cada agujero exactamente una vez (1 a %d).'%count)
    return order

def remap_loops(loops,order):
    if not order: return loops
    checked=parse_order(','.join(map(str,order)),len(loops)-1)
    return [loops[0]]+[loops[i] for i in checked]

def decode_orders(text):
    if not text: return {}
    value=json.loads(text)
    if not isinstance(value,dict) or any(not isinstance(k,str) or not isinstance(v,list) or any(type(i) is not int for i in v) for k,v in value.items()):
        raise ValueError('Correspondencia de agujeros guardada no válida.')
    return value

def encode_orders(orders):
    return json.dumps({k:list(v) for k,v in orders.items() if v},sort_keys=True,separators=(',',':'))

def direction(values):
    v=tuple(float(x) for x in values)
    if len(v)!=3 or not all(math.isfinite(x) for x in v): raise ValueError('Vector de binormal no válido.')
    n=math.hypot(*v)
    if n<1e-10: raise ValueError('La binormal no puede ser un vector nulo.')
    return tuple(x/n for x in v)

def ensure_properties(obj):
    g='Barrido avanzado'
    if 'AdvancedMode' not in obj.PropertiesList:
        obj.addProperty('App::PropertyEnumeration','AdvancedMode',g,'Orientación adicional; Automático anterior usa OrientationMode.')
        obj.AdvancedMode=list(ADVANCED_MODES); obj.AdvancedMode=ADVANCED_MODES[0]
    else:
        old=str(obj.AdvancedMode)
        if list(obj.getEnumerationsOfProperty('AdvancedMode'))!=list(ADVANCED_MODES):
            obj.AdvancedMode=list(ADVANCED_MODES); obj.AdvancedMode=old if old in ADVANCED_MODES else ADVANCED_MODES[0]
    if 'TwistAngle' not in obj.PropertiesList:
        obj.addProperty('App::PropertyFloat','TwistAngle',g,'Torsión total firmada en grados.').TwistAngle=90.
    if 'TwistLaw' not in obj.PropertiesList:
        obj.addProperty('App::PropertyEnumeration','TwistLaw',g); obj.TwistLaw=list(LAWS); obj.TwistLaw=LAWS[0]
    if 'SampleCount' not in obj.PropertiesList:
        obj.addProperty('App::PropertyInteger','SampleCount',g,'Secciones mínimas para interpolación suave.').SampleCount=41
    if 'BinormalDirection' not in obj.PropertiesList:
        obj.addProperty('App::PropertyVector','BinormalDirection',g,'Dirección global fija para orientar el barrido.')
        import FreeCAD as App
        obj.BinormalDirection=App.Vector(0,0,1)
    if 'GuidePath' not in obj.PropertiesList:
        obj.addProperty('App::PropertyLink','GuidePath',g,'Trayectoria auxiliar abierta que orienta las secciones.')
    if 'GuideReverse' not in obj.PropertiesList:
        obj.addProperty('App::PropertyBool','GuideReverse',g,'Invertir recorrido de la guía auxiliar.').GuideReverse=False
    if 'ChannelOrders' not in obj.PropertiesList:
        obj.addProperty('App::PropertyString','ChannelOrders',g,'Correspondencia de canales por nombre interno de perfil (JSON).').ChannelOrders='{}'
        obj.setEditorMode('ChannelOrders',1)

def object_options(obj):
    mode=str(getattr(obj,'AdvancedMode',ADVANCED_MODES[0]))
    v=getattr(obj,'BinormalDirection',None)
    opts=dict(mode=mode,binormal=(v.x,v.y,v.z) if v is not None else (0,0,1),guide=getattr(obj,'GuidePath',None),guide_reverse=bool(getattr(obj,'GuideReverse',False)),orders=decode_orders(getattr(obj,'ChannelOrders','{}')))

    if hasattr(obj,'TwistAngle'): opts.update(twist_angle=float(obj.TwistAngle),twist_law=str(obj.TwistLaw),sample_count=int(obj.SampleCount))
    return opts
