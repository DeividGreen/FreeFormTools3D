"""Independent moving rigid envelopes for CAD FFD; no FreeCAD dependency."""
import numpy as np
from freeform_tools_constraints import split_name

def parse_groups(text):
    groups=[]
    for group in text.split(';'):
        names=[]
        for token in group.replace(',',' ').split():
            name,axes=split_name(token)
            if ':' in token:raise ValueError('Los grupos rígidos no tienen ejes fijos.')
            if name not in names:names.append(name)
        if names:groups.append(tuple(names))
    return tuple(groups)

def serialize(groups):
    return tuple(' '.join(g) for g in groups)

def merged_boxes(boxes):
    """Touching protected envelopes share one pose, so the map is continuous."""
    pending=[(np.array(lo,float),np.array(hi,float),list(ids)) for lo,hi,ids in boxes]
    result=[]
    while pending:
        lo,hi,ids=pending.pop(0)
        i=0
        while i<len(pending):
            a,b,j=pending[i]
            if np.all(lo<=b) and np.all(a<=hi):
                lo=np.minimum(lo,a);hi=np.maximum(hi,b);ids+=j
                pending.pop(i);i=0
            else:i+=1
        # A newly enlarged box can touch an earlier result.
        if any(np.all(lo<=b) and np.all(a<=hi) for a,b,_ in result):
            pending=[(lo,hi,ids)]+result+pending;result=[]
        else:result.append((lo,hi,ids))
    return result

class RigidField:
    def __init__(self,field,boxes,width,diagonal=None):
        self.base=field;self.width=float(width)
        if self.width<=0 or not np.isfinite(self.width):raise ValueError('Transición inválida.')
        self.poses=[];self.profile_strength=0.
        for lo,hi,ids in merged_boxes(boxes):
            center=(lo+hi)*.5
            # Polar factor of the cage's local linear map, robust also for
            # planar faces/edges/vertices. Use a finite neighbourhood instead
            # of requiring an invertible selected-element point cloud.
            h=max(float(np.linalg.norm(hi-lo))*.025,self.width*.025,1e-6)
            d=np.eye(3)*h
            jac=(field(center+d)-field(center-d)).T/(2*h)
            u,_,vh=np.linalg.svd(jac)
            if np.linalg.det(u@vh)<0:u[:,-1]*=-1
            r=u@vh
            self.poses.append((lo,hi,center,np.asarray(field(center)),r,tuple(ids)))
        # High-transition option, only for two spatially distinct rigid regions.
        # Old documents omit diagonal and retain the original mapping.
        if diagonal and len(self.poses)==2:
            t=np.clip((self.width/float(diagonal)-.5)/1.5,0.,1.)
            self.profile_strength=float(t*t*(3-2*t))
            self.chord=self.poses[1][2]-self.poses[0][2]
            self.length=float(np.linalg.norm(self.chord))
            if self.length<=1e-10:self.profile_strength=0.
            if self.profile_strength:
                relative=self.poses[1][4]@self.poses[0][4].T
                angle=np.arccos(np.clip((np.trace(relative)-1)*.5,-1.,1.))
                _,v=np.linalg.eigh((relative+relative.T)*.5)
                axis=v[:,-1]
                skew=np.array([relative[2,1]-relative[1,2],relative[0,2]-relative[2,0],relative[1,0]-relative[0,1]])
                if axis@skew<0:axis=-axis
                self.axis=axis;self.angle=float(angle)
    def target(self,p,pose):
        _,_,c,q,r,_=pose
        return (np.asarray(p)-c)@r.T+q
    def ordinary(self,p):
        p=np.asarray(p,float);q=self.base(p)
        if not self.poses:return q
        # Weights with exact core priority and no discontinuity between
        # overlapping transition bands. Distances are to the envelope.
        a=[]
        for lo,hi,*_ in self.poses:
            d=np.linalg.norm(np.maximum(np.maximum(lo-p,p-hi),0.),axis=-1)
            t=np.clip(d/self.width,0,1)
            a.append(t*t*t*(10+t*(-15+6*t))) # complement of rigid weight, C2
        a=np.stack(a,axis=-1);base=np.prod(a,axis=-1)
        total=base.copy();out=q*base[...,None]
        for i,pose in enumerate(self.poses):
            w=(1-a[...,i])*np.prod(np.delete(a,i,axis=-1),axis=-1)
            total+=w;out+=self.target(p,pose)*w[...,None]
        return out/total[...,None]

    def section_field(self,p):
        """Transport chord-normal sections with a rotation, not an affine blend.
        Centreline remains the ordinary FFD field. A short local blend gives
        priority to complete rigid cores, including oblique/curved selected faces.
        """
        p=np.asarray(p,float);c=self.poses[0][2]
        t=np.clip((p-c)@self.chord/(self.length*self.length),0.,1.)
        line=c+t[...,None]*self.chord
        local=(p-line)@self.poses[0][4].T
        a=self.angle*t;cos=np.cos(a)[...,None];sin=np.sin(a)[...,None]
        rotated=local*cos+np.cross(self.axis,local)*sin+(local@self.axis)[...,None]*self.axis*(1-cos)
        result=self.ordinary(line)+rotated
        a=[]
        band=max(self.length*.12,1e-8)
        for lo,hi,*_ in self.poses:
            d=np.linalg.norm(np.maximum(np.maximum(lo-p,p-hi),0.),axis=-1)
            u=np.clip(d/band,0.,1.);a.append(u*u*u*(10+u*(-15+6*u)))
        a0,a1=a;w0=(1-a0)*a1;w1=(1-a1)*a0;w=a0*a1
        return (result*w[...,None]+self.target(p,self.poses[0])*w0[...,None]+self.target(p,self.poses[1])*w1[...,None])/(w+w0+w1)[...,None]

    def __call__(self,p):
        q=self.ordinary(p)
        if not self.profile_strength:return q
        return q+(self.section_field(p)-q)*self.profile_strength
