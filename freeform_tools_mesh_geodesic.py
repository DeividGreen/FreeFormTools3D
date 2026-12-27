"""Bounded multi-source shortest paths on a mesh edge graph.

This is the discrete edge-path approximation to surface geodesic distance,
not an exact continuous geodesic on triangle interiors. No new dependency.
"""
import heapq
import math
import numpy as np
from freeform_tools_mesh_edit_core import selection_ids


class SurfaceGraph:
    def __init__(self, edges, count):
        e=np.asarray(edges,dtype=np.int64);self.count=int(count)
        if e.ndim!=2 or e.shape[1]!=2 or self.count<1 or (e.size and (e.min()<0 or e.max()>=self.count)):
            raise ValueError('Conectividad de malla no válida.')
        # Unique undirected edges; store both directions in CSR ordering.
        e=np.unique(np.sort(e,axis=1),axis=0);e=e[e[:,0]!=e[:,1]]
        src=np.concatenate((e[:,0],e[:,1]));dst=np.concatenate((e[:,1],e[:,0]));order=np.lexsort((dst,src))
        self.src=src[order];self.dst=dst[order];self.offsets=np.r_[0,np.cumsum(np.bincount(self.src,minlength=self.count))]

    def distances(self, points, ids, radius, accelerated=True):
        p=np.asarray(points,float);ids=selection_ids(p,ids)
        if p.shape!=(self.count,3) or not np.isfinite(p).all() or not math.isfinite(radius) or radius<0:
            raise ValueError('Radio o tipo de influencia no válido.')
        dist=np.full(self.count,np.inf);dist[ids]=0.
        if radius==0 or len(ids)==self.count:return dist
        lengths=np.linalg.norm(p[self.src]-p[self.dst],axis=1)
        if accelerated:
            try:
                from scipy.sparse import csr_matrix
                from scipy.sparse.csgraph import dijkstra
            except ImportError:pass
            else:
                graph=csr_matrix((lengths,self.dst,self.offsets),shape=(self.count,self.count))
                try:return dijkstra(graph,directed=True,indices=ids,limit=radius,min_only=True)
                except TypeError:pass  # older scipy; bounded fallback
        # Heap fallback, only explores the radius-limited connected region.
        heap=[(0.,int(i)) for i in ids];heapq.heapify(heap)
        while heap:
            d,i=heapq.heappop(heap)
            if d!=dist[i]:continue
            for k in range(self.offsets[i],self.offsets[i+1]):
                j=int(self.dst[k]);nd=d+lengths[k]
                if nd<=radius and nd<dist[j]:
                    dist[j]=nd;heapq.heappush(heap,(nd,j))
        return dist

    def influence(self,points,ids,radius=0.,falloff='smooth',accelerated=True):
        ids=selection_ids(points,ids)
        if falloff not in ('smooth','linear') or not math.isfinite(radius) or radius<0:raise ValueError('Radio o tipo de influencia no válido.')
        if radius==0:
            w=np.zeros(self.count);w[ids]=1.;return w
        d=self.distances(points,ids,radius,accelerated)
        t=np.clip(1.-d/radius,0.,1.);w=t*t*(3.-2.*t) if falloff=='smooth' else t
        w[ids]=1.;return w
