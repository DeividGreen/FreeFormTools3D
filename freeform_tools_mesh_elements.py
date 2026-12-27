"""Indexed mesh vertex, edge and facet selection; no FreeCAD dependencies.

Element selections are independent of their deduplicated transformation vertices.
Area selection uses edge midpoints / triangle centroids. Symmetry requires an
actual reciprocal vertex correspondence and an existing reflected element.
"""
import numpy as np


class Elements:
    def __init__(self, faces, count):
        self.faces=np.asarray(faces,np.int64)
        self.count=int(count)
        raw=np.sort(self.faces[:,[[0,1],[1,2],[2,0]]].reshape(-1,2),axis=1)
        self.edges, inverse=np.unique(raw,axis=0,return_inverse=True)
        self.face_edges=inverse.reshape(-1,3)
        self.lookups={}

    def table(self, mode):
        if mode==0:return np.arange(self.count,dtype=np.int64)[:,None]
        if mode==1:return self.edges
        if mode==2:return self.faces
        raise ValueError('Invalid element mode')

    def size(self, mode):
        return (self.count,len(self.edges),len(self.faces))[mode]

    def vertices(self, mode, ids):
        ids=np.asarray(sorted(set(ids)),np.int64)
        if not len(ids):return np.empty(0,np.int64)
        if ids[0]<0 or ids[-1]>=self.size(mode):raise ValueError('Invalid element index')
        return ids if mode==0 else np.unique(self.table(mode)[ids])

    def centers(self, points, mode):
        p=np.asarray(points,float)
        return p if mode==0 else p[self.table(mode)].mean(axis=1)

    def lookup(self, mode):
        if mode not in self.lookups:
            self.lookups[mode]={tuple(sorted(row)):i for i,row in enumerate(self.table(mode).tolist())}
        return self.lookups[mode]

    def reflected(self, mode, ids, mirror):
        ids=set(ids)
        if mode==0:return mirror.expand(ids)
        if not ids:return ids,0
        rows=self.table(mode)[sorted(ids)]
        verts=np.unique(rows)
        matches=mirror.nearest(verts);good=matches>=0
        mirror.nearest(matches[good]);good[good]=mirror.cache[matches[good]]==verts[good]
        mapping=np.full(self.count,-1,np.int64);mapping[verts[good]]=matches[good]
        reflected=mapping[rows];lookup=self.lookup(mode);out=set(ids);miss=0
        for row in reflected:
            other=lookup.get(tuple(sorted(row))) if np.all(row>=0) else None
            if other is None:miss+=1
            else:out.add(other)
        return out,miss


def nearest_edge(screen_triangle, point):
    """Local edge number (01,12,20) nearest to a projected click."""
    t=np.asarray(screen_triangle,float);p=np.asarray(point,float)
    d=np.roll(t,-1,axis=0)-t;w=p-t;den=np.einsum('ij,ij->i',d,d)
    u=np.clip(np.divide(np.einsum('ij,ij->i',w,d),den,out=np.zeros(3),where=den>0),0,1)
    v=w-u[:,None]*d
    return int(np.argmin(np.einsum('ij,ij->i',v,v)))
