"""Experimental periodic meridian atlas for near-revolution genus-one meshes.

Uses only mesh coordinates: the cross-section comes from actual triangle
intersections, not from a CAD primitive or original source object. The same
full bidirectional geometric and native topology gates as the local atlas
must accept the candidate. A non-axisymmetric mesh may be rejected.
"""
import numpy as np


def meridian(points, faces):
    p=np.asarray(points,float); f=np.asarray(faces,int)
    center=p.mean(axis=0)
    values,axes=np.linalg.eigh(np.cov((p-center).T))
    # The rotation axis is the one whose perpendicular covariance eigenvalues
    # are closest, whether the object is tall or short.
    pair=lambda k:[i for i in range(3) if i!=k]
    k=min(range(3),key=lambda j:abs(values[pair(j)[0]]-values[pair(j)[1]])/max(values[pair(j)[1]],1e-30))
    axis=axes[:,k]; x=axes[:,pair(k)[1]]; y=np.cross(axis,x)
    # Rotate away from the principal axes to avoid vertices on the cut.
    angle=.17320508075688773
    x,y=np.cos(angle)*x+np.sin(angle)*y,-np.sin(angle)*x+np.cos(angle)*y
    frame=np.column_stack((x,y,axis))
    q=(p-center)@frame
    shift=(q.min(axis=0)+q.max(axis=0))*.5
    center=center+frame@shift; q-=shift
    # Use a plane passing through the rotation axis. If a vertex lies exactly
    # on the plane, try another azimuth rather than creating duplicate edges.
    eps=max(np.ptp(q,axis=0).max()*1e-12,1e-12)
    for rotation in (0.,.019,.037,.071):
        c,s=np.cos(rotation),np.sin(rotation)
        rot=np.array([[c,-s,0.],[s,c,0.],[0.,0.,1.]])
        loc=q@rot; fr=frame@rot
        if np.min(np.abs(loc[:,1]))>eps:break
    else: raise ValueError('Periodic section passes through a mesh vertex.')
    t=loc[f]; side=t[:,:,1]>0
    ids=np.flatnonzero(side.any(axis=1)&(~side).any(axis=1))
    nodes={}; adj={}
    for face in f[ids]:
        seg=[]
        for a,b in zip(face,np.roll(face,-1)):
            if (loc[a,1]>0)==(loc[b,1]>0):continue
            k=tuple(sorted((int(a),int(b))))
            if k not in nodes:
                aa,bb=loc[a],loc[b]; v=aa+(bb-aa)*(-aa[1]/(bb[1]-aa[1]))
                nodes[k]=v[[0,2]]
            seg.append(k)
        if len(seg)!=2:raise ValueError('Ambiguous meridian intersection.')
        a,b=seg
        if nodes[a][0]>eps and nodes[b][0]>eps:
            adj.setdefault(a,[]).append(b); adj.setdefault(b,[]).append(a)
        elif (nodes[a][0]>eps)!=(nodes[b][0]>eps):
            raise ValueError('Meridian intersects rotation axis.')
    if not adj or any(len(v)!=2 for v in adj.values()):raise ValueError('Meridian is not a closed loop.')
    start=min(adj,key=lambda k:(-nodes[k][0],nodes[k][1])); path=[start]; seen={start}; prev=None; cur=start
    while True:
        nxt=next(k for k in adj[cur] if k!=prev)
        if nxt==start:break
        if nxt in seen:raise ValueError('Self-crossing section graph.')
        path.append(nxt); seen.add(nxt); prev,cur=cur,nxt
    if len(path)!=len(adj):raise ValueError('Multiple meridian loops.')
    profile=np.array([nodes[k] for k in path])
    area=np.sum(profile[:,0]*np.roll(profile[:,1],-1)-profile[:,1]*np.roll(profile[:,0],-1))
    if area<0:profile=np.r_[profile[:1],profile[:0:-1]]
    return center,fr,profile


def _profile_segments(profile,tol,max_segments=64):
    """Adaptive cubic interpolation of actual profile; preserves sharp corners
    by splitting where the sampled cubic deviates from the source polyline.
    Error here is a prefilter only; final 3D validation remains mandatory.
    """
    from freeform_tools_brep_general import basis
    p=np.vstack((profile,profile[0])); step=np.linalg.norm(np.diff(p,axis=0),axis=1)
    keep=np.r_[True,step>1e-13]; p=p[keep]
    if len(p)<5:raise ValueError('Too few meridian points.')
    length=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
    if length[-1]<=0:raise ValueError('Empty meridian.')
    inv=np.linalg.inv(basis(np.linspace(0,1,4)))
    def interpolate(s):return np.column_stack([np.interp(s,length,p[:,j]) for j in range(2)])
    def segment(lo,hi):
        t=np.linspace(0,1,4); ctrl=inv@interpolate(lo+(hi-lo)*t)
        # Dense stations plus all original profile vertices in the span.
        s=np.unique(np.r_[np.linspace(lo,hi,65),length[(length>lo)&(length<hi)]])
        delta=np.linalg.norm(basis((s-lo)/(hi-lo))@ctrl-interpolate(s),axis=1)
        k=int(np.argmax(delta)); return ctrl,float(delta[k]),float(s[k])
    # Four initial sections avoid fitting the entire closed profile to one cubic.
    cuts=np.linspace(0,length[-1],5); work=[(float(a),float(b)) for a,b in zip(cuts[:-1],cuts[1:])]; result=[]
    while work:
        lo,hi=work.pop(0); ctrl,err,worst=segment(lo,hi)
        if err<=tol:
            result.append(ctrl);continue
        if len(result)+len(work)+2>max_segments:raise ValueError('Meridian exceeds cubic segment budget.')
        # Avoid arbitrarily tiny intervals when a worst station is near a seam.
        split=float(np.clip(worst,lo+.15*(hi-lo),hi-.15*(hi-lo)))
        work[:0]=[(lo,split),(split,hi)]
    return result


def section_patches(model, angular_count, profile_tol):
    """Tensor product of cubic meridian segments and cubic angular arcs.
    Circular seed is interpolated as polynomial, not a rational primitive.
    All surface boundaries are shared exactly in the mathematical model.
    """
    from freeform_tools_brep_general import Patch, basis, check_edges, check_regular_patch
    if model.euler!=0:raise ValueError('Periodic section requires Euler characteristic zero.')
    center,frame,profile=meridian(model.points,model.faces)
    segments=_profile_segments(profile,profile_tol)
    if angular_count*len(segments)>768 or angular_count*len(segments)>=len(model.faces):raise ValueError('Periodic section exceeds patch budget or does not reduce face count.')
    t=np.linspace(0,1,4); inv=np.linalg.inv(basis(t)); m=len(segments)
    angles=2*np.pi*np.arange(angular_count)/angular_count
    arcs=[]
    for i,a in enumerate(angles):
        b=angles[(i+1)%angular_count]
        if i==angular_count-1:b=2*np.pi
        u=a+(b-a)*t
        samples=np.column_stack((np.cos(u),np.sin(u)))
        # Exact periodic endpoint sharing.
        samples[0]=[np.cos(a),np.sin(a)]; end=angles[(i+1)%angular_count]
        samples[-1]=[np.cos(end),np.sin(end)]
        arcs.append(inv@samples)
    patches=[]
    for i,arc in enumerate(arcs):
        for j,ctrl in enumerate(segments):
            net=np.empty((4,4,3));net[:,:,:2]=arc[:,None,:]*ctrl[None,:,0,None];net[:,:,2]=ctrl[None,:,1]
            net=net@frame.T+center
            a=i*m+j;b=((i+1)%angular_count)*m+j;c=((i+1)%angular_count)*m+(j+1)%m;d=i*m+(j+1)%m
            check_regular_patch(net)
            patches.append(Patch((a,b,c,d),net))
    check_edges(patches)
    return patches,{'sections':len(segments),'angular':angular_count}
