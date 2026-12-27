"""Section-preserving localized twist with C2 transitions and no nodal mapping."""
import numpy as np
from freeform_tools_global_twist_core import GlobalTwistField, build_global_twist


def smooth(t):
    t = np.clip(t,0.,1.)
    return t*t*t*(10.+t*(-15.+6.*t))


class LocalAxisField(GlobalTwistField):
    """Twist along a normalized axial interval. A transition leaves the
    low end unchanged and rotates the high end rigidly; a symmetric peak
    returns to zero at both ends. Each plane is a rigid rotation.
    """
    def __init__(self, base, axis, length, angle, start, end, peak=False):
        super().__init__(base,axis,length,angle)
        if not np.isfinite([start,end]).all() or not 0 <= start < end <= 1 or (end-start)*length <= 1e-7:
            raise ValueError('El inicio debe ser menor que el final del tramo.')
        self.start,self.end,self.peak = float(start),float(end),bool(peak)

    def weight(self,points):
        z = (np.asarray(points,float)-self.base) @ self.axis / self.length
        t = (z-self.start)/(self.end-self.start)
        if self.peak:
            t = 1.-np.abs(2.*t-1.)
        return smooth(t)

    def __call__(self,points):
        q = np.asarray(points,float)-self.base
        z = q @ self.axis
        radial = q-z[...,None]*self.axis
        theta = np.radians(self.angle)*self.weight(points)
        return (self.base+z[...,None]*self.axis+
                radial*np.cos(theta)[...,None]+
                np.cross(self.axis,radial)*np.sin(theta)[...,None])


def build_local_axis(shape,field):
    # Reject known source self-intersections before invoking either fitter.
    from freeform_tools_organic_policy import validate_basic
    validate_basic(shape)
    if abs(field.angle)>1e-12:
        from freeform_tools_cad_input_recovery import prepare_native
        work,notes=prepare_native(shape)
        if work is not shape:
            result,info=build_global_twist(work,field)
            info["warnings"]=list(dict.fromkeys(notes+info.get("warnings",[])))
            info["volume_error_percent"]=100*(result.Volume/shape.Volume-1)
            return result,info
    return build_global_twist(shape,field)
