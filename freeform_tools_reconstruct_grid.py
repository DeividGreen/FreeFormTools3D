"""One tensor-product patch for a complete rectangular lattice of UV faces.
No intermediate sewing or BOP; original rim and tangent checks are mandatory.
"""
import math
from time import perf_counter
from functools import lru_cache
import numpy as np
from freeform_tools_crease_core import angle
from freeform_tools_smooth_local_core import degree_basis
from freeform_tools_reconstruct_core import _mapping, _oriented_data, _space, _check_tangent, _seam_angle, _topology_index

# side coordinates (u=0, u=1, v=0, v=1)
DIRS=((-1,0),(1,0),(0,-1),(0,1))

class GridMappingError(ValueError):
    """Incompatible or periodic mapping; exact merge may still work."""

class GridRimError(ValueError):
    """A sampled fit exceeds only the requested perimeter budget."""

class IncompleteGridError(ValueError):
    """Connected open lattice with unselected cells in its bounding rectangle."""

def uv(side,t):return ((0.,t),(1.,t),(t,0.),(t,1.))[side]

def coverage(cad,f,m,edges,side,eps=1e-7):
    a,b,c,d=cad.bounds_uv(f);intervals=[]
    for e in edges:
        q=np.asarray(cad.edge_uv(f,e,np.linspace(0,1,17)),float)
        x,y=(q[:,0]-a)/(b-a),(q[:,1]-c)/(d-c)
        u,v=((x,y),(y,1-x),(1-x,1-y),(1-y,x))[m.rotation]
        if m.flip:v=1-v
        fixed,t=(u,v) if side<2 else (v,u)
        if not np.isfinite(q).all() or np.max(abs(fixed-side%2))>eps or min(t)<-eps or max(t)>1+eps:return False
        intervals.append((min(t),max(t)))
    end=0.
    for lo,hi in sorted(intervals):
        if abs(lo-end)>eps or hi<=lo:return False
        end=hi
    return bool(intervals) and abs(end-1.)<=eps

from freeform_tools_uv_boundary import rectangular_boundary


def lattice(cad,faces,edges,crest_limit,minimum=3,organic=False,join_limit=4e-8,allow_irregular=False,policy=None):
    policy=policy or {}
    eps=policy.get("uv_eps",1e-7); max_cells=policy.get("max_cells",36)
    from freeform_tools_reconstruct_reparam import mapped
    def make(f,r,flip=False):return mapped(cad,f,r,flip,policy)
    if not minimum<=len(faces)<=max_cells:raise ValueError("Retícula B-spline: tamaño fuera del presupuesto de %d caras."%max_cells)
    if not all((organic and rectangular_boundary(cad,f,eps)) or cad.rectangular(f) for f in faces):raise ValueError('Retícula: solo parches rectangulares UV sin agujeros ni polos.')
    lookup=_topology_index(edges,cad.same,getattr(cad,'topology_key',None));owners=[[] for e in edges]
    for i,f in enumerate(faces):
        for e in cad.face_edges(f):
            j=lookup(e)
            if j is not None and i not in owners[j]:owners[j].append(i)
    links=[{} for f in faces];crest=0.
    for e,own in zip(edges,owners):
        if len(own)!=2:raise ValueError('Retícula: arista interna no manifold.')
        i,j=own;links[i].setdefault(j,[]).append(e);links[j].setdefault(i,[]).append(e)
        a=angle(cad,[faces[i],faces[j]],e)
        if a is None or not math.isfinite(a):raise ValueError('No se pudo medir una cresta interna.')
        crest=max(crest,a)
    if crest>crest_limit:raise ValueError('Cresta interna medida %.6g°; máximo autorizado %.6g°.'%(crest,crest_limit))
    placed={0:((0,0),make(faces[0],0))};todo=[0];occupied={(0,0):0}
    while todo:
        i=todo.pop(0);pos,m=placed[i]
        for j,es in links[i].items():
            sides=[k for k in range(4) if coverage(cad,faces[i],m,es,k,eps)]
            if len(sides)!=1:raise ValueError('Retícula: los vecinos deben compartir un lado UV completo; no se admiten uniones en T internas.')
            k=sides[0];target=tuple(a+b for a,b in zip(pos,DIRS[k]));other=k^1
            def compatible(n):
                return coverage(cad,faces[j],n,es,other,eps) and max(np.linalg.norm(m(*uv(k,t))-n(*uv(other,t))) for t in np.linspace(0,1,129 if organic else 65))<=join_limit
            if j in placed:
                if placed[j][0]!=target or not compatible(placed[j][1]):raise GridMappingError('Retícula: ciclo UV incompatible o periódico.')
                continue
            if target in occupied:raise ValueError('Retícula: superposición de celdas.')
            n=None
            for r in range(4):
                if n is not None:break
                for flip in (False,True):
                    try:
                        base=_mapping(faces[j],cad,r,flip)
                        if not coverage(cad,faces[j],base,es,other,eps):continue
                        candidate=make(faces[j],r,flip) if policy.get('reparam') else base
                        if compatible(candidate):n=candidate;break
                    except ValueError:continue
            if n is None:raise GridMappingError('Retícula: parametrización incompatible en un lado compartido.')
            placed[j]=(target,n);occupied[target]=j;todo.append(j)
    if len(placed)!=len(faces):raise ValueError('Retícula desconectada.')
    lo=np.min(list(occupied),axis=0);hi=np.max(list(occupied),axis=0);nx,ny=map(int,hi-lo+1)
    if nx*ny!=len(faces) and not allow_irregular:raise IncompleteGridError('Retícula incompleta: selecciona un rectángulo sin huecos.')
    cells={tuple(np.array(pos)-lo):(faces[i],m,i) for i,(pos,m) in placed.items()}
    for (i,j),(_,_,a) in cells.items():
        for di,dj in DIRS:
            other=cells.get((i+di,j+dj))
            if other is not None and other[2] not in links[a]:raise ValueError('Retícula: falta una unión topológica interior.')
    return cells,nx,ny,crest

def axis_breaks(cells,nx,ny,axis,weighted):
    n,m=(nx,ny) if axis==0 else (ny,nx)
    # The uniform fallback must span every cell, not just the first.
    widths=[1.] if weighted else [1.]*n
    if weighted:
        h=1e-5
        for i in range(n-1):
            ratios=[]
            for j in range(m):
                A=cells[(i,j) if axis==0 else (j,i)][1];B=cells[(i+1,j) if axis==0 else (j,i+1)][1]
                for t in np.linspace(0,1,9):
                    def sample(M,x):return M(x,t) if axis==0 else M(t,x)
                    a=np.linalg.norm(3*sample(A,1)-4*sample(A,1-h)+sample(A,1-2*h));b=np.linalg.norm(-3*sample(B,0)+4*sample(B,h)-sample(B,2*h))
                    if min(a,b)>1e-15:ratios.append(b/a)
            if not ratios:raise ValueError('Retícula: velocidad paramétrica degenerada.')
            widths.append(widths[-1]*float(np.clip(np.median(ratios),.02,50)))
    out=np.r_[0.,np.cumsum(widths)];out/=out[-1]
    if min(np.diff(out))<1e-6:raise ValueError('Retícula: intervalo paramétrico demasiado pequeño.')
    return out

def locate(t,breaks):
    i=min(len(breaks)-2,max(0,int(np.searchsorted(breaks,t,side='right')-1)))
    return i,float(np.clip((t-breaks[i])/(breaks[i+1]-breaks[i]),0,1))

def native(cad,cells,breaks,refine,organic=False):
    if any(getattr(m,"warped",False) for _,m,_ in cells.values()):return None
    data={ij:_oriented_data(cad,f,m) for ij,(f,m,_) in cells.items()}
    if any(x is None for x in data.values()):return None
    spaces=[]
    for axis,b in enumerate(breaks):
        p=max(3,max(d[axis][2] for d in data.values()))
        if p>20:return None
        entries={0.:p+1,1.:p+1}
        for x in b[1:-1]:entries[float(x)]=p-1
        if refine:
            for i,x in enumerate(b[1:-1],1):
                for k in (x-refine*(x-b[i-1]),x+refine*(b[i+1]-x)):entries[float(k)]=p-1
        for ij,d in data.items():
            k,m,deg=d[axis];i=ij[axis]
            for x,mult in zip(k,m):
                if not 1e-12<x<1-1e-12:continue
                x=float(b[i]+(b[i+1]-b[i])*x);near=next((y for y in entries if abs(y-x)<1e-12),x)
                entries[near]=max(entries.get(near,0),int(mult)+p-deg)
        space=_space(entries,p)
        if space is None:return None
        spaces.append(space)
    if all(d[2] is None for d in data.values()):return (*spaces,None)
    def w(ij,u,v):
        d=data[ij]
        if d[2] is None:return np.ones((len(u),len(v)))
        return degree_basis(*d[0][:2],u,d[0][2])@d[2]@degree_basis(*d[1][:2],v,d[1][2]).T
    factors={(0,0):1.};todo=[(0,0)];t=np.linspace(0,1,65)
    while todo:
        ij=todo.pop(0)
        for side,(di,dj) in enumerate(DIRS):
            q=(ij[0]+di,ij[1]+dj)
            if q not in data:continue
            def side_w(k,s):return w(k,[float(s%2)],t).ravel() if s<2 else w(k,t,[float(s%2)]).ravel()
            a,b=side_w(ij,side),side_w(q,side^1)
            if min(a.min(),b.min())<=0:return None
            r=a/b;f=float(np.median(r))*factors[ij]
            # In organic mode, nearly proportional weights may be fitted rather
            # than copied exactly. This is only a candidate-generation rule:
            # actual geometric residual, tangent, sewing and BOP stay mandatory.
            if not np.allclose(r*factors[ij],f,rtol=1e-4 if organic else 1e-10,atol=1e-12):return None
            if q in factors:
                if not np.isclose(f,factors[q],rtol=1e-4 if organic else 1e-10,atol=1e-12):return None
            else:factors[q]=f;todo.append(q)
    def denominator(u,v):
        out=np.empty((len(u),len(v)))
        us=[locate(x,breaks[0]) for x in u];vs=[locate(y,breaks[1]) for y in v]
        for k,l in data:
            ii=[i for i,(a,_) in enumerate(us) if a==k];jj=[j for j,(b,_) in enumerate(vs) if b==l]
            if ii and jj:out[np.ix_(ii,jj)]=factors[k,l]*w((k,l),[us[i][1] for i in ii],[vs[j][1] for j in jj])
        return out
    return (*spaces,denominator)

def fit_interior(at,p,ku,mu,kv,mv,du,dv,u,v):
    """Fit interior only; keep boundary poles and first derivative rows fixed."""
    us=np.unique(np.r_[u,np.linspace(0,1,min(97,3*len(u)))])
    vs=np.unique(np.r_[v,np.linspace(0,1,min(97,3*len(v)))])
    a=degree_basis(ku,mu,us,du);b=degree_basis(kv,mv,vs,dv)
    fixed=p.copy();fixed[2:-2,2:-2]=0.
    q=np.array([[at(x,y) for y in vs] for x in us])-np.einsum('ia,abc,jb->ijc',a,fixed,b,optimize=True)
    ai=np.linalg.pinv(a[:,2:-2],rcond=1e-10);bi=np.linalg.pinv(b[:,2:-2],rcond=1e-10)
    out=fixed.copy();out[2:-2,2:-2]=np.einsum('ia,abc,jb->ijc',ai,q,bi,optimize=True)
    return out if np.isfinite(out).all() else p


def shared_support_candidate(cad,cells,nx,ny,edges,crest,tol,rim_limit):
    """Re-use a single identical, nonperiodic spline underlying a full UV grid.

    This is not a sampled guess of equivalence: the adapter compares the
    complete native spline definition.  Check the rectangular tiling, actual
    face samples and 3D external edges before passing to the usual validator.
    """
    signature=getattr(cad,'spline_support_signature',None)
    if signature is None:return None
    f0=cells[0,0][0];key=signature(f0)
    if key is None:return None
    boxes={}
    for ij,(f,m,_) in cells.items():
        if m.rotation!=0 or m.flip or getattr(m,"warped",False) or signature(f)!=key:return None
        if cad.orientation_sign(f)!=cad.orientation_sign(f0):return None
        boxes[ij]=np.asarray(cad.bounds_uv(f),float)
    all_bounds=np.array(list(boxes.values()))
    a,b,c,d=map(float,(all_bounds[:,0].min(),all_bounds[:,1].max(),all_bounds[:,2].min(),all_bounds[:,3].max()))
    if not np.isfinite([a,b,c,d]).all() or min(b-a,d-c)<=0:return None
    # Every row/column must occupy the same interval on the shared support.
    eps=np.array([b-a,b-a,d-c,d-c])*1e-9
    ub=[a]+[float(boxes[i,0][1]) for i in range(nx-1)]+[b]
    vb=[c]+[float(boxes[0,j][3]) for j in range(ny-1)]+[d]
    if min(np.diff(ub))<=0 or min(np.diff(vb))<=0:return None
    for (i,j),box in boxes.items():
        if np.any(abs(box-np.array([ub[i],ub[i+1],vb[j],vb[j+1]]))>eps):return None
    out=cad.full_patch(f0,(a,b,c,d));actual=np.array(cad.bounds_uv(out))
    if np.any(abs(actual-np.array([a,b,c,d]))>eps):return None
    err=rim=ang=0.;samples=0
    for (i,j),(f,m,_) in cells.items():
        lo,hi,bot,top=boxes[i,j];data=cad.native_relief_data(f,(lo,hi,bot,top))
        if data is None:return None
        axes=[]
        for k,L,H in ((0,lo,hi),(1,bot,top)):
            vals=np.unique(np.r_[L,H,np.linspace(L,H,17),[x for x in data[k][0] if L<x<H]])
            axes.append(np.unique(np.r_[vals,(vals[:-1]+vals[1:])/2]))
        if len(axes[0])*len(axes[1])>50000:return None
        for x in axes[0]:
            u=ub[i]+(ub[i+1]-ub[i])*(x-lo)/(hi-lo)
            for y in axes[1]:
                v=vb[j]+(vb[j+1]-vb[j])*(y-bot)/(top-bot)
                r=float(np.linalg.norm(np.asarray(cad.point(f,x,y))-cad.point(out,u,v)))
                if not math.isfinite(r):return None
                err=max(err,r);samples+=1
                if (i==0 and x==lo) or (i==nx-1 and x==hi) or (j==0 and y==bot) or (j==ny-1 and y==top):rim=max(rim,r)
        # Also compare the actual boundary curves (prior sewing may have
        # introduced small differences from the underlying support).
        for e in cad.face_edges(f):
            if any(cad.same(e,h) for h in edges):continue
            ts=np.linspace(0,1,65);pts=np.asarray(cad.edge_samples(e,ts));uvs=np.asarray(cad.edge_uv(f,e,ts))
            for pt,(x,y) in zip(pts,uvs):
                u=ub[i]+(ub[i+1]-ub[i])*(x-lo)/(hi-lo);v=vb[j]+(vb[j+1]-vb[j])*(y-bot)/(top-bot)
                r=float(np.linalg.norm(pt-cad.point(out,u,v)))
                if not math.isfinite(r):return None
                rim=max(rim,r)
                n0=np.asarray(cad.normal(f,x,y));n1=np.asarray(cad.normal(out,u,v));den=np.linalg.norm(n0)*np.linalg.norm(n1)
                if not math.isfinite(den) or den<1e-25:return None
                ang=max(ang,math.degrees(math.acos(float(np.clip(abs(n0@n1)/den,0,1)))))
    if err>tol or rim>rim_limit or ang>1.:return None
    data=cad.native_relief_data(out,cad.bounds_uv(out))
    if data is None:return None
    return (out,err,rim,max(sum(m)-p-1 for k,m,p in data[:2]),ang,'orgánica: reutilización del soporte B-spline común %d×%d'%(nx,ny),crest,crest,samples)


def fit_grid(cad,faces,edges,tol,crest_limit,accept_candidate,organic=False,rim_limit=4e-8,layout=None,trim_cells=None,adapt_group=None,policy=None):
    policy=policy or {}
    cells,nx,ny,crest=layout if layout is not None else lattice(cad,faces,edges,crest_limit,2 if organic else 3,organic,min(rim_limit,tol*.25) if organic else 4e-8,policy=policy)
    best=None;failures=[]
    tangent_limit=policy.get("tangent",1. if organic else .2)
    seam_limit=policy.get("seam",tangent_limit)
    deadline=policy.get("deadline",float("inf"))
    if organic and trim_cells is None:
        try:
            candidate=shared_support_candidate(cad,cells,nx,ny,edges,crest,tol,rim_limit)
            if candidate is not None:
                accept_candidate(candidate);return candidate
        except Exception as exc:
            failures.append('Soporte común: '+str(exc))
    for weighted in (True,False):
        try:breaks=[axis_breaks(cells,nx,ny,a,weighted) for a in (0,1)]
        except ValueError:
            if weighted:continue
            raise
        @lru_cache(maxsize=200000)
        def at(u,v):
            i,x=locate(u,breaks[0]);j,y=locate(v,breaks[1]);return cells[i,j][1](x,y)
        def attempts():
            if organic:
                # Try genuinely small cubic spaces first. Uniform simple knots
                # yield C2, including at the former patch boundaries.
                for n in (1,2,4,8):
                    spaces=[]
                    for b in breaks:
                        e={0.:4,1.:4,**{float(x):1 for x in b[1:-1]}}
                        for a,z in zip(b[:-1],b[1:]):e.update({float(x):1 for x in np.linspace(a,z,n+1)[1:-1]})
                        spaces.append(_space(e,3))
                    yield (*spaces,None,'orgánica: ajuste cúbico compacto')
            for r in (0.,.125,.03125,.0078125,.001953125,.00048828125,.0001220703125,.000030517578125,.00000762939453125):
                try:q=native(cad,cells,breaks,r,organic)
                except Exception:q=None
                if q is not None:yield (*q,'retícula: nudos originales' if not r else 'retícula: refinamiento local')
            for n in (2,4,8,16):
                spaces=[]
                for b in breaks:
                    e={0.:4,1.:4,**{float(x):2 for x in b[1:-1]}}
                    for a,z in zip(b[:-1],b[1:]):e.update({float(x):1 for x in np.linspace(a,z,n+1)[1:-1]})
                    spaces.append(_space(e,3))
                yield (*spaces,None,'retícula: ajuste adaptativo')
        for U,V,den,method in attempts():
            if perf_counter()>deadline:raise ValueError("Presupuesto de cálculo de región alcanzado.")
            if U is None or V is None:continue
            ku,mu,du,u,iu=U;kv,mv,dv,v,iv=V
            if len(u)*len(v)>20000:continue
            def verify(k,b):return np.unique(np.r_[k,b,[a+(z-a)*t for a,z in zip(k[:-1],k[1:]) for t in (.125,.25,.5,.75,.875)],np.linspace(0,1,65)])
            us,vs=verify(ku,breaks[0]),verify(kv,breaks[1])
            if len(us)*len(vs)>200000:continue
            q=np.array([[at(x,y) for y in v] for x in u]);weights=None
            if den is not None:
                w=den(u,v);weights=iu@w@iv.T
                if not np.isfinite(weights).all() or min(weights.ravel())<=0:continue
                q=q*w[:,:,None]
            p=np.einsum('ia,abc,jb->ijc',iu,q,iv,optimize=True)
            if weights is not None:p/=weights[:,:,None]
            # In compact polynomial spaces, solve an overdetermined least
            # squares problem for the interior. Keep the two outer layers of
            # poles fixed (boundary and first derivatives of the interpolant).
            if organic and 'compacto' in method and len(u)>4 and len(v)>4:
                p=fit_interior(at,p,ku,mu,kv,mv,du,dv,u,v)
            bu=degree_basis(ku,mu,us,du);bv=degree_basis(kv,mv,vs,dv)
            pred=np.einsum('ia,abc,jb->ijc',bu,p if weights is None else p*weights[:,:,None],bv,optimize=True)
            if weights is not None:pred/=(bu@weights@bv.T)[:,:,None]
            target=np.array([[at(x,y) for y in vs] for x in us]);d=np.linalg.norm(pred-target,axis=-1)
            err=float(d.max());rim=float(max(d[0].max(),d[-1].max(),d[:,0].max(),d[:,-1].max()))
            if not all(map(math.isfinite,(err,rim))):continue
            score=max(err/tol,rim/rim_limit)
            if best is None or score<best[0]:best=(score,err,rim,method)
            if err>tol or rim>rim_limit:continue
            try:
                out=cad.make_relief_patch(faces[0],p,ku,mu,kv,mv,du,dv,weights)
                a,b,c,e=cad.bounds_uv(out)
                for side,ts in enumerate((vs,vs,us,us)):
                    for t in np.union1d(ts,np.linspace(0,1,129)):
                        x,y=uv(side,t);rim=max(rim,float(np.linalg.norm(at(x,y)-cad.point(out,a+(b-a)*x,c+(e-c)*y))))
                if organic:
                    # at() chooses one side at an old internal seam. Check the
                    # CAD candidate against BOTH original supports there and
                    # every individual cell boundary, including outer corners.
                    for (i,j),(_,m,_) in cells.items():
                        for side in range(4):
                            exterior=((i==0,i==nx-1,j==0,j==ny-1)[side])
                            for t in np.linspace(0,1,65):
                                x,y=uv(side,float(t));gx=breaks[0][i]+x*(breaks[0][i+1]-breaks[0][i]);gy=breaks[1][j]+y*(breaks[1][j+1]-breaks[1][j]);r=float(np.linalg.norm(m(x,y)-cad.point(out,a+(b-a)*gx,c+(e-c)*gy)))
                                if not math.isfinite(r):raise ValueError('Desviación no finita en un borde original.')
                                err=max(err,r)
                                if exterior:rim=max(rim,r)
                if rim>rim_limit or err>tol:continue
                tangent=_check_tangent(cad,out,at)
                seam=max([0.]+[_seam_angle(cad,out,float(x)) for x in breaks[0][1:-1]])
                # Same check for V seams, with U and V interchanged.
                for y in breaks[1][1:-1]:
                    h=min(1e-7,y*.01,(1-y)*.01)
                    for x in np.linspace(.001,.999,33):
                        n0,n1=[np.array(cad.normal(out,a+(b-a)*x,c+(e-c)*z)) for z in (y-h,y+h)]
                        norm=np.linalg.norm(n0)*np.linalg.norm(n1)
                        if not math.isfinite(norm) or norm<=1e-25:raise ValueError('Tangencia interior degenerada.')
                        seam=max(seam,math.degrees(math.acos(float(np.clip(abs(n0@n1)/norm,0,1)))))
                if tangent>tangent_limit or seam>seam_limit:raise ValueError('Tangencia insuficiente: perímetro %.6g°, unión %.6g°.'%(tangent,seam))
                extra=None
                if adapt_group is not None:
                    from freeform_tools_reconstruct_neighbors import split_support,external_rim
                    rim=max(rim,external_rim(cad,out,cells,breaks,edges))
                    if rim>rim_limit:raise ValueError('Adaptación: perímetro 3D exterior %.6g mm supera el límite %.6g mm.'%(rim,rim_limit))
                    out,patches,details,join,tangent2=split_support(cad,out,cells,breaks,trim_cells,adapt_group,tol,tangent_limit,us,vs)
                    tangent=max(tangent,tangent2);extra=dict(patches=patches,details=details,join=join)
                    method_label='adaptación de banda vecina: '+method
                elif trim_cells is not None:
                    from freeform_tools_reconstruct_irregular import trim_candidate
                    out,trim_rim,trim_tangent=trim_candidate(cad,out,cells,breaks,trim_cells,rim_limit,tangent_limit)
                    rim=max(rim,trim_rim);tangent=max(tangent,trim_tangent)
                    method_label='región irregular recortada: '+method
                else:method_label=method
                if policy.get("reparam"):method_label+=" / longitud de arco"
                candidate=(out,err,rim,max(len(u),len(v)),tangent,method_label+' %d×%d'%(nx,ny),crest,seam,at.cache_info().hits)
                accept_candidate(candidate if extra is None else candidate+(extra,));return candidate
            except Exception as exc:
                failures.append(str(exc))
                if len(failures)>=policy.get("candidate_failures",3):raise ValueError('Retícula: candidatos rechazados:\n'+'\n'.join(failures))
        if np.allclose(breaks[0],np.linspace(0,1,nx+1),atol=1e-12,rtol=0) and np.allclose(breaks[1],np.linspace(0,1,ny+1),atol=1e-12,rtol=0):break
    detail='' if best is None else ' Mejor ajuste: interior %.6g mm; perímetro %.6g mm (límite %.6g); método: %s.'%(best[1],best[2],rim_limit,best[3])
    hint=''
    if organic and best is not None and best[1]<=tol and rim_limit<best[2]<=2e-6:
        hint=' El mejor ajuste supera el margen de perímetro solicitado; puedes autorizar hasta 0,000002 mm y recalcular (no garantiza cosido ni BOP).'
    raise (GridRimError if hint else ValueError)('Reconstrucción de retícula insuficiente.'+detail+hint+('\n'+'\n'.join(failures) if failures else '')+' Se conserva el original.')
