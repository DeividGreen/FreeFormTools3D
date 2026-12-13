"""Analytic axial twist/taper, independent of CAD and nodal interpolation."""
import numpy as np
from freeform_tools_smooth_field import smoothstep


def section_frame(points):
    p=np.asarray(points,float)
    if p.ndim!=2 or p.shape[1]!=3 or len(p)<3 or not np.isfinite(p).all():
        raise ValueError('Selecciona al menos tres puntos no alineados de una sección plana.')
    center=p.mean(0);_,s,v=np.linalg.svd(p-center,full_matrices=False)
    if s[1]<=max(1e-7,s[0]*1e-8):raise ValueError('Los puntos de la sección están alineados.')
    axis=v[-1];axis=axis if axis[np.argmax(np.abs(axis))]>0 else -axis
    if np.max(np.abs((p-center)@axis))>max(1e-6,s[0]*1e-7):
        raise ValueError('La selección no pertenece a una sección plana. Selecciona un anillo coplanar.')
    return center,axis


class AxialModifier:
    """Rotation and positive radial scale varying smoothly with axial depth.
    A constant angle/scale outside a one-sided transition matches cap rotation.
    In two-sided mode the deformation fades away on either side of the section.
    The axial coordinate is invariant and each transverse plane has an
    invertible similarity transform (before CAD approximation).
    """
    def __init__(self,center,axis,angle,reach,factor=1.,both=False,linear=False):
        self.center=np.asarray(center,float);a=np.asarray(axis,float)
        if self.center.shape!=(3,) or a.shape!=(3,) or not np.isfinite(self.center).all() or not np.isfinite(a).all() or np.linalg.norm(a)<1e-12:
            raise ValueError('Eje de modificador no válido.')
        if not np.isfinite([angle,reach,factor]).all() or abs(angle)>180 or reach<=1e-7 or not .25<=factor<=2.:
            raise ValueError('Giro ±180°, alcance positivo y escala radial entre 25 y 200 %.')
        self.axis=a/np.linalg.norm(a);self.angle=np.radians(angle);self.reach=reach;self.factor=factor;self.both=both;self.linear=bool(linear)
    def weight(self,q):
        z=(np.asarray(q,float)-self.center)@self.axis
        depth=np.abs(z) if self.both else -z
        return np.clip(1-depth/self.reach,0.,1.) if self.linear else smoothstep(1-depth/self.reach)
    def apply_weight(self,q,w):
        q=np.asarray(q,float);r=q-self.center;z=r@self.axis;rad=r-z[...,None]*self.axis
        w=np.asarray(w,float);angle=self.angle*w;scale=1+(self.factor-1)*w
        rot=rad*np.cos(angle)[...,None]+np.cross(self.axis,rad)*np.sin(angle)[...,None]
        return self.center+z[...,None]*self.axis+rot*scale[...,None]

    def __call__(self,q):
        return self.apply_weight(q,self.weight(q))


class PlanarAxialModifier:
    """Keep the weight constant over each unsupported trimmed planar face.

    This is a shared spatial field, not a per-face projection. A constant
    weight is an affine transverse similarity, which maps any plane to a
    plane. The C2 mask blends it into the original axial modifier. Selected
    samples must stay outside the masks; overlapping caps are rejected.
    """
    def __init__(self,field,boundaries,selected):
        self.field=field;self.masks=[]
        selected=np.asarray(selected,float).reshape(-1,3)
        disks=[]
        for b in boundaries:
            b=np.asarray(b,float);center=b.mean(0)
            _,_,vh=np.linalg.svd(b-center,full_matrices=False)
            radius=float(np.max(np.linalg.norm(b-center,axis=1)))*1.002+1e-6
            disks.append((center,vh[-1],radius,b))
        for i,(center,normal,radius,b) in enumerate(disks):
            # A plane entirely in a constant-weight band needs no mask.
            # Include the disk's full projected axial extent, not only nodes.
            z=float((center-field.center)@field.axis)
            half=radius*np.sqrt(max(0.,1-float(normal@field.axis)**2))
            if half<1e-7:continue
            ends=np.array([z-half,z+half]);lo,hi=ends
            ztest=np.array([lo,hi,np.clip(0.,lo,hi)])
            weights=field.weight(field.center+ztest[:,None]*field.axis)
            if np.ptp(weights)<1e-12:continue
            width=radius*2.5
            if len(selected):
                v=selected-center;h=v@normal;rad=np.linalg.norm(v-h[:,None]*normal,axis=1)
                distance=np.maximum(abs(h),np.maximum(rad-radius,0.))
                width=min(width,float(distance.min())*.9)
            # Bound the support against every other cap's containing disk.
            # A conservative enclosing-ball bound is sufficient to ensure a
            # later mask cannot change an already protected planar boundary.
            for j,(other,_,r,_) in enumerate(disks):
                if j!=i:
                    gap=np.linalg.norm(other-center)-radius-r
                    width=min(width,float(gap)*.6)
            if width<max(1e-5,radius*.02):
                raise ValueError('Protección axial de tapas incompatible con la selección o con tapas próximas. Reduce el alcance o selecciona otra sección; se conserva el original.')
            self.masks.append((center,normal,radius,width,float(field.weight(center))))
    def __call__(self,q):
        q=np.asarray(q,float);w=self.field.weight(q)
        for center,normal,radius,width,constant in self.masks:
            v=q-center;h=v@normal;rad=np.linalg.norm(v-h[...,None]*normal,axis=-1)
            a=smoothstep(abs(h)/width);b=smoothstep((rad-radius)/width)
            mask=(1-a)*(1-b)
            w=w+(constant-w)*mask
        return self.field.apply_weight(q,w)
