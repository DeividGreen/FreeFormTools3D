"""FreeCAD adapter for local end editing and curved-contour inset."""
import math
import FreeCAD as App
import Part
from freeform_tools_analytic_extrude import CAD as AnalyticCAD
from freeform_tools_solid_object import vec,xyz
from freeform_tools_cap_core import cap_axis,edit_cap,inset_scaled,inset_offset

class CAD(AnalyticCAD):
    def copy(self,s): return s.copy()
    def bounds(self,s):
        try: b=s.optimalBoundingBox(False,False)
        except (AttributeError,TypeError): b=s.BoundBox
        return ((b.XMin,b.XMax),(b.YMin,b.YMax),(b.ZMin,b.ZMax))
    def simple_cap(self,f):
        if not self.is_plane(f) or len(f.Wires)!=1 or not f.Wires[0].isClosed() or not f.isValid(): raise ValueError('Se requiere una sección plana de un contorno cerrado, sin agujeros.')
    def transform_wire(self,f,center,shift,rotation,scale):
        w=f.OuterWire.copy(); c=vec(center)
        if abs(scale-1)>1e-12: w=w.scaled(scale,c)
        for i,a in enumerate(rotation):
            if abs(a)>1e-12: w.rotate(c,vec(tuple(float(j==i) for j in range(3))),a)
        w.translate(vec(shift)); return w
    def affine_band(self,s,axis,start,factor,shift):
        m=App.Matrix()
        for i in range(3):
            setattr(m,'A%d%d'%(i+1,axis+1),float(i==axis)+factor*shift[i])
            setattr(m,'A%d4'%(i+1),-start*factor*shift[i])
        transformed=self.single(s.transformGeometry(m))
        # GTransform can convert even planar caps into NURBS. Recover the
        # original analytic planes using their unchanged/translated boundaries.
        from freeform_tools_region_math import on_station
        lo,hi=self.bounds(s)[axis]; end=hi if factor>0 else lo
        tol=max(1e-6,(hi-lo)*1e-7)
        bases=[f for f in self.faces(s) if self.is_plane(f) and on_station(self.bounds(f),axis,start,tol)]
        ends=[f for f in self.faces(s) if self.is_plane(f) and on_station(self.bounds(f),axis,end,tol)]
        if len(bases)!=1 or len(ends)!=1: raise ValueError('Tapas del tramo afín no identificadas.')
        cap=ends[0].copy();cap.translate(vec(shift))
        faces=[];counts=[0,0]
        for f in self.faces(transformed):
            if on_station(self.bounds(f),axis,start,tol): faces.append(bases[0]);counts[0]+=1
            elif on_station(self.bounds(f),axis,end+shift[axis],tol): faces.append(cap);counts[1]+=1
            else: faces.append(f)
        if counts!=[1,1]: raise ValueError('Tapas transformadas no identificadas.')
        return self.close(faces)
    def loft_solid(self,wires): return self.single(Part.makeLoft(wires,True,False,False,3))
    def no_volume_overlap(self,a,b):
        c=a.common(b)
        if c.isNull() or not c.isValid() or c.Solids: raise ValueError('El tramo reconstruido se solapa con la región protegida.')
    def offset_wire(self,f,distance):
        # Offset sign can depend on wire orientation. Accept only the unique
        # closed inward wire that passes containment and distance checks.
        self.simple_cap(f);valid=[]
        for sign in (-1,1):
            try:
                g=f.OuterWire.makeOffset2D(sign*distance,2,False,False,False)
                ws=[g] if g.ShapeType=='Wire' else list(g.Wires)
                if len(ws)!=1 or not ws[0].isClosed() or not ws[0].isValid():continue
                w=ws[0];self.inset_faces(f,w)
                if f.OuterWire.distToShape(w)[0]<distance-max(1e-6,distance*1e-5):continue
                valid.append(w)
            except Exception:continue
        if len(valid)!=1:raise ValueError('No se pudo obtener un contorno interior único con ese margen. Reduce la distancia.')
        return valid[0]
    def inset_faces(self,f,w):
        cap=Part.Face(w)
        if not cap.isValid() or cap.Area<=1e-9: raise ValueError('Contorno interior no válido.')
        contact=f.common(cap)
        if contact.isNull() or not math.isclose(contact.Area,cap.Area,rel_tol=1e-7,abs_tol=1e-8): raise ValueError('El contorno interior sale de la cara.')
        # Distinguish contained from tangent/touching boundaries.
        if f.OuterWire.distToShape(w)[0]<=1e-6: raise ValueError('El contorno interior alcanza el borde exterior.')
        ring=f.cut(cap)
        if len(ring.Faces)!=1 or len(ring.Faces[0].Wires)!=2 or not ring.isValid(): raise ValueError('No se pudo crear el marco interior.')
        return ring.Faces[0],cap


def coplanar_poles(poles,tol=1e-7):
    """Conservative proof for a planar (including rational) B-spline support.
    Testing all control points is stronger than testing the four corners.
    Never use a visually flat face as evidence of planarity.
    """
    import numpy as np
    p=np.asarray(poles,dtype=float).reshape(-1,3)
    if len(p)<3 or not np.isfinite(p).all():return False
    q=p-p.mean(0);_,sigma,vh=np.linalg.svd(q,full_matrices=False)
    return bool(sigma[1]>tol and np.max(np.abs(q@vh[-1]))<=tol)


class InsetCAD(CAD):
    """Recognise truly planar B-spline supports without flattening curved faces.
    Only the selected face is represented on an analytic plane, retaining its
    exact wire; the core still checks containment, volume, sewing and BOP.
    """
    def plane_face(self,f):
        if type(f.Surface).__name__=='Plane':return f
        surf=f.Surface
        if (type(surf).__name__!='BSplineSurface' or not coplanar_poles([xyz(p) for row in surf.getPoles() for p in row])):
            raise ValueError('Inset: la cara no es un plano geométrico certificado. El suavizado puede curvar una cara aunque parezca plana. El Inset sobre superficies curvas aún no está disponible.')
        if len(f.Wires)!=1 or not f.OuterWire.isClosed() or not f.isValid():
            raise ValueError('Inset: se requiere una cara plana válida de un único contorno cerrado.')
        q=Part.Face(f.OuterWire)
        if (q.ShapeType!='Face' or type(q.Surface).__name__!='Plane' or not q.isValid() or len(q.Wires)!=1 or not math.isclose(q.Area,f.Area,rel_tol=1e-7,abs_tol=1e-8)):
            raise ValueError('Inset: no se pudo recuperar el plano sin alterar la geometría.')
        a,b,c,d=f.ParameterRange;x,y,z,t=q.ParameterRange
        if f.normalAt((a+b)/2,(c+d)/2).dot(q.normalAt((x+y)/2,(z+t)/2))<0:q.reverse()
        return q
    def cap_data(self,f):return super().cap_data(self.plane_face(f))
    def simple_cap(self,f):return super().simple_cap(self.plane_face(f))
    def inset_faces(self,f,w):return super().inset_faces(self.plane_face(f),w)

def build_cap(s,name,reach,shift,rotation,scale):
    from freeform_tools_diagnostics import with_source_diagnostic
    return with_source_diagnostic(s,lambda: edit_cap(CAD(),s,int(name[4:])-1,reach,shift,rotation,scale))
def build_scaled_inset(s,name,factor):
    from freeform_tools_inset_planar import build,polygon_points
    return build(s,name,1,factor,polygon_points(s,name))

def build_offset_inset(s,name,distance):
    from freeform_tools_inset_planar import build,polygon_points
    return build(s,name,0,distance,polygon_points(s,name))
