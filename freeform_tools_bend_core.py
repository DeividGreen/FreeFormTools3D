"""Circular axial bend. Pure vectorized field; CAD adapter is intentionally local."""
import math
import numpy as np


def transverse_axes(axis):
    a=np.asarray(axis,float)
    a=a/np.linalg.norm(a)
    u=np.eye(3)[int(np.argmin(np.abs(a)))]
    u=u-a*np.dot(u,a);u/=np.linalg.norm(u)
    return u,np.cross(a,u)


class BendField:
    def __init__(self,base,axis,length,angle,direction):
        self.base=np.asarray(base,float).copy()
        a=np.asarray(axis,float).copy();d=np.asarray(direction,float).copy()
        if (self.base.shape!=(3,) or a.shape!=(3,) or d.shape!=(3,) or
            not np.isfinite(np.r_[self.base,a,d,length,angle]).all() or
            np.linalg.norm(a)<1e-12 or length<=1e-7):
            raise ValueError('Eje, longitud o ángulo de flexión no válido.')
        self.axis=a/np.linalg.norm(a)
        d-=self.axis*np.dot(d,self.axis)
        if np.linalg.norm(d)<1e-12:raise ValueError('Dirección de flexión no válida.')
        self.direction=d/np.linalg.norm(d)
        self.side=np.cross(self.axis,self.direction)
        self.length=float(length);self.angle=float(angle)
        self.k=math.radians(self.angle)/self.length

    @property
    def radius(self):
        return 1/abs(self.k) if self.k else math.inf

    def __call__(self,points):
        p=np.asarray(points,float)
        if not self.k:return p.copy()
        q=p-self.base
        s=q@self.axis;u=q@self.direction;v=q@self.side
        t=self.k*s
        # Stable at zero and small angles; continuous continuation outside trim.
        axial=s*np.sinc(t/np.pi)
        transverse=.5*self.k*s*s*np.sinc(t/(2*np.pi))**2
        return (self.base+(axial-u*np.sin(t))[...,None]*self.axis+
                (transverse+u*np.cos(t))[...,None]*self.direction+
                v[...,None]*self.side)

    def centerline(self,count=65):
        return self(self.base+np.linspace(0,self.length,count)[:,None]*self.axis)

    def expected_volume(self,volume,centroid):
        # Integral of det(DF)=1-k*u over the source, not a reconstruction gate.
        return float(volume)*(1-self.k*float((np.asarray(centroid)-self.base)@self.direction))


def projected_limits(shape,base,direction):
    from freeform_tools_global_twist_core import frame
    low,a,length=frame(shape,direction,origin=base)
    u=float((low-base)@a)
    return u,u+length


def minimum_jacobian(field,limits):
    return min(1-field.k*float(x) for x in limits)


def build_bend(shape,field):
    from freeform_tools_organic_policy import validate_basic,boundary_euler,bop
    validate_basic(shape)
    if not field.angle:
        return shape,dict(error=0.,warnings=[],field_mode='identity',
                          volume_error_percent=0.,expected_volume=shape.Volume,
                          expected_volume_error_percent=0.)
    # This gate detects an actual collapse/inversion of material, not volume,
    # perimeter or fitting variation. Use native directional bounds.
    if minimum_jacobian(field,projected_limits(shape,field.base,field.direction))<=0:
        raise ValueError('Radio demasiado pequeño: la flexión pliega el material interior. Aumenta el radio o reduce el ángulo.')
    from freeform_tools_global_twist_core import build_global_twist
    # The motor accepts a generic sampled field, including its compatible
    # reticular recovery. Its torsion-specific volume report is replaced below.
    import freeform_tools_bend_recovery as recovery
    result,info=build_global_twist(shape,field,recovery=recovery)
    validate_basic(result)
    if boundary_euler(result)!=boundary_euler(shape):
        raise ValueError('La flexión modifica la topología global.')
    expected=field.expected_volume(shape.Volume,tuple(shape.Solids[0].CenterOfMass))
    info.update(expected_volume=expected,
                volume_error_percent=100*(result.Volume/shape.Volume-1),
                expected_volume_error_percent=100*(result.Volume/expected-1),
                warnings=list(dict.fromkeys(info.get('warnings',[])+bop(result))))
    return result,info


def preview_refine(points,faces,axis,length,limit=45000):
    """Refine the provisional triangulation BEFORE mapping, including planes.
    Never part of CAD reconstruction or final validation."""
    from freeform_tools_mesh_ffd import edge_data,_split_edges
    p=np.asarray(points,float);f=np.asarray(faces,np.int64).reshape(-1,3)
    if len(f)>limit:return None
    for _ in range(8):
        _,e,inv,_=edge_data(f)
        marked=np.abs((p[e[:,1]]-p[e[:,0]])@axis)>length/32
        if not marked.any():break
        if len(f)+int(marked[inv].sum())>limit:break
        p,f=_split_edges(p,f,e,inv,marked,limit)
    return p,f
