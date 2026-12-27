"""Trim-preserving adaptive curved inset.

Only the new contour is approximated; all new faces lie on the source
support. Uses the same advisory BOP policy as the other CAD solid tools.
"""
import math
import numpy as np
import FreeCAD as App
import Part
from freeform_tools_inset_distance import MetricField,inside_polygon
from freeform_tools_organic_policy import solid_bop,fit_target


def xy(p):return (float(p.x),float(p.y))
def xyz(p):return (float(p.x),float(p.y),float(p.z))


def signed_area(p):
    return float(np.sum(p[:,0]*np.roll(p[:,1],-1)-p[:,1]*np.roll(p[:,0],-1))*.5)


def uv_domain(face):
    """Read the real trim from its pcurves; no planar projection."""
    a,b,c,d=map(float,face.ParameterRange)
    if not all(map(math.isfinite,(a,b,c,d))) or b<=a or d<=c:raise ValueError('Dominio UV no válido.')
    origin=np.array([a,c]);span=np.array([b-a,d-c])
    def normalise(p):return (np.asarray(xy(p))-origin)/span
    def point(u,v):return xyz(face.valueAt(float(a+(b-a)*u),float(c+(d-c)*v)))
    # An artificial seam is not a physical boundary. Defer full-period
    # surfaces rather than inserting a false margin there. A collapsed
    # pole, in contrast, is part of the closed UV boundary.
    s=face.Surface
    for axis,extent in [('U',b-a),('V',d-c)]:
        try:
            periodic=getattr(s,'is'+axis+'Periodic')
            if periodic() if callable(periodic) else periodic:
                period=getattr(s,axis+'Period')
                if extent<(period() if callable(period) else period)*(1-1e-8):continue
                raise ValueError('Inset adaptativo: abre primero la costura periódica con una subdivisión.')
        except AttributeError:pass
    wires=[face.OuterWire]+[w for w in face.Wires if not w.isSame(face.OuterWire)]
    loops=[]
    for w in wires:
        edges=w.OrderedEdges
        if not w.isClosed() or any(e.isSame(t) for i,e in enumerate(edges) for t in edges[:i]):
            raise ValueError('Inset adaptativo: se necesita un contorno UV cerrado sin una costura duplicada.')
        pieces=[]
        for e in edges:
            # Even a geometrically collapsed edge can span an entire UV
            # side. Its native pcurve closes the chart at the pole. Only
            # omit an edge that contributes neither spatial nor UV span.
            try:pc,lo,hi=face.curveOnSurface(e)
            except Exception:
                # A missing zero-length pcurve is harmless only if the
                # remaining real pcurves already close the loop below.
                if e.Length<=1e-10:continue
                raise
            # Sample on the original pcurve (including non-linear trims).
            count=max(17,min(129,int(128*e.Length/max(w.Length,1e-12))+1))
            p=np.array([normalise(pc.value(float(t))) for t in np.linspace(lo,hi,count)])
            if e.Length<=1e-10 and np.isfinite(p).all() and np.max(np.linalg.norm(p-p[0],axis=1))<=1e-12:
                continue
            if str(e.Orientation)=='Reversed':p=p[::-1]
            pieces.append(p)
        if not pieces:raise ValueError('No se pudo leer el contorno UV.')
        # OrderedEdges usually supplies oriented edges. Allow a reversal
        # of samples if kernel orientation is inconsistent, never bridge
        # a missing segment across the face.
        def chain(first):
            seq=[first];gap=0.
            for p in pieces[1:]:
                if np.linalg.norm(seq[-1][-1]-p[-1])<np.linalg.norm(seq[-1][-1]-p[0]):p=p[::-1]
                gap=max(gap,float(np.linalg.norm(seq[-1][-1]-p[0])))
                seq.append(p)
            gap=max(gap,float(np.linalg.norm(seq[-1][-1]-seq[0][0])))
            return gap,np.concatenate([p[:-1] for p in seq])
        gap,poly=min((chain(pieces[0]),chain(pieces[0][::-1])),key=lambda r:r[0])
        if gap>.003 or not np.isfinite(poly).all() or abs(signed_area(poly))<1e-12:
            raise ValueError('No se pudo cerrar el contorno paramétrico de la cara.')
        if np.any(poly<-.003) or np.any(poly>1.003):raise ValueError('El contorno cruza una costura del soporte.')
        loops.append(np.clip(poly,0,1))
    # Common rectangular case: an exact rectangle, not a polyline mask.
    p=loops[0]
    rect=len(loops)==1 and abs(abs(signed_area(p))-1)<1e-5 and np.all(np.min(np.minimum(p,1-p),axis=1)<1e-5)
    if rect:
        # A true pole can collapse adjacent corners without compromising
        # the parameter rectangle. Verify the whole side, not just its
        # endpoints, so a folded or closed non-polar side is not mistaken
        # for a collapsed one. The field uses physical distances in 3D;
        # all samples of this collapsed boundary represent one point.
        uv=np.array(((0.,0.),(1.,0.),(1.,1.),(0.,1.)))
        corners=np.array([point(*q) for q in uv])
        # Model-scale numerical allowance for recognizing a singular
        # side, not a demanded deformation or fitting accuracy.
        pole_tol=max(1e-7,1e-7*face.BoundBox.DiagonalLength)
        for i in range(4):
            for j in range(i):
                if np.linalg.norm(corners[i]-corners[j])>=1e-8:continue
                if (i-j)%4 not in (1,3):
                    raise ValueError('Inset adaptativo: el dominio presenta esquinas coincidentes no adyacentes.')
                side=np.array([point(*((1-t)*uv[i]+t*uv[j])) for t in np.linspace(0,1,17)])
                if np.max(np.linalg.norm(side-side[0],axis=1))>pole_tol:
                    raise ValueError('Inset adaptativo: abre primero la costura del soporte con una subdivisión.')
    return point,None if rect else loops,origin,span


def simplify_path(path,scale,tol):
    """Closed RDP in physically scaled UV coordinates; preserve corners."""
    p=np.asarray(path,float);q=p*scale
    keep=np.linalg.norm(q-np.roll(q,1,axis=0),axis=1)>1e-10
    p=p[keep];q=q[keep]
    if len(p)<3:raise ValueError('El contorno interior degenera.')
    def simplify(q):
        if len(q)<=2:return [0,len(q)-1]
        a,b=q[0],q[-1];delta=b-a
        t=np.clip((q-a)@delta/max(float(delta@delta),1e-24),0,1)
        ds=np.linalg.norm(q-a-t[:,None]*delta,axis=1)
        i=int(np.argmax(ds))
        if ds[i]<=tol or i==0 or i==len(q)-1:return [0,len(q)-1]
        return simplify(q[:i+1])[:-1]+[i+j for j in simplify(q[i:])]
    k=int(np.argmax(np.linalg.norm(q-q[0],axis=1)))
    i=simplify(q[:k+1]);v=np.vstack((q[k:],q[:1]))
    j=[k+x for x in simplify(v)[:-1]]
    out=p[(i[:-1]+j)]
    return out if len(out)>=3 else p


def wire_for_path(surf,path,origin,span,field,style):
    # A bounded cubic Hermite/Bezier fit avoids the large overshoots that
    # unrestricted global interpolation can create between uneven points.
    # Split at corners; each smooth run is one B-spline on the support.
    p=simplify_path(path,field.spans,field.step*(.13 if style=='smooth' else .08))
    if signed_area(p)<0:p=p[::-1]
    def vec2(a):return App.Base.Vector2d(*map(float,origin+span*a))
    def line(a,b):return Part.Geom2d.Line2dSegment(vec2(a),vec2(b)).toShape(surf)
    q=p*field.spans
    prev=q-np.roll(q,1,axis=0);nxt=np.roll(q,-1,axis=0)-q
    lp=np.linalg.norm(prev,axis=1);ln=np.linalg.norm(nxt,axis=1)
    dots=np.sum(prev*nxt,axis=1)/np.maximum(lp*ln,1e-20)
    corners=list(np.flatnonzero(dots<.72))
    tangents=prev/np.maximum(lp[:,None],1e-20)+nxt/np.maximum(ln[:,None],1e-20)
    tangents/=np.maximum(np.linalg.norm(tangents,axis=1)[:,None],1e-20)
    def run(indices,closed=False):
        if len(indices)==2:return line(p[indices[0]],p[indices[1]])
        poles=[p[indices[0]]];knots=[0.]
        for k,(i,j) in enumerate(zip(indices,indices[1:])):
            u=q[j]-q[i];length=float(np.linalg.norm(u));direction=u/max(length,1e-20)
            t0=direction if (k==0 and not closed) else tangents[i]
            t1=direction if (k==len(indices)-2 and not closed) else tangents[j]
            # Limit lateral bulge by adjacent spacing; straight spans
            # remain straight, short spans cannot pull a long curve away.
            f0=min(lp[i],ln[i])/max(lp[i],ln[i],1e-20)
            f1=min(lp[j],ln[j])/max(lp[j],ln[j],1e-20)
            h0=length*f0*.25;h1=length*f1*.25
            h0=length*.25 if k==0 and not closed else h0
            h1=length*.25 if k==len(indices)-2 and not closed else h1
            if float(t0@direction)<0:t0=direction
            if float(t1@direction)<0:t1=direction
            poles.extend(((q[i]+h0*t0)/field.spans,(q[j]-h1*t1)/field.spans,p[j]))
            knots.append(knots[-1]+length)
        c=Part.Geom2d.BSplineCurve2d()
        c.buildFromPolesMultsKnots([vec2(x) for x in poles],[4]+[3]*(len(knots)-2)+[4],knots,False,3)
        # Tangents are C1 with respect to the chord-length knot spacing.
        # Prefer C1 knot representation, without rejecting any failed removal.
        for k in range(c.NbKnots-1,1,-1):
            try:c.removeKnot(k,2,float(max(span)*1e-5))
            except Exception:pass
        return c.toShape(surf)
    if style=='polygon':
        edges=[line(a,b) for a,b in zip(p,np.roll(p,-1,axis=0))]
    elif not corners:
        edges=[run(list(range(len(p)))+[0],True)]
    else:
        edges=[run(list(np.arange(a,b+1)%len(p))) for a,b in zip(corners,corners[1:]+[corners[0]+len(p)])]
    wire=Part.Wire(edges)
    if not wire.isClosed() or not wire.isValid():raise ValueError('No se pudo cerrar el nuevo contorno sobre el soporte.')
    return wire


class AdaptiveInset:
    def __init__(self,face,resolution=129,accelerate=True):
        self.face=face.copy();point,loops,self.origin,self.span=uv_domain(self.face)
        self.field=MetricField(point,loops,resolution,accelerate)
        self.resolution=resolution;self.accelerate=accelerate
        self.last=None
    def contour(self,margin):
        # Refinement is a computational choice, not a geometric acceptance
        # threshold. Very small requested widths can need more samples.
        if margin<3*self.field.step and self.resolution<161:
            point,loops,_,_=uv_domain(self.face)
            self.field=MetricField(point,loops,161,self.accelerate);self.resolution=161;self.last=None
        return self.field.contours(margin)
    def _wires(self,face,margin,style):
        paths=self.contour(margin)
        surf=face.Surface
        wires=[wire_for_path(surf,p,self.origin,self.span,self.field,style) for p in paths]
        # Measure the actual fitted curves in the estimated distance field.
        # The value is descriptive, not a pass/fail precision gate.
        vals=[]
        for wire in wires:
            for e in wire.Edges:
                for p in e.discretize(Number=max(13,min(193,2*int(e.Length/max(self.field.step,1e-12))+1))):
                    uv=np.array(surf.parameter(p))
                    uv=(uv-self.origin)/self.span
                    if np.any(uv<-.00001) or np.any(uv>1.00001):raise ValueError('El contorno ajustado sale del soporte.')
                    if not face.isPartOfDomain(float(uv[0]*self.span[0]+self.origin[0]),float(uv[1]*self.span[1]+self.origin[1])):
                        raise ValueError('El contorno ajustado sale de la cara.')
                    vals.append(float(self.field.evaluate(uv)))
        if not vals:raise ValueError('No se pudo medir el contorno adaptativo.')
        info=dict(style=style,regions=len(paths),minimum=min(vals),maximum=max(vals),mean=float(np.mean(vals)),step=self.field.step)
        return surf,paths,wires,info
    def preview(self,margin):
        if self.last is not None and self.last[0]==margin:return self.last[1:]
        failures=[]
        for style in ('smooth','polygon'):
            try:
                surf,paths,wires,info=self._wires(self.face.copy(),margin,style)
                # If smoothing severely distorts the numerical contour,
                # prefer the polygonal pcurve without rejecting the margin.
                if style=='smooth' and max(abs(info['minimum']-margin),abs(info['maximum']-margin))>max(self.field.step*1.5,margin*.3):
                    continue
                target=Part.Compound(wires)
                self.last=(margin,target,info);return target,info
            except Exception as exc:failures.append(str(exc))
        raise ValueError('No se pudo generar el contorno adaptativo: '+'; '.join(failures))


def make_regions(face,surf,paths,wires):
    """Nested UV loops: support separate interior islands and hole rings."""
    areas=[abs(signed_area(x)) for x in paths]
    parents=[]
    for i,p in enumerate(paths):
        hits=[j for j,q in enumerate(paths) if j!=i and areas[j]>areas[i] and bool(inside_polygon(p[0,0],p[0,1],q))]
        parents.append(min(hits,key=lambda j:areas[j]) if hits else None)
    def depth(i):
        d=0
        while parents[i] is not None:i=parents[i];d+=1
        return d
    bases=[Part.Face(surf,w) for w in wires]
    if any(not q.isValid() or q.Area<=0 for q in bases):raise ValueError('El recorte interior no forma una cara válida.')
    caps=[]
    for i,base in enumerate(bases):
        if depth(i)%2:continue
        cap=base
        for j,parent in enumerate(parents):
            if parent==i:cap=cap.cut(bases[j])
        if not cap.isValid() or len(cap.Faces)!=1:raise ValueError('No se pudieron recortar los agujeros interiores.')
        c=cap.Faces[0]
        u0,u1,v0,v1=c.ParameterRange
        if c.normalAt((u0+u1)/2,(v0+v1)/2).dot(face.normalAt((u0+u1)/2,(v0+v1)/2))<0:c.reverse()
        caps.append(c)
    if not caps:raise ValueError('No se obtuvo una cara interior.')
    rim=face
    for cap in caps:
        hit=face.common(cap)
        # Exact-support boolean containment. Allow modest native integration
        # differences; verify coverage independently for uncertain results.
        if hit.isNull() or not hit.Faces or not hit.isValid():raise ValueError('El recorte no queda dentro de la cara.')
        if not math.isclose(hit.Area,cap.Area,rel_tol=.005,abs_tol=1e-6):
            # One-sided testing of actual cap samples, not volume equality.
            from freeform_tools_reconstruct_auto import samples
            from freeform_tools_organic_surface import on_face
            tol=fit_target(face.BoundBox.DiagonalLength)
            if any(on_face(face,p,tol)>tol for p in samples(cap,True)):
                raise ValueError('El contorno interior invade una zona fuera de la cara.')
        rim=rim.cut(cap)
    if rim.isNull() or not rim.isValid() or not rim.Faces:raise ValueError('No se pudo construir el marco curvo.')
    parts=list(rim.Faces)+caps
    if not math.isclose(sum(p.Area for p in parts),face.Area,rel_tol=.002,abs_tol=1e-6):
        from freeform_tools_organic_surface import verify_support_partition
        verify_support_partition(face,parts,fit_target(face.BoundBox.DiagonalLength))
    return parts,len(caps)


def build(source,index,margin,prepared=None):
    """Exact-support BRep partition. Original and other tools are unchanged."""
    if not 0<=index<len(source.Faces):raise ValueError('Cara no encontrada.')
    if prepared is None:prepared=AdaptiveInset(source.Faces[index])
    _,preferred=prepared.preview(margin)
    failures=[]
    for style in dict.fromkeys((preferred['style'],'polygon')):
        try:
            work=source.copy();solid_bop(work)
            fs=list(work.Faces);face=fs[index]
            surf,paths,wires,info=prepared._wires(face,margin,style)
            parts,count=make_regions(face,surf,paths,wires)
            faces=fs[:index]+parts+fs[index+1:]
            def direct():
                shell=Part.makeShell(faces)
                if not shell.isClosed() or not shell.isValid():raise ValueError('No se pudo cerrar el recorte curvo.')
                r=Part.makeSolid(shell)
                if r.Volume<0:r.reverse()
                solid_bop(r)
                if len(r.Faces)!=len(faces):raise ValueError('El cosido pierde regiones del Inset.')
                return r
            try:r=direct()
            except Exception:
                from freeform_tools_sewing import sew_adaptive
                r,_=sew_adaptive(App,Part,faces,exact_support=True);solid_bop(r)
            if len(r.Faces)!=len(faces):raise ValueError('El cosido pierde regiones del Inset.')
            if not math.isclose(work.Volume,r.Volume,rel_tol=.002,abs_tol=1e-6):
                from freeform_tools_organic_surface import verify_exact_shell
                verify_exact_shell(work,r,fit_target(work.BoundBox.DiagonalLength))
            info.update(inner_faces=count,new_faces=len(parts),warnings=solid_bop(r))
            return r,info
        except Exception as exc:failures.append(style+': '+str(exc))
    raise ValueError('No se pudo reconstruir el Inset adaptativo. '+'; '.join(failures))
