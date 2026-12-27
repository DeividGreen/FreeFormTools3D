"""Conservative local diagonal flips; no vertex motion or face deletion.
Both reference and deformed triangulations must remain close to the old
piecewise-linear surfaces, and each patch must improve triangle conditioning.
"""
import numpy as np
from freeform_tools_mesh_ffd import arrays, validate, edge_data


def _quality(t):
    edges=np.roll(t,-1,axis=1)-t
    lengths2=np.sum(edges*edges,axis=(1,2))
    area=np.linalg.norm(np.cross(edges[:,0],-edges[:,2]),axis=1)
    return 2*np.sqrt(3.)*area/np.maximum(lengths2,1e-300)


def _patch_ok(points,a,b,c,d,limit):
    # Old diagonal a-b, proposed c-d. Project to a plane with the old
    # patch normal; a proper crossing guarantees a convex projected quad.
    A,B,C,D=points[[a,b,c,d]]
    n1=np.cross(B-A,C-A); n2=np.cross(A-B,D-B)
    l1=np.linalg.norm(n1);l2=np.linalg.norm(n2)
    if min(l1,l2)<=1e-14 or np.dot(n1,n2)<.995*l1*l2:return False
    n=n1/l1+n2/l2;n/=np.linalg.norm(n)
    u=B-A;v=D-C;w=C-A
    den=np.dot(np.cross(u,v),n)
    if abs(den)<=1e-14:return False
    s=np.dot(np.cross(w,v),n)/den;t=np.dot(np.cross(w,u),n)/den
    if not (1e-6<s<1-1e-6 and 1e-6<t<1-1e-6):return False
    # The two triangulated graphs agree on the perimeter; their maximum
    # difference along n is attained at the crossing of the diagonals.
    if np.linalg.norm(A+s*u-(C+t*v))>limit:return False
    return True


def improve_local(points,faces,deformed,selected,limit=.001,max_flips=512):
    p,f=arrays(points,faces);q=np.asarray(deformed,dtype=float)
    if q.shape!=p.shape or not np.isfinite(q).all() or not np.isfinite(limit) or limit<=0:raise ValueError('Invalid local quality inputs')
    ids=np.unique(np.asarray(selected,dtype=np.int64))
    if not len(ids) or ids.min()<0 or ids.max()>=len(f):raise ValueError('No valid local facets')
    _,e,inv,counts=edge_data(f)
    if np.any(counts!=2):raise ValueError('Local retriangulation requires closed manifold edges')
    neighbors=np.argsort(inv.ravel(),kind='stable').reshape(-1,2)//3
    edge_keys={tuple(row) for row in e.tolist()}
    target=np.unique(inv[ids]);target=target[:8192]
    oldq=_quality(q[f]);oldp=_quality(p[f]); options=[]
    for k in target:
        i,j=map(int,neighbors[k]);a,b=map(int,e[k]);fi=f[i];fj=f[j]
        if not any(fi[t]==a and fi[(t+1)%3]==b for t in range(3)):a,b=b,a
        c=next(int(x) for x in fi if x!=a and x!=b);d=next(int(x) for x in fj if x!=a and x!=b)
        key=tuple(sorted((c,d)))
        if c==d or key in edge_keys:continue
        new=np.array([[c,a,d],[d,b,c]],dtype=np.int64)
        nq=float(_quality(q[new]).min());np_=float(_quality(p[new]).min());oq=min(oldq[i],oldq[j]);op=min(oldp[i],oldp[j])
        if nq<=max(oq*1.12,oq+1e-6) or np_<op*.95:continue
        if not _patch_ok(p,a,b,c,d,limit) or not _patch_ok(q,a,b,c,d,limit):continue
        options.append((nq-oq,i,j,key,new))
    result=f.copy();used=set();new_edges=set();changed=0
    for _,i,j,key,new in sorted(options,key=lambda x:-x[0]):
        if i in used or j in used or key in new_edges:continue
        result[[i,j]]=new;used.update((i,j));new_edges.add(key);changed+=1
        if changed>=max_flips:break
    if changed:validate(p,result);validate(q,result)
    return result,changed
