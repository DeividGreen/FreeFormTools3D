"""Minimum-area triangulation of a spatial boundary polygon.

Dynamic programming over the ordered rim; O(n^3) arithmetic, O(n^2)
storage. No projection, new vertices, or alteration of existing facets.
The triangulation is only a proposal: exact geometry and rim provenance
must be checked by the caller before accepting a patch.
"""
import time
import numpy as np

def minimum_area_disk(p,loop,deadline,edge_weight=0.):
    loop=np.asarray(loop,dtype=int);x=p[loop];n=len(x)
    if n<3 or len(np.unique(loop))!=n:raise ValueError('Not a simple rim.')
    # Resource guard, not a geometric acceptance threshold. Native closure
    # remains available for exceptionally large rims.
    if n*n*16>64*1024*1024:raise ValueError('Spatial triangulation memory budget.')
    cost=np.full((n,n),np.inf);choice=np.full((n,n),-1,dtype=int)
    for i in range(n-1):cost[i,i+1]=0.
    for span in range(2,n):
        if time.monotonic()>deadline:raise TimeoutError('Spatial triangulation time budget.')
        for i in range(n-span):
            j=i+span;k=np.arange(i+1,j)
            u=x[k]-x[i];v=x[j]-x[i];w=x[j]-x[k]
            area=np.linalg.norm(np.cross(u,v),axis=1)*.5
            longest=np.maximum(np.maximum(np.einsum('ij,ij->i',u,u),np.einsum('ij,ij->i',w,w)),v@v)
            val=cost[i,k]+cost[k,j]+area
            if edge_weight:
                val+=edge_weight*(np.linalg.norm(u,axis=1)+np.linalg.norm(w,axis=1))
            val[area*2<=np.finfo(float).eps*longest]=np.inf
            t=int(np.argmin(val))
            cost[i,j]=val[t];choice[i,j]=k[t]
    if not np.isfinite(cost[0,n-1]):raise ValueError('No nondegenerate spatial triangulation.')
    out=[];stack=[(0,n-1)]
    while stack:
        i,j=stack.pop()
        if j-i<2:continue
        k=int(choice[i,j]);out.append([loop[i],loop[k],loop[j]])
        stack.extend(((i,k),(k,j)))
    return np.asarray(out,dtype=int)

def close_spatial_rims(p,f,r,deadline,log,progress=None):
    from freeform_tools_mesh_progressive import simple_loops,orient_partial
    from freeform_tools_mesh_repair import validate_boundary_additions
    from freeform_tools_mesh_inspect import inspect
    out=f;filled=0
    for loop in simple_loops(r.defects['open_edges'][1]):
        if progress:progress("Cierre de contornos espaciales")
        if time.monotonic()>deadline:break
        # Planar simple polygons use existing planar closure first. Do not
        # cap coplanar nested domains with independent disks.
        x=p[loop];c=x.mean(0);_,s,v=np.linalg.svd(x-c,full_matrices=False)
        if s[-1]<=max(1e-10,s[0]*1e-7):continue
        # Try area optimum, then mild edge regularization measured in units
        # of the local rim sampling, not fixed model dimensions.
        scale=float(np.median(np.linalg.norm(x-np.roll(x,1,axis=0),axis=1)))
        for weight in (0.,.05*scale):
            try:
                add=minimum_area_disk(p,loop,deadline,weight)
                g=np.vstack((out,add))
                # Validate each disk against entire accumulated surface;
                # a rejected patch cannot poison other independent rims.
                validate_boundary_additions(inspect(p,out),p,g)
                out=g;filled+=len(add);break
            except (ValueError,RuntimeError) as exc:log('Spatial rim (%d edges): %s'%(len(loop),exc))
            except TimeoutError:return p,out,filled
    if filled:p,out=orient_partial(p,out)
    return p,out,filled
