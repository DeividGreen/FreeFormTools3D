"""Explicit, selected edge collapses in a closed straight-edged planar BRep."""
from collections import Counter, defaultdict
import numpy as np
from freeform_tools_solid_math import edges, orient
from freeform_tools_uv_planarity import contour_error, rings_for
from freeform_tools_general_edit_core import nearest, _index


def collision_map(points,rings,mobile,reference,tolerance=1e-6,selected=None):
    """Resolve only disjoint selected-to-unselected, edge-connected pairs.

    With a selection, mobile/reference define the axial snap, not the weld.
    Without a selection retain the strict single-pair API.
    No proximity welding of unrelated vertices or multi-vertex clusters.
    """
    p=np.asarray(points,float);rings=[tuple(r) for r in rings]
    if mobile==reference or not (0<=mobile<len(p) and 0<=reference<len(p)):
        raise ValueError('Referencias de fusión incorrectas.')
    moving={mobile} if selected is None else set(selected)
    if mobile not in moving or reference in moving:
        raise ValueError('El destino de la fusión debe estar fuera de la selección.')
    pair=tuple(sorted((mobile,reference)))
    links={tuple(sorted(e)) for r in rings for e in edges(r)}
    # The snap reference specifies a coordinate, not necessarily a weld target.
    # Keep the strict explicit-pair contract for callers without a selection.
    if selected is None:
        if np.linalg.norm(p[mobile]-p[reference])>=tolerance:
            raise ValueError('Los vértices deben coincidir en XYZ para fusionarlos.')
        if pair not in links:
            raise ValueError('Solo se fusionan dos vértices unidos por una arista.')
    mapping={};used=set()
    for i in range(len(p)):
        for j in np.flatnonzero(np.linalg.norm(p[:i]-p[i],axis=1)<tolerance):
            j=int(j)
            if selected is None and (j,i)!=pair:raise ValueError('Hay otras coincidencias de nodos; reduce el desplazamiento.')
            if (i in moving)==(j in moving):raise ValueError('Coincidencia ajena a una pareja móvil-destino: nodos %d y %d.'%(j+1,i+1))
            if (j,i) not in links:raise ValueError('Los nodos %d y %d coinciden, pero no están unidos por una arista.'%(j+1,i+1))
            if i in used or j in used:raise ValueError('Hay un grupo de más de dos nodos coincidentes; fusión no admitida.')
            a,b=(i,j) if i in moving else (j,i)
            mapping[a]=b;used.update((i,j))
    if not mapping:raise ValueError('No hay nodos seleccionados coincidentes en XYZ para fusionar.')
    return mapping


def collapse(points, rings, mobile, reference, tolerance=1e-6, selected=None):
    p=np.asarray(points,float);rings=[tuple(r) for r in rings]
    mapping=collision_map(p,rings,mobile,reference,tolerance,selected)
    keep=[i for i in range(len(p)) if i not in mapping];ids={i:k for k,i in enumerate(keep)}
    ids.update({a:ids[b] for a,b in mapping.items()})
    q=p[keep].copy();new=[];sources=[];flat=[]
    for f,r in enumerate(rings):
        loop=[]
        for i in r:
            j=ids[i]
            if not loop or loop[-1]!=j:loop.append(j)
        if len(loop)>1 and loop[0]==loop[-1]:loop.pop()
        if len(set(loop))!=len(loop):raise ValueError('La fusión produciría un contorno que se toca a sí mismo.')
        if len(loop)<3:continue # an incident face may vanish after edge collapses
        xyz=q[loop];sv=np.linalg.svd(xyz-xyz.mean(axis=0),compute_uv=False)
        if sv[1]<1e-7 and any(i in mapping for i in r):
            # A wall with an intermediate subdivision vertex can collapse to
            # a line without reducing to only two distinct vertices.
            flat.append(set(loop));continue
        new.append(tuple(loop));sources.append(f)
    if flat:
        # Transfer intermediate nodes of collapsed walls to the surviving
        # edge(s). Only use nodes from the same collapsed face, not unrelated
        # vertices that happen to lie on the line elsewhere in the solid.
        for k,r in enumerate(new):
            expanded=[]
            for a,b in edges(r):
                expanded.append(a);v=q[b]-q[a];length=np.linalg.norm(v)
                candidates=set().union(*(f for f in flat if a in f and b in f))
                interior=[]
                if length>1e-7:
                    for j in candidates-{a,b}:
                        t=float(np.dot(q[j]-q[a],v)/length**2)
                        if 1e-7/length<t<1-1e-7/length and np.linalg.norm(q[j]-q[a]-t*v)<1e-7:interior.append((t,j))
                expanded.extend(j for t,j in sorted(interior))
            if len(set(expanded))!=len(expanded):raise ValueError('La fusión produciría un contorno que se toca a sí mismo.')
            new[k]=tuple(expanded)
    if len(new)<4:raise ValueError('La fusión eliminaría demasiadas caras.')
    error=contour_error(q,new)
    if error:raise ValueError(error+' No se puede fusionar conservando caras planas.')
    # Closed, connected, orientable edge manifold with nonzero signed volume.
    new=orient(q.tolist(),new)
    # Each vertex link must be a single cycle (reject pinched shells).
    for i in range(len(q)):
        links=defaultdict(list)
        for r in new:
            if i in r:
                k=r.index(i);a,b=r[k-1],r[(k+1)%len(r)];links[a].append(b);links[b].append(a)
        if not links or any(len(v)!=2 for v in links.values()):raise ValueError('La fusión no conserva un entorno de vértice válido.')
        seen=set();todo=[next(iter(links))]
        while todo:
            v=todo.pop()
            if v not in seen:seen.add(v);todo.extend(links[v])
        if len(seen)!=len(links):raise ValueError('La fusión produciría una envolvente pinzada.')
    return q,new,sources


def build(model,target,mobile,reference,selected=None):
    cad=model.cad;rings=rings_for(model)
    if rings is None or getattr(cad,'allow_open',False):raise ValueError('Fusión disponible solo en sólidos cerrados de caras planas y aristas rectas.')
    err=cad.bop_error(model.source)
    if err:raise ValueError('El original no supera BOP. Prepara CAD con J, N.\n'+str(err))
    q,loops,sources=collapse(target,rings,mobile,reference,selected=selected)
    fs=[]
    for r,f in zip(loops,sources):
        fs.append(cad.make_planar(model.faces[f],[[(cad.make_line(q[a],q[b]),False) for a,b in edges(r)]]))
    result=cad.sew(fs);cad.basic(result)
    re=cad.edges(result);expected={tuple(sorted(e)) for r in loops for e in edges(r)}
    if len(cad.nodes(result))!=len(q) or len(re)!=len(expected) or len(cad.faces(result))!=len(loops):raise ValueError('La reconstrucción no conserva la topología fusionada prevista.')
    if {nearest(q,p,2e-6) for p in cad.nodes(result)}!=set(range(len(q))):raise ValueError('La reconstrucción ha alterado los vértices.')
    actual=[tuple(sorted(nearest(q,p,2e-6) for p in cad.edge_samples(e,np.array([0.,1.])))) for e in re]
    if Counter(actual)!=Counter(expected):raise ValueError('La reconstrucción ha alterado las aristas.')
    before=Counter(tuple(sorted(tuple(sorted(e)) for e in edges(r))) for r in loops)
    after=Counter(tuple(sorted(actual[_index(re,e,cad.same)] for e in cad.face_edges(f))) for f in cad.faces(result))
    if before!=after or not all(cad.planar(f) for f in cad.faces(result)):raise ValueError('La reconstrucción ha alterado las caras planas.')
    err=cad.bop_error(result)
    if err:raise ValueError('La fusión no supera BOP. Se conserva el original.\n'+str(err))
    return result,{'error':0.,'samples':0,'merged':True,'merged_count':len(model.points)-len(q),'removed_faces':len(model.faces)-len(loops),'planarity':True,'tolerance':model.tol}
