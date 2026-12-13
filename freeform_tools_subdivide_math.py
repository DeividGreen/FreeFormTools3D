"""Conforming midpoint subdivision of quadrilateral BRep patches.
Each split edge propagates to the opposite edge of every incident quad.
No hanging nodes, and no global remeshing or triangulation.
"""
from collections import defaultdict, deque, Counter
import math
from freeform_tools_solid_math import edges
from freeform_tools_math import check_new_point


def key(a,b): return tuple(sorted((a,b)))


def split_plan(loops, face_ids=(), edge_ids=()):
    loops=[tuple(f) for f in loops]; uses=defaultdict(list)
    for i,f in enumerate(loops):
        if len(f)<3 or len(set(f))!=len(f): raise ValueError('Contorno no válido.')
        for j,(a,b) in enumerate(edges(f)): uses[key(a,b)].append((i,j))
    if any(len(x)!=2 for x in uses.values()): raise ValueError('Se requiere una envolvente cerrada sin aristas ramificadas.')
    marked=set()
    for i in face_ids:
        if not 0<=i<len(loops) or len(loops[i])!=4: raise ValueError('Selecciona caras de cuatro vértices.')
        marked.update(key(*e) for e in edges(loops[i]))
    for a,b in edge_ids:
        k=key(a,b)
        if k not in uses: raise ValueError('Arista seleccionada no válida.')
        marked.add(k)
    if not marked: raise ValueError('Selecciona alguna cara cuadrangular o arista.')
    queue=deque(sorted(marked))
    while queue:
        k=queue.popleft()
        for i,j in uses[k]:
            if len(loops[i])!=4: raise ValueError('El corte alcanza una cara no cuadrangular; no se puede propagar sin cambiar su topología.')
            opposite=key(*edges(loops[i])[(j+2)%4])
            if opposite not in marked: marked.add(opposite); queue.append(opposite)
    return {i:(key(f[0],f[1]) in marked,key(f[1],f[2]) in marked) for i,f in enumerate(loops) if len(f)==4 and any(key(*e) in marked for e in edges(f))}


def bounds(split):
    u=(0.,*fractions_of(split[0]),1.); v=(0.,*fractions_of(split[1]),1.)
    return [(a,b,c,d) for a,b in zip(u,u[1:]) for c,d in zip(v,v[1:])]


def layout(points,loops,plan,value,radial=None):
    """value(face index, normalized u,v) -> XYZ. Shared midpoint IDs."""
    pts=list(points); new_ids={}; out=[]; radial=radial or {}
    if sum(len(bounds(plan[i])) if i in plan else 1 for i in range(len(loops)))>500: raise ValueError('La subdivisión supera el límite de 500 caras.')
    def new_node(k,p):
        p=tuple(p)
        if k in new_ids:
            j=new_ids[k]
            if math.dist(p,pts[j])>1e-7: raise ValueError('Los parámetros de una arista compartida no coinciden. No se puede subdividir esta unión de forma segura.')
            return j
        check_new_point(pts,p); j=len(pts); pts.append(p); new_ids[k]=j; return j
    def ek(x,y,t): return ('edge',*key(x,y),round(t if x<y else 1-t,12))
    def node(i,u,v):
        a,b,c,d=loops[i]
        if u in (0.,1.) and v in (0.,1.): return {(0.,0.):a,(1.,0.):b,(1.,1.):c,(0.,1.):d}[u,v]
        k=ek(a,b,u) if v==0 else ek(d,c,u) if v==1 else ek(a,d,v) if u==0 else ek(b,c,v) if u==1 else ('face',i,round(u,12),round(v,12))
        return new_node(k,value(i,u,v))
    for i,f in enumerate(loops):
        if i in radial:
            from freeform_tools_solid_math import planar_convex
            if not planar_convex(points,f): raise ValueError('La subdivisión radial requiere una cara plana convexa.')
            cuts=radial[i]; center=new_node(('center',i),tuple(sum(points[j][a] for j in f)/len(f) for a in range(3)))
            segments=[]
            for (a,b),ts in zip(edges(f),cuts):
                segments.append([new_node(ek(a,b,t),tuple((1-t)*x+t*y for x,y in zip(points[a],points[b]))) for t in ts])
            # At symmetric midpoints preserve quads where geometrically convex.
            quads=[]
            if all(ts==(.5,) for ts in cuts):
                quads=[(a,segments[j][0],center,segments[j-1][0]) for j,a in enumerate(f)]
            if quads and all(planar_convex(pts,q) for q in quads):
                out.extend((i,'radial',q) for q in quads)
            else:
                for j,a in enumerate(f):
                    chain=[a,*segments[j],f[(j+1)%len(f)]]
                    out.extend((i,'radial',(x,y,center)) for x,y in zip(chain,chain[1:]))
            continue
        if i not in plan: out.append((i,None,tuple(f))); continue
        for a,b,c,d in bounds(plan[i]): out.append((i,(a,b,c,d),(node(i,a,c),node(i,b,c),node(i,b,d),node(i,a,d))))
    uses=Counter(key(*e) for _,_,f in out for e in edges(f))
    if any(n!=2 for n in uses.values()): raise ValueError('La subdivisión no es conforme.')
    if len(pts)>500 or len(out)>500: raise ValueError('La subdivisión supera el límite de 500 vértices o caras.')
    return pts,out,set(uses)


def cut_positions(count=1, bias=0.):
    """Bias in [-.9,.9]; positive moves cuts towards directed end."""
    if not isinstance(count,int) or not 1<=count<=12 or not math.isfinite(bias) or abs(bias)>.9:
        raise ValueError('Número o desplazamiento de cortes fuera de rango.')
    return tuple(round(t+bias*t*(1-t),12) for t in (i/(count+1) for i in range(1,count+1)))


def advanced_plan(loops, face_ids=(), edge_ids=(), fractions=(.5,)):
    """Propagate directed parameters; detect inconsistent orientation on a loop."""
    if not fractions or any(not math.isfinite(t) or not 0<t<1 for t in fractions): raise ValueError('Cortes interiores no válidos.')
    loops=[tuple(f) for f in loops]; uses=defaultdict(list)
    for i,f in enumerate(loops):
        if len(f)<3 or len(set(f))!=len(f): raise ValueError('Contorno no válido.')
        for j,(a,b) in enumerate(edges(f)): uses[key(a,b)].append((i,j))
    if any(len(x)!=2 for x in uses.values()): raise ValueError('Se requiere una envolvente cerrada sin aristas ramificadas.')
    marks={}; queue=deque()
    def put(a,b,ts):
        k=key(a,b); vals=tuple(sorted(set(round(t if a<b else 1-t,12) for t in ts)))
        if k not in uses: raise ValueError('Arista seleccionada no válida.')
        if k in marks:
            if marks[k]!=vals: raise ValueError('Los cortes orientados son incompatibles en este anillo. Usa una distribución simétrica o selecciona una sola arista.')
        else: marks[k]=vals; queue.append(k)
    def get(a,b):
        ts=marks.get(key(a,b),()); return ts if a<b else tuple(sorted(round(1-t,12) for t in ts))
    for i in face_ids:
        if not 0<=i<len(loops) or len(loops[i])!=4: raise ValueError('Selecciona caras de cuatro vértices.')
        a,b,c,d=loops[i]; put(a,b,fractions); put(a,d,fractions)
    for a,b in edge_ids: put(a,b,fractions)
    if not queue: raise ValueError('Selecciona alguna cara cuadrangular o arista.')
    while queue:
        k=queue.popleft()
        for i,j in uses[k]:
            f=loops[i]
            if len(f)!=4: raise ValueError('El corte alcanza una cara no cuadrangular.')
            a,b=f[j],f[(j+1)%4]; d,c=f[(j+3)%4],f[(j+2)%4]; put(d,c,get(a,b))
    return {i:(get(f[0],f[1]),get(f[0],f[3])) for i,f in enumerate(loops) if len(f)==4 and any(key(*e) in marks for e in edges(f))}


def fractions_of(x): return (.5,) if x is True else () if x is False else tuple(x)


def mixed_plan(loops, face_ids=(), edge_ids=(), fractions=(.5,)):
    """Quad strips propagate; planar non-quads absorb cuts with a radial patch.

    Return the original UV plan plus per-polygon directed boundary cuts.
    Geometry validation (convex, planar polygons) is performed by the caller.
    """
    if not fractions or any(not math.isfinite(t) or not 0<t<1 for t in fractions):
        raise ValueError('Cortes interiores no válidos.')
    loops=[tuple(f) for f in loops]; uses=defaultdict(list)
    for i,f in enumerate(loops):
        if len(f)<3 or len(set(f))!=len(f): raise ValueError('Contorno no válido.')
        for j,(a,b) in enumerate(edges(f)): uses[key(a,b)].append((i,j))
    if any(len(x)!=2 for x in uses.values()): raise ValueError('Se requiere una envolvente cerrada sin aristas ramificadas.')
    marks={}; queue=deque()
    def put(a,b,ts):
        k=key(a,b); vals=tuple(sorted(set(round(t if a<b else 1-t,12) for t in ts)))
        if k not in uses: raise ValueError('Arista seleccionada no válida.')
        if k in marks:
            if marks[k]!=vals: raise ValueError('Cortes orientados incompatibles. Usa una distribución simétrica o una sola arista.')
        else: marks[k]=vals; queue.append(k)
    def get(a,b):
        ts=marks.get(key(a,b),()); return ts if a<b else tuple(sorted(round(1-t,12) for t in ts))
    for i in face_ids:
        if not 0<=i<len(loops): raise ValueError('Cara seleccionada no válida.')
        f=loops[i]
        if len(f)==4: put(f[0],f[1],fractions); put(f[0],f[3],fractions)
        else:
            for a,b in edges(f): put(a,b,fractions)
    for a,b in edge_ids: put(a,b,fractions)
    if not queue: raise ValueError('Selecciona alguna cara o arista.')
    while queue:
        k=queue.popleft()
        for i,j in uses[k]:
            f=loops[i]
            if len(f)!=4: continue
            a,b=f[j],f[(j+1)%4]; d,c=f[(j+3)%4],f[(j+2)%4]; put(d,c,get(a,b))
    uv={}; radial={}
    for i,f in enumerate(loops):
        if not any(key(*e) in marks for e in edges(f)): continue
        if len(f)==4: uv[i]=(get(f[0],f[1]),get(f[0],f[3]))
        else: radial[i]=tuple(get(a,b) for a,b in edges(f))
    return uv,radial
