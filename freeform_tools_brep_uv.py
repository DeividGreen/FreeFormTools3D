"""Constrained LSCM and regularized XYZ tensor-product fitting on a mesh disk.

The initial integration uses the existing four straight, shared boundary chains.
SciPy is optional; no network or new mandatory dependencies. No global projection.
"""
import numpy as np


def parameterize(points, faces, boundary_ids, boundary_uv):
    from scipy import sparse
    from scipy.sparse.linalg import spsolve, lsqr
    p = np.asarray(points, float); f = np.asarray(faces, int)
    ids = np.asarray(boundary_ids, int); fixed = np.asarray(boundary_uv, float)
    n = len(p)
    if n > 30000: raise ValueError('UV region exceeds bounded fitting budget (30000 vertices).')
    if len(np.unique(ids)) != len(ids): raise ValueError('Repeated UV boundary vertex.')
    # Check oriented disk incidence, including the exact supplied boundary.
    directed = f[:,[0,1,1,2,2,0]].reshape(-1,2)
    edges, inverse, counts = np.unique(np.sort(directed,axis=1),axis=0,return_inverse=True,return_counts=True)
    if counts.max()>2 or n-len(edges)+len(f)!=1:
        raise ValueError('UV region is not a topological disk.')
    actual = edges[counts==1]
    expected = np.sort(np.column_stack((ids,np.roll(ids,-1))),axis=1)
    if set(map(tuple,actual)) != set(map(tuple,expected)):
        raise ValueError('UV boundary differs from region boundary.')
    orientation = np.bincount(inverse,weights=np.where(directed[:,0]<directed[:,1],1.,-1.))
    if np.any(orientation[counts==2]!=0): raise ValueError('Inconsistent UV source orientation.')
    interior = np.setdiff1d(np.arange(n),ids)
    a,b,c = p[f].transpose(1,0,2)
    e1,e2=b-a,c-a
    length=np.linalg.norm(e1,axis=1); cross=np.linalg.norm(np.cross(e1,e2),axis=1)
    if np.any(length<=0) or np.any(cross<=0): raise ValueError('Degenerate UV input triangle.')
    x=np.einsum('ij,ij->i',e1,e2)/length; y=cross/length
    # Gradients of barycentric shape functions in each triangle's local frame.
    dx=np.column_stack((-1/length,1/length,np.zeros(len(f))))
    dy=np.column_stack(((x/length-1)/y,-x/(length*y),1/y))
    w=np.sqrt(cross*.5)[:,None]; dx*=w; dy*=w
    rows=np.repeat(np.arange(len(f)),3); cols=f.ravel()
    Gx=sparse.coo_matrix((dx.ravel(),(rows,cols)),shape=(len(f),n)).tocsr()
    Gy=sparse.coo_matrix((dy.ravel(),(rows,cols)),shape=(len(f),n)).tocsr()
    C=sparse.bmat([[Gx,-Gy],[Gy,Gx]],format='csr')
    locked=np.r_[ids,ids+n]; free=np.r_[interior,interior+n]
    z=np.zeros(2*n); z[locked]=fixed.T.ravel()
    def valid(uv):
        if not np.isfinite(uv).all() or uv.min() < -1e-10 or uv.max() > 1+1e-10: return False
        a,b,c=uv[f].transpose(1,0,2); d=b-a; e=c-a
        return bool(np.all(d[:,0]*e[:,1]-d[:,1]*e[:,0]>1e-14))
    if len(free):
        sol=lsqr(C[:,free],-(C[:,locked]@z[locked]),atol=1e-9,btol=1e-9,iter_lim=600)
        z[free]=sol[0]
    uv=z.reshape(2,n).T.copy()
    if valid(uv): return np.clip(uv,0,1),'constrained LSCM'
    # Positive-weight Tutte map with convex boundary; reject degeneracy too.
    u,v=edges.T
    A=sparse.coo_matrix((np.ones(2*len(edges)),(np.r_[u,v],np.r_[v,u])),shape=(n,n)).tocsr()
    L=sparse.diags(np.asarray(A.sum(axis=1)).ravel())-A
    uv=np.zeros((n,2)); uv[ids]=fixed
    if len(interior): uv[interior]=spsolve(L[interior][:,interior],-(L[interior][:,ids]@fixed))
    if not valid(uv): raise ValueError('UV parameterization has inverted or degenerate triangles.')
    return np.clip(uv,0,1),'positive-weight harmonic'


def fit_disk(model, ids, edges, area, normals):
    from freeform_tools_brep_freeform import _outline, _basis, _controls, _regularizer, Spline
    from freeform_tools_spline_math import knot_data
    corners,sides,owners,incident=_outline(model,edges)
    verts,inv=np.unique(model.faces[ids],return_inverse=True)
    p=model.points[verts]; f=inv.reshape(-1,3)
    square=np.array([[0,0],[1,0],[1,1],[0,1]],float)
    border=[]; b_uv=[]
    for i,side in enumerate(sides):
        d=corners[(i+1)%4]-corners[i]
        if d@d<=1e-20: raise ValueError('Degenerate UV boundary.')
        t=np.clip((model.points[side]-corners[i])@d/(d@d),0,1)
        t[0],t[-1]=0,1
        border.extend(np.searchsorted(verts,side[:-1])); b_uv.extend(square[i]+t[:-1,None]*(square[(i+1)%4]-square[i]))
    uv,method=parameterize(p,f,border,b_uv)
    tri=p[f]; uvtri=uv[f]; centers=tri.mean(axis=1); cuv=uvtri.mean(axis=1)
    weights=np.bincount(f.ravel(),weights=np.repeat(area[ids],3))/3
    w=np.r_[weights,area[ids]]; w/=w.sum()
    samples=np.vstack((uv,cuv)); xyz=np.vstack((p,centers))
    if len(w)>8192:
        pick=np.searchsorted(np.cumsum(w),(np.arange(8192)+.5)/8192)
        samples,xyz,w=samples[pick],xyz[pick],np.full(8192,1./8192)
    mids=((tri+np.roll(tri,1,axis=1))*.5).reshape(-1,3)
    miduv=((uvtri+np.roll(uvtri,1,axis=1))*.5).reshape(-1,2)
    checks=np.vstack((p,centers,mids)); coords=np.vstack((uv,cuv,miduv))
    origin=corners[0]; a,b,c,d=corners-origin
    def base(q):
        u,v=q[:,0:1],q[:,1:2]
        return origin+u*b+v*d+u*v*(c-b-d)
    residual=xyz-base(samples)
    normal=np.cross(corners[2]-corners[0],corners[3]-corners[1]); length=np.linalg.norm(normal)
    if length<=1e-12: raise ValueError('Degenerate UV corner normal.')
    normal/=length
    for n in (4,6,8,10,12,16):
        if (n-2)**2>len(p): continue
        k=knot_data(n)[2]; knots=(k,k)
        mask=np.zeros((n,n),bool); mask[1:-1,1:-1]=True
        u,v=(_basis(t,k) for t in samples.T)
        design=(u[:,1:-1,None]*v[:,None,1:-1]).reshape(len(u),-1)
        penalty=_regularizer(n,mask,knots)
        system=(design.T*w)@design+(2e-6/(n-2)**2)*(penalty.T@penalty)+np.eye(mask.sum())*1e-12
        control=np.linalg.solve(system,(design.T*w)@residual)
        g=_controls(k); grid=np.stack(np.meshgrid(g,g,indexing='ij'),axis=-1).reshape(-1,2)
        net=base(grid).reshape(n,n,3); net[mask]+=control
        if not np.isfinite(net).all(): continue
        def evaluate(q):
            x,y=(_basis(t,k) for t in q.T)
            return np.einsum('bi,ijc,bj->bc',x,net,y,optimize=True)
        errors=[]
        for start in range(0,len(coords),4096):
            sl=slice(start,start+4096)
            err=np.linalg.norm(evaluate(coords[sl])-checks[sl],axis=1)
            if not np.isfinite(err).all() or err.max()>model.settings.organic_tolerance: break
            errors.append(err)
        else:
            # Keep the existing graph orientation guard in this first beta.
            # Check both the source correspondence and a uniform UV grid.
            grid=np.stack(np.meshgrid(np.linspace(0,1,17),np.linspace(0,1,17),indexing='ij'),axis=-1).reshape(-1,2)
            ix=np.linspace(0,len(cuv)-1,min(len(cuv),2048),dtype=int)
            q=np.vstack((grid,cuv[ix])); h=1e-5
            du=evaluate(np.clip(q+[h,0],0,1))-evaluate(np.clip(q-[h,0],0,1))
            dv=evaluate(np.clip(q+[0,h],0,1))-evaluate(np.clip(q-[0,h],0,1))
            nn=np.cross(du,dv); mag=np.linalg.norm(nn,axis=1)
            if np.any(mag<=1e-20): continue
            nn/=mag[:,None]
            if np.min(nn@normal)<=1e-4 or np.min(np.einsum('ij,ij->i',nn[len(grid):],normals[ids][ix]))<=0: continue
            errors=np.concatenate(errors); peak=int(np.argmax(errors))
            return Spline(net,knots,sides,normal,float(errors[peak]),float(np.sqrt(np.mean(errors**2))),checks[peak],(),method)
    raise ValueError('UV spline exceeds tolerance or orientation checks.')
