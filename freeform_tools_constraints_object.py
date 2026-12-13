"""FreeCAD selection, reference geometry and shared restriction panel."""
import numpy as np
import Part
import FreeCAD as App
def tup(p):return (p.x,p.y,p.z)
from freeform_tools_constraints import Region,ConstraintMask,parse_names,split_name


def items(shape,names):
    out=[]
    for token in names:
        name,_=split_name(token)
        kind=name.rstrip('0123456789');idx=int(name[len(kind):])-1
        seq=getattr(shape,{'Vertex':'Vertexes','Edge':'Edges','Face':'Faces'}[kind])
        if not 0<=idx<len(seq):raise ValueError('Elemento fijo inexistente: '+name)
        out.append((token,seq[idx]))
    return out


def make_mask(shape,names,width):
    regions=[]
    for name,e in items(shape,names):
        if name.startswith('Vertex'):
            p=tup(e.Point);regions.append(Region(p,p));continue
        try:b=e.optimalBoundingBox(False,False)
        except Exception:b=e.BoundBox
        lo=(b.XMin,b.YMin,b.ZMin);hi=(b.XMax,b.YMax,b.ZMax);plane=line=None
        if name.startswith('Face') and type(e.Surface).__name__=='Plane':
            a,u,c,v=e.ParameterRange;plane=(np.asarray(tup(e.valueAt((a+u)/2,(c+v)/2))),np.asarray(tup(e.normalAt((a+u)/2,(c+v)/2))))
        if name.startswith('Edge') and type(e.Curve).__name__ in ('Line','LineSegment') and len(e.Vertexes)==2:
            line=tuple(tup(v.Point) for v in e.Vertexes)
        regions.append(Region(lo,hi,plane,line))
    return ConstraintMask(regions,width,axes=[split_name(n)[1] for n in names])


def verify(shape,result,names,tol,field=None):
    """Independent sampled displacement check against boundary, never solid interior."""
    if not names:return 0.
    edges=faces=None;peak=0.
    def target(p,axes):
        if axes=='XYZ':return p
        if field is None:raise ValueError('La comprobación de restricciones parciales requiere el campo de deformación.')
        q=np.asarray(tup(p),float);r=np.asarray(field(q[None,:]),float)[0].copy()
        locked=[i for i,a in enumerate('XYZ') if a in axes]
        if not np.isfinite(r).all() or np.max(np.abs(r[locked]-q[locked]))>1e-8:raise ValueError('El campo no respeta los ejes fijados.')
        r[locked]=q[locked]
        return App.Vector(*map(float,r))
    for name,e in items(shape,names):
        _,axes=split_name(name)
        if name.startswith('Vertex'):
            p=target(e.Point,axes);peak=max(peak,min((v.Point-p).Length for v in result.Vertexes));continue
        if name.startswith('Edge'):
            if edges is None:edges=Part.makeCompound(result.Edges)
            points=e.discretize(Number=33);boundary=edges
        else:
            if faces is None:faces=Part.makeCompound(result.Faces)
            vertices,triangles=e.tessellate(max(tol*2,e.BoundBox.DiagonalLength/35,1e-5));boundary=faces
            points=list(vertices)[::max(1,(len(vertices)+79)//80)]
            if type(e.Surface).__name__=='Plane':
                for a,b,c in triangles[::max(1,(len(triangles)+39)//40)]:
                    points.append((vertices[a]+vertices[b]+vertices[c])/3.)
            for edge in e.Edges:points.extend(edge.discretize(Number=9))
        for p in points:peak=max(peak,Part.Vertex(target(p,axes)).distToShape(boundary)[0])
    if peak>tol:raise ValueError('La geometría restringida supera la tolerancia de protección (%.6g mm; objetivo %.6g). Se conserva el original.'%(peak,tol))
    return peak


