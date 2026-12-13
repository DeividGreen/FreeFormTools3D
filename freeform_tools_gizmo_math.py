"""Pure geometry for viewport manipulators. All angles in degrees at the UI boundary."""
import math
from freeform_tools_profile_math import add,sub,mul,dot,cross,norm,unit
from freeform_tools_sweep_frames import rotate
from freeform_tools_math import segment_distance

AXES=((1.,0.,0.),(0.,1.,0.),(0.,0.,1.))

def euler_axis(index,angles,scaling=False):
    """Axis of an Euler parameter (X then Y then Z), or pre-rotation scale axis."""
    v=AXES[index]
    for i in range(0 if scaling else index+1,3):
        v=rotate(v,AXES[i],math.radians(angles[i]))
    return unit(v)

def ring_points(center,axis,radius,count=72):
    n=unit(axis); seed=min(AXES,key=lambda a:abs(dot(a,n)))
    u=unit(cross(n,seed)); v=cross(n,u)
    return [add(center,mul(add(mul(u,math.cos(i*2*math.pi/count)),mul(v,math.sin(i*2*math.pi/count))),radius)) for i in range(count+1)]

def ring_hit(pixel,projected):
    return min((segment_distance(pixel,a,b)[0] for a,b in zip(projected,projected[1:])),default=float('inf'))

def plane_intersection(a,b,origin,normal,min_cos=.025):
    d=unit(sub(b,a)); n=unit(normal); den=dot(d,n)
    if abs(den)<min_cos: return None
    return add(a,mul(d,dot(sub(origin,a),n)/den))

def radial(a,b,origin,axis):
    p=plane_intersection(a,b,origin,axis)
    if p is None: return None
    v=sub(p,origin)
    return unit(v) if norm(v)>1e-8 else None

def signed_increment(previous,current,axis):
    return math.degrees(math.atan2(dot(cross(previous,current),axis),max(-1.,min(1.,dot(previous,current)))))

def scale_factor(initial,delta,handle_length):
    if handle_length<=0: raise ValueError('Longitud del manipulador no válida.')
    return max(.001,min(1000.,initial*(1.+delta/handle_length)))

def snap(value,step):
    return round(value/step)*step if step>0 else value

def tangent_handle(anchor,direction,length,end=False):
    return add(anchor,mul(unit(direction),-length if end else length))

def handle_setting(anchor,point,end=False):
    v=sub(point,anchor); length=norm(v)
    if length<=1e-6: raise ValueError('El manejador debe quedar separado del extremo.')
    return mul(v,(-1. if end else 1.)/length),length
