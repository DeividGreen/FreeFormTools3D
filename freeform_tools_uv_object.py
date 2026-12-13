"""FreeCAD exact UV adapter, independent of the vertex editing restrictions."""
import math
import Part
from freeform_tools_prepare import CAD as PrepareCAD
from freeform_tools_region_object import CAD as RegionCAD
from freeform_tools_uv_core import partition
from freeform_tools_uv_boundary import rectangular_boundary

class CAD(PrepareCAD):
    def cylinder_rims(self,shape):
        fs=shape.Faces
        sides=[f for f in fs if type(f.Surface).__name__=='Cylinder']
        caps=[f for f in fs if type(f.Surface).__name__=='Plane']
        if len(fs)!=3 or len(sides)!=1 or len(caps)!=2:return None
        rims=[];radius=float(sides[0].Surface.Radius)
        for f in caps:
            if len(f.Wires)!=1 or len(f.Edges)!=1:return None
            e=f.Edges[0];c=e.Curve
            if type(c).__name__!='Circle' or not e.isClosed():return None
            if not math.isclose(e.Length,2*math.pi*radius,rel_tol=1e-7,abs_tol=1e-7):return None
            if not math.isclose(c.Radius,radius,rel_tol=1e-7,abs_tol=1e-7):return None
            hits=[x for x in shape.Edges if x.isSame(e)]
            if len(hits)!=1:return None
            rims.append(hits[0])
        h=(rims[1].Curve.Center-rims[0].Curve.Center).Length
        if h<=1e-6 or radius<=1e-6:return None
        if not math.isclose(shape.Volume,math.pi*radius**2*h,rel_tol=1e-6,abs_tol=1e-8):return None
        return radius,h,rims
    def round_rims(self,shape,radius,rims):
        return shape.makeFillet(float(radius),list(rims))
    def bounds_uv(self,f):return tuple(f.ParameterRange)
    def area(self,f):return f.Area
    def equivalent(self,a,b):return RegionCAD().equivalent(a,b)
    def full_patch(self,f,cell):
        s=f.Surface; a,b,c,d=cell
        if type(s).__name__=='BSplineSurface' and not s.isUPeriodic() and not s.isVPeriodic():
            s=s.copy();s.segment(a,b,c,d);g=s.toShape()
        else:g=s.toShape(a,b,c,d)
        if g.ShapeType!='Face' or not g.isValid():raise ValueError('No se pudo construir un parche UV válido.')
        if str(g.Orientation)!=str(f.Orientation):g.reverse()
        return g
    def face_edges(self,f):return list(f.Edges)
    def wires(self,f):return [list(w.OrderedEdges) for w in [f.OuterWire]+[w for w in f.Wires if not w.isSame(f.OuterWire)]]
    def edge_uv(self,f,e,t):
        pc,a,b=f.curveOnSurface(e)
        q=[pc.value(float(a+(b-a)*x)) for x in t]
        return [(p.x,p.y) for p in q]
    def edge_samples(self,e,t):
        a,b=e.FirstParameter,e.LastParameter
        q=[e.valueAt(float(a+(b-a)*x)) for x in t]
        return [(p.x,p.y,p.z) for p in q]
    def rectangular(self,f):
        # Avoid filling any nonrectangular trim or hole. For periodic seams and
        # degenerate pole edges, the UV bounds and actual area are sufficient
        # only when every nondegenerate boundary is an iso-parameter line.
        if len(f.Wires)!=1:return False
        a,b,c,d=self.bounds_uv(f)
        try:
            g=self.full_patch(f,(a,b,c,d))
            if not math.isclose(g.Area,f.Area,rel_tol=1e-6,abs_tol=1e-8):
                surf=f.Surface
                return (type(surf).__name__=='BSplineSurface' and not surf.isUPeriodic()
                        and not surf.isVPeriodic() and rectangular_boundary(self,f))
            eps=max(b-a,d-c)*1e-7
            for e in f.Edges:
                pc,lo,hi=f.curveOnSurface(e)
                uv=[pc.value(lo+(hi-lo)*i/16) for i in range(17)]
                if not any(all(abs(getattr(p,k)-v)<=eps for p in uv) for k,v in (('x',a),('x',b),('y',c),('y',d))):return False
            return True
        except Exception:return False
    def patch(self,f,cell,full):
        g=self.full_patch(f,cell)
        if full:return [g]
        # For a trimmed face, intersect the exact support patch with the
        # original face; never fill its holes or extend beyond its boundary.
        h=f.common(g)
        if h.isNull():return []
        if not h.isValid():raise ValueError('La intersección del parche con el contorno no es válida.')
        out=[]
        for q in h.Faces:
            if q.Area<=1e-10:raise ValueError('La retícula genera una cara demasiado pequeña.')
            # Orient by comparison at an actual interior point of the patch.
            u0,u1,v0,v1=q.ParameterRange
            p=q.valueAt((u0+u1)/2,(v0+v1)/2)
            out.append(self.orient(q,f,p))
        return out
    def sew(self,faces):
        faces=list(faces)
        try:s=super().sew(faces)
        except Exception as original:
            from freeform_tools_sewing import inherited_margin,sew_solid
            tol=inherited_margin(faces)
            if tol is None:raise
            import FreeCAD as App
            try:s=sew_solid(App,Part,faces,tol,force_native=True)
            except Exception as exc:raise ValueError(str(original)+' Cosido compatible: '+str(exc)) from exc
        if len(s.Vertexes)>500 or len(s.Edges)>1500:raise ValueError('La subdivisión supera 500 vértices o 1500 aristas.')
        return s

def build_uv(shape,ids,nu,nv):return partition(CAD(),shape,ids,nu,nv)


def build_uv_mode(shape,ids,nu,nv,mode='exact',strength=.5,protect=True,angle=30.,manual=(),extra_refinement=False):
    """Keep exact partition untouched; only opt-in smoothing changes geometry."""
    if mode not in ('exact','smooth'):raise ValueError('Modo de subdivisión desconocido.')
    if mode=='exact' or strength==0:return build_uv(shape,ids,nu,nv)
    from freeform_tools_general_edit_object import CAD as EditCAD,vec
    from freeform_tools_uv_smooth import smooth_model,key,prepare_smooth_model
    import numpy as np
    from freeform_tools_cylinder_smooth import smooth_cylinder
    cad=EditCAD();ids=tuple(ids)
    rounded=smooth_cylinder(cad,shape,ids,nu,nv,strength,protect,manual)
    if rounded is not None:return rounded
    m,info=prepare_smooth_model(cad,shape,ids,nu,nv,orthogonal=not protect and not manual);fixed=set()
    tol=max(1e-6,min(1e-5,m.tol*.01))
    for i in manual:
        if not 0<=i<len(shape.Edges):raise ValueError('Arista protegida no válida.')
        old=shape.Edges[i];hits=[]
        for j,e in enumerate(m.edges):
            q=m.cad.edge_samples(e,np.linspace(0,1,9))
            if max(Part.Vertex(vec(tuple(p))).distToShape(old)[0] for p in q)<=tol:hits.append(key(*m.ends[j]))
        if not hits:raise ValueError('No se pudo identificar la arista protegida Edge%d tras subdividir.'%(i+1))
        fixed.update(hits)
    out,details=smooth_model(m,strength,protect,angle,fixed,tangent_blend=bool(info.get('orthogonal_base')),extra_refinement=extra_refinement)
    info.update(details);info.update(after=len(out.Faces),volume_after=out.Volume,mode='smooth',manual_count=len(manual))
    return out,info
