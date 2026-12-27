"""Geometry-agnostic conforming local refinement for the experimental atlas.

Only NumPy and the existing point-to-triangle search are required. No shape
recognition, source CAD, or additional FreeCAD dependencies. A shared edge is
fitted once; local interior damping never changes it. Bad charts request local
conforming refinement. Final native topology and distance gates are unchanged.
"""
import numpy as np
from freeform_tools_brep_general import Patch, basis, evaluate, check_edges, check_regular_patch

# Oversampled least squares with fixed endpoints / fixed boundary poles.
STATIONS = np.linspace(0., 1., 7)
B = basis(STATIONS)
BI = B[1:-1, 1:-1]
INV = np.linalg.pinv(BI)
CHECK = np.linspace(0., 1., 7)


def refine_scaffold(points, faces, marked, tree):
    """Red/green splitting: all edges of marked triangles, compatible splits
    of their neighbors. Preserve orientation and the abstract mesh topology.
    New midpoints can follow the source, provided incident triangles do
    not collapse or reverse relative to the conforming linear split.
    """
    p = list(np.asarray(points, dtype=float)); f = np.asarray(faces, dtype=int)
    split = {}
    def key(a,b): return (min(a,b), max(a,b))
    for i in sorted(set(marked)):
        a,b,c = f[i]
        for x,y in ((a,b),(b,c),(c,a)):
            k=key(x,y)
            if k not in split:
                split[k]=len(p);p.append((p[x]+p[y])*.5)
    out=[]
    for a,b,c in f:
        m=[split.get(key(a,b)),split.get(key(b,c)),split.get(key(c,a))]
        k=sum(x is not None for x in m)
        if k==0:out.append((a,b,c))
        elif k==3:
            x,y,z=m;out.extend(((a,x,z),(x,b,y),(z,y,c),(x,y,z)))
        elif k==1:
            j=next(i for i,x in enumerate(m) if x is not None)
            v=(a,b,c);a1,b1,c1=v[j],v[(j+1)%3],v[(j+2)%3];x=m[j]
            out.extend(((a1,x,c1),(x,b1,c1)))
        else:
            j=next(i for i,x in enumerate(m) if x is None)
            v=(a,b,c);a1,b1,c1=v[j],v[(j+1)%3],v[(j+2)%3];y=m[(j+1)%3];z=m[(j+2)%3]
            out.append((c1,z,y))
            # Split the remaining quadrilateral along its shorter diagonal.
            if np.linalg.norm(p[a1]-p[y]) <= np.linalg.norm(p[b1]-p[z]):
                out.extend(((a1,b1,y),(a1,y,z)))
            else:out.extend(((a1,b1,z),(b1,y,z)))
    p=np.asarray(p); out=np.asarray(out,dtype=int)
    # Move only newly inserted vertices. The same point is shared by all
    # adjacent triangles. Reject projected locations that would collapse
    # or reverse any incident triangle; retain the linear midpoint instead.
    for (a,b),i in split.items():
        incident=out[np.any(out==i,axis=1)]
        tri=p[incident]; normal=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
        mag=np.linalg.norm(normal,axis=1)
        q=tree.closest(p[i])[0]
        if np.linalg.norm(q-p[i])>.5*np.linalg.norm(p[a]-p[b]):continue
        old=p[i].copy();p[i]=q
        tri=p[incident]; new=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);newmag=np.linalg.norm(new,axis=1)
        if np.any(newmag<.05*mag) or np.any(np.sum(new*normal,axis=1)<.1*mag*newmag):p[i]=old
    return p,out


class AdaptiveFitter:
    def __init__(self, tree, tolerance):
        self.tree=tree;self.tol=tolerance;self.cache={};self.patch_cache={}

    def project(self,q):
        # Cache identical geometric samples across refinement rounds. Exact
        # float tuple; no rounding or tolerance-based geometry merging.
        key=tuple(q)
        if key not in self.cache:self.cache[key]=self.tree.closest(q)[0]
        return self.cache[key]

    def fit(self,points,faces,checkpoint=None):
        p=np.asarray(points); nodes=list(p); mid={}; quads=[]
        def midpoint(a,b):
            key=tuple(sorted((a,b)))
            if key not in mid:mid[key]=len(nodes);nodes.append((p[a]+p[b])*.5)
            return mid[key]
        for i,(a,b,c) in enumerate(faces):
            ab,bc,ca=midpoint(a,b),midpoint(b,c),midpoint(c,a)
            center=len(nodes);nodes.append((p[a]+p[b]+p[c])/3.)
            quads.extend(((i,a,ab,center,ca),(i,b,bc,center,ab),(i,c,ca,center,bc)))
        nodes=np.asarray(nodes);vertices={};edges={}
        def vertex(i):
            if i not in vertices:vertices[i]=self.project(nodes[i])
            return vertices[i]
        def edge(a,b):
            key=tuple(sorted((a,b)))
            if key not in edges:
                x,y=key; origin=vertex(x); end=vertex(y)-origin
                raw=np.array([self.project((1-t)*nodes[x]+t*nodes[y])-origin for t in STATIONS[1:-1]])
                inner=INV@(raw-B[1:-1,3,None]*end)
                edges[key]=np.vstack((np.zeros(3),inner,end))+origin
            return edges[key] if a<b else edges[key][::-1]
        patches=[];bad={};errors={}
        for index,(parent,a,b,c,d) in enumerate(quads):
            if checkpoint and index % 12 == 0:checkpoint("Fitting adaptive patch %d / %d"%(index+1,len(quads)))
            # Unchanged chart geometry can be reused across refinement rounds.
            # Use coordinates, not transient quad node identifiers.
            key=tuple(tuple(nodes[i]) for i in (a,b,c,d))
            cached=self.patch_cache.get(key)
            if cached is not None:
                best,best_err=cached
                if best is None or best_err>self.tol:
                    bad[parent]=max(bad.get(parent,0.),best_err/self.tol)
                    errors[parent]='cached fold or distance failure'
                if best is not None:patches.append(Patch((a,b,c,d),best))
                continue
            net=np.empty((4,4,3));net[:,0]=edge(a,b);net[-1,:]=edge(b,c)
            net[:,-1]=edge(d,c);net[0,:]=edge(a,d)
            origin=net[0,0].copy();net-=origin
            # Coons control net: smooth transfinite interpolation of the
            # shared boundaries. It is the regularization baseline.
            for i,u in enumerate((1/3,2/3),1):
                for j,v in enumerate((1/3,2/3),1):
                    bil=(1-u)*(1-v)*net[0,0]+u*(1-v)*net[-1,0]+u*v*net[-1,-1]+(1-u)*v*net[0,-1]
                    net[i,j]=(1-v)*net[i,0]+v*net[i,-1]+(1-u)*net[0,j]+u*net[-1,j]-bil
            base=net.copy();grid=evaluate(base,STATIONS)
            target=np.array([[self.project(q+origin)-origin for q in row] for row in grid[1:-1,1:-1]])
            correction=np.einsum('iu,jv,uvc->ijc',INV,INV,target-grid[1:-1,1:-1])
            best=None; best_err=np.inf; reason='fold or degenerate chart'
            for damping in (1.,.75,.5,.25,0.):
                trial=base.copy();trial[1:-1,1:-1]+=damping*correction;trial+=origin
                try:check_regular_patch(trial)
                except ValueError:continue
                err=float(self.tree.distances(evaluate(trial,CHECK).reshape(-1,3)).max())
                if err<best_err:best,best_err=trial,err
                if err<=self.tol:break
            self.patch_cache[key]=(best,best_err)
            if best is None or best_err>self.tol:
                score=best_err/self.tol if best is not None else float('inf')
                bad[parent]=max(bad.get(parent,0.),score)
                reason='distance %.6g mm'%best_err if best is not None else reason
                errors[parent]=reason
            if best is not None:patches.append(Patch((a,b,c,d),best))
        if not bad:check_edges(patches)
        return patches,bad,errors


def adaptive_patches(points, faces, tree, tolerance, max_triangles=256, rounds=5, feedback=None, checkpoint=None, diagnostic=None):
    """Yield candidate atlases; keep refining only failed chart neighborhoods.
    The optional feedback list accepts a source point rejected by the final
    mesh-to-BRep gate, so the closest chart neighborhood can be refined too.
    """
    p=np.asarray(points); f=np.asarray(faces); fitter=AdaptiveFitter(tree,tolerance)
    trace=[]
    for step in range(rounds):
        if checkpoint:checkpoint("Adaptive refinement round %d"%(step+1))
        patches,bad,errors=fitter.fit(p,f,checkpoint=checkpoint)
        trace.append('round %d: %d triangles, %d failed chart groups'%(step+1,len(f),len(bad)))
        if diagnostic is not None:
            worst=sorted(bad,key=lambda i:(-bad[i],i))[:12]
            diagnostic.event('adaptive_round', round=step+1, triangles=len(f), failed_groups=len(bad),
                             worst=[dict(triangle=int(i), center_mm=p[f[i]].mean(axis=0).tolist(),
                                         reason=errors.get(i,''), ratio=float(bad[i]) if np.isfinite(bad[i]) else None) for i in worst])
        if not bad:
            if feedback is not None:feedback.clear()
            yield patches,dict(strategy='adaptive',scaffold=len(f),blend=1.,rounds=step+1,trace=list(trace))
            if feedback is None or not feedback:return
            # A missing source sample can reveal an under-resolved feature
            # even if every reverse patch sample was within tolerance.
            q=np.asarray(feedback[-1]);centers=p[f].mean(axis=1)
            best=int(np.argmin(np.linalg.norm(centers-q,axis=1)))
            bad={best:float('inf')}
        if step+1==rounds:break
        # Each red split adds at most six triangles including neighbors.
        # Fit as many worst regions as the remaining face budget permits.
        budget=max_triangles-len(f)
        if budget<3:break
        marked=sorted(bad,key=lambda i:(-bad[i],i))[:max(1,budget//6)]
        while marked:
            p2,f2=refine_scaffold(p,f,marked,tree)
            if len(f2)<=max_triangles:break
            marked=marked[:-1]
        if not marked:break
        p,f=p2,f2
    raise ValueError('; '.join(trace)+'; local refinement budget exhausted.')
