"""Camera plane through-cut: native CAD faces and booleans, no tessellation."""
import math
import FreeCAD as App
import Part
from freeform_tools_organic_policy import solid_bop

V=App.Vector
KINDS=('rectangle','circle','polygon')
OPERATIONS=('remove','keep','split')

class Plane:
    """Frozen orthographic screen mapping; x/y in viewport pixels."""
    def __init__(self,anchor,origin,xstep,ystep):
        self.anchor=tuple(anchor);self.origin=V(origin)
        self.xstep=V(xstep);self.ystep=V(ystep)
        self.normal=self.xstep.cross(self.ystep)
        if not all(math.isfinite(x) for v in (self.origin,self.xstep,self.ystep) for x in (v.x,v.y,v.z)) or self.normal.Length<=0:
            raise ValueError('No se pudo determinar el plano de corte.')
        self.normal.normalize()
    def point(self,p):
        return self.origin+self.xstep*(p[0]-self.anchor[0])+self.ystep*(p[1]-self.anchor[1])
    def same_view(self,other):
        # Only a gesture compatibility check, not a CAD fitting tolerance.
        pitch=max(self.xstep.Length,self.ystep.Length)
        # Compare screen mapping, ignoring changes in focal plane depth.
        delta=other.point(self.anchor)-self.origin
        delta=delta-self.normal*delta.dot(self.normal)
        return (delta.Length<=pitch*.5 and (self.xstep-other.xstep).Length<=pitch*.0005
                and (self.ystep-other.ystep).Length<=pitch*.0005)

def outline(plane,kind,points,closed=True):
    """Preview on the SAME frozen mapping used by the native cutter."""
    if not points:return []
    if kind=='rectangle' and len(points)==2:
        a,b=points;points=[a,(b[0],a[1]),b,(a[0],b[1])]
    elif kind=='circle' and len(points)==2:
        c=plane.point(points[0]);r=(plane.point(points[1])-c).Length
        u=V(plane.xstep);u.normalize();v=plane.normal.cross(u)
        return [c+r*(u*math.cos(2*math.pi*i/96)+v*math.sin(2*math.pi*i/96)) for i in range(97)]
    result=[plane.point(p) for p in points]
    return result+[result[0]] if closed and len(result)>2 else result

def profile(plane,kind,points):
    if kind not in KINDS:raise ValueError('Contorno de corte no válido.')
    if kind=='circle':
        if len(points)!=2:raise ValueError('Dibuja primero un contorno cerrado.')
        center=plane.point(points[0]);r=(plane.point(points[1])-center).Length
        if not math.isfinite(r) or r<=0:raise ValueError('El contorno de corte no tiene área.')
        face=Part.Face(Part.Wire([Part.makeCircle(r,center,plane.normal)]))
    else:
        if (kind=='rectangle' and len(points)!=2) or (kind=='polygon' and len(points)<3):raise ValueError('Dibuja primero un contorno cerrado.')
        pts=outline(plane,kind,points)
        # Consecutive clicks at exactly the same point are harmless.
        unique=[]
        for p in pts:
            if not unique or (p-unique[-1]).Length>0:unique.append(p)
        if len(unique)>1 and (unique[0]-unique[-1]).Length==0:unique.pop()
        if len(unique)<3:raise ValueError('El contorno de corte no tiene área.')
        face=Part.Face(Part.makePolygon(unique+[unique[0]]))
    if face.isNull() or not face.isValid() or not math.isfinite(face.Area) or face.Area<=0:
        raise ValueError('El contorno debe ser cerrado, sin cruces y con área positiva.')
    return face

def cutter(source,plane,kind,points):
    f=profile(plane,kind,points);bb=source.BoundBox;n=plane.normal
    depths=[(V(x,y,z)-plane.origin).dot(n) for x in (bb.XMin,bb.XMax) for y in (bb.YMin,bb.YMax) for z in (bb.ZMin,bb.ZMax)]
    lo,hi=min(depths),max(depths)
    # Extend beyond the whole bounding box in both directions. No dependence
    # on view clipping planes or an arbitrary maximum length.
    padding=max(.01,bb.DiagonalLength*.05)
    f.translate(n*(lo-padding));tool=f.extrude(n*(hi-lo+2*padding))
    solid_bop(tool)
    return tool

def components(shape):
    """Only material components; tangential contacts have no volume."""
    if shape.isNull():return []
    return list(shape.Solids)

def build(source,plane,kind,points,operation):
    if operation not in OPERATIONS:raise ValueError('Operación de corte no válida.')
    from freeform_tools_cad_input_recovery import prepare_native
    work,notes=prepare_native(source)
    tool=cutter(work,plane,kind,points)
    # Do not impose mass-conservation targets. The native Boolean must
    # actually return valid closed material, including disjoint components.
    inside=components(work.common(tool))
    if not inside:raise ValueError('El contorno no corta material del sólido.')
    outside=[]
    if operation in ('remove','split'):
        outside=components(work.cut(tool))
        if not outside:raise ValueError('El contorno abarca todo el sólido; no queda material exterior.')
    if operation=='split':
        parts=[('outside',s) for s in outside]+[('inside',s) for s in inside]
    elif operation=='remove':parts=[('outside',s) for s in outside]
    else:parts=[('inside',s) for s in inside]
    results=[]
    for role,s in parts:
        warnings=solid_bop(s)
        results.append((role,s,list(dict.fromkeys(notes+warnings))))
    return results
