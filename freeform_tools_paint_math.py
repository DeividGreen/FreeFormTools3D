"""Screen-space selection primitives; no GUI or CAD dependencies."""
import math


def segment_distance(p,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1]; d=dx*dx+dy*dy
    t=max(0.,min(1.,((p[0]-a[0])*dx+(p[1]-a[1])*dy)/d)) if d else 0.
    return math.hypot(p[0]-a[0]-t*dx,p[1]-a[1]-t*dy)


def stroke_samples(a,b,step=5):
    n=max(1,int(math.ceil(math.dist(a,b)/step)))
    return [(round(a[0]+(b[0]-a[0])*i/n),round(a[1]+(b[1]-a[1])*i/n)) for i in range(n+1)]


def in_box(p,a,b):
    return all(min(x,y)<=v<=max(x,y) for v,x,y in zip(p,a,b))


def update_selection(old,hits,subtract=False):
    return set(old)-set(hits) if subtract else set(old)|set(hits)


def pick_matches(info,doc,name,kind):
    if not info or info.get('Document')!=doc or info.get('Object')!=name: return None
    component=info.get('Component','')
    return component if component.startswith(kind) and component[len(kind):].isdigit() else None


def bounds(points):
    return (min(p[0] for p in points), min(p[1] for p in points),
            max(p[0] for p in points), max(p[1] for p in points))


def overlap(a,b):
    return a[0]<=b[2] and b[0]<=a[2] and a[1]<=b[3] and b[1]<=a[3]


def rect_segment(a,b,rect):
    """Clip a screen-space segment; return parameter interval or None."""
    lo,hi=0.,1.
    for i in range(2):
        d=b[i]-a[i]; lower,upper=rect[i],rect[i+2]
        if abs(d)<1e-12:
            if not lower<=a[i]<=upper:return None
            continue
        x,y=sorted(((lower-a[i])/d,(upper-a[i])/d))
        lo,hi=max(lo,x),min(hi,y)
        if lo>hi:return None
    return lo,hi


def lerp(a,b,t):
    return tuple(x+(y-x)*t for x,y in zip(a,b))


def clip_polygon(points,rect):
    """Sutherland-Hodgman clipping against a rectangle."""
    poly=list(points)
    for axis,limit,sign in ((0,rect[0],1),(0,rect[2],-1),(1,rect[1],1),(1,rect[3],-1)):
        if not poly:break
        out=[]; prev=poly[-1]; pin=sign*(prev[axis]-limit)>=0
        for cur in poly:
            cin=sign*(cur[axis]-limit)>=0
            if cin!=pin:
                t=(limit-prev[axis])/(cur[axis]-prev[axis]);out.append(lerp(prev,cur,t))
            if cin:out.append(cur)
            prev,pin=cur,cin
        poly=out
    return poly


def polygon_area(poly):
    if len(poly)<3:return 0.
    return abs(sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(poly,poly[1:]+poly[:1])))*.5


def center(points):
    return tuple(sum(p[i] for p in points)/len(points) for i in range(2))


def polygon_probes(poly):
    """Interior screen points, avoiding ambiguous picks exactly on edges."""
    if polygon_area(poly)<=1e-9:return []
    c=center(poly)
    return [c]+[lerp(p,c,.25) for p in poly]+[lerp(lerp(a,b,.5),c,.25) for a,b in zip(poly,poly[1:]+poly[:1])]


def closest_parameter(p,a,b):
    d=(b[0]-a[0],b[1]-a[1]);dd=d[0]**2+d[1]**2
    return max(0.,min(1.,((p[0]-a[0])*d[0]+(p[1]-a[1])*d[1])/dd)) if dd else 0.


def cross(a,b,c):
    return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])


def in_triangle(p,t):
    if abs(cross(*t))<=1e-9:return False
    ds=[cross(a,b,p) for a,b in zip(t,t[1:]+t[:1])]
    return min(ds)>=-1e-9 or max(ds)<=1e-9


def segment_intersection(a,b,c,d):
    r=(b[0]-a[0],b[1]-a[1]);s=(d[0]-c[0],d[1]-c[1]);q=(c[0]-a[0],c[1]-a[1])
    den=r[0]*s[1]-r[1]*s[0]
    if abs(den)<1e-12:return None
    t=(q[0]*s[1]-q[1]*s[0])/den; u=(q[0]*r[1]-q[1]*r[0])/den
    return lerp(a,b,t) if 0<=t<=1 and 0<=u<=1 else None


def triangle_brush_probes(tri,a,b,r):
    """Witnesses inside a projected triangle and within the swept brush disk.

    Includes segment/edge crossing, containment, and closest points, not just
    vertices or centroid. Nudge boundary witnesses inward for native picking.
    """
    if abs(cross(*tri))<=1e-9:return []
    c=center(tri); candidates=[c]+list(tri)
    for p in (a,b,lerp(a,b,.5)):
        if in_triangle(p,tri):candidates.append(p)
    for x,y in zip(tri,tri[1:]+tri[:1]):
        hit=segment_intersection(a,b,x,y)
        if hit is not None:candidates.append(hit)
        candidates.extend(lerp(x,y,closest_parameter(p,x,y)) for p in (a,b))
    result=[]
    for p in candidates:
        if segment_distance(p,a,b)>r:continue
        # First try an interior point, retaining exact witness for tangencies.
        for f in (.1,.01,0.):
            q=lerp(p,c,f)
            if segment_distance(q,a,b)<=r and q not in result:result.append(q)
    return result
