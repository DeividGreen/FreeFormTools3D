"""FreeCAD exact UV adapter, independent of the vertex editing restrictions."""
import math
import Part
from freeform_tools_prepare import CAD as PrepareCAD
from freeform_tools_region_object import CAD as RegionCAD
from freeform_tools_uv_core import partition
from freeform_tools_uv_boundary import rectangular_boundary

class CAD(PrepareCAD):
    organic_policy=True
    def organic_bop(self,shape):
        from freeform_tools_organic_policy import bop
        return bop(shape)
    def verify_partition(self,f,parts):
        from freeform_tools_organic_surface import verify_support_partition
        return verify_support_partition(f,parts,.01)
    def verify_split(self,source,result,force=False):
        from freeform_tools_organic_policy import boundary_euler as euler
        if euler(source)!=euler(result):raise ValueError('Ha cambiado la topología global de la subdivisión.')
        # All output regions are copied from or intersected with the source
        # exact support. Additional solid sampling is needed only if sewing
        # moved boundaries or kernel mass/bounds disagree appreciably.
        need=force or getattr(self,'sew_info',{}).get('sew_margin',0)>.001
        if not math.isclose(source.Volume,result.Volume,rel_tol=.002,abs_tol=1e-7):need=True
        try:self.check_bounds(source,result)
        except ValueError:need=True
        if not need:return 0.
        from freeform_tools_organic_surface import verify_exact_shell
        return verify_exact_shell(source,result,.05)
    def split_native(self,source,face_parts):
        from freeform_tools_organic_policy import validate_basic,bop
        cuts=[]
        for f,parts in face_parts:
            local=[]
            for patch in parts:
                for e in patch.Edges:
                    if e.Length<=1e-8:continue
                    p=e.valueAt((e.FirstParameter+e.LastParameter)/2)
                    if min(Part.Vertex(p).distToShape(x)[0] for x in f.Edges)<=1e-5:continue
                    if any(abs(x.Length-e.Length)<=1e-5 and Part.Vertex(p).distToShape(x)[0]<=1e-5 for x in local):continue
                    local.append(e)
            cuts.extend((e,f) for e in local)
        if not cuts:raise ValueError('No se localizaron cortes interiores nativos.')
        left,right=Part.makeSplitShape(source,cuts)
        fs=[]
        for item in list(left)+list(right):
            for f in item.Faces:
                if not any(f.isSame(x) for x in fs):fs.append(f)
        shell=Part.makeShell(fs)
        if not shell.isClosed() or not shell.isValid():raise ValueError('El corte nativo no cierra la envolvente.')
        s=Part.makeSolid(shell)
        if s.Volume<0:s.reverse()
        validate_basic(s);issues=bop(s)
        return s,dict(sew_method='native split',sew_margin=0.,topological_tolerance=float(s.getTolerance(1)),warnings=issues)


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
        from freeform_tools_sewing import sew_adaptive
        from freeform_tools_organic_policy import MAX_VERTICES,MAX_EDGES
        import FreeCAD as App
        s,self.sew_info=sew_adaptive(App,Part,faces,exact_support=True)
        if len(s.Vertexes)>MAX_VERTICES or len(s.Edges)>MAX_EDGES:
            raise ValueError('Presupuesto de topología de subdivisión superado.')
        return s

def build_uv(shape,ids,nu,nv):return partition(CAD(),shape,ids,nu,nv)


def build_uv_mode(shape,ids,nu,nv,mode='exact',strength=.5,protect=True,angle=30.,manual=(),extra_refinement=False):
    if mode not in ('exact','smooth'):raise ValueError('Modo de subdivisión desconocido.')
    if not math.isfinite(strength) or not 0<=strength<=1 or not math.isfinite(angle) or not 1<=angle<=90:
        raise ValueError('Parámetros de suavizado no válidos.')
    ids=tuple(ids)
    if any(not isinstance(i,int) or not 0<=i<len(shape.Edges) for i in manual):raise ValueError('Arista protegida no válida.')
    try:return _build_uv_mode(shape,ids,nu,nv,mode,strength,protect,angle,manual,extra_refinement)
    except ValueError as exc:
        if mode!='smooth' or strength==0:raise
        from freeform_tools_organic_surface import smooth_trimmed
        from freeform_tools_general_edit_object import CAD
        result,info=smooth_trimmed(CAD(),shape,ids,nu,nv,strength,protect,angle,manual)
        info.setdefault('warnings',[]).append('Se utilizó la alternativa con contornos CAD.')
        return result,info

def _build_uv_mode(shape,ids,nu,nv,mode='exact',strength=.5,protect=True,angle=30.,manual=(),extra_refinement=False):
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
