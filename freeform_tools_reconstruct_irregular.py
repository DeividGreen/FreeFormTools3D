"""Conservative first organic irregular-region reconstruction.
A rectangular compatible support is completed using existing neighbouring faces
only as mathematical references. Only the original selection is replaced.
No extrapolation, no interior holes, no T-junctions or periodic wrap.
"""
import math
import numpy as np
from freeform_tools_reconstruct_grid import lattice, DIRS, coverage, uv
from freeform_tools_reconstruct_core import _mapping, _topology_index
from freeform_tools_crease_core import angle
from freeform_tools_uv_boundary import rectangular_boundary


def boundary_loop(cells):
    """CCW grid-cell perimeter, preserving every unit segment; reject holes/pinches."""
    cells=set(cells);edges=set()
    if not cells:raise ValueError('Región irregular vacía.')
    for i,j in cells:
        q=((i,j),(i+1,j),(i+1,j+1),(i,j+1))
        for a,b in zip(q,q[1:]+q[:1]):
            if (b,a) in edges:edges.remove((b,a))
            else:edges.add((a,b))
    nexts={};incoming=set()
    for a,b in edges:
        if a in nexts or b in incoming:raise ValueError('Región irregular: contorno con contacto puntual o ramificación.')
        nexts[a]=b;incoming.add(b)
    start=min(nexts);loop=[start];p=start
    for _ in edges:
        p=nexts[p]
        if p==start:break
        loop.append(p)
    if p!=start or len(loop)!=len(edges):raise ValueError('Región irregular: no se admiten huecos interiores ni contornos múltiples.')
    if sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(loop,loop[1:]+loop[:1]))!=2*len(cells):raise ValueError('Región irregular: perímetro inconsistente.')
    return loop


def complete_region(cad,fs,ids,edges,internal,tol,crest_limit,rim_limit,policy=None):
    policy=policy or {}
    eps=policy.get("uv_eps",1e-7);max_cells=policy.get("max_cells",36)
    from freeform_tools_reconstruct_reparam import mapped
    join=min(rim_limit,tol*.25)
    local,nx,ny,crest=lattice(cad,[fs[i] for i in ids],[edges[j] for j in internal],crest_limit,3,True,join,allow_irregular=True,policy=policy)
    selected=set(local);boundary_loop(selected)
    if nx*ny>max_cells:raise ValueError("Región irregular: el soporte rectangular supera el presupuesto de %d celdas."%max_cells)
    cells={pos:(f,m,ids[i]) for pos,(f,m,i) in local.items()}
    lookup=_topology_index(edges,cad.same,getattr(cad,'topology_key',None));owners=[[] for _ in edges]
    for i,f in enumerate(fs):
        for e in cad.face_edges(f):
            k=lookup(e)
            if k is None:raise ValueError('Región irregular: arista sin correspondencia.')
            if i not in owners[k]:owners[k].append(i)
    links=[{} for _ in fs]
    for e,own in zip(edges,owners):
        if len(own)==2:
            i,j=own;links[i].setdefault(j,[]).append(e);links[j].setdefault(i,[]).append(e)
    used=set(ids)
    def compatible(f,m,g,n,es,side):
        if not es or not coverage(cad,f,m,es,side,eps) or not coverage(cad,g,n,es,side^1,eps):return False
        return max(np.linalg.norm(m(*uv(side,t))-n(*uv(side^1,t))) for t in np.linspace(0,1,129))<=join
    while len(cells)<nx*ny:
        proposals=[]
        for pos in sorted(set((i,j) for i in range(nx) for j in range(ny))-set(cells)):
            adjacent=[]
            for side,(di,dj) in enumerate(DIRS):
                q=(pos[0]+di,pos[1]+dj)
                if q in cells:adjacent.append((side^1,cells[q]))
            if not adjacent:continue
            side,(f,m,i)=adjacent[0];candidates=[]
            for j,es in links[i].items():
                if j in used or not coverage(cad,f,m,es,side,eps):continue
                g=fs[j]
                if not (rectangular_boundary(cad,g,eps) or cad.rectangular(g)):continue
                for r in range(4):
                    for flip in (False,True):
                        try:n=mapped(cad,g,r,flip,policy)
                        except ValueError:continue
                        if not all(compatible(h,o,g,n,links[k].get(j),s) for s,(h,o,k) in adjacent):continue
                        angles=[angle(cad,[h,g],e) for s,(h,o,k) in adjacent for e in links[k][j]]
                        if any(a is None or not math.isfinite(a) or a>crest_limit for a in angles):continue
                        candidates.append((g,n,j,max(angles,default=0.)))
            if len(candidates)==1:proposals.append((pos,candidates[0]))
        if not proposals:raise ValueError('Región irregular: no se puede completar un soporte UV compatible con las caras vecinas existentes.')
        pos,(g,n,j,a)=proposals[0];cells[pos]=(g,n,j);used.add(j);crest=max(crest,a)
    # Verify all contacts, including those created by completing the support.
    for pos,(f,m,i) in cells.items():
        for side,(di,dj) in enumerate(DIRS):
            q=(pos[0]+di,pos[1]+dj)
            if q not in cells:continue
            g,n,j=cells[q]
            if not compatible(f,m,g,n,links[i].get(j),side):raise ValueError('Región irregular: soporte con unión UV incompatible.')
    return (cells,nx,ny,crest),selected


def trim_candidate(cad,out,cells,breaks,selected,rim_limit,tangent_limit):
    """Verify true selected perimeter, including concave sides inside support."""
    a,b,c,d=cad.bounds_uv(out);U,V=breaks;rim=0.;tangent=0.
    def coords(x,y):return a+(b-a)*x,c+(d-c)*y
    h=1e-6
    for i,j in sorted(selected):
        _,m,_=cells[i,j]
        for side,(di,dj) in enumerate(DIRS):
            if (i+di,j+dj) in selected:continue
            for t in np.linspace(0,1,129):
                x,y=uv(side,float(t));gx=U[i]+x*(U[i+1]-U[i]);gy=V[j]+y*(V[j+1]-V[j]);u,v=coords(gx,gy)
                e=float(np.linalg.norm(m(x,y)-cad.point(out,u,v)))
                if not math.isfinite(e):raise ValueError('Región irregular: perímetro no finito.')
                rim=max(rim,e)
                if 0<t<1:
                    du=m(min(1.,x+h),y)-m(max(0.,x-h),y);dv=m(x,min(1.,y+h))-m(x,max(0.,y-h));normal=np.cross(du,dv);n=np.asarray(cad.normal(out,u,v),float);norm=np.linalg.norm(normal)*np.linalg.norm(n)
                    if not math.isfinite(norm) or norm<=1e-25:raise ValueError('Región irregular: tangencia degenerada.')
                    tangent=max(tangent,math.degrees(math.acos(float(np.clip(abs(normal@n)/norm,0.,1.)))))
    if rim>rim_limit or tangent>tangent_limit:raise ValueError('Región irregular: perímetro %.6g mm (límite %.6g); tangencia %.6g° (límite %.6g).'%(rim,rim_limit,tangent,tangent_limit))
    loop=[coords(U[i],V[j]) for i,j in boundary_loop(selected)]
    patch=cad.trim_region(out,loop)
    if len(cad.wires(patch))!=1:raise ValueError('Región irregular: el recorte no produjo un contorno único.')
    # Verify selected and excluded cell interiors against the actual CAD trim.
    for i,j in cells:
        for x in (.2,.5,.8):
            for y in (.2,.5,.8):
                u,v=coords(U[i]+x*(U[i+1]-U[i]),V[j]+y*(V[j+1]-V[j]))
                if bool(cad.in_domain(patch,u,v))!=((i,j) in selected):raise ValueError('Región irregular: el recorte no conserva la máscara de selección.')
                if (i,j) in selected and np.linalg.norm(np.asarray(cad.point(patch,u,v))-cad.point(out,u,v))>1e-8:raise ValueError('Región irregular: el recorte alteró la superficie de soporte.')
    return patch,rim,tangent
