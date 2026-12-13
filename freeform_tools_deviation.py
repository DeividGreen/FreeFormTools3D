"""Read-only directed CAD boundary-distance samples for a validated preview.

No tessellation or solid interior query is used in the distance calculation.
The map is a finite sample, not a certified Hausdorff bound.
"""
import math
import numpy as np
from collections import namedtuple

Sample = namedtuple('Sample','face point normal distance')
COLORS=((.12,.66,.95),(.12,.83,.68),(.62,.85,.25),(1.,.79,.16),(1.,.35,.10),(.91,.13,.24))
LIMITS=(.1,.25,.5,.75,1.)

def band(distance,scale):
    if not math.isfinite(distance) or distance<0 or not math.isfinite(scale) or scale<=0:raise ValueError('Escala o distancia no válida.')
    return sum(distance>scale*x for x in LIMITS)

def face_names(names,info):
    return tuple(dict.fromkeys(tuple(names)+tuple((info.get('adaptation') or {}).get('details',{}))))

def summarize(samples):
    if not samples:raise ValueError('No hay muestras válidas.')
    ds=[s.distance for s in samples]
    return dict(count=len(ds),maximum=max(ds),mean=math.fsum(ds)/len(ds),rms=math.sqrt(math.fsum(d*d for d in ds)/len(ds)),faces=len({s.face for s in samples}))

def _xyz(v):
    r=tuple(float(x) for x in v)
    if len(r)!=3 or not all(math.isfinite(x) for x in r):raise ValueError('Coordenadas de muestra no válidas.')
    return r

def _normal(cad,f,u,v):
    try:
        q=_xyz(cad.normal(f,u,v));length=math.hypot(*q)
        return tuple(x/length for x in q) if length>1e-14 else (0.,0.,0.)
    except Exception:return (0.,0.,0.)

class SurfaceSearch:
    """Independent numerical local projection to rescue missed CAD extrema.

    All improved values come from an actual point in a trimmed result face.
    They are upper estimates of the nearest distance, not certified minima.
    """
    def __init__(self,cad,result):
        self.cad=cad;self.faces=[];self.points=[];self.uvs=[];self.ids=[]
        for f in cad.faces(result):
            a,b,c,d=map(float,cad.bounds_uv(f));lo=np.array([a,c]);span=np.array([b-a,d-c]);idx=len(self.faces)
            if not np.all(np.isfinite([*lo,*span])) or np.any(span<=0):continue
            self.faces.append((f,lo,span))
            for i in range(9):
                for j in range(9):
                    uv=np.array([i/8,j/8]);u,v=lo+span*uv
                    if cad.in_domain(f,u,v):
                        self.points.append(_xyz(cad.point(f,u,v)));self.uvs.append(uv);self.ids.append(idx)
        self.points=np.asarray(self.points);self.uvs=np.asarray(self.uvs);self.ids=np.asarray(self.ids)
    def improve(self,p,distance):
        if distance<=1e-8 or not len(self.points):return distance
        p=np.asarray(p);sq=np.sum((self.points-p)**2,axis=1);best=distance;visited={}
        # Up to six seeds from nearby result faces, including two distinct
        # seeds on the nearest face. No geometry is changed.
        for k in np.argsort(sq):
            idx=int(self.ids[k]);count=visited.get(idx,0)
            if count>=2:continue
            if sum(visited.values())>=6:break
            visited[idx]=count+1
            f,lo,span=self.faces[idx]
            def point(x):return np.asarray(self.cad.point(f,*(lo+span*x)),dtype=float)
            def check(x,q):
                nonlocal best
                if self.cad.in_domain(f,*(lo+span*x)):
                    best=min(best,float(np.linalg.norm(q-p)))
            x=self.uvs[k].copy()
            try:
                q=point(x);check(x,q)
                for _ in range(25):
                    cols=[]
                    for axis in (0,1):
                        l=x.copy();r=x.copy();l[axis]=max(0.,x[axis]-1e-5);r[axis]=min(1.,x[axis]+1e-5)
                        cols.append((point(r)-point(l))/(r[axis]-l[axis]))
                    step=np.linalg.lstsq(np.stack(cols,axis=1),p-q,rcond=None)[0]
                    if not np.all(np.isfinite(step)):break
                    old=np.linalg.norm(q-p);improved=False
                    for factor in (1.,.5,.25,.125,.0625,.03125):
                        trial=np.clip(x+factor*step,0,1);y=point(trial)
                        if np.linalg.norm(y-p)<old:
                            check(trial,y);x,q=trial,y;improved=True;break
                    if not improved or np.linalg.norm(step)<1e-11 or best<=1e-8:break
            except (ValueError,RuntimeError,ArithmeticError,np.linalg.LinAlgError):continue
            if best<=1e-8:break
        return best

def measure(cad,source,result,names,density=11,max_samples=2400):
    """Sample original trimmed faces and their boundaries; nearest result boundary.

    Adapter must build a compound of faces (not a solid) and return distance
    to that compound. Any missing face or failed distance aborts the map.
    """
    names=tuple(dict.fromkeys(names));fs=cad.faces(source)
    if not names or any(not n.startswith('Face') or not n[4:].isdigit() or not 1<=int(n[4:])<=len(fs) for n in names):raise ValueError('Caras de mapa no válidas.')
    if density not in (7,11,19) or max_samples<len(names)*4:raise ValueError('Resolución de mapa no válida.')
    budget=max_samples//len(names);n=min(density,max(2,math.isqrt(max(4,budget*3//4))))
    target=cad.deviation_boundary(result);samples=[];search=None;rescued=0
    for name in names:
        f=fs[int(name[4:])-1];a,b,c,d=map(float,cad.bounds_uv(f));pts={}
        if not all(map(math.isfinite,(a,b,c,d))) or not(a<b and c<d):raise ValueError(name+': dominio UV no válido.')
        # Cell centres avoid poles and preserve thin trimmed interiors where sampled.
        for i in range(n):
            u=a+(b-a)*(i+.5)/n
            for j in range(n):
                v=c+(d-c)*(j+.5)/n
                if cad.in_domain(f,u,v):
                    p=_xyz(cad.point(f,u,v));pts[p]=_normal(cad,f,u,v)
        edges=cad.face_edges(f);boundary=[]
        for e in edges:
            for p in cad.edge_samples(e,(0.,.25,.5,.75,1.)):
                p=_xyz(p)
                if p not in pts:
                    try:normal=_normal(cad,f,*cad.deviation_uv(f,p))
                    except Exception:normal=(0.,0.,0.)
                    boundary.append((p,normal))
        boundary=list(dict(boundary).items());remaining=budget-len(pts)
        if len(boundary)>remaining:
            boundary=[boundary[k*len(boundary)//remaining] for k in range(remaining)] if remaining else []
        pts.update(boundary)
        if not pts:raise ValueError(name+': no se pudo muestrear su dominio.')
        for p,normal in pts.items():
            dist=float(cad.deviation_distance(target,p))
            if not math.isfinite(dist) or dist<0:raise ValueError(name+': distancia CAD no válida.')
            if dist>1e-8:
                if search is None:search=SurfaceSearch(cad,result)
                better=search.improve(p,dist)
                if better<dist-1e-8:rescued+=1
                dist=better
            samples.append(Sample(name,p,normal,dist))
    stats=summarize(samples);stats['refined']=rescued
    return samples,stats
