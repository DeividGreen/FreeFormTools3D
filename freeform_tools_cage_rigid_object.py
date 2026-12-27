"""CAD adapter: safe enclosing volumes and native rigid surface copies."""
import numpy as np
import FreeCAD as App
import Part
from freeform_tools_constraints_object import items
from freeform_tools_cage_rigid import RigidField,parse_groups
from freeform_tools_organic_surface import fitted_face,on_face

def xyz(p):return (p.x,p.y,p.z)
def bounds(e):
    if e.ShapeType=='Vertex':
        a=np.array(xyz(e.Point));return a,a
    try:b=e.optimalBoundingBox(False,False)
    except Exception:b=e.BoundBox
    return np.array([b.XMin,b.YMin,b.ZMin]),np.array([b.XMax,b.YMax,b.ZMax])

def boxes(shape,groups):
    out=[]
    for i,group in enumerate(groups):
        bb=[bounds(e) for _,e in items(shape,group)]
        out.append((np.min([a for a,b in bb],axis=0),np.max([b for a,b in bb],axis=0),[i]))
    return out

def make_field(shape,groups,width,base,profile=False):
    return RigidField(base,boxes(shape,parse_groups(';'.join(groups))),width,shape.BoundBox.DiagonalLength if profile else None)

def placement(pose):
    _,_,c,q,r,_=pose
    m=App.Matrix()
    for i in range(3):
        for j in range(3):setattr(m,'A%d%d'%(i+1,j+1),float(r[i,j]))
        setattr(m,'A%d4'%(i+1),float((q-r@c)[i]))
    return App.Placement(m)

class Recovery:
    """Optional path of the organic fitter; other deformation tools untouched."""
    def __init__(self,field):self.field=field;self.exact_count=0
    def fit_central_face(self,cad,f,field,n,repairs,remaining):
        lo,hi=bounds(f)
        for pose in self.field.poses:
            a,b,*_=pose
            # Bounding-box comparisons only identify the exact path.
            if np.all(lo>=a-1e-8) and np.all(hi<=b+1e-8):
                q=f.copy();q.Placement=placement(pose).multiply(q.Placement)
                self.exact_count+=1
                return [q],0.,'direct'
        try:q,e=fitted_face(f,field,n,repairs);return [q],e,'direct'
        except Exception:
            from freeform_tools_bend_recovery import fit_central_face
            return fit_central_face(cad,f,field,n,repairs,remaining)
    def sew_total(self,faces,source,error):
        from freeform_tools_bend_recovery import sew_total
        return sew_total(faces,source,error)

def protection_error(shape,result,groups,field,tol):
    from freeform_tools_reconstruct_auto import samples
    peak=0.
    for i,group in enumerate(parse_groups(';'.join(groups))):
        pose=next(p for p in field.poses if i in p[-1])
        for name,e in items(shape,group):
            if name.startswith('Face'):points=samples(e,True)
            elif name.startswith('Edge'):points=e.discretize(Number=33)
            else:points=[e.Point]
            for p in points:
                target=App.Vector(*map(float,field.target(np.array(xyz(p)),pose)))
                if name.startswith('Face'):
                    d=min(on_face(f,target,tol) for f in result.Faces)
                else:
                    d=Part.Vertex(target).distToShape(Part.Compound(result.Edges if name.startswith('Edge') else result.Vertexes))[0]
                peak=max(peak,float(d))
    return peak

def connected_groups(shape,names):
    """Selected elements sharing source topology move together; remote sets stay independent."""
    elements=items(shape,tuple(dict.fromkeys(names)))
    groups=[]
    for name,e in elements:
        vertices=[e] if e.ShapeType=='Vertex' else e.Vertexes
        touching=[]
        for i,(_,vs) in enumerate(groups):
            if any(a.isSame(b) for a in vertices for b in vs):touching.append(i)
        ns=[name];vs=list(vertices)
        for i in reversed(touching):
            a,b=groups.pop(i);ns+=a;vs+=b
        groups.append((ns,vs))
    return tuple(tuple(sorted(g)) for g,_ in groups)
