"""Exact BRep patch subdivision, retaining planar and polynomial geometry."""
import math
import Part
from freeform_tools_solid_object import xyz,vec,match
from freeform_tools_solid_math import bilinear_poles,bilinear_value,edges
from freeform_tools_curved_edit_object import validate_source,same_keys
from freeform_tools_curved_object import close_faces,polygon
from freeform_tools_subdivide_math import split_plan,layout,key,advanced_plan,fractions_of,mixed_plan


def uv_bounds(spec,rect):
    _,ku,kv,*_=spec; a,b,c,d=rect
    return (ku[0]+a*(ku[-1]-ku[0]),ku[0]+b*(ku[-1]-ku[0]),kv[0]+c*(kv[-1]-kv[0]),kv[0]+d*(kv[-1]-kv[0]))


def surface(spec):
    net,ku,kv,mu,mv,du,dv=spec; s=Part.BSplineSurface(); s.buildFromPolesMultsKnots([[vec(p) for p in row] for row in net],mu,mv,ku,kv,False,False,du,dv); return s


class Subdivision:
    def __init__(self,shape,names,fractions=None,reverse=False):
        self.shape=shape.copy(); self.points=[xyz(v.Point) for v in self.shape.Vertexes]; self.specs=validate_source(self.shape,self.points)
        self.faces=list(self.shape.Faces); self.loops=[f for f,_ in self.specs]; selected=[]; ee=[]
        for name in names:
            if name.startswith('Face') and name[4:].isdigit() and 1<=int(name[4:])<=len(self.faces): selected.append(int(name[4:])-1)
            elif name.startswith('Edge') and name[4:].isdigit() and 1<=int(name[4:])<=len(self.shape.Edges):
                ee.append(tuple(match(self.points,xyz(v.Point)) for v in self.shape.getElement(name).Vertexes))
            else: raise ValueError('Selecciona caras cuadrangulares o aristas de un mismo sólido.')
        self.radial={}
        if any(len(f)!=4 for f in self.loops):
            self.plan,self.radial=mixed_plan(self.loops,selected,[e[::-1] if reverse else e for e in ee],(.5,) if fractions is None else fractions)
            if any(self.specs[i][1] is not None for i in self.radial): raise ValueError('La subdivisión radial requiere caras planas convexas.')
        else:
            self.plan=split_plan(self.loops,selected,ee) if fractions is None else advanced_plan(self.loops,selected,[e[::-1] if reverse else e for e in ee],fractions)
        self.nodes,self.cells,self.keys=layout(self.points,self.loops,self.plan,self.value,self.radial)
        self.all_planar=all(spec is None for _,spec in self.specs)
        self.polyhedral_mode=all(spec is None or (spec[5:]==(1,1) and len(spec[0])==2 and all(len(row)==2 for row in spec[0])) for _,spec in self.specs)
        self.check_boundaries()
    def value(self,i,u,v):
        loop,spec=self.specs[i]
        if spec is None: return bilinear_value(bilinear_poles(self.points,loop),u,v)
        a,_,b,_=uv_bounds(spec,(u,u,v,v)); return xyz(self.faces[i].valueAt(a,b))
    def check_boundaries(self):
        # Shared UV parameterization must agree, not just endpoint positions.
        # Otherwise the later corner-displacement editor could open a seam.
        samples={}
        for i in self.radial:
            for a,b in edges(self.loops[i]):
                x,y=sorted((a,b)); vals=[tuple((1-t)*u+t*v for u,v in zip(self.points[x],self.points[y])) for t in (0.,.25,.5,.75,1.)]
                samples[key(a,b)]=vals
        for i in self.plan:
            a,b,c,d=self.loops[i]
            for x,y,fun in [(a,b,lambda t:(t,0)),(b,c,lambda t:(1,t)),(d,c,lambda t:(t,1)),(a,d,lambda t:(0,t))]:
                k=key(x,y); vals=[self.value(i,*fun(t if x<y else 1-t)) for t in (0.,.25,.5,.75,1.)]
                if k in samples and any(math.dist(p,q)>1e-7 for p,q in zip(samples[k],vals)): raise ValueError('Parametrización incompatible en una arista compartida.')
                samples[k]=vals
    def build(self):
        result=[]
        for i,rect,loop in self.cells:
            original=self.faces[i]; spec=self.specs[i][1]
            if rect is None: f=original
            elif spec is None: f=polygon([self.nodes[j] for j in loop])
            else:
                s=surface(spec); s.segment(*uv_bounds(spec,rect)); f=s.toShape()
                if str(original.Orientation)=='Reversed': f.reverse()
            result.append(f)
        s=close_faces(result,self.nodes,len(self.keys))
        if same_keys(s,self.nodes)!=self.keys: raise ValueError('La subdivisión ha alterado las aristas previstas.')
        # Splitting exact surfaces can change the default quadrature. This
        # check is supplementary to exact patch segmentation and BOP.
        from freeform_tools_organic_policy import solid_bop
        self.warnings=solid_bop(s)
        if not math.isclose(s.Volume,self.shape.Volume,rel_tol=.002,abs_tol=1e-6):
            from freeform_tools_organic_surface import verify_exact_shell
            verify_exact_shell(self.shape,s,.05)
            self.warnings.append('Discrepancia de integración de volumen %.6g mm³; geometría contrastada.'%(s.Volume-self.shape.Volume))
        return s
