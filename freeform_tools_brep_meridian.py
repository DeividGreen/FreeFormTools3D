"""Coherent local meridian supports on the ORIGINAL mesh.

A rotational axis is a hypothesis, not a requirement on the whole object.
Repeated meridian stations supply line/circle hypotheses. Validate each
connected 3D region, independent of its neighbors, including chord samples
and oriented normals. No STEP reference or model-specific dimensions.
"""
from dataclasses import dataclass, replace
from itertools import combinations
import math
import numpy as np
from freeform_tools_brep_regions import Region, Plane, _components, _groups, _topology
from freeform_tools_brep_cylinder import Cylinder, basis
from freeform_tools_brep_quadric import Cone, Sphere, Samples


@dataclass(frozen=True)
class Torus:
    origin: np.ndarray
    axis: np.ndarray
    major: float
    minor: float
    inward: bool
    residual: float = 0.
    rms: float = 0.
    facet: float = 0.
    stability: float = 1.
    witness: object = None
    kind = 'torus'

    def radial(self,p):
        d=p-self.origin
        return d-(d@self.axis)[...,None]*self.axis

    def errors(self,p):
        d=p-self.origin
        return np.hypot(np.linalg.norm(self.radial(p),axis=-1)-self.major,d@self.axis)-self.minor


def _cluster(x,eps):
    order=np.argsort(x,kind='stable')
    starts=np.r_[0,np.flatnonzero(np.diff(x[order])>eps)+1,len(x)]
    labels=np.empty(len(x),dtype=int)
    labels[order]=np.repeat(np.arange(len(starts)-1),np.diff(starts))
    return labels


def _stations(q,eps):
    _,ids=np.unique(np.column_stack((_cluster(q[:,0],eps),_cluster(q[:,1],eps))),axis=0,return_inverse=True)
    count=np.bincount(ids)
    centers=np.column_stack([np.bincount(ids,weights=x)/count for x in q.T])
    return centers,ids,count


def _hypotheses(q,edges,eps,extent,radial=True):
    # Generate hypotheses from local mesh edges, not arbitrary 3-point RANSAC.
    adj=[[] for _ in q];seen=set()
    for a,b in edges:
        v=q[b]-q[a];length=np.linalg.norm(v)
        if length<8*eps:continue
        n=np.array([-v[1],v[0]])/length
        if n[np.argmax(abs(n))]<0:n=-n
        h=float(q[a]@n)
        key=('l',*np.round(np.r_[n*extent,h]/(8*eps)).astype(int))
        if key not in seen:
            seen.add(key);yield ('line',n,h)
        adj[a].append(b);adj[b].append(a)
    for i,nn in enumerate(adj):
        if len(nn)>16:
            nn=sorted(nn,key=lambda j:np.linalg.norm(q[i]-q[j]))[:16]
        for j,k in combinations(nn,2):
            a,b=q[j]-q[i],q[k]-q[i]
            det=a[0]*b[1]-a[1]*b[0]
            if abs(det)<.015*np.linalg.norm(a)*np.linalg.norm(b):continue
            u,v=a@a/2,b@b/2
            c=q[i]+np.array([u*b[1]-v*a[1],a[0]*v-b[0]*u])/det
            r=np.linalg.norm(c-q[i])
            if not 16*eps<r<4*extent or (radial and c[0]<-eps):continue
            key=('c',*np.round(np.r_[c,r]/(16*eps)).astype(int))
            if key not in seen:
                seen.add(key);yield ('circle',c,r)


def _line_fit(x):
    center=x.mean(axis=0)
    _,_,vt=np.linalg.svd(x-center,full_matrices=False)
    n=vt[-1]
    return n,float(n@center)


def _circle_fit(x):
    c=x.mean(axis=0);q=x-c
    v,_,rank,_=np.linalg.lstsq(np.c_[2*q,np.ones(len(q))],np.sum(q*q,axis=1),rcond=1e-10)
    r2=v[2]+v[:2]@v[:2]
    if rank!=3 or r2<=0:return None
    return c+v[:2],math.sqrt(r2)


def _make_support(model, ids, origin, axis, kind, v, t, area, normals, eps):
    p,f=model.points,model.faces
    data=Samples(p,f,area,normals,ids)
    d=data.points-origin;z=d@axis;rho=np.linalg.norm(d-z[:,None]*axis,axis=1)
    mid=p[f[ids]].mean(axis=1)-origin;h=mid@axis;rad=mid-h[:,None]*axis
    rr=np.linalg.norm(rad,axis=1);unit=rad/np.maximum(rr[:,None],1e-20)
    if kind=='line':
        n,off=v,t
        if abs(n[0])<1e-5:
            normal=axis*np.sign(n[1]);station=origin+axis*(off/n[1])
            dots=normals[ids]@normal
            if np.mean(dots)<0:normal=-normal;dots=-dots
            if dots.min()<.9999:return None
            err=abs((data.points-station)@normal).max()
            return Plane(station,normal,float(err),0.) if err<=eps else None
        slope=-n[1]/n[0];r=off/n[0]
        if np.min(r+slope*z)<-eps:return None
        expected=(unit-slope*axis)/math.hypot(1.,slope)
        if abs(slope)<1e-5:
            radius=float(rho.mean())
            if radius<=eps:return None
            from freeform_tools_brep_cylinder import _range
            bounds=_range(d-z[:,None]*axis,data.faces)
            if bounds is None:return None
            lo,hi,angle=bounds
            err=rho-radius
            facet=max(abs(lo-radius),abs(hi-radius))
            inward=float(data.w@np.einsum('ij,ij->i',expected,normals[ids]))<0
            s=Cylinder(origin,axis,radius,radius,float(abs(err).max()),float(abs(err).max()),float(np.sqrt(np.mean(err*err))),facet,facet,angle,inward,360.,float(z.min()),float(z.max()))
        else:
            s=Cone(origin,axis,float(r),float(slope),float(z.min()),float(z.max()),360.,False,0.,0.,0.,1.)
    else:
        c,r=v,t
        if c[0]<=r+eps:return None # regular ring tori only
        expected=(unit*(rr-c[0])[:,None]+(h-c[1])[:,None]*axis)
        expected/=np.maximum(np.linalg.norm(expected,axis=1)[:,None],1e-20)
        mer=np.column_stack((rho-c[0],z-c[1]))
        av=np.linalg.eigvalsh(mer.T@mer/len(mer))
        # At least a resolved meridian arc, not a tiny near-planar sliver.
        if av[0] < r*r*.00008:return None
        s=Torus(origin+axis*c[1],axis,float(c[0]),float(r),False)
    dots=np.einsum('ij,ij->i',expected,normals[ids])
    sign=-1 if data.w@dots<0 else 1
    if np.min(sign*dots)<.90 or data.w@(1-sign*dots)>.012:return None
    s=replace(s,inward=sign<0)
    if s.kind!='cylinder':
        # Samples.check has exact chord extrema for sphere/cone; torus
        # validation below uses explicit midpoint/centroid samples.
        if s.kind=='torus':
            tri=p[f[ids]]
            e=s.errors(data.points);q=np.vstack([tri.mean(1),*((tri[:,i]+tri[:,(i+1)%3])*.5 for i in range(3))])
            err=abs(s.errors(q));idx=np.argmax(err)
            s=replace(s,residual=float(abs(e).max()),rms=float(np.sqrt(np.mean(e*e))),facet=max(float(err[idx]),float(abs(e).max())),witness=q[idx])
        else:s=data.check(s)
    if s is None or s.residual>eps or s.facet>model.settings.tolerance:return None
    # Ensure genuine azimuthal variation; planar strips must not be cylinders.
    radial=d-z[:,None]*axis;uv=radial@basis(axis).T
    az=np.arctan2(uv[:,1],uv[:,0]);az=np.sort(az)
    sweep=2*math.pi-np.max(np.diff(np.r_[az,az[0]+2*math.pi]))
    if sweep<math.radians(12):return None
    return replace(s,sweep=math.degrees(sweep)) if s.kind in ('cone','cylinder') else s


def recognize(model,tick=lambda s:None,extra_axes=()):
    """Return mutually exclusive, connected supports on the original indices.

    Preserve precise existing regions. Decompose remaining smooth bands along
    independent meridian families; require repeated station evidence (CAD STL).
    """
    p,f=model.points,model.faces
    extent=float(np.linalg.norm(np.ptp(p,axis=0)))
    eps=min(model.settings.tolerance*.015,max(extent*2e-7,float(np.abs(p).max())*2e-7,1e-7))
    tri=p[f];cross=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);area=np.linalg.norm(cross,axis=1)*.5
    normals=cross/(2*area[:,None])
    _,i,j,_,_,_=_topology(p,f);a,b=i//3,j//3
    labels=np.full(len(f),-1,dtype=int);regions=[]
    axes=[]
    def add(ids,s):
        labels[ids]=len(regions);regions.append(Region(ids,float(area[ids].sum()),s))
    for r in model.regions:
        s=r.surface
        if s.kind=='cylinder':
            if not any(abs(s.axis@ax)>1-1e-8 and np.linalg.norm(s.radial(o))<eps*8 for o,ax in axes):
                axes.append((s.origin.copy(),s.axis.copy()))
        if s.kind in ('plane','cylinder','cone','sphere') and s.residual<=max(eps,model.settings.tolerance*1e-4):
            add(r.indices,s)
    for origin,axis in axes[:6]:
        if not np.any(labels<0):break
        tick('Recognizing local meridian lines and circular profiles')
        d=p-origin;z=d@axis;rho=np.linalg.norm(d-z[:,None]*axis,axis=1)
        centers,index,count=_stations(np.column_stack((rho,z)),eps)
        if len(centers)>1800 or len(centers)<4:continue
        remaining=np.flatnonzero(labels<0)
        sf=index[f[remaining]]
        edges=np.unique(np.sort(sf[:,[0,1,1,2,2,0]].reshape(-1,2),axis=1),axis=0)
        edges=edges[edges[:,0]!=edges[:,1]]
        # Encode distinct triangle station triples and area; vote cheaply.
        unique,inverse=np.unique(np.sort(sf,axis=1),axis=0,return_inverse=True)
        weights=np.bincount(inverse,weights=area[remaining])
        proposals=[];signatures=set()
        for h,(kind,v,t) in enumerate(_hypotheses(centers,edges,eps,extent)):
            if h>=20000:break
            if h%1024==0:tick('Screening local meridian support hypotheses')
            dist=abs(centers@v-t) if kind=='line' else abs(np.linalg.norm(centers-v,axis=1)-t)
            ok=dist<=eps*3
            if ok.sum()<(2 if kind=='line' else 4):continue
            mask=ok[unique].all(axis=1)
            if not mask.any():continue
            signature=(kind,np.packbits(mask).tobytes())
            if signature in signatures:continue
            signatures.add(signature)
            proposals.append((float(weights[mask].sum()),kind,mask))
        for _,kind,mask in sorted(proposals,key=lambda x:-x[0])[:256]:
            cand=remaining[mask[inverse] & (labels[remaining]<0)]
            if len(cand)<8:continue
            eligible=np.zeros(len(f),bool);eligible[cand]=True
            good=eligible[a]&eligible[b]
            comp=_components(len(f),a[good],b[good])
            for group in _groups(comp[cand]):
                ids=cand[group]
                if len(ids)<8:continue
                q=centers[np.unique(index[f[ids]])]
                if kind=='circle' and len(q)<4:continue
                fit=_line_fit(q) if kind=='line' else _circle_fit(q)
                if fit is None:continue
                if kind=='line' and abs(fit[0][0])>1e-5 and abs(fit[0][1]/fit[0][0])>1e-5:
                    span=float(np.linalg.norm(np.ptp(q,axis=0)))
                    if len(q)<3 and span<extent*.02:continue
                    if span<extent*.002:continue
                s=_make_support(model,ids,origin,axis,kind,*fit,area,normals,eps*4)
                if s is None:continue
                # A quantized station may land in an adjacent bucket. Grow
                # from the fitted support using actual 3D vertices, not bins.
                if s.kind=='torus':
                    near=abs(s.errors(p))<=eps*4
                    d=tri.mean(axis=1)-s.origin;h=d@s.axis;rad=d-h[:,None]*s.axis
                    rr=np.linalg.norm(rad,axis=1)
                    nn=rad*((rr-s.major)/np.maximum(rr,1e-20))[:,None]+h[:,None]*s.axis
                    nn/=np.maximum(np.linalg.norm(nn,axis=1)[:,None],1e-20)
                    dot=np.einsum('ij,ij->i',nn,normals)*(-1 if s.inward else 1)
                    eligible=(labels<0)&near[f].all(1)&(dot>.9)
                    good=eligible[a]&eligible[b]
                    parts=_components(len(f),a[good],b[good])
                    grown=np.flatnonzero(eligible&(parts==parts[ids[0]]))
                    if len(grown)>len(ids):
                        vtx=np.unique(f[grown]);q=np.column_stack((rho[vtx],z[vtx]))
                        refined=_circle_fit(q)
                        fit2=_make_support(model,grown,origin,axis,kind,*refined,area,normals,eps*4) if refined else None
                        if fit2 is not None:ids,s=grown,fit2
                add(ids,s)

    # Independent extruded side walls can be joined tangentially to the
    # radial body. Work in a transverse plane with the same axis direction,
    # but no assumption about the position of their individual centers.
    extruded_axes = axes[:4] + [(p.mean(0),v) for v in extra_axes
                                if not any(abs(v@a)>.999999 for _,a in axes[:4])]
    for origin,axis in extruded_axes:
        tick('Recognizing local extruded line and circle profiles')
        remaining=np.flatnonzero((labels<0)&(abs(normals@axis)<.002))
        if not len(remaining):continue
        frame=basis(axis);xy=(p-origin)@frame.T
        verts=np.unique(f[remaining]);q,index,count=_stations(xy[verts],eps)
        if len(q)>1800:continue
        index0=np.full(len(p),-1,dtype=int);index0[verts]=index
        sf=index0[f[remaining]]
        edges=np.unique(np.sort(sf[:,[0,1,1,2,2,0]].reshape(-1,2),axis=1),axis=0)
        edges=edges[edges[:,0]!=edges[:,1]]
        options=[];seen=set()
        for h,(kind,v,t) in enumerate(_hypotheses(q,edges,eps,extent,False)):
            if h>=20000:break
            if extra_axes and h%1024==0:tick('Screening extruded support hypotheses')
            ok=(abs(q@v-t) if kind=='line' else abs(np.linalg.norm(q-v,axis=1)-t))<=eps*3
            if ok.sum()<(2 if kind=='line' else 4):continue
            mask=ok[sf].all(axis=1)
            if not mask.any():continue
            sig=(kind,np.packbits(mask).tobytes())
            if sig not in seen:
                seen.add(sig);options.append((float(area[remaining[mask]].sum()),kind,mask))
        for _,kind,mask in sorted(options,key=lambda x:-x[0])[:512]:
            cand=remaining[mask&(labels[remaining]<0)]
            if len(cand)<2:continue
            eligible=np.zeros(len(f),bool);eligible[cand]=True;good=eligible[a]&eligible[b]
            comp=_components(len(f),a[good],b[good])
            for group in _groups(comp[cand]):
                ids=cand[group]
                if len(ids)<2:continue
                q2=xy[np.unique(f[ids])]
                if kind=='line':
                    v,t=_line_fit(q2);normal=v@frame;station=origin+normal*t
                    dots=normals[ids]@normal
                    if np.mean(dots)<0:normal=-normal;dots=-dots
                    err=float(abs((p[f[ids]]-station)@normal).max())
                    if dots.min()>.99999 and err<=eps*4:add(ids,Plane(station,normal,err,0.))
                else:
                    fit=_circle_fit(q2)
                    if fit is None:continue
                    center,r=fit;c=origin+center@frame
                    s=_make_support(model,ids,c,axis,'line',np.array([1.,0.]),r,area,normals,eps*4)
                    if s is not None:add(ids,s)
    # Leave unsupported islands unassigned; the dispatcher preserves its earlier fallbacks.
    directed,i,j,outer,_,_=_topology(p,f)
    out=replace(model,regions=regions,labels=labels,decisions=[],rejected=[],joints={},closed_atlas=None)

    split=labels[a]!=labels[b]
    out.borders=np.column_stack((directed[i[split]],labels[a[split]],labels[b[split]]))
    return out

def secondary_axes(model,tick=lambda s:None):
    """Vote for independent extrusion directions from adjacent pending facets."""
    tick('Finding local curvature axes')
    p,f = model.points,model.faces
    tri = p[f]
    n = np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
    area = np.linalg.norm(n,axis=1)*.5
    n /= 2*area[:,None]
    _,i,j,_,_,_ = _topology(p,f)
    a,b = i//3,j//3
    free = model.labels<0
    cross = np.cross(n[a],n[b])
    mag = np.linalg.norm(cross,axis=1)
    ids = np.flatnonzero(free[a]&free[b]&(mag>.001)&(mag<.6))
    if len(ids)>50000:
        ids = ids[np.linspace(0,len(ids)-1,50000,dtype=int)]
    ax = cross[ids]/mag[ids,None]
    if not len(ax):
        return []
    ax *= np.sign(ax[np.arange(len(ax)),np.argmax(abs(ax),axis=1)])[:,None]
    _,inv,count = np.unique(np.round(ax,2),axis=0,return_inverse=True,return_counts=True)
    directions = []
    inv = inv.reshape(-1)
    for k in np.argsort(count)[::-1][:24]:
        tick('Refining local curvature axes')
        if count[k]<5:
            break
        v = ax[inv==k].mean(axis=0)
        v /= np.linalg.norm(v)
        if any(abs(v@w)>.999 for w in directions):
            continue
        good = free & (abs(n@v)<.003)
        if good.sum()<8:
            continue
        vals,vecs = np.linalg.eigh((n[good].T*area[good])@n[good]/area[good].sum())
        if vals[1]<.002 or vals[0]>1e-5:
            continue
        v = vecs[:,0]
        if not any(abs(v@w)>.999 for w in directions):
            directions.append(v)
        if len(directions)>=6:
            break
    return directions


def recognize_extended(model,tick=lambda s:None,baseline=None):
    """An optional second pass; never replace any prior classified triangle."""
    baseline = model if baseline is None else baseline
    if not len(baseline.pending):
        return None
    axes = secondary_axes(model,tick)
    if not axes:
        return None
    out = recognize(model,tick,axes)
    # Keep the existing partition as an independent candidate; the expanded
    # one must retain every previously established surface, including splines.
    from freeform_tools_brep_inventory import type_labels
    before,after = type_labels(baseline),type_labels(out)
    assigned = baseline.labels>=0
    if len(out.pending)>=len(baseline.pending) or np.any(before[assigned]!=after[assigned]):
        return None
    # Also preserve the original fast analysis if the meridian alternative
    # was less complete or classified an organic surface differently.
    assigned = model.labels>=0
    if np.any(type_labels(model)[assigned]!=after[assigned]):
        return None
    out.reasons = {'remaining_after_extended_recognition':len(out.pending)}
    return out
