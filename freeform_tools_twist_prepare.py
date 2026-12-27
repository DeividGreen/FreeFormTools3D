"""Conservative twist-only preparation and two-disc column assemblies."""
import math
import numpy as np


def clean_planar(cad,s):
    """Remove redundant collinear edge splits, not geometric features."""
    if not cad.planar_polygonal(s):return s
    q=cad.refine(s)
    if len(cad.nodes(q))>=len(cad.nodes(s)):return s
    cad.basic(q);cad.check_bounds(s,q)
    if len(cad.faces(q))!=len(cad.faces(s)) or not math.isclose(cad.volume(s),cad.volume(q),rel_tol=1e-8,abs_tol=1e-7):return s
    from freeform_tools_organic_policy import operation_bop
    try:operation_bop(cad,s);operation_bop(cad,q)
    except ValueError:return s
    # Same face areas and planar support, not only volume/bounds.
    for f in cad.faces(s):
        if not any(cad.same_planar_region(f,g) for g in cad.faces(q)):return s
    return q


class ColumnStack:
    """Two circular end plates joined by disjoint full circular columns.
    Their analytic circular sections are rotated together around the selected
    plate normal; the plate solids themselves remain unchanged. No mesh.
    """
    def __init__(self,cad,source,center,axis):
        self.cad=cad;self.source=source;self.center=np.asarray(center,float);self.axis=np.asarray(axis,float).copy();self.axis/=np.linalg.norm(self.axis)
        axis=self.axis;center=self.center;parts=[];planes=[]
        from freeform_tools_organic_policy import operation_bop
        self.source_warnings=operation_bop(cad,source)
        for f in cad.faces(source):
            a,b,c,d=cad.bounds_uv(f)
            if cad.planar(f):
                n=np.asarray(cad.normal(f,(a+b)/2,(c+d)/2),float);n/=np.linalg.norm(n)
                if abs(n@axis)<1-1e-9:raise ValueError('Las tapas no son transversales.')
                p=np.asarray(cad.point(f,(a+b)/2,(c+d)/2));planes.append((float((p-center)@axis),len(cad.wires(f))));continue
            if not cad.cylinder(f) or not cad.rectangular(f) or abs(b-a-2*math.pi)>1e-7:raise ValueError('Se requieren cilindros completos.')
            p=np.array([cad.point(f,u,v) for u,v in ((a,c),((a+b)/2,c),(a,d),((a+b)/2,d))]);r=np.linalg.norm(p[0]-p[1])/2
            x=(p[0]+p[1])/2;y=(p[2]+p[3])/2;v=y-x
            if r<=1e-7 or np.linalg.norm(v)<=1e-7 or abs(v@axis)/np.linalg.norm(v)<1-1e-9:raise ValueError('Cilindros no paralelos al eje.')
            z0=float((x-center)@axis);z1=float((y-center)@axis)
            if z0>z1:x,y=y,x;z0,z1=z1,z0
            # Cylinder centre transverse to the selected axis.
            radial=x-center-z0*axis
            parts.append((z0,z1,radial,float(r)))
        if len(planes)!=4 or len(parts)<3 or len(parts)>14:raise ValueError('Se requieren dos discos y columnas circulares.')
        plates=[p for p in parts if np.linalg.norm(p[2])<1e-6]
        if len(plates)!=2:raise ValueError('Se requieren dos discos coaxiales.')
        plates.sort(key=lambda p:p[0]);low,high=plates;lo,hi=low[1],high[0]
        columns=[p for p in parts if np.linalg.norm(p[2])>=1e-6];tol=2e-6
        if hi-lo<tol or (abs(low[0])>tol and abs(high[1])>tol):raise ValueError('Selecciona una cara exterior de un disco.')
        for p in columns:
            if abs(p[0]-lo)>tol or abs(p[1]-hi)>tol or np.linalg.norm(p[2])+p[3]>min(low[3],high[3])+tol:raise ValueError('Las columnas deben unir ambos discos y quedar dentro de sus contornos.')
        for i,p in enumerate(columns):
            if any(np.linalg.norm(p[2]-q[2])<=p[3]+q[3]+tol for q in columns[:i]):raise ValueError('Columnas en contacto o superpuestas.')
        expected=[(low[0],1),(lo,len(columns)+1),(hi,len(columns)+1),(high[1],1)]
        if any(abs(a[0]-b[0])>tol or a[1]!=b[1] for a,b in zip(sorted(planes),expected)):raise ValueError('Contornos de los discos incompatibles.')
        volume=sum(math.pi*p[3]**2*(p[1]-p[0]) for p in parts)
        if not math.isclose(cad.volume(source),volume,rel_tol=1e-7,abs_tol=1e-6):raise ValueError('La geometría no equivale a discos y columnas macizas.')
        self.plates=plates;self.columns=columns;self.lo=lo;self.hi=hi;self.depth=hi-lo;self.volume=volume
        # Exterior selected face may be at either end; orient axis outward.
        if abs(low[0])<=tol:
            self.axis=-axis;self.plates=[(-b,-a,r,k) for a,b,r,k in plates[::-1]];self.columns=[(-b,-a,r,k) for a,b,r,k in columns];self.lo,self.hi=-hi,-lo
        radial=self.columns[0][2];self.ref=radial/np.linalg.norm(radial)

    def field(self,angle,reach=100.,linear=False):
        from freeform_tools_modifier_field import AxialModifier
        return AxialModifier(self.center+self.axis*self.hi,self.axis,angle,self.depth*reach/100.,1.,False,linear=linear)

    def point(self,z,radial):return self.center+self.axis*z+radial

    def preview(self,field):
        for a,b,r,k in self.columns:
            for t in (0.,math.pi/2,math.pi,3*math.pi/2):
                v=k*(self.ref*math.cos(t)+np.cross(self.axis,self.ref)*math.sin(t));yield field(np.array([self.point(z,r+v) for z in np.linspace(a,b,65)]))
        for a,b,r,k in self.plates:
            for z in (a,b):yield np.array([self.point(z,r+k*(self.ref*math.cos(t)+np.cross(self.axis,self.ref)*math.sin(t))) for t in np.linspace(0,2*math.pi,65)])

    def build(self,field):
        cad=self.cad;parts=[];error=0.
        for a,b,r,k in self.plates:parts.append(cad.make_cylinder(self.point(a,r),self.axis,k,b-a))
        for a,b,r,k in self.columns:
            # Cubic loft through exact circular sections; midpoint checks on
            # the ideal twisted surface, with a bounded adaptive section count.
            for count in (25,49,97):
                zs=np.linspace(a,b,count);centers=field(np.array([self.point(z,r) for z in zs]));angles=field.angle*field.weight(np.array([self.point(z,r) for z in zs]));refs=[self.ref*math.cos(t)+np.cross(self.axis,self.ref)*math.sin(t) for t in angles]
                q=cad.circle_loft(centers,self.axis,k,refs);cad.basic(q)
                checks=(zs[:-1]+zs[1:])/2
                # Independent samples on each of four azimuths at intermediate sections.
                probes=np.array([self.point(z,r+k*(self.ref*math.cos(t)+np.cross(self.axis,self.ref)*math.sin(t))) for z in checks for t in (0.,math.pi/2,math.pi,3*math.pi/2)])
                err=cad.sample_distance(q,field(probes))
                if err<=.005:break
            else:raise ValueError('El barrido de columnas no alcanza 0,005 mm de precisión muestreada.')
            error=max(error,err);parts.append(q)
        # Join the bottom plate, all columns, then the top plate.
        result=cad.fuse_parts([parts[0]]+parts[2:]+[parts[1]])
        cad.basic(result)
        from freeform_tools_organic_policy import operation_bop
        warnings=operation_bop(cad,result)
        if not math.isclose(cad.volume(result),self.volume,rel_tol=2e-4,abs_tol=1e-5):raise ValueError('El volumen de la torsión no coincide con el de partida.')
        return result,{'warnings':warnings,'source_warnings':self.source_warnings,'error':error,'max_angle':None,'protected_caps':4,'column_count':len(self.columns)}
