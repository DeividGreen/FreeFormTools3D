"""Trimmed height-field chart for compatible nonrectangular BRep regions.

Fit a tensor-product B-spline in physical projected coordinates to sampled
original CAD faces. Trim against the *external* boundary (including holes
when supported by the native face constructor); no mesh or filling of holes.
Only charts with consistent normals and an injective local projection are
attempted. Final spatial, volume, topology and BOP checks are external.
"""
import math
from time import perf_counter
import numpy as np
import Part
import FreeCAD as App
from freeform_tools_smooth_local_core import degree_basis


def xyz(v):return np.array((v.x,v.y,v.z),float)


def chart_data(faces,edges):
    pts=[];normals=[];bound=[]
    for f in faces:
        a,b,c,d=f.ParameterRange
        n=0
        for u in np.linspace(a,b,17):
            for v in np.linspace(c,d,17):
                if not f.isPartOfDomain(float(u),float(v)):continue
                try:
                    p=xyz(f.valueAt(float(u),float(v)));q=xyz(f.normalAt(float(u),float(v)))
                    if np.linalg.norm(q)<1e-12:continue
                    pts.append(p);normals.append(q/np.linalg.norm(q));n+=1
                except Exception:continue
        if n<3:raise ValueError('Carta: dominio insuficientemente muestreado.')
    normals=np.asarray(normals);normal=normals.mean(axis=0);length=np.linalg.norm(normal)
    if length<.1:raise ValueError('Carta: región no proyectable en una sola dirección.')
    normal/=length
    if np.min(normals@normal)<.22:raise ValueError('Carta: proyección con posibles pliegues o paredes verticales.')
    # Stable orthonormal physical coordinate system.
    ref=np.eye(3)[np.argmin(abs(normal))]
    x=np.cross(ref,normal);x/=np.linalg.norm(x);y=np.cross(normal,x)
    R=np.array([x,y,normal]);origin=np.asarray(pts).mean(axis=0)
    for e in edges:
        p=np.asarray([xyz(e.valueAt(e.FirstParameter+(e.LastParameter-e.FirstParameter)*float(t))) for t in np.linspace(0,1,65)])
        bound.extend(p)
    local=(np.asarray(pts)-origin)@R.T
    perimeter=(np.asarray(bound)-origin)@R.T
    allp=np.vstack([local,perimeter]);lo=allp[:,:2].min(axis=0);hi=allp[:,:2].max(axis=0);width=hi-lo
    if width.min()<=1e-8:raise ValueError('Carta: proyección degenerada.')
    # Pad the domain so the trim never coincides with a numerically rounded
    # surface limit. UV stays normalized, x/y remain affine in the surface.
    lo-=width*.01;width*=1.02
    return origin,R,lo,width,local,perimeter


def loop_edges(edges):
    groups=Part.sortEdges(edges)
    if not groups or sum(len(g) for g in groups)!=len(edges):raise ValueError('Carta: perímetro no ordenable.')
    if any(not Part.Wire(g).isClosed() for g in groups):raise ValueError('Carta: perímetro abierto.')
    return groups


def trim(surf,loops,project):
    out=[]
    for loop in loops:
        es=[];outline=[]
        for e in loop:
            a,b=e.FirstParameter,e.LastParameter
            pts=np.asarray([project(e.valueAt(a+(b-a)*float(t))) for t in np.linspace(0,1,65)])
            if str(e.Orientation)=='Reversed':pts=pts[::-1]
            outline.extend(pts[:-1])
            chord=pts[-1]-pts[0];den=float(chord@chord)
            if den>1e-18:
                along=(pts-pts[0])@chord/den
                err=np.linalg.norm(pts-pts[0]-along[:,None]*chord,axis=1).max()
            else:err=float('inf')
            vecs=[App.Base.Vector2d(float(u),float(v)) for u,v in pts]
            if err<1e-8 and np.min(np.diff(along))>=-1e-8:
                curve=Part.Geom2d.Line2dSegment(vecs[0],vecs[-1])
            else:
                curve=Part.Geom2d.BSplineCurve2d()
                if den<=1e-18:curve.interpolate(Points=vecs[:-1],PeriodicFlag=True)
                else:curve.interpolate(Points=vecs)
            es.append(curve.toShape(surf))
        w=Part.Wire(es)
        if not w.isClosed():raise ValueError('Carta: recorte proyectado abierto.')
        p=np.asarray(outline)
        area=.5*float(np.sum(p[:,0]*np.roll(p[:,1],-1)-np.roll(p[:,0],-1)*p[:,1]))
        if abs(area)<1e-10:raise ValueError('Carta: contorno proyectado degenerado.')
        out.append((w,area))
    # Outer CCW, inner CW in the chart's outward frame. Never discard holes.
    out.sort(key=lambda t:abs(t[1]),reverse=True)
    wires=[]
    for i,(w,area) in enumerate(out):
        if (area>0)!=(i==0):w.reverse()
        wires.append(w)
    f=Part.Face(surf,wires[0])
    # FreeCAD's multi-wire constructor can add the full underlying domain
    # as a third wire. Instead subtract bounded patches on this same
    # surface. The actual boundary, area and topology are checked afterward.
    for index,hole in enumerate(wires[1:],start=2):
        result=None
        for reverse in (False,True):
            try:
                w=hole.copy()
                if reverse:w.reverse()
                cut=f.cut(Part.Face(surf,w))
                if len(cut.Faces)==1 and len(cut.Faces[0].Wires)==index and 0<cut.Area<f.Area:
                    result=cut.Faces[0];break
            except Exception:continue
        if result is None:raise ValueError('Carta: el recorte interior no conserva los agujeros.')
        f=result
    if len(f.Wires)!=len(wires):raise ValueError('Carta: el recorte no conserva los agujeros.')
    return f


def boundary_check(faces,edges,patch,surf,project,rim,tangent_limit):
    # Compare actual perimeter curves bidirectionally rather than only the
    # regression's projected height residual.
    for source,target in ((edges,patch.Edges),(patch.Edges,edges)):
        target=Part.Compound(list(target))
        for e in source:
            for p in e.discretize(Number=33):
                d=Part.Vertex(p).distToShape(target)[0]
                if not math.isfinite(d) or d>rim:
                    raise ValueError('Carta: desviación del perímetro %.6g mm > %.6g mm.'%(d,rim))
    worst=0.
    for e in edges:
        own=[f for f in faces if any(e.isSame(x) for x in f.Edges)]
        if len(own)!=1:raise ValueError('Carta: propietario del perímetro ambiguo.')
        f=own[0]
        for t in np.linspace(.075,.925,13):
            p=e.valueAt(e.FirstParameter+(e.LastParameter-e.FirstParameter)*float(t))
            n=f.normalAt(*f.Surface.parameter(p))
            u,v=project(p);q=patch.normalAt(float(u),float(v))
            ang=math.degrees(n.getAngle(q))
            if not math.isfinite(ang):raise ValueError('Carta: tangencia no finita.')
            worst=max(worst,ang)
    if worst>tangent_limit:raise ValueError('Carta: tangencia %.6g° > %.6g°.'%(worst,tangent_limit))
    return worst


def candidates(faces,edges,tol,rim,deadline,tangent_limit=10.):
    if not edges:raise ValueError('Carta: no hay contorno exterior.')
    loops=loop_edges(edges)
    origin,R,lo,width,local,perimeter=chart_data(faces,edges)
    uv=np.vstack([local[:,:2],perimeter[:,:2]])
    uv=(uv-lo)/width
    z=np.r_[local[:,2],perimeter[:,2]]
    def project(p):return (((xyz(p)-origin)@R.T)[:2]-lo)/width
    # Interior + strongly weighted true boundary. A smoothness penalty on
    # second differences stabilizes the unobserved part of the rectangular
    # support (ultimately trimmed away).
    weights=np.r_[np.ones(len(local)),np.full(len(perimeter),12.)]
    errors=[]
    for n in (4,6,9,13,18):
        if perf_counter()>deadline:break
        k=np.linspace(0,1,n-2);m=[4]+[1]*(len(k)-2)+[4]
        expanded=np.repeat(k,m);greville=np.array([expanded[i+1:i+4].mean() for i in range(n)])
        a=degree_basis(k,m,uv[:,0],3);b=degree_basis(k,m,uv[:,1],3)
        M=(a[:,:,None]*b[:,None,:]).reshape(len(uv),-1)
        D=np.diff(np.eye(n),n=2,axis=0)
        reg=np.vstack([np.kron(D,np.eye(n)),np.kron(np.eye(n),D)])
        A=np.vstack([M*weights[:,None],reg*.025]);rhs=np.r_[z*weights,np.zeros(len(reg))]
        try:
            coeff=np.linalg.lstsq(A,rhs,rcond=1e-9)[0]
            residual=np.abs(M@coeff-z)
            if not np.isfinite(coeff).all() or residual.max()>tol or residual[-len(perimeter):].max()>rim:
                errors.append('ajuste %.6g mm, perímetro %.6g mm'%(residual.max(),residual[-len(perimeter):].max()));continue
            h=coeff.reshape(n,n)
            poles=[[App.Vector(*map(float,origin+np.array((lo[0]+width[0]*u,lo[1]+width[1]*v,h[i,j]))@R)) for j,v in enumerate(greville)] for i,u in enumerate(greville)]
            surf=Part.BSplineSurface();surf.buildFromPolesMultsKnots(poles,m,m,list(k),list(k),False,False,3,3)
            f=trim(surf,loops,project)
            if not f.isValid() or f.Area<=0:raise ValueError('Carta: recorte inválido.')
            # Orientation of fitted frame follows mean original outward normal.
            if str(f.Orientation)=='Reversed':f.reverse()
            boundary_check(faces,edges,f,surf,project,rim,tangent_limit)
            yield f,float(residual.max()),float(residual[-len(perimeter):].max())
        except Exception as exc:errors.append(str(exc))
    if errors:raise ValueError('Carta física: '+errors[-1])
