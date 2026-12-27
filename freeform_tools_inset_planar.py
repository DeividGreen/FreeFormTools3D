"""Planar Inset preserving the source surface and all hole boundaries.

Offset each boundary towards the material, not towards a global centroid.
The original face is partitioned into the inner region and its border faces.
"""
import math
import Part
from freeform_tools_cap_object import InsetCAD
from freeform_tools_organic_policy import solid_bop
from freeform_tools_inset_core import inset_ring, inset_from_contours
from freeform_tools_inset_object import CAD as PolygonCAD, inset_data
from freeform_tools_solid_object import xyz


def planar_face(face):
    # The existing certified plane recognizer also handles flat BSplines.
    # Kernel offsets/booleans may update tolerances in their arguments.
    face=face.copy()
    if type(face.Surface).__name__=='Plane':
        f=face
    else:
        from freeform_tools_cap_object import coplanar_poles
        s=face.Surface
        if type(s).__name__!='BSplineSurface' or not coplanar_poles([xyz(p) for row in s.getPoles() for p in row]):
            raise ValueError('La cara no es plana.')
        f=Part.makeFace(list(face.Wires),'Part::FaceMakerBullseye')
        if f.ShapeType!='Face' or type(f.Surface).__name__!='Plane' or len(f.Wires)!=len(face.Wires):
            raise ValueError('No se pudo recuperar el plano de la cara.')
        align(f,face)
    if not f.Wires or any(not w.isClosed() for w in f.Wires) or not f.isValid():
        raise ValueError('Se necesita una cara plana válida con contornos cerrados.')
    return f


def align(f,reference):
    u,v,w,t=f.ParameterRange
    a,b,c,d=reference.ParameterRange
    if f.normalAt((u+v)/2,(w+t)/2).dot(reference.normalAt((a+b)/2,(c+d)/2))<0:
        f.reverse()
    return f


def boundaries(f):
    outer=f.OuterWire
    return [outer]+[w for w in f.Wires if not w.isSame(outer)]


def margin_reference(f):
    ws=boundaries(f)
    # Exact half-width for a concentric annulus, characteristic half-width
    # for other faces, capped by the closest pair of distinct boundaries.
    ref=f.Area/max(sum(w.Length for w in ws),1e-12)
    if len(ws)>1:
        ref=min(ref, min(ws[i].distToShape(ws[j])[0]/2 for i in range(len(ws)) for j in range(i)))
    return ref


def offset_boundary(w,d,expand,info=None):
    original=Part.Face(w)
    def accepted(candidate):
        if not candidate.isClosed() or not candidate.isValid():return False
        q=Part.Face(candidate)
        if not q.isValid() or (q.Area>original.Area)!=expand:return False
        if w.distToShape(candidate)[0]<=1e-7:return False
        # A nested contour must not cross its source boundary.
        return (original if expand else q).cut(q if expand else original).Area<=max(1e-6,d*d*.001)
    def candidates(wire):
        for join in (2,0): # intersect straight edges first, then rounded corners
            for sign in (-1,1):
                try:
                    shape=wire.makeOffset2D(sign*d,join,False,False,False)
                    ws=[shape] if shape.ShapeType=='Wire' else list(shape.Wires)
                    if len(ws)==1:yield ws[0]
                except Exception:continue
    for q in candidates(w):
        try:
            if accepted(q):return q
        except Exception:continue
    # Native offset of a closed segmented BSpline can fail even on a plane.
    # Approximate ONLY the new contour, leaving the original wire untouched.
    # Try a smooth periodic interpolation of the offset polygon first.
    for count in (97,193):
        try:
            pts=w.discretize(Number=count)
            if (pts[0]-pts[-1]).Length>1e-7:pts.append(pts[0])
            else:pts[-1]=pts[0]
            poly=Part.makePolygon(pts)
        except Exception:continue
        for q in candidates(poly):
            try:
                if not accepted(q):continue
                ps=q.discretize(Number=count)
                # Avoid rounding pronounced corners with a global spline.
                tangents=[ps[i+1]-ps[i] for i in range(len(ps)-1)]
                smooth=all(x.Length>1e-10 for x in tangents) and all(
                    x.dot(y)/(x.Length*y.Length)>.85 for x,y in zip(tangents,tangents[1:]+tangents[:1]))
                if smooth:
                    try:
                        curve=Part.BSplineCurve();curve.interpolate(Points=ps[:-1],PeriodicFlag=True)
                        spline=Part.Wire(curve.toShape())
                        if accepted(spline):
                            if info is not None:info['approximate']=True
                            return spline
                    except Exception:pass
                if info is not None:info['approximate']=True
                return q
            except Exception:continue
    raise ValueError('No se obtuvo un contorno interior con ese margen. Reduce la distancia.')


def partitions(f,mode,value,info=None):
    if not math.isfinite(value) or (mode==0 and value<=0) or (mode==1 and not 0<value<1):
        raise ValueError('Margen positivo o escala interior entre 0 y 100 %.')
    ws=boundaries(f)
    if mode==1 and len(ws)==1:
        inner=[ws[0].scaled(value,f.CenterOfMass)]
    else:
        d=value if mode==0 else (1-value)*margin_reference(f)
        inner=[offset_boundary(w,d,i>0,info) for i,w in enumerate(ws)]
    # FaceMaker can swap the outer wire and a larger inner hole when they
    # pass one another. Check their intended nesting before building a face.
    outer=Part.Face(inner[0]);holes=[Part.Face(w) for w in inner[1:]]
    for i,h in enumerate(holes):
        if h.Area>=outer.Area or h.cut(outer).Area>max(1e-6,h.Area*1e-6) or inner[0].distToShape(inner[i+1])[0]<=1e-7:
            raise ValueError('El margen consume la banda de material. Reduce la distancia.')
        for j,k in enumerate(holes[:i]):
            if h.common(k).Area>1e-7 or inner[i+1].distToShape(inner[j+1])[0]<=1e-7:
                raise ValueError('Los agujeros interiores se encuentran. Reduce la distancia.')
    cap=Part.makeFace(inner,'Part::FaceMakerBullseye')
    if cap.ShapeType!='Face' or not cap.isValid() or len(cap.Wires)!=len(ws) or cap.Area<=0:
        raise ValueError('El margen hace que los contornos se crucen o desaparezcan.')
    if any(w.distToShape(q)[0]<=1e-7 for w in ws for q in inner):
        raise ValueError('El contorno interior alcanza el borde de la cara.')
    # Strong containment: cap is inside material, not merely inside outer rim.
    if cap.cut(f).Area>max(1e-6,cap.Area*1e-6):
        raise ValueError('El contorno interior sale de la cara o invade un agujero.')
    rim=f.cut(cap)
    if not rim.isValid() or not rim.Faces or any(x.Area<=0 for x in rim.Faces):
        raise ValueError('No se pudo separar el marco interior.')
    if not math.isclose(sum(x.Area for x in rim.Faces)+cap.Area,f.Area,rel_tol=.002,abs_tol=1e-6):
        raise ValueError('No se pudo confirmar la partición de la cara.')
    return [align(x,f) for x in rim.Faces],align(cap,f)


def polygon_points(source,name):
    try:
        p=inset_data(source,name)
        from freeform_tools_solid_math import planar_convex
        return p if planar_convex(p,tuple(range(len(p)))) else None
    except Exception:return None


def polygon_target(points,f,mode,value):
    if mode==0:return inset_ring(points,value)
    if not 0<value<1:raise ValueError('Escala interior entre 0 y 100 %.')
    c=xyz(f.CenterOfMass)
    return [tuple(a+value*(b-a) for a,b in zip(c,p)) for p in points]


def build(source,name,mode,value,points=None):
    # Never allow kernel booleans to update the frozen or document BRep.
    source=source.copy()
    solid_bop(source)
    index=int(name[4:])-1
    face=source.Faces[index];f=planar_face(face)
    if points is not None:
        q=polygon_target(points,f,mode,value)
        return inset_from_contours(PolygonCAD(),source,index,points,q)
    rims,cap=partitions(f,mode,value)
    faces=list(source.Faces);faces[index:index+1]=rims+[cap]
    shell=Part.makeShell(faces)
    if not shell.isValid() or not shell.isClosed():
        raise ValueError('No se pudo cerrar el sólido con los nuevos contornos.')
    result=Part.makeSolid(shell);solid_bop(result)
    if len(result.Faces)!=len(faces):
        raise ValueError('No se conservaron todas las nuevas regiones.')
    if not math.isclose(source.Volume,result.Volume,rel_tol=.002,abs_tol=1e-6):
        raise ValueError('No se pudo confirmar que el Inset conserva la forma.')
    return result
