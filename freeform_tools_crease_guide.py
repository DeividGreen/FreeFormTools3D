"""Local cross-section guide only. No fillet, BOP, tessellation or CAD object."""
import math
import numpy as np
from freeform_tools_crease_core import adjacent

def unit(v):
    d=np.linalg.norm(v)
    if not np.isfinite(d) or d<1e-10:raise ValueError('degenerate direction')
    return v/d

def frames(cad,shape,index,vec,count=21):
    e=cad.edges(shape)[index];faces=adjacent(cad,shape,e)
    if len(faces)!=2:return []
    ts=np.linspace(0.,1.,count)
    pts=cad.edge_samples(e,ts)
    result=[]
    probe=max(1e-7,min(float(e.Length)*.002,float(shape.BoundBox.DiagonalLength)*.0005))
    for k,t in enumerate(ts):
        # Use a nearby interior parameter for normals and orientation at
        # endpoints, avoiding singular vertices and adjacent trimmed edges.
        t0=float(np.clip(t,.002,.998))
        try:
            a,p,b=cad.edge_samples(e,[t0-.001,t0,t0+.001])
            tangent=unit(b-a);normals=[]
            for face in faces:
                uv=face.Surface.parameter(vec(p));n=np.asarray(cad.normal(face,*uv),float)
                normals.append(unit(n-tangent*np.dot(tangent,n)))
            dirs=[]
            for j,face in enumerate(faces):
                n=normals[j];other=normals[1-j]
                u=unit(other-n*np.dot(n,other))
                # Test which direction lies on the actual trimmed face
                # (works for both inward and outward fillets).
                found=False
                for sign in (1.,-1.):
                    test=vec(p+sign*probe*u)
                    uv=face.Surface.parameter(test)
                    q=face.valueAt(*uv)
                    if face.isInside(q,max(1e-8,probe*.005),True):
                        dirs.append(sign*u);found=True;break
                if not found:raise ValueError('face side not found')
            u,v=dirs;theta=math.acos(float(np.clip(np.dot(u,v),-1.,1.)))
            if min(theta,math.pi-theta)<.01:raise ValueError('near tangent')
            # Unit-radius tangent points and bisector center.
            dist=1./math.tan(theta*.5)
            x=dist*u;y=dist*v;c=unit(u+v)/math.sin(theta*.5)
            result.append((float(t),pts[k],x,y,c))
        except Exception:result.append(None)
    return result

def paths(samples,a,b=None):
    """Two rails and sampled circular sections for a local rolling radius."""
    left=[];right=[];sections=[];rails=[]
    for k,item in enumerate(samples):
        if item is None:
            if len(left)>1:rails.extend((left,right))
            left=[];right=[];continue
        t,p,x,y,c=item;r=(1.-t)*a+t*(a if b is None else b)
        left.append(p+r*x);right.append(p+r*y)
        if k in (0,len(samples)//2,len(samples)-1):
            arc=[]
            for f in np.linspace(0,1,13):
                v=unit((1-f)*(x-c)+f*(y-c));arc.append(p+r*(c+v))
            sections.append(arc)
    if len(left)>1:rails.extend((left,right))
    return rails+sections

def clipped_paths(cad,shape,index,samples,a,b,vec):
    """Approximate error guide bounded by the local trimmed supports.
    This is display clipping only, not a radius limit or CAD validation.
    """
    faces=adjacent(cad,shape,cad.edges(shape)[index])
    if len(faces)!=2:return paths(samples,a,b)
    tol=max(1e-8,shape.BoundBox.DiagonalLength*1e-7)
    scaled=[]
    for item in samples:
        if item is None:scaled.append(None);continue
        t,p,x,y,c=item;radius=(1-t)*a+t*(a if b is None else b)
        def inside(r):
            for face,d in zip(faces,(x,y)):
                try:
                    uv=face.Surface.parameter(vec(p+r*d));q=face.valueAt(*uv)
                    if not face.isInside(q,tol,True):return False
                except Exception:return False
            return True
        if inside(radius):r=radius
        else:
            lo,hi=0.,min(radius,shape.BoundBox.DiagonalLength*2.)
            for _ in range(10):
                mid=(lo+hi)*.5
                if inside(mid):lo=mid
                else:hi=mid
            r=lo
        # The arc renderer uses a unit radius: scale its local frame here.
        # Avoid zero-length arcs (e.g. vertex at a tapered tip).
        scaled.append((t,p,x*r,y*r,c*r) if r>tol else None)
    # paths() normalizes the radial directions; it needs the actual radius
    # per frame, rather than a scaled unit frame.
    rails=[];left=[];right=[];sections=[]
    for k,item in enumerate(scaled):
        if item is None:
            if len(left)>1:rails.extend((left,right))
            left=[];right=[];continue
        t,p,x,y,c=item
        left.append(p+x);right.append(p+y)
        if k in (0,len(scaled)//2,len(scaled)-1):
            radius=np.linalg.norm(x-c);arc=[]
            for f in np.linspace(0,1,13):
                arc.append(p+c+radius*unit((1-f)*(x-c)+f*(y-c)))
            sections.append(arc)
    if len(left)>1:rails.extend((left,right))
    return rails+sections
