"""Opt-in reconstruction with a single complete adjacent UV strip.
The selected region becomes one face; the strip keeps one face per cell.
Only the common support moves, not the exterior of the enlarged region.
"""
import numpy as np
from freeform_tools_reconstruct_core import _topology_index, selected
from freeform_tools_reconstruct_grid import lattice, coverage
from freeform_tools_reconstruct_irregular import trim_candidate


def neighbor_layout(cad,s,fs,ids,edges,internal,tol,crest_limit,rim_limit):
    """Find one full, unambiguous strip of at most four rectangular neighbours."""
    join=min(rim_limit,tol*.25)
    cells,nx,ny,_=lattice(cad,[fs[i] for i in ids],[edges[j] for j in internal],crest_limit,2,True,join)
    lookup=_topology_index(edges,cad.same,getattr(cad,'topology_key',None));owners=[[] for _ in edges]
    for i,f in enumerate(fs):
        for e in cad.face_edges(f):
            k=lookup(e)
            if k is None:raise ValueError('Adaptación: arista sin correspondencia.')
            if i not in owners[k]:owners[k].append(i)
    chosen=set(ids);links={i:{} for i in ids}
    for e,own in zip(edges,owners):
        if len(own)!=2:continue
        for i,j in (own,own[::-1]):
            if i in chosen and j not in chosen:links[i].setdefault(j,[]).append(e)
    for side in range(4):
        boundary=[(i,j) for i,j in cells if (i==0,i==nx-1,j==0,j==ny-1)[side]]
        if len(boundary)>4 or len(ids)+len(boundary)>36:continue
        extra=[]
        for pos in sorted(boundary):
            f,m,k=cells[pos];i=ids[k]
            hits=[j for j,es in links[i].items() if coverage(cad,f,m,es,side)]
            if len(hits)!=1 or hits[0] in extra:break
            extra.append(hits[0])
        if len(extra)!=len(boundary):continue
        group=ids+extra
        try:
            _,_,_,inner=selected(cad,s,['Face%d'%(i+1) for i in group])
            layout=lattice(cad,[fs[i] for i in group],[edges[j] for j in inner],crest_limit,3,True,join)
        except ValueError:continue
        mask={pos for pos,(_,_,k) in layout[0].items() if k<len(ids)}
        # Never choose more than the single full strip, or a partial UV contact.
        if len(mask)!=len(ids) or len(layout[0])-len(mask)!=len(extra):continue
        return layout,mask,extra,group,inner
    raise ValueError('Adaptación: no se encontró una banda vecina UV completa compatible (hasta 4 caras).')


def external_rim(cad,support,cells,breaks,inner_edges):
    """Check actual external 3D curves, not only their surface supports."""
    a,b,c,d=cad.bounds_uv(support);U,V=breaks;worst=0.
    ts=np.linspace(0,1,65)
    for (i,j),(f,m,_) in cells.items():
        lo,hi,bot,top=cad.bounds_uv(f)
        for e in cad.face_edges(f):
            if any(cad.same(e,h) for h in inner_edges):continue
            points=np.asarray(cad.edge_samples(e,ts));uv=np.asarray(cad.edge_uv(f,e,ts))
            x,y=(uv[:,0]-lo)/(hi-lo),(uv[:,1]-bot)/(top-bot)
            u,v=((x,y),(y,1-x),(1-x,1-y),(1-y,x))[m.rotation]
            if m.flip:v=1-v
            gx=U[i]+u*(U[i+1]-U[i]);gy=V[j]+v*(V[j+1]-V[j])
            fitted=np.asarray([cad.point(support,a+(b-a)*q,c+(d-c)*r) for q,r in zip(gx,gy)])
            ds=np.linalg.norm(points-fitted,axis=1)
            if not np.isfinite(ds).all():raise ValueError('Adaptación: perímetro externo no finito.')
            worst=max(worst,float(ds.max()))
    return worst


def split_support(cad,support,cells,breaks,mask,group,tol,tangent_limit,us,vs):
    """Trim the same support into the main face and one face per neighbour.
    Interior seams may move within tol; external rim is checked by fit_grid.
    """
    main,join,tangent=trim_candidate(cad,support,cells,breaks,mask,tol,tangent_limit)
    a,b,c,d=cad.bounds_uv(support);U,V=breaks;patches=[];details={}
    for pos,(f,m,k) in sorted(cells.items()):
        if pos in mask:continue
        patch,rim,ang=trim_candidate(cad,support,cells,breaks,{pos},tol,tangent_limit)
        i,j=pos;u0,u1=U[i:i+2];v0,v1=V[j:j+2]
        # Include the fitter's knot-aware samples plus a cell-local grid.
        xx=np.unique(np.r_[np.linspace(0,1,17),(us[(us>=u0)&(us<=u1)]-u0)/(u1-u0)])
        yy=np.unique(np.r_[np.linspace(0,1,17),(vs[(vs>=v0)&(vs<=v1)]-v0)/(v1-v0)])
        if len(xx)*len(yy)>200000:raise ValueError('Adaptación: presupuesto de muestras superado.')
        ds=np.asarray([float(np.linalg.norm(m(x,y)-cad.point(support,a+(b-a)*(u0+x*(u1-u0)),c+(d-c)*(v0+y*(v1-v0))))) for x in xx for y in yy])
        err=float(ds.max())
        if not np.isfinite(ds).all() or err>tol:raise ValueError('Adaptación: desviación vecina superior al límite.')
        details['Face%d'%(group[k]+1)]={'error':max(err,rim),'angle':ang};patches.append(patch)
        tangent=max(tangent,ang)
    return main,patches,details,join,tangent
