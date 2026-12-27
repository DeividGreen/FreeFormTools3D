"""Conservative union of intersecting positive closed shells. Optional backends.
No union of disconnected groups, inward shells (possible cavities), or invalid shells.
All candidates receive independent exact and sampled geometric validation.
"""
import numpy as np
from freeform_tools_mesh_inspect import inspect, _incidence
from freeform_tools_brep_regions import _components, _groups
from freeform_tools_mesh_global_audit import audit_global


def face_components(f):
    """Labels for facet connectivity, including edges with more than two faces."""
    _,_,_,counts,order,first,_,_=_incidence(f)
    return _components(len(f),order//3,np.repeat(first//3,counts))


def split_shells(p,f):
    _,_,_,counts,order,first,_,_=_incidence(f)
    if np.any(counts!=2):raise ValueError('Shell union requires closed edge-manifold components; non-manifold separation deferred.')
    labels=_components(len(f),order//3,np.repeat(first//3,counts))
    out=[]
    for ids in _groups(labels):
        used,inv=np.unique(f[ids],return_inverse=True)
        q=p[used];g=inv.reshape(-1,3)
        r=inspect(q,g)
        if not r.clean_topology:raise ValueError('Invalid or inward component; possible cavity preserved, union deferred.')
        out.append((q,g,r))
    return out


def signed_index(p,f):
    # VTK unsigned distance and ray-based containment on a validated closed shell.
    from vtkmodules.vtkCommonCore import vtkPoints
    from vtkmodules.vtkCommonDataModel import vtkCellArray,vtkPolyData
    from vtkmodules.vtkFiltersCore import vtkImplicitPolyDataDistance
    from vtkmodules.util.numpy_support import numpy_to_vtk,numpy_to_vtkIdTypeArray,vtk_to_numpy
    from vtkmodules.vtkFiltersModeling import vtkSelectEnclosedPoints
    pts=vtkPoints();pts.SetData(numpy_to_vtk(np.ascontiguousarray(p,dtype=float),deep=True))
    cells=vtkCellArray();cells.SetData(3,numpy_to_vtkIdTypeArray(np.ascontiguousarray(f.ravel(),dtype=np.int64),deep=True))
    poly=vtkPolyData();poly.SetPoints(pts);poly.SetPolys(cells)
    dist=vtkImplicitPolyDataDistance();dist.SetInput(poly)
    def evaluate(x):
        x=np.ascontiguousarray(x,dtype=float)
        # The pseudonormal sign can be wrong near concave intersection edges.
        # Use unsigned nearest-surface distance plus independent ray containment.
        unsigned=np.abs([dist.EvaluateFunction(a.tolist()) for a in x])
        sample_points=vtkPoints();sample_points.SetData(numpy_to_vtk(x,deep=True))
        cloud=vtkPolyData();cloud.SetPoints(sample_points)
        check=vtkSelectEnclosedPoints();check.SetInputData(cloud);check.SetSurfaceData(poly)
        check.SetTolerance(1e-9);check.CheckSurfaceOff();check.Update()
        selected=check.GetOutput().GetPointData().GetArray('SelectedPoints')
        if selected is None:raise ValueError('VTK shell containment unavailable.')
        inside=vtk_to_numpy(selected).astype(bool)
        return np.where(inside,-unsigned,unsigned)
    return evaluate


def samples(p,f,limit=6000):
    # Include deterministic spread and largest triangles; each shell sampled separately.
    t=p[f];a=np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1)
    ids=np.unique(np.r_[np.linspace(0,len(f)-1,min(len(f),limit),dtype=int),np.argsort(a)[-min(256,len(f)):]])
    tri=t[ids];n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);n/=np.linalg.norm(n,axis=1)[:,None]
    return tri.mean(1),n


def prepare(report,log):
    shells=split_shells(report.points,report.faces)
    if len(shells)<2 or len(shells)>16:raise ValueError('Union requires 2–16 individually valid shells.')
    diag=float(np.linalg.norm(np.ptp(report.points,axis=0)))
    tol=min(.05,max(1e-6,diag*.001))
    # Do not silently fill nested shells or merge disconnected bodies.
    indices=[signed_index(p,f) for p,f,_ in shells]
    data=[samples(p,f) for p,f,_ in shells]
    graph=[set() for _ in shells]
    for i,(p,f,r) in enumerate(shells):
        proof=audit_global(p,f,max_seconds=90.,max_hits=1)
        if not proof['complete'] or proof['status']!='clear':raise ValueError('Component %d exact audit did not pass: %s'%(i+1,proof))
        log('Shell %d: %d facets; volume %.9g mm³; exact audit clear.'%(i+1,len(f),r.signed_volume))
    for i,(p,f,r) in enumerate(shells):
        for j in range(i):
            q,g,_=shells[j]
            if np.any(p.max(0)<=q.min(0)) or np.any(q.max(0)<=p.min(0)):continue
            # Positive sampled penetration, in both directions for nested-shell detection.
            a=indices[j](data[i][0]);b=indices[i](data[j][0]);eps=max(1e-8,diag*1e-9)
            if not np.isfinite(a).all() or not np.isfinite(b).all():raise ValueError('Non-finite shell classification.')
            if np.max(a)<-eps or np.max(b)<-eps:raise ValueError('Nested component; cavity/material intent ambiguous, union deferred.')
            if np.any(a<-eps) or np.any(b<-eps):graph[i].add(j);graph[j].add(i)
    seen={0};stack=[0]
    while stack:
        i=stack.pop()
        for j in graph[i]-seen:seen.add(j);stack.append(j)
    if len(seen)!=len(shells):raise ValueError('Separate or merely touching components; automatic union deferred.')
    return shells,indices,data,tol


def validate_union(prepared,q,g):
    shells,indices,data,tol=prepared
    # Audit actual float32 coordinates used by FreeCAD Mesh, not only backend doubles.
    from freeform_tools_mesh_ffd import arrays
    q,g=arrays(q,g)
    q=q.astype(np.float32).astype(float)
    q,inv=np.unique(q,axis=0,return_inverse=True);g=inv.ravel()[g]
    after=inspect(q,g)
    if not after.clean_topology:raise ValueError('Boolean result has invalid topology or multiple shells.')
    volumes=[r.signed_volume for _,_,r in shells];vol=after.signed_volume
    if vol<max(volumes)*.999 or vol>sum(volumes)*1.001:raise ValueError('Union volume outside component volume bounds.')
    out=signed_index(q,g);maxerr=0.
    # Source exterior must survive. Interior interface removal is permitted.
    for i,(x,n) in enumerate(data):
        d=out(x);others=np.vstack([s(x) for j,s in enumerate(indices) if j!=i]);other=others.min(0)
        exposed=other>tol
        err=max(float(np.maximum(d,0).max()),float(np.abs(d[exposed]).max()) if exposed.any() else 0.)
        if not np.isfinite(err) or err>tol:raise ValueError('Union lost source material or exterior surface: %.6g mm > %.6g mm.'%(err,tol))
        maxerr=max(maxerr,err)
    x,n=samples(q,g,10000);d=np.vstack([s(x) for s in indices]);err=float(np.min(np.abs(d),axis=0).max())
    # Output must lie on source surfaces, and not deep inside any source solid.
    if not np.isfinite(d).all() or err>tol or np.min(d)<-tol:raise ValueError('Union boundary deviates from exposed input surfaces.')
    maxerr=max(maxerr,err)
    # Do not offset across a concave seam: a finite outward probe can enter
    # an adjacent solid even on a correct union. The boundary and exterior
    # coverage tests above use actual surface samples, not offset probes.
    proof=audit_global(q,g,max_seconds=90.,max_hits=8)
    if proof['status']!='clear' or not proof['complete']:raise ValueError('Union global exact audit did not pass: '+str(proof))
    return q,g,{'global_exact_audit':proof,'union_components':len(shells),'union_source_volume_sum_mm3':sum(volumes),'union_volume_mm3':vol,'union_max_sample_deviation_mm':maxerr,'union_deviation_limit_mm':tol}


def manifold_union(shells):
    import manifold3d as m
    result=None
    for p,f,_ in shells:
        mesh=m.Mesh(vert_properties=np.ascontiguousarray(p,dtype=np.float32),tri_verts=np.ascontiguousarray(f,dtype=np.uint32))
        body=m.Manifold(mesh)
        if body.is_empty() or body.status()!=m.Error.NoError:raise ValueError('Manifold rejected input shell: '+str(body.status()))
        result=body if result is None else result+body
    if result.is_empty() or result.status()!=m.Error.NoError:raise ValueError('Manifold union failed: '+str(result.status()))
    mesh=result.to_mesh();return np.asarray(mesh.vert_properties)[:,:3],np.asarray(mesh.tri_verts)


def native_union(shells,native_arrays):
    import Mesh
    result=None
    for p,f,_ in shells:
        coords=p[f].reshape(-1,3).tolist();body=Mesh.Mesh([tuple(x) for x in coords])
        result=body if result is None else result.unite(body)
        if result is None or not result.CountFacets:raise ValueError('FreeCAD Mesh.unite returned an empty mesh.')
    return native_arrays(result)


def union_candidates(report,native_arrays,log,ensure_openscad=None):
    from freeform_tools_openscad import find_openscad, manifold_error
    import freeform_tools_openscad as engines
    try:prepared=prepare(report,log)
    except Exception as exc:log('Shell union preparation: '+str(exc));return
    backends=[('Manifold',manifold_union),('FreeCAD Mesh.unite',lambda s:native_union(s,native_arrays))]
    if engines.PORTABLE_TEST:
        log('OpenSCAD portable-only session test; other union engines skipped.')
        backends=[]
    def run_openscad(shells):
        exe=find_openscad()
        if not exe and ensure_openscad is not None:exe=ensure_openscad()
        if not exe:raise ValueError('OpenSCAD executable not available. Optional official download: https://openscad.org/downloads.html')
        log('OpenSCAD executable: '+str(exe))
        return openscad_union(shells,exe=exe)
    backends.append(('OpenSCAD CGAL',run_openscad))
    for name,backend in backends:
        try:
            q,g=backend(prepared[0]);q,g,changes=validate_union(prepared,q,g)
            yield 'Shell union · '+name,q,g,changes
        except Exception as exc:log('Shell union '+name+': '+(manifold_error(exc) if name=='Manifold' else str(exc)))


def openscad_union(shells,exe=None):
    # External optional executable; no shell invocation and bounded subprocess.
    import os,tempfile,subprocess,struct
    from freeform_tools_openscad import find_openscad
    exe=exe or find_openscad()
    if not exe:raise ValueError('OpenSCAD executable not available.')
    with tempfile.TemporaryDirectory(prefix='fft3d_union_') as folder:
        paths=[]
        for i,(p,f,_) in enumerate(shells):
            path=os.path.join(folder,'shell%d.stl'%i);paths.append(path)
            # Binary STL, little endian, 50 bytes per triangle.
            t=p[f].astype('<f4');record=np.zeros(len(f),dtype=[('normal','<f4',(3,)),('tri','<f4',(3,3)),('attr','<u2')]);record['tri']=t
            with open(path,'wb') as stream:stream.write(b'FFT3D'.ljust(80,b' '));stream.write(struct.pack('<I',len(f)));stream.write(record.tobytes())
        script=os.path.join(folder,'union.scad');target=os.path.join(folder,'union.stl')
        with open(script,'w',encoding='utf8') as stream:stream.write('union(){\n'+''.join('import("shell%d.stl");\n'%i for i in range(len(paths)))+'}\n')
        run=subprocess.run([exe,'--export-format','binstl','-o',target,script],cwd=folder,capture_output=True,timeout=120)
        if run.returncode or not os.path.isfile(target):raise ValueError('OpenSCAD union failed: '+run.stderr.decode(errors='replace')[-700:])
        with open(target,'rb') as stream:
            stream.read(80);count=struct.unpack('<I',stream.read(4))[0]
            if not 0<count<=300000:raise ValueError('Boolean output exceeds triangle budget.')
            raw=stream.read()
        if len(raw)!=50*count:raise ValueError('Unexpected binary STL format.')
        rec=np.frombuffer(raw,dtype=[('normal','<f4',(3,)),('tri','<f4',(3,3)),('attr','<u2')]);q,inv=np.unique(rec['tri'].reshape(-1,3),axis=0,return_inverse=True)
        return q.astype(float),inv.reshape(-1,3)
