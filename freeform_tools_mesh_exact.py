"""Exact narrow-phase triangle intersection for native-reported facets.
Binary floating point coordinates are converted to integers on a common
power-of-two grid. A shared topological vertex/edge is permitted contact;
any additional contact is rejected. This is not a full independent broad phase.
"""
from fractions import Fraction
import time
import numpy as np


def _sub(a,b):return tuple(x-y for x,y in zip(a,b))
def _dot(a,b):return sum(x*y for x,y in zip(a,b))
def _cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def _orient(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])

def _integer_points(t):
    ratios=[float(x).as_integer_ratio() for x in t.ravel()];den=max(d for _,d in ratios)
    v=[n*(den//d) for n,d in ratios]
    return [tuple(v[i:i+3]) for i in range(0,len(v),3)]

def _inside(p,t):
    s=[_orient(t[i],t[(i+1)%3],p) for i in range(3)]
    return all(x>=0 for x in s) or all(x<=0 for x in s)

def _coplanar(a,b,normal,shared):
    k=max(range(3),key=lambda j:abs(normal[j]));a2=[tuple(v for j,v in enumerate(p) if j!=k) for p in a];b2=[tuple(v for j,v in enumerate(p) if j!=k) for p in b]
    allowed={tuple(v for j,v in enumerate(p) if j!=k) for p in shared}
    if len(shared)==2:
        u,v=tuple(allowed);c=next(p for p in a2 if p not in allowed);d=next(p for p in b2 if p not in allowed)
        return _orient(u,v,c)*_orient(u,v,d)>=0
    for p in a2:
        if p not in allowed and _inside(p,b2):return True
    for p in b2:
        if p not in allowed and _inside(p,a2):return True
    for i in range(3):
        u,v=a2[i],a2[(i+1)%3]
        for j in range(3):
            x,y=b2[j],b2[(j+1)%3]
            if _orient(u,v,x)*_orient(u,v,y)<0 and _orient(x,y,u)*_orient(x,y,v)<0:return True
    # Endpoint/collinear contacts not permitted by topology were covered by
    # the inclusive vertex-in-triangle tests above.
    return False

def _interval(t,s,k):
    values=[Fraction(t[i][k]) for i in range(3) if s[i]==0]
    for i in range(3):
        j=(i+1)%3
        if s[i]*s[j]<0:values.append(Fraction(t[j][k]*s[i]-t[i][k]*s[j],s[i]-s[j]))
    return (min(values),max(values)) if values else None

def improper_contact(points,face_a,face_b):
    """True for intersections outside their common topological simplex."""
    fa,fb=tuple(map(int,face_a)),tuple(map(int,face_b));common=set(fa)&set(fb)
    if len(common)>=3:return True
    a_b=_integer_points(points[np.asarray(fa+fb)]);a,b=a_b[:3],a_b[3:]
    na=_cross(_sub(a[1],a[0]),_sub(a[2],a[0]));nb=_cross(_sub(b[1],b[0]),_sub(b[2],b[0]))
    if not any(na) or not any(nb):return True
    sa=[_dot(nb,_sub(p,b[0])) for p in a];sb=[_dot(na,_sub(p,a[0])) for p in b]
    if min(sa)>0 or max(sa)<0 or min(sb)>0 or max(sb)<0:return False
    shared=[a[fa.index(i)] for i in sorted(common)]
    if not any(sa) and not any(sb):return _coplanar(a,b,na,shared)
    direction=_cross(na,nb)
    if not any(direction):return False # distinct parallel planes
    if len(common)==2:return False # their common edge is the plane intersection
    k=max(range(3),key=lambda j:abs(direction[j]));ia=_interval(a,sa,k);ib=_interval(b,sb,k)
    if ia is None or ib is None:return False
    lo=max(ia[0],ib[0]);hi=min(ia[1],ib[1])
    if lo>hi:return False
    if len(common)==1 and lo==hi==shared[0][k]:return False
    return True

def audit_facets(points,faces,ids,max_pairs=50000,max_seconds=8.,max_hits=1):
    """Exhaustive exact narrow phase for every AABB neighbour of every ID.
    Return inconclusive on budget exhaustion; never certify a partial audit.
    """
    p=np.asarray(points,dtype=np.float64);f=np.asarray(faces,dtype=np.int64)
    ids=np.unique(np.asarray(ids,dtype=np.int64))
    if not len(ids) or ids.min()<0 or ids.max()>=len(f) or not np.isfinite(p).all():return {'status':'inconclusive','pairs':0}
    t=p[f];lo=t.min(1);hi=t.max(1);checked=set();start=time.monotonic()
    # Sorted interval endpoints: restrict the broad phase to the smallest
    # axis half-space, then test all three axes. No candidate is discarded
    # unless its closed bounding boxes are disjoint.
    low_order=np.argsort(lo,axis=0,kind='stable');high_order=np.argsort(hi,axis=0,kind='stable')
    low_sorted=np.take_along_axis(lo,low_order,axis=0);high_sorted=np.take_along_axis(hi,high_order,axis=0)
    hits=[]
    def finish(complete):
        if hits:return {'status':'intersection','pairs':len(checked),'facets':hits[0],'intersections':hits,'complete':complete}
        return {'status':'clear' if complete else 'inconclusive','pairs':len(checked)}
    for i in ids:
        if time.monotonic()-start>max_seconds:return finish(False)
        upper=[int(np.searchsorted(low_sorted[:,k],hi[i,k],side='right')) for k in range(3)]
        lower=[int(np.searchsorted(high_sorted[:,k],lo[i,k],side='left')) for k in range(3)]
        counts=upper+[len(f)-x for x in lower];axis=int(np.argmin(counts))
        pool=low_order[:upper[axis],axis] if axis<3 else high_order[lower[axis-3]:,axis-3]
        candidates=np.sort(pool[np.all(lo[pool]<=hi[i],axis=1)&np.all(hi[pool]>=lo[i],axis=1)])
        for j in candidates:
            if i==j:continue
            pair=(min(int(i),int(j)),max(int(i),int(j)))
            if pair in checked:continue
            if len(checked)>=max_pairs or time.monotonic()-start>max_seconds:return finish(False)
            checked.add(pair)
            if improper_contact(p,f[pair[0]],f[pair[1]]):
                hits.append(pair)
                if len(hits)>=max_hits:return finish(False)
    return finish(True)
