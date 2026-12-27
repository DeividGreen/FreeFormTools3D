"""Experimental local bicubic atlas. No global radial chart or analytic recognition.

A decimated closed triangular scaffold defines topology, not final geometry.
Each triangle becomes three quads; shared curves use identical projected
samples. All native work is isolated in reconstruct_general().
"""
from dataclasses import dataclass
from time import perf_counter
import heapq
import numpy as np

from freeform_tools_brep_regions import Analysis, _topology, _components
from freeform_tools_brep_quality import stats
from freeform_tools_mesh_ffd import arrays

TARGETS = (32, 64, 128, 256)
MAX_SCAFFOLD = 256
MAX_ADAPTIVE_SCAFFOLD = 1024
ADAPTIVE_TARGETS = (64, 128, 256, 384, 512, 768)
MAX_INITIAL_ADAPTIVE_SCAFFOLD = 768
SECTION_ATTEMPTS = ((4,.35),(6,.35),(8,.15),(12,.15))


def _geometry(points, faces):
    p, f = arrays(points, faces)
    t = p[f]
    cross = np.cross(t[:,1]-t[:,0], t[:,2]-t[:,0])
    area = np.linalg.norm(cross, axis=1)*.5
    if not np.isfinite(area).all() or np.any(area <= 5e-15):
        raise ValueError('Degenerate triangles in local atlas.')
    _, i, j, outer, volume, euler = _topology(p, f)
    if len(outer) or volume is None or len(np.unique(_components(len(f),i//3,j//3))) != 1:
        raise ValueError('Local atlas requires one closed, oriented, connected mesh.')
    return p, f, area, volume, euler


def analyze_general(points, faces, settings):
    start = perf_counter()
    p,f,area,volume,euler = _geometry(points,faces)
    p,f=p.copy(),f.copy()
    p.flags.writeable=f.flags.writeable=False
    return Analysis(p,f,settings,[],np.full(len(f),-1,dtype=int),float(area.sum()),volume,euler,
                    np.empty((0,4),dtype=int),dict(bend=0,isolated=0,fit=0),perf_counter()-start)


def _closest(q, t):
    """Closest point on each closed triangle, including edges."""
    a,b,c=t.transpose(1,0,2)
    dot=lambda x,y: np.einsum('ij,ij->i',x,y)
    n=np.cross(b-a,c-a); nn=dot(n,n)
    h=dot(q-a,n); projection=q-h[:,None]/nn[:,None]*n
    best=np.full(len(t),np.inf); result=np.empty_like(a)
    inside=np.ones(len(t),bool)
    for x,y in ((a,b),(b,c),(c,a)):
        d=y-x; w=q-x
        v=x+np.clip(dot(w,d)/dot(d,d),0.,1.)[:,None]*d
        d2=dot(q-v,q-v); take=d2<best
        result[take]=v[take]; best[take]=d2[take]
        inside &= dot(np.cross(d,projection-x),n)>=0.
    result[inside]=projection[inside]; best[inside]=(h*h/nn)[inside]
    k=int(np.argmin(best)); return float(best[k]),result[k],k


class ProjectionTree:
    """Exact point-to-triangle search (up to float arithmetic), no SciPy."""
    def __init__(self, triangles):
        self.t=np.asarray(triangles,dtype=float)
        self.lo=self.t.min(axis=1); self.hi=self.t.max(axis=1)
        self.center=(self.lo+self.hi)*.5; self.nodes=[]
        self.root=self._build(np.arange(len(self.t)))

    def _build(self,ids):
        lo=self.lo[ids].min(axis=0); hi=self.hi[ids].max(axis=0)
        k=len(self.nodes); self.nodes.append(None)
        if len(ids)<=16:
            self.nodes[k]=(lo,hi,ids,None,None)
        else:
            axis=int(np.argmax(np.ptp(self.center[ids],axis=0)))
            m=len(ids)//2; ids=ids[np.argpartition(self.center[ids,axis],m)]
            a=self._build(ids[:m]); b=self._build(ids[m:])
            self.nodes[k]=(lo,hi,None,a,b)
        return k

    def closest(self,q):
        def bound(k):
            lo,hi,*_=self.nodes[k]
            d=np.maximum(0.,np.maximum(lo-q,q-hi)); return float(d@d)
        heap=[(bound(self.root),self.root)]; best=np.inf; point=None; idx=-1
        while heap:
            d,k=heapq.heappop(heap)
            if d>best+1e-14: break
            _,_,ids,a,b=self.nodes[k]
            if ids is not None:
                distance,p,i=_closest(q,self.t[ids])
                if distance<best: best,point,idx=distance,p,int(ids[i])
            else:
                for child in (a,b):
                    dd=bound(child)
                    if dd<=best+1e-14: heapq.heappush(heap,(dd,child))
        return point,float(np.sqrt(best)),idx

    def distances(self,points):
        return np.array([self.closest(q)[1] for q in points])


def basis(t):
    t=np.asarray(t); s=1-t
    return np.column_stack((s**3,3*t*s*s,3*t*t*s,t**3))


def evaluate(net,t):
    b=basis(t)
    return np.einsum('ui,vj,ijc->uvc',b,b,net)


@dataclass
class Patch:
    corners: tuple
    net: np.ndarray


def check_regular_patch(net):
    """Sample actual Jacobian normals, not a projection onto a fixed plane.
    A patch may turn beyond 90 degrees relative to its scaffold. Reject
    sampled degeneracy or abrupt reversal; native BOP still guards overlaps.
    This is a sampled prefilter, not a proof of regularity.
    """
    t=np.linspace(0,1,13); b=basis(t)
    d=3*np.column_stack((-(1-t)**2,(1-t)**2-2*t*(1-t),2*t*(1-t)-t*t,t*t))
    du=np.einsum('ui,vj,ijc->uvc',d,b,net)
    dv=np.einsum('ui,vj,ijc->uvc',b,d,net)
    n=np.cross(du,dv); mag=np.linalg.norm(n,axis=2)
    scale=float(np.linalg.norm(np.ptp(net.reshape(-1,3),axis=0)))
    if not np.isfinite(mag).all() or mag.min()<=max(1e-14,scale*scale*1e-10):
        raise ValueError('Degenerate local B-spline Jacobian.')
    n/=mag[:,:,None]
    if min(np.sum(n[1:]*n[:-1],axis=2).min(),np.sum(n[:,1:]*n[:,:-1],axis=2).min())<=0:
        raise ValueError('Abrupt local B-spline normal reversal (possible fold).')


def fit_patches(points, faces, tree, blend=1.):
    """Split each oriented scaffold triangle into 3 quads. Shared projected
    samples are cached before fitting; cubic boundary poles are shared to
    numerical precision. Every input facet has exactly three output faces.
    """
    p=np.asarray(points); f=np.asarray(faces)
    if not 0.<blend<=1.:raise ValueError('Projection blend must be in (0,1].')
    def project(q):return q+blend*(tree.closest(q)[0]-q)
    nodes=list(p); mid={}; quads=[]
    def midpoint(a,b):
        key=tuple(sorted((a,b)))
        if key not in mid:
            mid[key]=len(nodes); nodes.append((p[a]+p[b])*.5)
        return mid[key]
    for a,b,c in f.tolist():
        ab,bc,ca=midpoint(a,b),midpoint(b,c),midpoint(c,a)
        center=len(nodes); nodes.append((p[a]+p[b]+p[c])/3.)
        quads.extend(((a,ab,center,ca),(b,bc,center,ab),(c,ca,center,bc)))
    nodes=np.asarray(nodes); projected={}; edges={}
    t=np.linspace(0,1,4); inverse=np.linalg.inv(basis(t))
    def vertex(k):
        if k not in projected: projected[k]=project(nodes[k])
        return projected[k]
    def edge(a,b):
        key=tuple(sorted((a,b)))
        if key not in edges:
            x,y=key
            edges[key]=np.array([vertex(x),*(project((1-v)*nodes[x]+v*nodes[y]) for v in t[1:-1]),vertex(y)])
        return edges[key] if a<b else edges[key][::-1]
    patches=[]
    for a,b,c,d in quads:
        sample=np.empty((4,4,3))
        sample[:,0]=edge(a,b); sample[-1,:]=edge(b,c)
        sample[:,-1]=edge(d,c); sample[0,:]=edge(a,d)
        for i,u in enumerate(t[1:-1],1):
            for j,v in enumerate(t[1:-1],1):
                q=(1-u)*(1-v)*nodes[a]+u*(1-v)*nodes[b]+u*v*nodes[c]+(1-u)*v*nodes[d]
                sample[i,j]=project(q)
        # Centering avoids loss of precision for distant placements.
        origin=sample[0,0]; net=np.einsum('iu,jv,uvc->ijc',inverse,inverse,sample-origin)+origin
        # Retain previously accepted charts; if the coarse plane test fails,
        # allow a regularly turning surface instead of rejecting solely on
        # its direction relative to a flat scaffold. Both paths still have
        # identical final BRep, BOP, topology, and deviation gates.
        g=evaluate(net,np.linspace(0,1,9))
        du=np.diff(g,axis=0)[:,:-1]; dv=np.diff(g,axis=1)[:-1]
        n=np.cross(nodes[b]-nodes[a],nodes[d]-nodes[a]); n/=np.linalg.norm(n)
        if np.min(np.einsum('ijk,k->ij',np.cross(du,dv),n))<=1e-14:
            try:check_regular_patch(net)
            except ValueError as exc:raise ValueError('Patch %d: %s'%(len(patches)+1,exc)) from exc
        patches.append(Patch((a,b,c,d),net))
    check_edges(patches)
    return patches


def check_edges(patches):
    shared={}
    for patch in patches:
        a,b,c,d=patch.corners; n=patch.net
        for x,y,poles in ((a,b,n[:,0]),(b,c,n[-1,:]),(c,d,n[::-1,-1]),(d,a,n[0,::-1])):
            key=tuple(sorted((x,y))); canonical=poles if x<y else poles[::-1]
            if key not in shared: shared[key]=[(x<y,canonical)]
            else: shared[key].append((x<y,canonical))
    for pair in shared.values():
        if len(pair)!=2 or pair[0][0]==pair[1][0] or not np.allclose(pair[0][1],pair[1][1],atol=1e-8,rtol=0):
            raise ValueError('Local atlas has inconsistent shared boundary curves.')
    return len(shared)


def source_samples(points,faces,limit=768):
    """Deterministic spatial stratification, large facets and extremal vertices."""
    triangles=points[faces]; c=triangles.mean(axis=1)
    order=np.lexsort((c[:,2],c[:,1],c[:,0]))
    areas=np.linalg.norm(np.cross(triangles[:,1]-triangles[:,0],triangles[:,2]-triangles[:,0]),axis=1)
    ids=np.unique(np.r_[order[np.linspace(0,len(order)-1,min(limit,len(order)),dtype=int)],np.argsort(areas)[-64:]])
    t=triangles[ids]; center=t.mean(axis=1)
    return np.unique(np.vstack((center,t.reshape(-1,3),(t+np.roll(t,1,axis=1)).reshape(-1,3)*.5,
                              points[np.r_[points.argmin(axis=0),points.argmax(axis=0)]])),axis=0)


def reverse_samples(patches,tree,tolerance):
    # Sample actual parametric surfaces (not a coarse triangulation).
    values=[]; stations=np.linspace(0,1,7)
    for patch in patches:
        d=tree.distances(evaluate(patch.net,stations).reshape(-1,3))
        if d.max()>tolerance:
            raise ValueError('Local patch deviation %.6g mm > %.6g mm.'%(d.max(),tolerance))
        values.extend(d)
    return stats(values)


def _native_shape(patches,model,app,part,tolerance):
    from freeform_tools_sewing import sew_solid
    faces=[]
    for patch in patches:
        s=part.BSplineSurface()
        s.buildFromPolesMultsKnots([[app.Vector(*v) for v in row] for row in patch.net.tolist()],
                                  [4,4],[4,4],[0.,1.],[0.,1.],False,False,3,3)
        face=s.toShape()
        if not face.isValid() or len(face.Edges)!=4: raise ValueError('Invalid native local patch.')
        faces.append(face)
    shape=sew_solid(app,part,faces,1e-7)
    if (shape.isNull() or not shape.isValid() or not shape.isClosed() or len(shape.Solids)!=1 or len(shape.Shells)!=1
        or not shape.Shells[0].isClosed() or len(shape.Faces)!=len(faces)):
        raise ValueError('Invalid native local atlas solid.')
    if len(shape.Vertexes)-len(shape.Edges)+len(shape.Faces)!=model.euler or len(shape.Edges)!=check_edges(patches):
        raise ValueError('Local atlas changed mesh topology.')
    from freeform_tools_brep_validation import check_topology
    check_topology(shape,tolerance)
    if shape.check(True): raise ValueError('Local atlas failed BOP check.')
    if not np.isfinite(shape.Volume) or shape.Volume<=0 or abs(shape.Volume-model.volume)>model.area*tolerance:
        raise ValueError('Local atlas volume deviation exceeds budget.')
    # Match the unchanged native control nets; no relying on face ordering.
    remaining=list(patches)
    for face in shape.Faces:
        s=face.Surface
        if (type(s).__name__!='BSplineSurface' or s.UDegree!=3 or s.VDegree!=3 or s.isURational() or s.isVRational()
            or list(s.getUMultiplicities())!=[4,4] or list(s.getVMultiplicities())!=[4,4]
            or not np.allclose(s.getUKnots(),[0,1],atol=1e-12,rtol=0) or not np.allclose(s.getVKnots(),[0,1],atol=1e-12,rtol=0)
            or not np.allclose(face.ParameterRange,[0,1,0,1],atol=1e-10,rtol=0)):
            raise ValueError('Native sewing changed the local surface support.')
        net=np.array([[(v.x,v.y,v.z) for v in row] for row in s.getPoles()])
        def same_support(original):
            if net.shape!=original.shape:return False
            for base in (original,original.transpose(1,0,2)):
                for u,v in ((1,1),(-1,1),(1,-1),(-1,-1)):
                    if np.allclose(net,base[::u,::v],atol=1e-8,rtol=0):return True
            return False
        match=next((i for i,p in enumerate(remaining) if same_support(p.net)),None)
        if match is None: raise ValueError('Native surface does not match local patch.')
        patch=remaining.pop(match); g=evaluate(patch.net,[.49,.51]); n=np.cross(g[1,0]-g[0,0],g[0,1]-g[0,0])
        normal=face.normalAt(.5,.5)
        if n@np.array([normal.x,normal.y,normal.z])<=0: raise ValueError('Native patch orientation changed.')
    return shape


def reconstruct_general(model, adaptive=False, mode=None, checkpoint=None, diagnostic=None):
    from freeform_tools_brep_auto import StopReconstruction
    mode = mode or ('adaptive' if adaptive else 'both')
    adaptive = mode == 'adaptive'
    tick = checkpoint or (lambda stage: None)
    import FreeCAD as App
    import Part
    from freeform_tools_mesh_cad import verified_native,native_arrays
    from freeform_tools_brep_cad import Result
    start=perf_counter(); notes=[]
    result=Result('failed',None,np.full_like(model.labels,-1),general={'attempts':[]})
    tolerance=model.settings.organic_tolerance
    feedback=[]
    def failure(message):
        result.general["attempts"].append(message)
        if diagnostic is not None: diagnostic.event("attempt_rejected", reason=message)
    def accept(patches,metadata):
        stage='BRep-to-mesh deviation'
        try:
            tick('Checking patch distances')
            reverse=reverse_samples(patches,tree,tolerance)
            tick('Sewing and checking solid')
            stage='native sewing / topology / BOP'
            shape=_native_shape(patches,model,App,Part,tolerance)
            stage='mesh-to-BRep deviation'
            boundary=Part.makeCompound(shape.Faces)
            forward=[]
            for i,q in enumerate(samples):
                if i % 16 == 0: tick("Checking mesh-to-solid distances")
                d=float(boundary.distToShape(Part.Vertex(App.Vector(*q.tolist())))[0])
                if not np.isfinite(d) or d>tolerance:
                    feedback.append(q.copy())
                    if diagnostic is not None:
                        diagnostic.event("source_deviation", point_mm=q.tolist(), distance_mm=d if np.isfinite(d) else None, tolerance_mm=tolerance)
                    raise ValueError('Source-to-BRep deviation %.6g mm > %.6g mm.'%(d,tolerance))
                forward.append(d)
        except StopReconstruction:
            raise
        except Exception as exc:
            raise ValueError('%s: %s'%(stage,str(exc) or type(exc).__name__)) from exc
        result.status='complete'; result.shape=shape; result.labels[:]=0
        result.coverage=1.; result.forward=stats(forward); result.reverse=reverse
        result.volume=float(shape.Volume); result.tolerance=float(shape.getTolerance(1))
        result.general.update(metadata,patches=len(patches),poles=16*len(patches))
    try:
        tick("Validating source mesh")
        source,note=verified_native(model.points,model.faces,allow_exact=True)
        if note:
            notes.append(note)
            if diagnostic is not None: diagnostic.event('source_validation_note', reason=note)
        tick("Building source projection index")
        tree=ProjectionTree(model.points[model.faces]); samples=source_samples(model.points,model.faces)
        # A periodic meridian is a second chart family, not a required type of
        # surface. Only genus-one meshes can use this candidate. No original CAD.
        if model.euler==0 and mode in ('both','section'):
            from freeform_tools_brep_section_atlas import section_patches
            for angular,frac in SECTION_ATTEMPTS:
                tick("Fitting periodic sections")
                tag='Periodic section %d (profile %.3g mm)'%(angular,tolerance*frac)
                stage='meridian / profile fit'
                try:
                    patches,metadata=section_patches(model,angular,tolerance*frac)
                    tag+=' / %d patches'%len(patches)
                    stage='validation'
                    accept(patches,dict(metadata,strategy='section'))
                    break
                except StopReconstruction:
                    raise
                except Exception as exc:
                    failure('%s [%s]: %s'%(tag,stage,str(exc) or type(exc).__name__))
        if result.shape is None and mode != 'section':
            from freeform_tools_brep_scaffold import scaffolds
            def native_scaffold(target):
                scaffold=source.copy()
                if target<len(model.faces):scaffold.decimate(int(target))
                return native_arrays(scaffold)
            def validate_scaffold(p,f):
                _,_,_,_,euler=_geometry(p,f)
                if euler!=model.euler:raise ValueError('Decimation changed mesh topology.')
                verified_native(p,f,allow_exact=True)
            candidates=scaffolds(model.points,model.faces,ADAPTIVE_TARGETS if adaptive else TARGETS,
                                native_scaffold,validate_scaffold,
                                MAX_INITIAL_ADAPTIVE_SCAFFOLD if adaptive else MAX_SCAFFOLD,
                                tick,failure,diagnostic.event if diagnostic is not None else None,
                                alternative=adaptive)
            for p,f,tag,backend in candidates:
                stage='scaffold fitting'
                try:
                    if adaptive:
                        from freeform_tools_brep_adaptive import adaptive_patches
                        try:
                            for candidate,metadata in adaptive_patches(p,f,tree,tolerance,
                                                               min(MAX_ADAPTIVE_SCAFFOLD,(len(model.faces)-1)//3),
                                                               feedback=feedback, checkpoint=tick, diagnostic=diagnostic):
                                try:
                                    if len(candidate)>=len(model.faces):
                                        raise ValueError('Adaptive atlas does not reduce face count.')
                                    accept(candidate,dict(metadata,scaffold_backend=backend))
                                    break
                                except StopReconstruction:
                                    raise
                                except Exception as exc:
                                    failure('Adaptive %s: %s'%('; '.join(metadata['trace']),exc))
                        except StopReconstruction:
                            raise
                        except Exception as exc:
                            failure('Adaptive: %s'%exc)
                        if result.shape is not None:break
                        continue
                    stage='local patch fitting'
                    # A weaker common projection can avoid local overshoot;
                    # the original tolerance and solid validity are not relaxed.
                    for blend in (1.,.65,.35):
                        tick("Fitting local patches (projection %.2f)" % blend)
                        try:patches=fit_patches(p,f,tree,blend=blend)
                        except ValueError as exc:
                            failure('%s [projection %.2f]: %s'%(tag,blend,exc));continue
                        try:
                            accept(patches,dict(strategy='local',scaffold=len(f),blend=blend,scaffold_backend=backend))
                            break
                        except StopReconstruction:
                            raise
                        except Exception as exc:
                            failure('%s [projection %.2f]: %s'%(tag,blend,exc))
                    if result.shape is not None:break
                except StopReconstruction:
                    raise
                except Exception as exc:
                    failure('%s [%s]: %s'%(tag,stage,str(exc) or type(exc).__name__))
        if result.shape is None:result.issues[-1]=('No adaptive atlas passed all validation gates.' if adaptive else 'No local or periodic atlas passed all validation gates.')
    except StopReconstruction:
        raise
    except Exception as exc:
        reason=getattr(exc,'details',{}).get('exact_reason','')
        result.issues[-1]='Source mesh / setup: '+(str(exc) or type(exc).__name__)+((' · '+reason) if reason else '')
    result.notes=notes;result.seconds=perf_counter()-start
    return result
