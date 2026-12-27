"""General FFD on CAD surfaces. Exact source preparation where possible.
Full spheres use a six-patch cubed-sphere atlas without degenerate poles.
All non-polynomial output is a checked B-spline approximation, not a mesh.
"""
import math
import numpy as np
from freeform_tools_cage_math import lattice,offsets,check_field
from freeform_tools_general_edit_core import Model,fit_surface,interp,nearest
from freeform_tools_conform import conform,open_periodic_cylinders
from freeform_tools_uv_core import partition
from freeform_tools_smooth_field import continuity

class CageField:
    def __init__(self,bounds,dims,controls):
        self.bounds=np.asarray(bounds,float); self.dims=tuple(dims)
        self.delta=np.asarray(offsets(lattice(bounds,dims),controls),float).reshape(*dims,3)
    def __call__(self,p):
        p=np.asarray(p,float);t=(p-self.bounds[:,0])/(self.bounds[:,1]-self.bounds[:,0]);b=[]
        for a,n in enumerate(self.dims):
            x=t[...,a];b.append(np.stack([math.comb(n-1,i)*x**i*(1-x)**(n-1-i) for i in range(n)],axis=-1))
        return p+np.einsum('...i,...j,...k,ijkd->...d',*b,self.delta,optimize=True)


def sphere_grid(center,radius,axis,sign,t):
    # cyclic local axes: du x dv points outwards for both signs.
    a=(axis+1)%3;b=(axis+2)%3
    u,v=np.meshgrid(2*np.asarray(t)-1,2*np.asarray(t)-1,indexing='ij')
    q=np.zeros((*u.shape,3));q[...,axis]=sign;q[...,a]=u;q[...,b]=sign*v
    return np.asarray(center)+radius*q/np.linalg.norm(q,axis=-1,keepdims=True)


def sphere_patches(center,radius,t):
    return [sphere_grid(center,radius,a,s,t) for a in range(3) for s in (-1,1)]


def build_sphere(cad,source,center,radius,field,tol):
    """Fit identical sampled edge curves from adjacent symmetric charts."""
    from freeform_tools_smooth_field import continuity
    ref=cad.faces(source)[0]
    for n in (17,33,65):
        grids=sphere_patches(center,radius,np.linspace(0,1,2*n-1));targets=[field(g) for g in grids]
        fits=[fit_surface(q,n) for q in targets];err=max(x[1] for x in fits)
        if err>tol:continue
        k,m=interp(n)[:2];faces=[cad.make_patch(ref,p,k,m) for p,_ in fits]
        result=cad.sew(faces);cad.basic(result)
        if (len(cad.faces(result)),len(cad.edges(result)),len(cad.nodes(result)))!=(6,12,8):raise ValueError('La jaula esférica no conserva sus seis parches cuadrangulares.')
        angles=continuity(cad,result,np.asarray(cad.nodes(result)),nearest);maximum=max(a[0] for a in angles.values())
        if maximum>2. and not getattr(cad,'organic_policy',False):continue
        warnings=[]
        if getattr(cad,'organic_policy',False):
            warnings=cad.organic_bop(result)
            if maximum>2.:warnings.append('Tangencia esférica aproximada: %.3f°.'%maximum)
        else:
            from freeform_tools_organic_policy import operation_bop
            warnings=operation_bop(cad,result)
        return result,{'error':err,'max_angle':maximum,'samples':n,'tolerance':tol,'warnings':warnings}
    raise ValueError('No se alcanza el ajuste o la continuidad de la jaula esférica. Reduce la transformación.')


def circular_cap(cad,f):
    if not cad.planar(f):return False
    ws=cad.wires(f)
    if len(ws)!=1 or len(ws[0])<4 or len(ws[0])%4:return False
    q=np.concatenate([cad.edge_samples(e,np.linspace(0,1,13)) for e in ws[0]])
    center=q.mean(0);_,_,vh=np.linalg.svd(q-center,full_matrices=False)
    xy=(q-center)@vh[:2].T;x,y=xy.T
    a=np.column_stack((2*x,2*y,np.ones(len(x))));b=x*x+y*y
    cx,cy,k=np.linalg.lstsq(a,b,rcond=None)[0];r2=k+cx*cx+cy*cy
    if r2<=1e-14:return False
    r=math.sqrt(r2);d=np.linalg.norm(xy-[cx,cy],axis=1)
    return bool(np.max(np.abs(d-r))<max(1e-7,r*1e-6) and math.isclose(cad.area(f),math.pi*r*r,rel_tol=1e-5,abs_tol=1e-9))


def quad_circular_caps(cad,s):
    from freeform_tools_cylinder_smooth import quad_disk
    patches=[];changed=False
    for f in cad.faces(s):
        if circular_cap(cad,f):patches.extend(quad_disk(cad,f));changed=True
        else:patches.append(f)
    if not changed:return s
    r=cad.sew(patches);cad.basic(r);cad.check_bounds(s,r)
    if not math.isclose(cad.volume(s),cad.volume(r),rel_tol=1e-6,abs_tol=1e-8):cad.equivalent(s,r)
    from freeform_tools_organic_policy import operation_bop
    operation_bop(cad,r)
    return r


def cylinder_model(cad,s):
    """Exact partition of a full cylinder, including quad caps."""
    from freeform_tools_cylinder_smooth import quad_disk
    if cad.cylinder_rims(s) is None:return None
    fs=cad.faces(s);divided,_=partition(cad,s,[i for i,f in enumerate(fs) if not cad.planar(f)],4,2)
    patches=[]
    for f in cad.faces(divided):patches.extend(quad_disk(cad,f) if cad.planar(f) else [f])
    result=cad.sew(patches);cad.basic(result);cad.check_bounds(s,result)
    if not math.isclose(cad.volume(s),cad.volume(result),rel_tol=1e-6,abs_tol=1e-8):cad.equivalent(s,result)
    from freeform_tools_organic_policy import operation_bop
    operation_bop(cad,result)
    return Model(cad,conform(cad,result))


def prepare_model(cad,s):
    # Try existing compatible patches first, then exact refinement of curved
    # faces, or orthogonal decomposition of a concave planar shell.
    model=cylinder_model(cad,s)
    if model is not None:return model
    from freeform_tools_uv_smooth import orthogonal_base
    initial_error=None
    try:
        m=Model(cad,conform(cad,quad_circular_caps(cad,open_periodic_cylinders(cad,s))))
        if len({tuple(sorted(e)) for e in m.ends})==len(m.ends):
            if any(not cad.planar(f) for f in m.faces) or all(g is not None for g in m.samples(5)[2]):return m
    except ValueError as exc:initial_error=str(exc)
    fs=cad.faces(s)
    if all(cad.planar(f) for f in fs):
        base=orthogonal_base(cad,s)
        if base is not None:return Model(cad,conform(cad,base))
        raise ValueError('Jaula general: las caras planas deben admitir una retícula cuadrangular compatible.')
    # No repeated subdivision of already complex solids.
    ids=[i for i,f in enumerate(fs) if not cad.planar(f)]
    from freeform_tools_budget import MAX_EDIT_FACES
    if len(fs)+len(ids)*7>MAX_EDIT_FACES:raise ValueError('Jaula general: la preparación supera el límite de %d caras.'%MAX_EDIT_FACES)
    try:
        r,_=partition(cad,s,ids,4,2)
        m=Model(cad,conform(cad,quad_circular_caps(cad,r)))
    except Exception as exc:
        raise ValueError('Jaula: no se pudo preparar una retícula CAD compatible. El fallo corresponde a la preparación, no necesariamente al sólido de entrada. Se conserva el original.\n'+('Retícula inicial: '+initial_error+'\n' if initial_error else '')+'Refinamiento: '+str(exc)) from exc
    # Non-quad caps are accepted if the deformation preserves their plane;
    # Model will explicitly reject a nonplanar trim, never fill it in.
    return m


def model_lines(m):
    _,E,F=m.samples(7)
    lines=list(E)
    for g in F:
        if g is not None:
            mid=len(g)//2;lines.extend((g[mid,:],g[:,mid]))
    return lines[::max(1,math.ceil(len(lines)/160))]


def build_model(m,field):
    return m.build_modifier(field,'cage-ffd')
