"""FreeCAD adapter and preview for intact planar faces, including holes."""
import FreeCAD as App
import Part
from freeform_tools_curved_object import checked_shape
from freeform_tools_solid_object import xyz, vec
from freeform_tools_region_object import CAD as RegionCAD
from freeform_tools_analytic_extrude_core import extend

class CAD(RegionCAD):
    def is_plane(self,f): return type(f.Surface).__name__=='Plane'
    def points(self,f): return [xyz(v.Point) for v in f.Vertexes]
    def cap_data(self,f):
        if not self.is_plane(f) or not f.Wires or any(not w.isClosed() for w in f.Wires) or not f.isValid():
            raise ValueError('Selecciona una cara plana válida con contornos cerrados.')
        # normalAt is evaluated on the oriented face; overlap and shell
        # validation provide independent guards against a wrong direction.
        u0,u1,v0,v1=f.ParameterRange
        n=f.normalAt((u0+u1)/2,(v0+v1)/2)
        n.normalize()
        return xyz(f.CenterOfMass),xyz(n),f.Area
    def local_sweep(self,source,index,n,distance):
        from freeform_tools_extrusion_geometry import sweep
        return sweep(source,index,n,distance,prefer_shell=True)
    def prism(self,f,d): return self.single(f.extrude(vec(d)))
    def confirm_union(self,s,e,result):
        ref=self.single(s.fuse(e))
        from freeform_tools_organic_policy import solid_bop
        solid_bop(ref)
        self.equivalent(ref,result)
    def no_overlap(self,s,e):
        c=s.common(e)
        if c.isNull() or not c.isValid(): raise ValueError('No se pudo validar la intersección con el sólido original.')
        if c.Solids: raise ValueError('La extensión se solapa con el sólido original.')


def extrude_analytic(s,name,distance):
    from freeform_tools_diagnostics import with_source_diagnostic
    return with_source_diagnostic(s,lambda: extend(CAD(),s.copy(),int(name[4:])-1,distance))


def preview_data(s,name):
    f=s.getElement(name); origin,n,area=CAD().cap_data(f)
    # Keep wire boundaries distinct; closed circles have only one topological vertex.
    paths=[]
    for w in f.Wires:
        for e in w.Edges:
            count=2 if type(e.Curve).__name__=='Line' else 65
            paths.append([xyz(e.valueAt(e.FirstParameter+(e.LastParameter-e.FirstParameter)*i/(count-1))) for i in range(count)])
    return f,n,area,paths
