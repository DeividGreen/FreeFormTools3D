"""Native B-spline reconstruction checks and optional read-only FCStd replay."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
import time
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
import native_brep_0291


def lifted(points, mask, wave=False, sign=1.):
    x,y = points[mask,:2].T*np.pi/10.
    points[mask,2] += sign*np.sin(x*(2 if wave else 1))*np.sin(y)*.9


def box(n=18, two=False):
    p,f = native_brep_0291.grid_cube(n)
    lifted(p,p[:,2]==10)
    if two:
        lifted(p,p[:,2]==0,True,-1.)
    return p,f


def sheet(n=18):
    p,f = native_brep_0291.curved_sheet(n)
    p[:,2] = 0.
    lifted(p,np.ones(len(p),bool),True)
    return p,f


def tangent_test():
    """Isolate a known plane/patch split. The seam is supplied for this test."""
    from freeform_tools_brep_regions import analyze,Settings,Region,Plane,_topology
    from freeform_tools_brep_freeform import extend
    from freeform_tools_brep_cad import reconstruct
    p,f = sheet(32)
    x,y = p[:,:2].T
    p[:,2] = .45*np.sin(np.pi*x/10.)**2*np.sin(np.pi*y/10.)**2
    left = p.copy()
    left[:,0] -= 10.
    left[:,2] = 0.
    p[x==0.,2] = 0.
    points,inv = np.unique(np.vstack((left,p)),axis=0,return_inverse=True)
    faces = inv.ravel()[np.vstack((f,f+len(p)))]
    m = analyze(points,faces,Settings(freeform=True,organic_tolerance=.05))
    directed,i,j,outer,_,_ = _topology(points,faces)
    a,b,c = points[faces].transpose(1,0,2)
    n = np.cross(b-a,c-a)
    area = np.linalg.norm(n,axis=1)/2.
    n /= 2.*area[:,None]
    m.labels[:] = -1
    m.labels[:len(f)] = 0
    m.regions[:] = [Region(np.arange(len(f)),100.,Plane(np.zeros(3),np.array([0.,0.,1.]),0.,0.))]
    extend(m,area,n,directed,i,j,outer)
    assert len(m.curved)==1 and len(m.regions[1].surface.tangent)==1
    split = m.labels[i//3]!=m.labels[j//3]
    h = np.r_[i[split],outer]
    m.borders = np.column_stack((directed[h],m.labels[h//3],
                                 np.r_[m.labels[j[split]//3],np.full(len(outer),-2)]))
    r = reconstruct(m)
    assert r.status=='partial' and not r.issues and not len(r.pending),r.issues
    assert len(r.shape.Faces)==2 and not r.shape.check(True)
    curved = next(g for g in r.shape.Faces if type(g.Surface).__name__=='BSplineSurface')
    angle = []
    for y in np.linspace(0.,10.,25):
        import FreeCAD as App
        u,v = curved.Surface.parameter(App.Vector(0.,float(y),0.))
        angle.append(curved.normalAt(u,v).getAngle(App.Vector(0.,0.,1.)))
    assert max(angle)<1e-6
    print('PASS seeded G1',np.degrees(max(angle)),curved.Surface.NbUPoles)


def exercise(directory=None):
    handles = native_brep_0291.bootstrap()
    import FreeCAD as App
    import Part
    root = Path(__file__).resolve().parents[1]
    sys.path.insert(0,str(root))
    from freeform_tools_brep_regions import analyze,Settings
    from freeform_tools_brep_cad import reconstruct
    from freeform_tools_mesh_cad import source_arrays,topology
    from freeform_tools_mesh_ffd import refine_facets
    assert Path(sys.modules[analyze.__module__].__file__).parent == root
    assert tuple(App.Version()[:3]) == ('26','3','0')
    print(App.Version()[:4],Part.OCC_VERSION,root)
    before = list(App.listDocuments())

    def check(name,data,tol=.1,expected=None,state='complete',enabled=True):
        p,f = data
        start = time.perf_counter()
        m = analyze(p,f,Settings(freeform=enabled,organic_tolerance=tol))
        r = reconstruct(m)
        total = time.perf_counter()-start
        faces = r.shape.Faces if r.shape else []
        types = Counter(type(face.Surface).__name__ for face in faces)
        splines = [face for face in faces if type(face.Surface).__name__=='BSplineSurface']
        poles = [[g.Surface.NbUPoles,g.Surface.NbVPoles] for g in splines]
        links = [sum(any(e.isSame(h) for other in faces if not other.isSame(g)
                         for h in other.Edges) for e in g.Edges) for g in splines]
        def stat(s):
            return [s.count,s.maximum,s.rms] if s else []
        row = dict(name=name,vertices=len(p),triangles=len(f),tol=tol,enabled=enabled,
                   regions=Counter(s.surface.kind for s in m.regions),status=r.status,
                   faces=types,poles=poles,shared=links,area=r.coverage*100,pending=len(r.pending),
                   volume=m.volume,result=r.volume,topology=r.tolerance,
                   analysis=round(m.seconds,4),total=round(total,4),
                   forward=stat(r.forward),reverse=stat(r.reverse),
                   organic=[[stat(a),stat(b)] for a,b in r.organic.values()],
                   issues=r.issues,unsupported=m.freeform_issues[:5])
        print(json.dumps(row,ensure_ascii=False),flush=True)
        if expected is not None:
            assert r.status==state and types==expected,(name,types,r.issues)
        if r.shape is not None:
            assert r.shape.isValid() and not r.shape.check(True)
            assert r.tolerance <= 2.01e-7
            assert len(r.organic)==len(splines)
            assert all(max(a.maximum,b.maximum)<=tol for a,b in r.organic.values())
            assert all(g.Surface.UDegree==(7 if g.Surface.isUPeriodic() else 3)
                       and g.Surface.VDegree==3 for g in splines)
            if splines:
                # Check that the actual analytic supports and control nets
                # survive a BRep exchange in memory, without saving a document.
                copy = Part.Shape()
                copy.importBrepFromString(r.shape.exportBrepToString())
                assert copy.isValid() and not copy.check(True)
                assert copy.ShapeType==r.shape.ShapeType and copy.isClosed()==r.shape.isClosed()
                assert Counter(type(g.Surface).__name__ for g in copy.Faces)==types
                assert sorted([g.Surface.NbUPoles,g.Surface.NbVPoles] for g in copy.Faces
                              if type(g.Surface).__name__=='BSplineSurface')==sorted(poles)
                if r.volume is not None:
                    assert np.isclose(copy.Volume,r.volume,atol=1e-8,rtol=1e-9)
            if r.status=='complete':
                assert r.shape.ShapeType=='Solid' and r.shape.isClosed() and r.volume>0
                assert len(r.shape.Shells)==1 and not len(r.pending) and abs(r.coverage-1.)<1e-8
                assert all(n==(2 if g.Surface.isUPeriodic() else 4) for n,g in zip(links,splines))
            else:
                assert r.status=='partial' and not r.shape.Solids and r.volume is None
        else:
            assert r.status=='failed' and len(r.pending)==len(f)
        return row

    if directory:
        for path in sorted(directory.glob('*.FCStd')):
            digest = hashlib.sha256(path.read_bytes()).digest()
            doc = App.openDocument(str(path.resolve()))
            try:
                objects = [o for o in doc.Objects if o.isDerivedFrom('Mesh::Feature')]
                print('Document',path.name,[(obj.Name,obj.Label) for obj in objects])
                if not objects:
                    # A CAD-only document can supply a temporary tessellation.
                    # Do not add a mesh feature or recompute/save the document.
                    for body in doc.Objects:
                        if body.TypeId=='PartDesign::Body' and body.Shape.Solids:
                            check(path.stem+'/'+body.Name+' (MeshPart)',source_arrays(body,.008,.14))
                for obj in objects:
                    p,f = source_arrays(obj,.05)
                    name = path.stem+'/'+obj.Name
                    if obj.Name=='FFT3DEditedMesh':
                        check(name,(p,f),enabled=False)
                        for t in (.05,.1,.25,.5):
                            check(name,(p,f),t)
                    else:
                        check(name,(p,f))
            finally:
                App.closeDocument(doc.Name)
                assert digest==hashlib.sha256(path.read_bytes()).digest()
    else:
        import MeshPart
        tangent_test()
        one = {'Plane':5,'BSplineSurface':1}
        two = {'Plane':4,'BSplineSurface':2}
        check('control',box(),expected={'Plane':5},state='partial',enabled=False)
        for t in (.05,.1,.25,.5):
            check('cube',box(),t,one)
        check('tight',box(),.00001,{'Plane':5},state='partial')
        check('wave',sheet(22),.05,{'BSplineSurface':1},'partial')
        check('two',box(24,True),.05,two)
        # Lose one spline after recognition and verify the original region
        # IDs, four adjacent planes and the other spline after reassembly.
        from unittest.mock import patch
        import freeform_tools_brep_mixed as mixed
        model = analyze(*box(24,True),Settings(freeform=True,organic_tolerance=.05))
        bad,good = model.curved
        build = mixed.spline_patch
        def fail_one(model,k,*args):
            if model.regions[k].surface is rejected:
                raise ValueError('Injected spline failure')
            return build(model,k,*args)
        rejected = model.regions[bad].surface
        with patch.object(mixed,'spline_patch',side_effect=fail_one):
            kept = reconstruct(model)
        assert kept.status=='partial' and not kept.shape.Solids and kept.volume is None
        assert set(kept.organic)=={good} and set(kept.issues)=={bad}
        assert len(kept.shape.Faces)==5 and kept.shape.isValid() and not kept.shape.check(True)
        assert np.array_equal(kept.pending,np.flatnonzero(model.labels==bad))
        print('PASS isolated spline',len(kept.pending),kept.coverage)
        p,f = box()
        rng = np.random.default_rng(294)
        for _ in range(3):
            p,f = refine_facets(p,f,rng.choice(len(f),len(f)//5,replace=False))
        rot,_ = np.linalg.qr(rng.normal(size=(3,3)))
        check('rotated-irregular',(p@rot+[8,-6,9],rng.permutation(f)),.05,one)
        p,f = box(24)
        inner = (p[:,2]>10.00001)
        p[inner,2] += rng.uniform(-.015,.015,inner.sum())
        check('noise',(p,f),.05,one)
        shape = Part.makeBox(10,10,10).cut(Part.makeCylinder(2,12,App.Vector(-1,5,4),App.Vector(1,0,0)))
        p,f = topology(MeshPart.meshFromShape(Shape=shape,LinearDeflection=.005,
                                             AngularDeflection=.12,Relative=False))
        for _ in range(4):
            p,f = refine_facets(p,f,np.flatnonzero((p[f,2]==10.).all(axis=1)))
        lifted(p,p[:,2]==10.)
        check('hybrid',(p,f),.1,dict(one,Cylinder=1))
        check('dense',box(88),.05,one)
    assert before==list(App.listDocuments())
    print('PASS')


if __name__ == '__main__':
    import native_brep_0294
    native_brep_0294.exercise(Path(sys.argv[1]).resolve() if len(sys.argv)>1 else None)
