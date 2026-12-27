"""One candidate metric for source analytic regions and actual trimmed CAD faces."""
import numpy as np
from freeform_tools_brep_envelope import signed,NATIVE

def measure(model,shape,tick=lambda s:None):
    import Part
    import FreeCAD as App
    tol=model.settings.tolerance
    f=model.faces;p=model.points
    faces=shape.Faces
    cache=[]
    kinds={NATIVE[r.surface.kind] for r in model.regions if r.surface.kind in NATIVE}
    for i,face in enumerate(faces if kinds else []):
        if i%64==0:tick('Measuring analytic surface retention')
        name=type(face.Surface).__name__
        if name not in kinds:continue
        vs,ts=face.tessellate(max(.01,tol*.1))
        if not len(vs):continue
        q=np.array([tuple(v) for v in vs],dtype=float)
        q=q[np.linspace(0,len(q)-1,min(len(q),24),dtype=int)]
        bb=face.BoundBox
        low=np.array([bb.XMin,bb.YMin,bb.ZMin])-tol
        high=np.array([bb.XMax,bb.YMax,bb.ZMax])+tol
        cache.append((face,name,q,low,high))
    retained=total=0.;coverage={};raw={}
    for i,r in enumerate(model.regions):
        s=r.surface
        if s.kind not in NATIVE:continue
        tick('Measuring source region correspondence')
        tri=p[f[r.indices]]
        a=np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)
        if not a.sum():continue
        # Deterministic area-stratified sampling with a minimum per triangle for small regions.
        if len(tri)<=32:
            probes=tri.mean(axis=1);weights=a/a.sum()
        else:
            ids=np.searchsorted(np.cumsum(a),(np.arange(32)+.5)*a.sum()/32)
            probes=tri[ids].mean(axis=1);weights=np.full(32,1/32)
        total+=r.area
        hits=np.zeros(len(probes),dtype=bool)
        low=tri.min(axis=(0,1));high=tri.max(axis=(0,1))
        for face,name,q,fl,fh in cache:
            if name!=NATIVE[s.kind] or np.any(fh<low) or np.any(fl>high):continue
            if np.max(abs(signed(s,q)[0]))>tol:continue
            # At least one real finite face of the correct type must cover each sample.
            possible=np.flatnonzero(~hits & np.all(probes>=fl,axis=1)&np.all(probes<=fh,axis=1))
            for k in possible:
                if Part.Vertex(App.Vector(*probes[k])).distToShape(face)[0]<=tol:hits[k]=True
            if hits.all():break
        ratio=min(1.,float(weights[hits].sum()))
        if hits.all():ratio=1.
        coverage[str(i)]=ratio;raw[str(i)]={'kind':s.kind,'source_area':r.area,'fraction':ratio}
        retained+=ratio*r.area
    return {'region_coverage':coverage,'regions':raw,'recognized_area':total,'retained_area':retained,
      'retained_source_area_percent':min(100.,100*retained/model.area),'retained_recognized_percent':min(100.,100*retained/total) if total else None,
      'all_confirmed_preserved':bool(total and all(x==1. for x in coverage.values()))}

def score(result):
    m=result.general['analytic_retention']
    fractions=list(m['region_coverage'].values())
    return (m['all_confirmed_preserved'],m['retained_area'],sum(x==1. for x in fractions),-len(result.shape.Faces))

def annotate(result,model,tick=lambda s:None):
    info=measure(model,result.shape,tick)
    result.general['analytic_retention']=info
    result.general['retained_source_area_percent']=info['retained_source_area_percent']
    result.general['retained_source_regions']=[int(i) for i,x in info['region_coverage'].items() if x==1.]
    return info
