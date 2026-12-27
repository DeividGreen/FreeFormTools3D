"""Conservative feature and planar edge-chain selection on indexed triangle meshes.

No new geometry: only existing edges can be selected. A junction of degree >2
is deliberately a stopping point, not an arbitrary continuation.
"""
from dataclasses import dataclass
import numpy as np

@dataclass(frozen=True)
class Contour:
    edges: tuple
    closed: bool
    junction: bool

class ContourIndex:
    def __init__(self, points, elements):
        self.p=np.asarray(points,float); self.e=elements
        f=elements.faces; edges=elements.edges
        raw=elements.face_edges.ravel(); order=np.argsort(raw,kind='stable')
        self.counts=np.bincount(raw,minlength=len(edges)); starts=np.cumsum(self.counts)-self.counts
        self.two=np.flatnonzero(self.counts==2)
        self.first=order[starts[self.two]]; self.second=order[starts[self.two]+1]
        v=self.p[f]; n=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0]); lengths=np.linalg.norm(n,axis=1)
        n=np.divide(n,lengths[:,None],out=np.zeros_like(n),where=lengths[:,None]>0)
        self.angles=np.zeros(len(edges)); self.angles[self.counts==1]=180.
        self.angles[self.two]=np.degrees(np.arccos(np.clip(np.einsum('ij,ij->i',n[self.first//3],n[self.second//3]),-1,1)))
        self.boundary=self.counts==1
        self.opposite=np.column_stack((f[self.first//3,(self.first%3+2)%3],f[self.second//3,(self.second%3+2)%3]))
    def feature_mask(self, angle):
        if not 0<float(angle)<=180:raise ValueError('Invalid feature angle')
        return self.boundary|((self.counts==2)&(self.angles>=angle))
    def plane_mask(self, seed, axis, tolerance):
        if axis not in (0,1,2) or not np.isfinite(tolerance) or tolerance<=0:raise ValueError('Invalid contour plane')
        z=self.p[:,axis]; level=z[self.e.edges[seed]].mean(); d=z-level
        in_plane=np.all(np.abs(d[self.e.edges])<=tolerance,axis=1)
        out=in_plane&self.boundary
        # An internal edge of a flat cap is not a contour. A ring in a
        # cylinder has incident triangles on opposite sides of the plane;
        # a cap rim has one coplanar triangle and one off-plane triangle.
        a,b=d[self.opposite].T
        off_a=np.abs(a)>tolerance;off_b=np.abs(b)>tolerance
        crosses=(off_a&off_b&(np.sign(a)!=np.sign(b)))|(off_a^off_b)
        out[self.two]=in_plane[self.two]&crosses
        return out
    def candidates(self, edge_ids, mode, angle, tolerance):
        if mode==0:
            mask=self.feature_mask(angle);return [int(i) for i in edge_ids if mask[i]]
        axis=mode-1
        return [int(i) for i in edge_ids if abs(np.diff(self.p[self.e.edges[i],axis])[0])<=2*tolerance and self.plane_mask(i,axis,tolerance)[i]]
    def trace(self, seed, mask):
        if seed<0 or seed>=len(self.e.edges) or not mask[seed]:return Contour((),False,False)
        adjacency={}
        for i in np.flatnonzero(mask):
            a,b=self.e.edges[i];adjacency.setdefault(int(a),[]).append(int(i));adjacency.setdefault(int(b),[]).append(int(i))
        selected={int(seed)};stack=[int(seed)];junction=False
        while stack:
            i=stack.pop()
            for v in self.e.edges[i]:
                adj=adjacency[int(v)]
                if len(adj)>2:junction=True
                if len(adj)!=2:continue
                for k in adj:
                    if k not in selected:selected.add(k);stack.append(k)
        # Test degree within the selected chain, not in the feature graph.
        _,degree=np.unique(self.e.edges[sorted(selected)].ravel(),return_counts=True)
        return Contour(tuple(sorted(selected)),bool(len(selected)>=3 and np.all(degree==2)),junction)

def combine_selection(old, hits, subtract=False):
    """Plain clicks add whole contours, Ctrl-click subtracts them."""
    return set(old)-set(hits) if subtract else set(old)|set(hits)

def nearest_candidate(screen_edges, point, ids, max_pixels=14.):
    """Nearest eligible projected segment; reject clicks away from a contour."""
    if not len(ids):return None
    t=np.asarray(screen_edges,float);p=np.asarray(point,float);d=t[:,1]-t[:,0];w=p-t[:,0]
    den=np.einsum('ij,ij->i',d,d);u=np.clip(np.divide(np.einsum('ij,ij->i',w,d),den,out=np.zeros(len(t)),where=den>0),0,1)
    dist=np.linalg.norm(w-u[:,None]*d,axis=1);k=int(np.argmin(dist))
    return int(ids[k]) if dist[k]<=max_pixels else None

@dataclass(frozen=True)
class Section:
    edges: tuple
    vertices: tuple
    closed: bool
    junction: bool
    segments: int


def geometric_section(points, elements, axis, level, target):
    """Trace the connected mesh/plane intersection nearest the surface hit.

    Node identities are original vertices or crossings of indexed edges. No
    coordinate welding, new geometry, or joining nearby independent loops.
    Selection is the supporting edges/vertices of that section (a narrow band
    when the plane cuts through triangles). Coplanar cap interiors are ignored.
    """
    p=np.asarray(points,float);f=elements.faces;e=elements.edges;fe=elements.face_edges
    target=np.asarray(target,float);axis=int(axis);level=float(level)
    if axis not in (0,1,2) or not np.isfinite(level) or target.shape!=(3,) or not np.isfinite(target).all():raise ValueError('Invalid section plane')
    d=p[:,axis]-level;eps=max(1e-12,float(np.ptp(p,axis=0).max())*1e-10,abs(level)*1e-14)
    sign=np.sign(np.where(np.abs(d)<=eps,0.,d)).astype(np.int8);s=sign[f]
    # Crossing faces and faces with an actual edge in the plane. Ignore point
    # tangencies and fully coplanar triangles.
    count0=np.count_nonzero(s==0,axis=1)
    fs=np.flatnonzero(((s.min(axis=1)<0)&(s.max(axis=1)>0))|(count0==2))
    empty=Section((),(),False,False,0)
    if not len(fs):return empty
    n=len(p);node_pos={};segments={}
    for i in fs:
        tri=f[i];si=s[i];zeros=np.flatnonzero(si==0);nodes=[];support=set()
        for j in zeros:
            v=int(tri[j]);nodes.append(v);node_pos[v]=p[v]
        for j in range(3):
            k=(j+1)%3;edge=int(fe[i,j]);a,b=int(tri[j]),int(tri[k]);sa,sb=int(si[j]),int(si[k])
            if sa*sb<0:
                node=n+edge;nodes.append(node);support.add(edge)
                if node not in node_pos:node_pos[node]=p[a]+(p[b]-p[a])*(d[a]/(d[a]-d[b]))
            elif sa==0 and sb==0:support.add(edge)
        if len(nodes)!=2 or nodes[0]==nodes[1]:continue
        # When a plane hits a vertex and crosses the opposite edge, include
        # one incident edge so edge mode also moves that section vertex.
        if len(zeros)==1:
            j=int(zeros[0]);a=(j+1)%3;b=(j+2)%3
            support.add(int(fe[i,j if abs(d[tri[a]])<=abs(d[tri[b]]) else b]))
        key=tuple(sorted(nodes));segments.setdefault(key,set()).update(support)
    if not segments:return empty
    keys=list(segments);a=np.asarray([node_pos[x] for x,y in keys]);b=np.asarray([node_pos[y] for x,y in keys]);v=b-a;w=target-a
    den=np.einsum('ij,ij->i',v,v);t=np.clip(np.divide(np.einsum('ij,ij->i',v,w),den,out=np.zeros(len(v)),where=den>0),0,1)
    dist=np.linalg.norm(w-t[:,None]*v,axis=1);seed=int(np.argmin(dist))
    # A click should lie on the selected section. Reject a distant tangent or
    # an unrelated component when the clicked face has no real section.
    if dist[seed]>max(eps*50,1e-8):return empty
    adjacency={}
    for i,(x,y) in enumerate(keys):adjacency.setdefault(x,[]).append(i);adjacency.setdefault(y,[]).append(i)
    chosen={seed};stack=[seed];junction=False
    while stack:
        i=stack.pop()
        for node in keys[i]:
            adj=adjacency[node]
            if len(adj)>2:junction=True
            if len(adj)!=2:continue
            for j in adj:
                if j not in chosen:chosen.add(j);stack.append(j)
    selected=set();degrees={}
    for i in chosen:
        key=keys[i];selected.update(segments[key])
        for node in key:degrees[node]=degrees.get(node,0)+1
    verts=set(int(v) for v in e[sorted(selected)].ravel());verts.update(v for v in degrees if v<n)
    return Section(tuple(sorted(selected)),tuple(sorted(verts)),len(chosen)>=3 and all(k==2 for k in degrees.values()),junction,len(chosen))
