"""Symmetry-preserving analytic smoothing for an unpartitioned full cylinder.
Unlike nodal relaxation this removes the two circular creases by exact
rolling-ball fillets, then partitions the new CAD boundary for editing.
"""
import math
import numpy as np
from freeform_tools_uv_core import grid,partition
from freeform_tools_conform import conform
from freeform_tools_general_edit_core import Model,nearest
from freeform_tools_smooth_field import continuity


def quad_disk(cad,face):
    """Use exact rim arcs and a square interior grid; no triangular poles."""
    wires=cad.wires(face)
    if len(wires)!=1:raise ValueError('La tapa circular necesita un único contorno.')
    edges=list(wires[0]);n=len(edges)
    if n<4 or n%4:raise ValueError('La tapa circular necesita un múltiplo de cuatro sectores.')
    # Walk the topological wire by geometric endpoints, regardless of the
    # parameter orientation of its individual curves.
    raw=[cad.edge_samples(e,np.array([0.,1.])) for e in edges]
    if np.linalg.norm(raw[0][1]-raw[1][0])<1e-6 or np.linalg.norm(raw[0][1]-raw[1][1])<1e-6:rev=False
    else:rev=True
    outer=[];uses=[];end=None
    for e,q in zip(edges,raw):
        if end is not None:rev=np.linalg.norm(q[1]-end)<np.linalg.norm(q[0]-end)
        a,b=q[::-1] if rev else q
        if end is not None and np.linalg.norm(a-end)>1e-6:raise ValueError('Contorno circular no ordenado.')
        outer.append(a);uses.append((e,bool(rev)!=cad.reversed(e)));end=b
    outer=np.asarray(outer)
    if np.linalg.norm(end-outer[0])>1e-6:raise ValueError('Contorno circular abierto.')
    k=n//4;center=outer.mean(0);corners=center+.45*(outer[::k]-center)
    inner=np.array([(1-j/k)*corners[i]+(j/k)*corners[(i+1)%4] for i in range(4) for j in range(k)])
    def line(a,b):return (cad.make_line(a,b),False)
    def patch(ring):return cad.make_planar(face,[ring])
    out=[]
    for i in range(n):
        j=(i+1)%n
        out.append(patch([uses[i],line(outer[j],inner[j]),line(inner[j],inner[i]),line(inner[i],outer[i])]))
    a,b,c,d=corners
    def point(i,j):
        u=i/k;v=j/k
        return (1-u)*(1-v)*a+u*(1-v)*b+u*v*c+(1-u)*v*d
    for i in range(k):
        for j in range(k):
            q=[point(i,j),point(i+1,j),point(i+1,j+1),point(i,j+1)]
            out.append(patch([line(x,y) for x,y in zip(q,q[1:]+q[:1])]))
    if not math.isclose(sum(cad.area(f) for f in out),cad.area(face),rel_tol=1e-7,abs_tol=1e-9):raise ValueError('La retícula cuadrangular no conserva el área de la tapa.')
    return out


def smooth_cylinder(cad,shape,ids,nu,nv,strength,protect,manual):
    """Return None for noneligible inputs; never silently degrade a failed fit."""
    faces=cad.faces(shape)
    if protect or manual or set(ids)!=set(range(len(faces))) or not 0<strength<=1:
        return None
    if len(faces)!=3:return None
    spec=cad.cylinder_rims(shape)
    if spec is None:return None
    grid((0.,1.,0.,1.),nu,nv) # same input validation as exact subdivision
    radius,height,rims=spec
    cad.basic(shape)
    err=cad.bop_error(shape)
    if err:raise ValueError('El cilindro original no supera BOP.\n'+err)
    r=.5*min(radius,height/2)*strength
    rounded=cad.round_rims(shape,r,rims)
    cad.basic(rounded)
    err=cad.bop_error(rounded)
    if err:raise ValueError('El redondeo circular no supera BOP.\n'+err)
    if len(cad.faces(rounded))!=5:raise ValueError('El redondeo circular no conserva las cinco superficies esperadas.')
    u=4*math.ceil(max(4,nu)/4);v=nv
    curved=[i for i,f in enumerate(cad.faces(rounded)) if not cad.planar(f)]
    divided,_=partition(cad,rounded,curved,u,v)
    # Build true quadrilateral cap regions instead of a Cartesian disk cut
    # (which creates triangular clipped regions at the rim).
    patches=[]
    for face in cad.faces(divided):
        patches.extend(quad_disk(cad,face) if cad.planar(face) else [face])
    capped=cad.sew(patches);cad.basic(capped);cad.check_bounds(rounded,capped)
    if not math.isclose(cad.volume(rounded),cad.volume(capped),rel_tol=1e-6,abs_tol=1e-8):cad.equivalent(rounded,capped)
    m=Model(cad,conform(cad,capped))
    if any(grid is None for grid in m.samples(5)[2]):raise ValueError('La tapa no es completamente editable.')
    cu=cv=u//4
    angles=continuity(cad,m.source,m.points,nearest)
    maximum=max((a[0] for a in angles.values()),default=0.)
    if maximum>.1:raise ValueError('El redondeo circular no conserva las tangencias (%.4f°).'%maximum)
    err=cad.bop_error(m.source)
    if err:raise ValueError('La retícula redondeada no supera BOP.\n'+err)
    return m.source,{'before':len(faces),'after':len(m.faces),'added':len(m.faces)-len(faces),
        'volume_before':cad.volume(shape),'volume_after':cad.volume(m.source),'mode':'smooth',
        'method':'cylinder_round','radius':r,'protected':0,'movement':r,'max_angle':maximum,
        'error':0.,'requested_uv':(nu,nv),'actual_uv':(u,v),'cap_uv':(cu,cv),'cap_regions':u+cu*cv,'manual_count':0}
