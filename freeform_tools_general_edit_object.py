"""Native FreeCAD adapter for conforming UV editing."""
import numpy as np
import Part
from freeform_tools_solid_object import vec,xyz
from freeform_tools_uv_object import CAD as UVCAD
from freeform_tools_general_edit_core import Model
from freeform_tools_conform import conform,open_periodic_cylinders

class CAD(UVCAD):
    def degenerate_node(self,e):
        # A true pole edge has one vertex and zero length. Never classify a
        # closed circle or short ordinary edge as a collapsed UV boundary.
        try:
            if len(e.Vertexes)==1 and float(e.Length)<=1e-10:
                predicate=getattr(e,'isDegenerated',None)
                if predicate is None or (predicate() if callable(predicate) else bool(predicate)):
                    return xyz(e.Vertexes[0].Point)
        except Exception:pass
        return None
    def nodes(self,s):return [xyz(v.Point) for v in s.Vertexes]
    def edges(self,s):return list(s.Edges)
    def face_edges(self,f):return list(f.Edges)
    def same(self,a,b):return a.isSame(b)
    def straight(self,e):
        from freeform_tools_curved_object import straight
        return straight(e)
    def planar(self,f):return type(f.Surface).__name__=='Plane'
    def geometric_planar(self,f):
        from freeform_tools_geometry_kind import surface_planar
        return surface_planar(f)
    def reversed(self,e):return str(e.Orientation)=='Reversed'
    def wires(self,f):return [list(w.OrderedEdges) for w in [f.OuterWire]+[w for w in f.Wires if not w.isSame(f.OuterWire)]]
    def edge_samples(self,e,t):
        pole=self.degenerate_node(e)
        if pole is not None:return np.repeat(np.asarray(pole,float)[None,:],len(t),axis=0)
        a,b=e.FirstParameter,e.LastParameter
        return np.array([xyz(e.valueAt(float(a+(b-a)*x))) for x in t])
    def point(self,f,u,v):return xyz(f.valueAt(float(u),float(v)))
    def normal(self,f,u,v):
        try:return xyz(f.normalAt(float(u),float(v)))
        except Exception as exc:raise ValueError('Normal CAD no definida en U=%.9g, V=%.9g (%s): %s'%(u,v,type(f.Surface).__name__,exc)) from exc
    def edge_uv(self,f,e,t):
        pc,a,b=f.curveOnSurface(e)
        q=[pc.value(float(a+(b-a)*x)) for x in t]
        return [(p.x,p.y) for p in q]
    def direct_margin(self,s):
        # Never enlarge the margin just to make a direct deformation work.
        t=float(s.getTolerance(1))
        return max(1e-7,min(2e-6,t)) if t<=4e-6 else t
    def direct_rectangular(self,f):
        from freeform_tools_uv_boundary import rectangular_boundary
        return rectangular_boundary(self,f)
    def direct_data(self,f,bounds):
        s=f.Surface; a,b,c,d=bounds
        if type(s).__name__=='Plane':
            p=np.array([[self.point(f,u,v) for v in (c,d)] for u in (a,b)])
            return ([a,b],[2,2],1),([c,d],[2,2],1),p,None
        if type(s).__name__!='BSplineSurface' or s.isUPeriodic() or s.isVPeriodic():return None
        s=s.copy();s.segment(*bounds)
        u=(s.getUKnots(),s.getUMultiplicities(),s.UDegree);v=(s.getVKnots(),s.getVMultiplicities(),s.VDegree)
        p=np.asarray([[xyz(q) for q in row] for row in s.getPoles()],float)
        w=np.asarray(s.getWeights(),float) if s.isURational() or s.isVRational() else None
        return u,v,p,w
    def direct_patch(self,f,p,ku,mu,kv,mv,du,dv,w,trim):
        s=Part.BSplineSurface();args=([[vec(tuple(map(float,x))) for x in row] for row in p],list(map(int,mu)),list(map(int,mv)),list(map(float,ku)),list(map(float,kv)),False,False,int(du),int(dv))
        s.buildFromPolesMultsKnots(*args) if w is None else s.buildFromPolesMultsKnots(*args,w.tolist())
        if trim:
            edges=[]
            ff=f.copy()
            if str(ff.Orientation)=='Reversed':ff.reverse()
            for e in ff.OuterWire.OrderedEdges:
                pc,a,b=ff.curveOnSurface(e);q=pc.toShape(s,a,b)
                if str(e.Orientation)=='Reversed':q.reverse()
                edges.append(q)
            wire=Part.Wire(edges)
            if not wire.isClosed() or not wire.isValid():raise ValueError('Contorno FFD directo abierto o inválido.')
            q=Part.Face(s,wire)
        else:q=s.toShape()
        if str(q.Orientation)!=str(f.Orientation):q.reverse()
        if q.ShapeType!='Face' or not q.isValid() or len(q.Wires)!=1 or len(q.Edges)!=len(f.Edges):raise ValueError('La FFD directa no conserva el contorno CAD.')
        return q
    def direct_plane(self,f):
        # Construct only if the deformed wire really defines a plane. The
        # source surface and its edge geometry have already been checked.
        try:
            q=Part.Face(f.OuterWire)
            if not self.planar(q) or not q.isValid() or len(q.Edges)!=len(f.Edges):return None
            a,b,c,d=f.ParameterRange;x,y,z,t=q.ParameterRange
            if f.normalAt((a+b)/2,(c+d)/2).dot(q.normalAt((x+y)/2,(z+t)/2))<0:q.reverse()
            return q
        except Exception:return None
    def direct_sew(self,faces,margin):
        from freeform_tools_sewing import sew_solid
        import FreeCAD as App
        return sew_solid(App,Part,faces,margin)
    def make_line(self,a,b):return Part.makeLine(vec(tuple(a)),vec(tuple(b)))
    def make_edge(self,p,k,m):
        c=Part.BSplineCurve();c.buildFromPolesMultsKnots([vec(tuple(x)) for x in p],m,k,False,3);return c.toShape()
    def make_patch(self,f,p,k,m,kv=None,mv=None):
        s=Part.BSplineSurface();s.buildFromPolesMultsKnots([[vec(tuple(x)) for x in row] for row in p],m,m if mv is None else mv,k,k if kv is None else kv,False,False,3,3)
        q=s.toShape()
        if str(q.Orientation)!=str(f.Orientation):q.reverse()
        return q
    def make_planar(self,f,rings):
        wires=[]
        for ring in rings:
            es=[]
            for e,rev in ring:
                c=e.copy()
                if rev:c.reverse()
                es.append(c)
            w=Part.Wire(es)
            if not w.isClosed() or not w.isValid():raise ValueError('Contorno plano reconstruido no válido.')
            wires.append(w)
        q=Part.Face(wires[0]) if len(wires)==1 else Part.makeFace(wires,'Part::FaceMakerBullseye')
        if q.ShapeType!='Face' or len(q.Wires)!=len(wires) or not q.isValid():raise ValueError('No se pudo reconstruir la tapa plana.')
        # Sew fixes shell orientation; preserve the normal where meaningful.
        try:
            a,b,c,d=f.ParameterRange; x,y,z,t=q.ParameterRange
            if f.normalAt((a+b)/2,(c+d)/2).dot(q.normalAt((x+y)/2,(z+t)/2))<0:q.reverse()
        except Exception:pass
        return q

class PlanarCAD(CAD):
    def planar(self,f):
        from freeform_tools_geometry_kind import surface_planar
        return surface_planar(f)

class OpenCAD(PlanarCAD):
    """The same shared-edge fitter, but preserve an open face/shell."""
    allow_open=True
    organic_policy=False
    def basic(self,s):
        from freeform_tools_geometry_kind import is_open_surface
        if not is_open_surface(s) or s.isNull() or not s.isValid() or s.Area<=1e-10:
            raise ValueError('Se requiere una cara o envolvente abierta CAD válida.')
        if s.ShapeType=='Shell' and s.isClosed():raise ValueError('La envolvente debe ser abierta.')
    def sew(self,faces):
        faces=list(faces)
        if len(faces)==1:return faces[0]
        c=Part.makeCompound(faces);c.sewShape(1e-7)
        if len(c.Shells)!=1 or len(c.Shells[0].Faces)!=len(faces):raise ValueError('No se pudo coser una única superficie abierta.')
        return c.Shells[0]

def model(s):
    from freeform_tools_geometry_kind import planar_polygonal,is_open_surface
    if is_open_surface(s):
        # Do not call solid-specific conform/volume machinery for open objects.
        return Model(OpenCAD(),s)
    if planar_polygonal(s):
        # Preserve the original topology, including concave and segmented planar faces.
        return Model(PlanarCAD(),s)
    cad=CAD()
    from freeform_tools_cad_input_recovery import prepare_native
    original=s
    s,notes=prepare_native(s,preserve_other_routes=True)
    try:m=Model(cad,conform(cad,open_periodic_cylinders(cad,s)))
    except ValueError as exc:
        from freeform_tools_organic_surface import OrganicModel,open_seams
        try:prepared=open_seams(cad,s)
        except Exception:prepared=s
        m=OrganicModel(cad,prepared);m.preparation_reason=str(exc)
    m.input_preparation_notes=notes if s is not original else []
    return m


def promote_closed_shell(shell):
    """Normalize an actually closed shell, not an open surface or a mesh.
    Preserve the original enumeration so a clicked VertexN keeps its identity.
    """
    if shell.ShapeType!='Shell' or not shell.isClosed() or shell.isNull() or not shell.isValid():
        raise ValueError('Se requiere una única envolvente cerrada y válida.')
    solid=Part.makeSolid(shell)
    if solid.Volume<0:solid.reverse()
    CAD().basic(solid)
    for attr in ('Faces','Edges','Vertexes'):
        a,b=getattr(shell,attr),getattr(solid,attr)
        if len(a)!=len(b) or any(not x.isSame(y) for x,y in zip(a,b)):
            raise ValueError('La conversión de envolvente altera la numeración de subelementos.')
    from freeform_tools_organic_policy import solid_bop
    solid_bop(solid)
    return solid


def editable_shape(o):
    from freeform_tools_geometry_kind import open_component
    from freeform_tools_profile_object import root_coordinates
    from freeform_tools_curved_object import checked_shape
    surface=open_component(o.Shape)
    if surface is not None:
        root_coordinates(o)
        if surface.ShapeType=='Shell' and surface.isClosed():return promote_closed_shell(surface)
        OpenCAD().basic(surface);return surface
    return checked_shape(o,organic=True)

def selection_on_refinement(source,model,names):
    """Map the original selection to all nodes of its exact refinement."""
    from freeform_tools_solid_selection import selection_nodes
    from freeform_tools_solid_object import match
    if getattr(model,'organic',False):
        from freeform_tools_general_edit_core import nearest
        match=lambda points,p:nearest(np.asarray(points),np.asarray(p),max(1e-6,min(.01,model.tol*.1)))
    # The exact refinement introduces vertices on previously closed circles
    # and cylindrical walls. Resolve these selections by geometric membership.
    def lies(p,item):
        if getattr(model,'organic',False) and item.ShapeType=='Face':
            from freeform_tools_organic_surface import on_face
            return on_face(item,vec(tuple(p)),.0001)<=.0001
        return Part.Vertex(vec(tuple(p))).distToShape(item)[0]<=(.0001 if getattr(model,'organic',False) else 1e-7)
    ordinary=[];periodic=[]
    for name in names:
        item=source.getElement(name)
        if source is not model.source and ((item.ShapeType=='Edge' and len(item.Vertexes)==1) or (item.ShapeType=='Face' and len(item.Vertexes)<3)):
            if not name.startswith(item.ShapeType):raise ValueError('Selección no válida.')
            periodic.append((item.ShapeType,name,()))
        else:ordinary.append(name)
    ids,entities=selection_nodes(source,ordinary,[tuple(p) for p in model.points],match,xyz) if ordinary else ((),())
    entities=tuple(entities)+tuple(periodic)
    selected=set(ids);edges=set()
    if source is not model.source:
        # A rectangular vertex selection of a whole original edge must also
        # move the intermediate nodes introduced by exact refinement. Otherwise
        # hidden stationary nodes can pin the selected ring between its ends.
        original_selected=set(ids)
        for item in source.Edges:
            vertices=list(item.Vertexes)
            if len(vertices)!=2:continue
            ends={match(model.points,xyz(v.Point)) for v in vertices}
            if len(ends)!=2 or not ends.issubset(original_selected):continue
            for i,p in enumerate(model.points):
                if lies(p,item):selected.add(i)
    for kind,name,_ in entities:
        item=source.getElement(name)
        if kind=='Vertex':continue
        boundaries=[item] if kind=='Edge' else item.Edges
        if source is not model.source:
            for i,p in enumerate(model.points):
                if lies(p,item):selected.add(i)
            # Include only edges lying on the original boundary, not chords.
            for i,e in enumerate(model.edges):
                a,b=e.FirstParameter,e.LastParameter
                if any(all(Part.Vertex(e.valueAt(a+(b-a)*t)).distToShape(old)[0]<=1e-7 for t in (0.,.25,.5,.75,1.)) for old in boundaries):edges.add(i)
        else:
            edges.update(i for i,e in enumerate(model.edges) if any(e.isSame(old) for old in boundaries))
    if not selected:raise ValueError('No se encontraron nodos de la selección.')
    return tuple(sorted(selected)),edges


class TwistCAD(PlanarCAD):
    def planar_polygonal(self,s):
        from freeform_tools_geometry_kind import planar_polygonal
        return planar_polygonal(s)
    def refine(self,s):return s.copy().removeSplitter()
    def same_planar_region(self,f,g):
        import math
        if not math.isclose(f.Area,g.Area,rel_tol=1e-8,abs_tol=1e-7):return False
        try:return math.isclose(f.common(g).Area,f.Area,rel_tol=1e-8,abs_tol=1e-7)
        except Exception:return False
    def cylinder(self,f):return type(f.Surface).__name__=='Cylinder'
    def make_cylinder(self,c,a,r,h):return Part.makeCylinder(float(r),float(h),vec(tuple(c)),vec(tuple(a)))
    def circle_loft(self,centers,axis,r,refs):
        # Explicit X axis fixes each circle's seam phase under torsion.
        import math
        wires=[]
        for c,x in zip(centers,refs):
            pos=vec(tuple(c));a=vec(tuple(axis));edge=Part.makeCircle(float(r),pos,a)
            start=np.array(xyz(edge.valueAt(edge.FirstParameter)))-c
            theta=math.degrees(math.atan2(float(axis@np.cross(start,x)),float(start@x)))
            edge.rotate(pos,a,theta);wires.append(Part.Wire([edge]))
        return Part.makeLoft(wires,True,False,False,3)
    def sample_distance(self,s,points):
        shell=Part.makeCompound(s.Faces)
        return max(Part.Vertex(vec(tuple(p))).distToShape(shell)[0] for p in points)
    def fuse_parts(self,parts):
        s=parts[0]
        for p in parts[1:]:s=s.fuse(p)
        return s.removeSplitter()
