"""Axial zone bounds, shared by CAD and tests."""
import math

def stations(bounds,axis,low,high):
    if axis not in (0,1,2): raise ValueError('Eje XYZ no válido.')
    a,b=bounds[axis]
    if not all(math.isfinite(x) for x in (a,b,low,high)) or b-a<=1e-6 or not 0<low<high<100:
        raise ValueError('Define dos cortes interiores ordenados (0 < inicio < fin < 100 %).')
    x=a+(b-a)*low/100; y=a+(b-a)*high/100
    if min(x-a,y-x,b-y)<max(1e-5,(b-a)*1e-7): raise ValueError('Cortes demasiado próximos.')
    return x,y

def slab_box(bounds,axis,a,b):
    pad=max(1.,max(hi-lo for lo,hi in bounds)*.1)
    lower=[lo-pad for lo,hi in bounds]; upper=[hi+pad for lo,hi in bounds]
    lower[axis]=a; upper[axis]=b
    return tuple(lower),tuple(y-x for x,y in zip(lower,upper))

def on_station(bounds,axis,value,tol=1e-6):
    lo,hi=bounds[axis]
    return max(abs(lo-value),abs(hi-value))<=tol

def check_volume(before,after,rel=.002):
    if not all(math.isfinite(x) and x>0 for x in (before,after)) or not math.isclose(before,after,rel_tol=rel,abs_tol=1e-6):
        raise ValueError('La operación no conserva el volumen previsto (%.9g / %.9g mm³).'%(before,after))
