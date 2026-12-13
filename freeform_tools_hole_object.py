"""FreeCAD adapter for direct through-hole editing."""
import math
import Part
from freeform_tools_solid_object import vec,xyz
from freeform_tools_region_object import CAD as RegionCAD
from freeform_tools_hole_core import inspect,edit,sub,dot,mul

class CAD(RegionCAD):
    def edges(self,s): return list(s.Edges)
    def wires(self,f): return list(f.Wires)
    def outer(self,f): return f.OuterWire
    def area(self,f): return f.Area
    def circle(self,e):
        c=e.Curve
        if type(c).__name__!='Circle' or not e.isClosed() or not math.isclose(e.Length,2*math.pi*c.Radius,rel_tol=1e-7,abs_tol=1e-7): return None
        return xyz(c.Center),float(c.Radius)
    def cylinder(self,f):
        s=f.Surface
        if type(s).__name__!='Cylinder': return None
        return xyz(s.Center),xyz(s.Axis),float(s.Radius)
    def plane_normal(self,f):
        if type(f.Surface).__name__!='Plane': return None
        u,U,v,V=f.ParameterRange; return xyz(f.normalAt((u+U)/2,(v+V)/2))
    def inward(self,f,origin,axis):
        u,U,v,V=f.ParameterRange; u=(u+U)/2; v=(v+V)/2
        p=sub(xyz(f.valueAt(u,v)),origin); radial=sub(p,mul(axis,dot(p,axis)))
        return dot(radial,xyz(f.normalAt(u,v)))<0
    def ring(self,c,a,r): return Part.Wire([Part.makeCircle(r,vec(c),vec(a))])
    def make_cap(self,original,wires):
        s=Part.makeFace(wires,'Part::FaceMakerBullseye')
        if s.isNull() or len(s.Faces)!=1 or not s.isValid(): raise ValueError('Los contornos no forman una única cara plana válida.')
        f=s.Faces[0]
        if len(f.Wires)!=len(wires): raise ValueError('Los contornos se cruzan o se anidan incorrectamente.')
        if dot(self.plane_normal(f),self.plane_normal(original))<0: f.reverse()
        return f
    def contains_disk(self,cap,disk,ring):
        if any(ring.distToShape(w)[0]<=1e-6 for w in cap.Wires): return False
        c=cap.common(disk)
        return not c.isNull() and c.isValid() and math.isclose(c.Area,disk.Area,rel_tol=1e-7,abs_tol=1e-7)
    def make_cylinder(self,c,a,r,h): return Part.makeCylinder(r,h,vec(c),vec(a))
    def contains_cylinder(self,healed,cylinder,expected):
        c=healed.common(cylinder)
        return not c.isNull() and c.isValid() and math.isclose(c.Volume,expected,rel_tol=1e-7,abs_tol=1e-6)
    def inner_side(self,s):
        f=next(f for f in s.Faces if self.cylinder(f) is not None); f.reverse(); return f

