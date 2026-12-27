"""Bounded exhaustive triangle AABB broad phase; exact narrow phase.
Optional STRtree acceleration, otherwise a NumPy 3D bounding-volume tree.
A clean result is returned only after all unordered overlapping pairs are tested.
"""
import time
import numpy as np
from freeform_tools_mesh_exact import improper_contact


def _bvh_pairs(lo, hi, leaf=24):
    # Partition by centroid, keeping exact closed bounds at every node.
    centers=(lo+hi)*.5
    def build(ids):
        a,b=lo[ids].min(0),hi[ids].max(0)
        if len(ids)<=leaf:return a,b,ids,None,None
        k=int(np.argmax(np.ptp(centers[ids],axis=0)))
        order=ids[np.argsort(centers[ids,k],kind='stable')];m=len(order)//2
        return a,b,None,build(order[:m]),build(order[m:])
    root=build(np.arange(len(lo)))
    stack=[(root,root)]
    while stack:
        a,b=stack.pop()
        if np.any(a[0]>b[1]) or np.any(b[0]>a[1]):continue
        if a is b and a[2] is None:
            stack.extend(((a[3],a[3]),(a[3],a[4]),(a[4],a[4])));continue
        if a[2] is not None and b[2] is not None:
            x,y=a[2],b[2]
            mask=np.all(lo[x,None]<=hi[y],axis=2)&np.all(hi[x,None]>=lo[y],axis=2)
            if a is b:mask &= np.triu(np.ones(mask.shape,bool),1)
            i,j=np.nonzero(mask)
            yield np.minimum(x[i],y[j]),np.maximum(x[i],y[j]);continue
        if b[2] is not None or (a[2] is None and np.max(a[1]-a[0])>=np.max(b[1]-b[0])):
            stack.extend(((a[3],b),(a[4],b)))
        else:stack.extend(((a,b[3]),(a,b[4])))


def _strtree_pairs(lo,hi,shapely):
    boxes=shapely.box(lo[:,0],lo[:,1],hi[:,0],hi[:,1]);tree=shapely.STRtree(boxes)
    # Adaptive batch size caps intermediate arrays in dense overlapping meshes.
    step=max(1,min(128,500000//len(lo)))
    for offset in range(0,len(lo),step):
        i,j=tree.query(boxes[offset:offset+step]);i+=offset
        ok=(i<j)&(lo[i,2]<=hi[j,2])&(hi[i,2]>=lo[j,2])
        yield i[ok],j[ok]


def audit_global(points,faces,max_pairs=4000000,max_seconds=90.,max_hits=128,use_shapely=True):
    p=np.asarray(points,dtype=np.float64);f=np.asarray(faces,dtype=np.int64)
    if not len(f) or not np.isfinite(p).all():return {'status':'inconclusive','pairs':0,'complete':False,'intersections':[]}
    t=p[f];lo=t.min(1);hi=t.max(1);start=time.monotonic();count=0;hits=[];backend='NumPy BVH'
    pairs=None
    if use_shapely:
        try:
            import shapely
            if int(shapely.__version__.split('.')[0])>=2:
                pairs=_strtree_pairs(lo,hi,shapely);backend='STRtree'
        except (ImportError,AttributeError,ValueError):pass
    if pairs is None:pairs=_bvh_pairs(lo,hi)
    def finish(complete):
        return {'status':'intersection' if hits else ('clear' if complete else 'inconclusive'),
                'pairs':count,'complete':complete,'intersections':hits,'backend':backend,'seconds':round(time.monotonic()-start,3)}
    for aa,bb in pairs:
        if time.monotonic()-start>=max_seconds:return finish(False)
        for a,b in zip(aa,bb):
            if count>=max_pairs or time.monotonic()-start>=max_seconds:return finish(False)
            count+=1
            if improper_contact(p,f[a],f[b]):
                hits.append((int(a),int(b)))
                if len(hits)>=max_hits:return finish(False)
    return finish(True)
