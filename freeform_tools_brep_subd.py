"""Experimental inverse SubD reconstruction for closed triangle meshes.

Catmull-Clark / child UV / tensor interpolation adapted from FcSubDModelerWB
(subd_modeler.py, Sedat Kuran, copyright 2026, MIT; see LICENSE_FcSubDModelerWB).
FFT3D additions: linear subdivision stencils, regularized inverse fit,
feature candidates and strict source/BRep gates. No original CAD required.
"""
from time import perf_counter
import numpy as np


def catmull_clark(V,F,crease=()):
    """Closed oriented manifold; V can contain arbitrary linear stencil channels.
    Hard crease subset of Sedat's crease rules (no semisharp/open boundaries).
    """
    V=np.asarray(V,float); F=np.asarray(F,int); N=len(V); nF,deg=F.shape
    fv=F.ravel(); fidx=np.repeat(np.arange(nF),deg)
    nxt=np.roll(F,-1,axis=1).ravel(); prv=np.roll(np.arange(len(fv)).reshape(F.shape),1,axis=1).ravel()
    fp=V[F].mean(1); keys=np.minimum(fv,nxt)*N+np.maximum(fv,nxt)
    uniq,einv=np.unique(keys,return_inverse=True); einv=einv.ravel(); E=len(uniq); ea,eb=uniq//N,uniq%N
    ecnt=np.bincount(einv,minlength=E)
    if not np.all(ecnt==2):raise ValueError('SubD requires closed manifold edges.')
    efs=np.zeros((E,V.shape[1]));np.add.at(efs,einv,fp[fidx]); mid=(V[ea]+V[eb])/2; ep=mid/2+efs/(2*ecnt[:,None])
    n=np.bincount(fv,minlength=N).astype(float);fsum=np.zeros_like(V);np.add.at(fsum,fv,fp[fidx]);rsum=np.zeros_like(V);np.add.at(rsum,ea,mid);np.add.at(rsum,eb,mid); m=np.bincount(np.r_[ea,eb],minlength=N)
    if np.any(n==0):raise ValueError('Unused cage vertices.')
    nn=n[:,None]; Vn=(fsum/nn+2*rsum/m[:,None]+(nn-3)*V)/nn
    child=set()
    if crease:
        sharp=np.array([(int(a),int(b)) in crease for a,b in zip(ea,eb)])
        ep[sharp]=mid[sharp]; a,b=ea[sharp],eb[sharp]
        nc=np.bincount(np.r_[a,b],minlength=N); nb=np.zeros_like(V)
        np.add.at(nb,a,V[b]);np.add.at(nb,b,V[a]); two=nc==2
        Vn[two]=.75*V[two]+.125*nb[two]; Vn[nc>=3]=V[nc>=3]
        for e in np.flatnonzero(sharp):
            child.add(tuple(sorted((int(ea[e]),N+int(e))))); child.add(tuple(sorted((int(eb[e]),N+int(e)))))
    return np.concatenate([Vn,ep,fp]),np.stack([fv,N+einv,N+E+fidx,N+einv[prv]],1),child


def child_uv(P):
    return np.stack([P,(P+np.roll(P,-1,1))/2,np.repeat(P.mean(1,keepdims=True),4,1),(P+np.roll(P,1,1))/2],2).reshape(-1,4,2)


def stencil_grids(faces,nvertices,k=2,crease=()):
    """Return unique sample stencils and grid indices (shared by construction)."""
    V,F,C=catmull_clark(np.eye(nvertices),faces,crease); M=len(F); corners=F.copy()
    P=np.tile(np.array([[0,0],[1,0],[1,1],[0,1]],float),(M,1,1))
    for _ in range(k): V,F,C=catmull_clark(V,F,C);P=child_uv(P)
    n=2**k; grid=np.full((M,n+1,n+1),-1,int); parent=np.arange(len(F))//4**k;ij=np.rint(P*n).astype(int)
    grid[np.repeat(parent,4),ij[...,0].ravel(),ij[...,1].ravel()]=F.ravel()
    if np.any(grid<0):raise ValueError('Incomplete SubD sample grid.')
    return V,grid,corners


def cubic_interp(m):
    """Sedat's clamped, equally spaced cubic interpolation, symmetric under reversal."""
    from scipy.interpolate import BSpline
    t=np.linspace(0,1,m);inner=[float(t[j:j+3].mean()) for j in range(1,m-3)]
    knots=[0.]+inner+[1.]; mult=[4]+[1]*len(inner)+[4]; U=np.repeat(knots,mult)
    A=BSpline.design_matrix(t,U,3).toarray()
    return np.linalg.inv(A),knots,mult


def feature_edges(points,faces,angle=50.):
    """Cage dihedral heuristic, not a claim that source features are recovered."""
    t=points[faces]; normals=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); normals/=np.linalg.norm(normals,axis=1)[:,None]
    seen={}; sharp=set(); cutoff=np.cos(np.deg2rad(angle))
    for i,face in enumerate(faces):
        for a,b in zip(face,np.roll(face,-1)):
            key=tuple(sorted((int(a),int(b))))
            if key in seen:
                if normals[i]@normals[seen[key]]<cutoff:sharp.add(key)
            else:seen[key]=i
    return sharp


class Locator:
    def __init__(self,p,f):
        from vtkmodules.vtkCommonCore import vtkPoints, reference
        from vtkmodules.vtkCommonDataModel import vtkCellArray,vtkPolyData,vtkStaticCellLocator
        from vtkmodules.util.numpy_support import numpy_to_vtk,numpy_to_vtkIdTypeArray
        pts=vtkPoints();pts.SetData(numpy_to_vtk(np.ascontiguousarray(p),deep=True));cells=vtkCellArray();cells.SetData(3,numpy_to_vtkIdTypeArray(np.ascontiguousarray(f.ravel(),dtype=np.int64),deep=True))
        self.poly=vtkPolyData();self.poly.SetPoints(pts);self.poly.SetPolys(cells)
        self.loc=vtkStaticCellLocator();self.loc.SetDataSet(self.poly);self.loc.BuildLocator();self.ref=reference
    def closest(self,points):
        out=np.empty_like(points); d=np.empty(len(points)); q=[0.,0.,0.];cid=self.ref(0);sid=self.ref(0);d2=self.ref(0.)
        for i,p in enumerate(points):
            self.loc.FindClosestPoint(p,q,cid,sid,d2);out[i]=q;d[i]=np.sqrt(float(d2))
        return out,d


def inverse_fit(cage,stencils,locator,source,checkpoint=lambda s:None,rounds=8):
    """Regularized two-way ICP on sampled subdivision surface. Keep best score.
    Nearest-point matches remain heuristic; never replace final distance gates.
    """
    from scipy.spatial import cKDTree
    origin=cage.mean(0); initial=cage-origin; x=initial.copy(); A=stencils
    scale=max(np.linalg.norm(np.ptp(cage,axis=0)),1e-9)
    # Balance the two sample sets by count; lightly penalize cage motion.
    lam=.015*len(A)/len(x); eye=np.eye(len(x)); best=None
    for step in range(rounds+1):
        checkpoint('SubD inverse fitting %d / %d'%(step,rounds))
        P=A@x+origin; q,d=locator.closest(P); dsrc,ix=cKDTree(P).query(source)
        score=float(np.sqrt(np.mean(d*d)+np.mean(dsrc*dsrc)))
        if best is None or score<best[0]:best=(score,x.copy(),float(d.max()),float(dsrc.max()))
        if step==rounds:break
        B=A[ix]; w=.5*len(A)/len(B)
        rhs=A.T@(q-origin)+w*B.T@(source-origin)+lam*initial
        fit=np.linalg.solve(A.T@A+w*B.T@B+lam*eye,rhs)
        delta=fit-x; length=np.linalg.norm(delta,axis=1); delta*=np.minimum(1.,.1*scale/np.maximum(length,1e-15))[:,None]
        x+=.7*delta
    return best[1]+origin,dict(fit_rms=best[0],grid_to_mesh=best[2],mesh_to_grid=best[3])


def poles_from_grids(grids):
    inv,knots,mults=cubic_interp(grids.shape[1]); origin=grids[:,:1,:1,:]
    poles=np.einsum('ia,mabc,jb->mijc',inv,grids-origin,inv)+origin
    return poles,knots,mults


def validate_samples(poles,knots,mults,locator,tol,checkpoint=lambda s:None):
    from scipy.interpolate import BSpline
    U=np.repeat(knots,mults); t=np.linspace(0,1,13); B=BSpline.design_matrix(t,U,3).toarray()
    values=[]
    for i,P in enumerate(poles):
        if i%16==0:checkpoint('Checking SubD patch %d / %d'%(i+1,len(poles)))
        G=np.einsum('ia,abc,jb->ijc',B,P,B);du=np.diff(G,axis=0)[:,:-1];dv=np.diff(G,axis=1)[:-1];n=np.cross(du,dv);mag=np.linalg.norm(n,axis=2)
        if not np.isfinite(mag).all() or mag.min()<=max(1e-15,np.linalg.norm(np.ptp(P.reshape(-1,3),axis=0))**2*1e-12):raise ValueError('SubD degenerate sampled patch.')
        n/=mag[:,:,None]
        if min(np.sum(n[1:]*n[:-1],axis=2).min(),np.sum(n[:,1:]*n[:,:-1],axis=2).min())<=0:raise ValueError('SubD sampled normal reversal.')
        _,d=locator.closest(G.reshape(-1,3))
        if d.max()>tol:raise ValueError('SubD surface-to-mesh deviation %.6g mm > %.6g mm'%(d.max(),tol))
        values.extend(d)
    from freeform_tools_brep_quality import stats
    return stats(values)


def native_solid(poles,knots,mults,model,tol,checkpoint):
    import FreeCAD as App, Part
    from freeform_tools_sewing import sew_solid
    faces=[]
    for i,P in enumerate(poles):
        if i%24==0:checkpoint('Building SubD BRep faces')
        s=Part.BSplineSurface();s.buildFromPolesMultsKnots([[App.Vector(*v) for v in row] for row in P.tolist()],mults,mults,knots,knots,False,False,3,3)
        face=s.toShape()
        if not face.isValid() or len(face.Edges)!=4:raise ValueError('Invalid native SubD patch.')
        faces.append(face)
    checkpoint('Sewing SubD surfaces'); shape=sew_solid(App,Part,faces,1e-7)
    if (not shape.isClosed() or not shape.isValid() or len(shape.Solids)!=1 or len(shape.Shells)!=1 or len(shape.Faces)!=len(faces)):raise ValueError('Invalid SubD solid.')
    if len(shape.Vertexes)-len(shape.Edges)+len(shape.Faces)!=model.euler or len(shape.Edges)!=2*len(faces):raise ValueError('SubD topology changed.')
    checkpoint('Checking SubD BOP');
    from freeform_tools_brep_validation import check_topology
    check_topology(shape,tol)
    if shape.check(True):raise ValueError('SubD BOP failure.')
    if not np.isfinite(shape.Volume) or shape.Volume<=0 or abs(shape.Volume-model.volume)>model.area*tol:raise ValueError('SubD volume deviation exceeds budget.')
    # Native sewing must retain full supports and the same control nets.
    remaining=list(poles)
    for face in shape.Faces:
        s=face.Surface
        if (type(s).__name__!='BSplineSurface' or s.UDegree!=3 or s.VDegree!=3 or s.isURational() or s.isVRational() or list(s.getUMultiplicities())!=mults or list(s.getVMultiplicities())!=mults or not np.allclose(s.getUKnots(),knots,atol=1e-12,rtol=0) or not np.allclose(s.getVKnots(),knots,atol=1e-12,rtol=0) or not np.allclose(face.ParameterRange,[0,1,0,1],atol=1e-10,rtol=0)):
            raise ValueError('Native sewing changed SubD support.')
        net=np.array([[(v.x,v.y,v.z) for v in row] for row in s.getPoles()]);
        def same(orig):
            return net.shape==orig.shape and any(np.allclose(net,b[::u,::v],atol=1e-8,rtol=0) for b in (orig,orig.transpose(1,0,2)) for u,v in ((1,1),(-1,1),(1,-1),(-1,-1)))
        match=next((i for i,p in enumerate(remaining) if same(p)),None)
        if match is None:raise ValueError('Native SubD control net changed.')
        remaining.pop(match)
    return shape


class SubDBudget(Exception):pass


def reconstruct_subd(model,checkpoint=None,diagnostic=None,seconds=35.):
    """Bounded alternative; unchanged existing engines remain available."""
    from freeform_tools_brep_auto import StopReconstruction
    from freeform_tools_brep_cad import Result
    from freeform_tools_brep_general import _geometry, source_samples, check_edges, Patch
    from freeform_tools_brep_quality import stats
    from freeform_tools_mesh_cad import verified_native,native_arrays
    from freeform_tools_brep_scaffold import scaffolds
    import FreeCAD as App, Part
    start=perf_counter(); result=Result('failed',None,np.full_like(model.labels,-1),general={'attempts':[]}); tol=model.settings.organic_tolerance
    def tick(stage):
        if checkpoint:checkpoint(stage)
        if perf_counter()-start>seconds:raise SubDBudget('SubD experimental effort limit reached.')
    def event(*a,**kw):
        if diagnostic is not None:diagnostic.event(*a,**kw)
    def fail(msg):result.general['attempts'].append(str(msg));event('subd_rejected',reason=str(msg))
    try:
        tick('Validating SubD source');source,_=verified_native(model.points,model.faces,allow_exact=True)
        locator=Locator(model.points,model.faces); samples=source_samples(model.points,model.faces)
        fit_samples=source_samples(model.points,model.faces,limit=384)
        def native(n):
            m=source.copy()
            if n<len(model.faces):m.decimate(int(n))
            return native_arrays(m)
        def validate(p,f):
            if _geometry(p,f)[-1]!=model.euler:raise ValueError('SubD scaffold topology changed.')
            verified_native(p,f,allow_exact=True)
        for p,f,tag,backend in scaffolds(model.points,model.faces,(64,128,256),native,validate,256,tick,fail,event):
            # Keep memory bounded; remove unused vertices and remap.
            used,ix=np.unique(f,return_inverse=True);p=p[used];f=ix.reshape(f.shape)
            sharp=feature_edges(p,f)
            for crease in ([sharp,set()] if sharp else [set()]):
                try:
                    tick('Generating SubD stencils');A,G,C=stencil_grids(f,len(p),k=2,crease=crease)
                    x,info=inverse_fit(p,A,locator,fit_samples,tick)
                    event('subd_fit',scaffold=len(f),backend=backend,creases=len(crease),**info)
                    P,K,M=poles_from_grids((A@x)[G]);check_edges([Patch(tuple(c),n) for c,n in zip(C,P)])
                    # No relaxed tolerance: samples on the actual interpolated B-spline.
                    reverse=validate_samples(P,K,M,locator,tol,tick)
                    shape=native_solid(P,K,M,model,tol,tick);boundary=Part.makeCompound(shape.Faces);forward=[]
                    for i,q in enumerate(samples):
                        if i%16==0:tick('Checking SubD mesh-to-BRep distances')
                        d=float(boundary.distToShape(Part.Vertex(App.Vector(*q.tolist())))[0])
                        if not np.isfinite(d) or d>tol:raise ValueError('SubD mesh-to-BRep deviation %.6g mm > %.6g mm'%(d,tol))
                        forward.append(d)
                    result.status='complete';result.shape=shape;result.labels[:]=0;result.coverage=1.;result.forward=stats(forward);result.reverse=reverse;result.volume=float(shape.Volume);result.tolerance=float(shape.getTolerance(1));result.general.update(strategy='subd',patches=len(P),poles=int(np.prod(P.shape[:3])),scaffold=len(f),scaffold_backend=backend,creases=len(crease),**info);result.seconds=perf_counter()-start
                    return result
                except (StopReconstruction,SubDBudget):raise
                except Exception as exc:fail('%s / creases %d: %s'%(tag,len(crease),exc))
    except StopReconstruction:raise
    except Exception as exc:fail(str(exc) or type(exc).__name__)
    result.seconds=perf_counter()-start;result.issues[-1]='No inverse SubD candidate passed all gates.';return result
