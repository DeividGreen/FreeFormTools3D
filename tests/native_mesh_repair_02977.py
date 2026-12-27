"""Independent synthetic native regression for 0.29.77. Run with FreeCAD Python."""
import json,sys,time
import numpy as np
import FreeCAD,Mesh,Part,MeshPart
from freeform_tools_mesh_inspect import inspect,repair_proposal
from freeform_tools_mesh_repair import candidates,face_delta
from freeform_tools_mesh_exact import audit_facets
from freeform_tools_mesh_global_audit import audit_global
from freeform_tools_mesh_cad import native_arrays,verified_native,facet_ids,native_mesh,NativeMeshError

def cube(n=4):
    # Independent grid tessellation of six faces, exact common nodes.
    p=[];f=[]
    for axis in range(3):
        others=[i for i in range(3) if i!=axis]
        for side in (0,1):
            ix=len(p)
            for i in range(n+1):
                for j in range(n+1):
                    q=np.zeros(3);q[axis]=side*20;q[others]=[20*i/n,20*j/n];p.append(q)
            for i in range(n):
                for j in range(n):
                    a=ix+i*(n+1)+j;b=a+n+1;c=b+1;d=a+1
                    tris=[[a,b,c],[a,c,d]]
                    if np.cross(np.array(p[b])-p[a],np.array(p[c])-p[a])[axis]*(2*side-1)<0:tris=[t[::-1] for t in tris]
                    f.extend(tris)
    p,inv=np.unique(p,axis=0,return_inverse=True)
    return p,inv.ravel()[np.array(f)]

def mesh(p,f):return Mesh.Mesh([tuple(x) for x in p[f].reshape(-1,3)])
def inverse_native(r,m):
    if m.hasSelfIntersections():
        ids=facet_ids(m.getSelfIntersections(),len(r.faces))
        if ids:
            r.defects['suspected_intersections']=('face',np.asarray(ids))
            a=audit_facets(r.points,r.faces,ids,max_pairs=50000,max_seconds=12,max_hits=32)
            r.defects['intersections']=('face',np.unique(np.asarray(a.get('intersections',[]),dtype=int)))
            if a['status']=='clear':r.defects['suspected_intersections']=('face',np.empty(0,dtype=int))
            r.intersection_status=a['status']
        else:r.intersection_status='inconclusive'
    else:r.intersection_status='native_clear'

def canonical(p,f):
    x,inv=np.unique(np.asarray(p,dtype=np.float32),axis=0,return_inverse=True)
    y=np.sort(inv.ravel()[f],axis=1);return x,y[np.lexsort(y.T[::-1])]

def evaluate(name,p,f):
    start=time.monotonic();m=mesh(p,f);p,f=native_arrays(m);r=inspect(p,f);inverse_native(r,m)
    logs=[];out=None
    for tag,q,g,c in candidates(r,m,native_arrays,logs.append,ensure_openscad=None):
        try:
            proof=c.get('global_exact_audit',{});global_ok=proof.get('status')=='clear' and proof.get('complete') is True
            if global_ok:
                try:native=native_mesh(q,g,inspection=True)
                except NativeMeshError as exc:
                    if exc.failures!=('Autointersecciones detectadas por FreeCAD.',) or exc.mesh is None:raise
                    native=exc.mesh
            else:native,_=verified_native(q,g,allow_exact=True,inspection=True)
            a,b=native_arrays(native)
            x,y=canonical(q,g);u,v=canonical(a,b)
            if not np.array_equal(x,u) or not np.array_equal(y,v):raise ValueError('native changed connectivity')
            after=inspect(a,b)
            if not after.clean_topology:raise ValueError('invalid native topology')
            removed,added=face_delta(p,f,a,b)
            if len(added) and not global_ok:
                aud=audit_facets(a,b,added,max_pairs=150000,max_seconds=20,max_hits=8)
                if aud['status']!='clear':raise ValueError(str(aud))
            # Extra independent global check (not the baseline panel for all paths).
            proof=audit_global(a,b,max_seconds=15,max_hits=8,use_shapely=False)
            out=dict(method=tag,faces=len(b),area=after.area,volume=after.signed_volume,global_status=proof['status'],global_complete=proof['complete'],changes=c)
            break
        except Exception as e:logs.append(tag+' [validation]: '+str(e))
    print(json.dumps(dict(case=name,source_faces=len(f),counts={k:v for k,v in r.counts.items() if v},components=r.components,intersection=r.intersection_status,result=out,seconds=round(time.monotonic()-start,3),logs=logs),default=str),flush=True)
    return out

p,f=cube(4);q,g=cube(16);a,b=cube(1)
cases={}
cases['clean']=(p,f)
rev=f.copy();rev[17]=rev[17,::-1];cases['one_reversed']=(p,rev)
cases['duplicate']=(p,np.vstack([f,f[16]]))
cases['hole_coarse']=(p,np.delete(f,18,0))
cases['hole_dense']=(q,np.delete(g,18,0))
cases['two_planes_holes']=(q,np.delete(g,[18,800],0))
cases['entire_cap']=(a,b[:-2])
# exact geometry seam with a finite gap at one vertex of one triangle
r=p.copy();tri=f.copy();r=np.vstack([r,r[tri[22,0]]+[.003,.002,.001]]);tri[22,0]=len(r)-1
cases['unwelded_0.003mm']=(r,tri)
# Split one edge on only one side: T-junction, no geometric gap.
tri=f.copy();i=20;u,v,w=tri[i];r=np.vstack([p,(p[u]+p[v])*.5]);mid=len(r)-1
cases['t_junction']=(r,np.vstack([np.delete(tri,i,0),[u,mid,w],[mid,v,w]]))
# appended flap attached to intact edge
u,v,w=f[19];r=np.vstack([p,(p[u]+p[v])*.5+[-.6,.3,.2]])
cases['extra_flap']=(r,np.vstack([f,[u,v,len(r)-1]]))
# curved mesh, one local hole
s=MeshPart.meshFromShape(Shape=Part.makeSphere(12),LinearDeflection=.15,AngularDeflection=.35,Relative=False)
r,tri=native_arrays(s);cases['sphere_hole']=(r,np.delete(tri,45,0))
cases['sphere_cluster_hole']=(r,np.delete(tri,np.flatnonzero(np.isin(tri,tri[45,0]).any(1)),0))
# separate/nested shells should be preserved and not blindly merged
cases['disconnected']=(np.vstack([a,a+30]),np.vstack([b,b+len(a)]))
cases['cavity']=(np.vstack([a,a*.2+8]),np.vstack([b,b[:,::-1]+len(a)]))
cases['overlap']=(np.vstack([a,a+[8,5,4]]),np.vstack([b,b+len(a)]))
# numerical topology cleanup plus missing face / orientation
tri=np.delete(g,18,0);tri[38]=tri[38,::-1];tri=np.vstack([tri,tri[120]])
cases['mixed_cleanup_hole']=(q,tri)
if __name__=="__main__":
    if len(sys.argv)>1:
        evaluate(sys.argv[1],*cases[sys.argv[1]])
    else:
        def check(name,p,f,expected):
            r=evaluate(name,p,f)
            if expected:
                assert r and r['global_status']=='clear' and r['global_complete'],name
            else:assert r is None,name
        for name,(p,f) in cases.items():
            check(name,p,f,name not in ('clean','disconnected','cavity'))
        a=.63;b=.37
        ca,sa,cb,sb=np.cos(a),np.sin(a),np.cos(b),np.sin(b)
        R=np.array([[ca,-sa,0],[sa,ca,0],[0,0,1]])@np.array([[1,0,0],[0,cb,-sb],[0,sb,cb]])
        for name in ('t_junction','entire_cap','extra_flap','mixed_cleanup_hole','sphere_cluster_hole'):
            for scale in (.1,10.):
                p,f=cases[name];check(name+' rotated '+str(scale),p@R.T*scale+[3,-7,11],f,True)

