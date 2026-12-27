"""Analytic reference shapes, fit and native OCCT checks for FreeCAD 26.3."""
from collections import Counter
import json
import math
from pathlib import Path
import sys
import time
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
import native_brep_0291


def sectorfan(n=48):
    a=np.linspace(0,2*math.pi/3,n+1)
    p=np.vstack((np.c_[5*np.cos(a),5*np.sin(a),np.zeros(n+1)],[0.,0.,10.],[0.,0.,0.]))
    u=np.arange(n);tip=n+1;center=n+2
    f=np.vstack((np.c_[u,u+1,np.full(n,tip)],np.c_[u+1,u,np.full(n,center)],[center,0,tip],[center,tip,n]))
    return p,f


def exercise():
    handles = native_brep_0291.bootstrap()
    import FreeCAD as App
    import Part
    import MeshPart
    root = Path(__file__).resolve().parents[1]
    sys.path.insert(0,str(root))
    from freeform_tools_brep_regions import analyze,Settings
    from freeform_tools_brep_cad import reconstruct
    from freeform_tools_mesh_cad import topology
    from freeform_tools_mesh_ffd import refine_facets
    assert Path(sys.modules[analyze.__module__].__file__).parent == root
    assert tuple(App.Version()[:3]) == ('26','3','0')
    print(App.Version()[:4], Part.OCC_VERSION, root)
    before = list(App.listDocuments())
    V = App.Vector

    def mesh(shape):
        assert shape.isValid()
        return topology(MeshPart.meshFromShape(Shape=shape.cleaned(),LinearDeflection=.008,
                                               AngularDeflection=.14,Relative=False))

    def cone(a=5,b=2,h=10,o=V(),d=V(0,0,1),ang=360):
        return Part.makeCone(a,b,h,o,d,ang)

    def sphere(lo=-90,hi=90,ang=360):
        return Part.makeSphere(5,V(),V(0,0,1),lo,hi,ang)

    def profile(points):
        v = [V(x,0,z) for x,z in points]
        return Part.Face(Part.makePolygon(v+v[:1])).revolve(V(),V(0,0,1),360)

    def types(shape):
        return Counter(type(f.Surface).__name__ for f in shape.Faces) if shape else Counter()

    def compare(shape, reference):
        result = {}
        for face in shape.Faces:
            s = face.Surface
            candidates = [g.Surface for g in reference.Faces if type(g.Surface)==type(s)]
            if type(s).__name__ == 'Cone':
                orig = min(candidates,key=lambda x:(x.Apex-s.Apex).Length)
                values = dict(apex=(s.Apex-orig.Apex).Length,
                              angle=math.degrees(abs(abs(s.SemiAngle)-abs(orig.SemiAngle))),
                              axis=math.degrees(math.asin(min(1.,s.Axis.cross(orig.Axis).Length))))
                for e in face.Edges:
                    if e.Length < 1e-8 or type(e.Curve).__name__ != 'Circle':
                        continue
                    ref = abs((e.Curve.Center-orig.Apex).dot(orig.Axis)*math.tan(orig.SemiAngle))
                    values['rim'] = max(values.get('rim',0.),abs(e.Curve.Radius-ref))
            elif type(s).__name__ == 'Sphere':
                orig = min(candidates,key=lambda x:(x.Center-s.Center).Length)
                values = dict(center=(s.Center-orig.Center).Length,radius=abs(s.Radius-orig.Radius))
            else:
                continue
            for key,err in values.items():
                result[key] = max(result.get(key,0.),err)
        return result

    failures = []
    def test(name, shape, data=None, state='complete', expected=None, cfg=Settings(.02), noise=False):
        p,f = mesh(shape) if data is None else data
        start = time.perf_counter()
        m = analyze(p,f,cfg)
        r = reconstruct(m)
        total = time.perf_counter()-start
        actual = types(r.shape)
        curves = [m.regions[k].surface for k in m.curved]
        supports = curves + m.rejected
        err = compare(r.shape,shape) if state=='complete' and r.shape else {}
        report = dict(name=name,triangles=len(f),vertices=len(p),status=r.status,faces=sum(actual.values()),
                      types=actual,regions=len(m.regions),pending=len(r.pending),area=100*r.coverage,
                      tol=cfg.tolerance,fit=max((c.residual for c in supports),default=None),
                      facet=max((c.facet for c in supports),default=None),
                      forward=[r.forward.maximum,r.forward.rms] if r.forward else [],
                      reverse=[r.reverse.maximum,r.reverse.rms] if r.reverse else [],
                      input_volume=m.volume,volume=r.volume,reference=shape.Volume if shape else None,
                      analysis=round(m.seconds,4),total=round(total,4),errors=err,issues=r.issues)
        print(json.dumps(report,ensure_ascii=False),flush=True)
        try:
            assert r.status==state and actual==(types(shape) if expected is None else expected)
            if state=='failed':
                assert not r.shape and len(r.pending)==len(f)
                return
            assert not r.issues and r.shape.isValid() and not r.shape.check(True)
            assert max(r.forward.maximum,r.reverse.maximum)<=cfg.tolerance
            assert r.tolerance <= 2.01e-7
            if state=='complete':
                assert not len(r.pending) and math.isclose(r.coverage,1.,abs_tol=1e-8)
                assert r.shape.ShapeType=='Solid' and r.shape.isClosed() and r.volume>0
                assert math.isclose(r.volume,shape.Volume,rel_tol=.001 if noise else 2e-5)
                for key,value in err.items():
                    limit = .005 if noise else (.01 if key=='apex' else .0001)
                    assert value < limit, (key,value)
                if name in ('hollow','funnel','cavity'):
                    assert any(c.inward for c in curves)
                assert sum(len(g.Wires)-1 for g in r.shape.Faces)==sum(len(g.Wires)-1 for g in shape.Faces)
            else:
                assert not r.shape.Solids and r.volume is None
        except AssertionError as exc:
            print('FAIL',name,exc,flush=True)
            failures.append(name)

    funnel = profile([(2,0),(2,5),(7,12),(7,14),(6.5,14),(6.5,12),(1.5,5),(1.5,0)])
    step = profile([(0,0),(5,0),(5,5),(3,10),(3,15),(0,15)])
    cavity = Part.makeBox(20,20,10,V(-10,-10,-10)).cut(sphere().translated(V(0,0,2)))
    dome = Part.makeCylinder(5,10).fuse(sphere(0).translated(V(0,0,10))).removeSplitter()
    for name,shape in (
            ('apex',cone(5,0)),('frustum',cone()),('hollow',cone().cut(cone(4,1))),
            ('rotated',cone(o=V(-2,3,7),d=V(3,2,1))),('narrow',cone(5,4.9)),
            ('wide',cone(8,1,3)),('sector',cone(ang=120)),('step',step),('funnel',funnel),
            ('sphere',sphere()),('hemisphere',sphere(0)),('cap',sphere(42)),
            ('band',sphere(-35,45)),('spherical-sector',sphere(-30,60,90)),
            ('cavity',cavity),('dome',dome)):
        test(name,shape)
    test('open-cone',cone().Faces[0],state='partial',expected={'Cone':1})
    test('apex-sector',cone(5,0,ang=120),sectorfan())
    test('open-sphere',sphere(25).Faces[0],state='partial',expected={'Sphere':1})
    test('strict',sphere(),state='failed',expected={},cfg=Settings(.001))
    test('sphere-disabled',sphere(),state='failed',expected={},cfg=Settings(.025,spheres=False))
    test('disabled',cone(),state='partial',expected={'Plane':2},cfg=Settings(.02,cones=False))
    test('torus',Part.makeTorus(10,3),state='failed',expected={})
    rng = np.random.default_rng(413)
    p,f = mesh(sphere())
    test('ellipsoid',None,(p*[1.05,1.,1.],f),'failed',{},Settings(.35))
    q = p.copy()
    q[:,0] += .04*q[:,2]**2
    q[:,1] *= 1.+.08*np.sin(q[:,2])
    test('organic',None,(q,f),'failed',{},Settings(.3))
    for name,shape in (('cone',cone()),('sphere',sphere())):
        p,f = mesh(shape)
        noisy = p+rng.uniform(-.0001,.0001,p.shape)
        test('noise-'+name,shape,(noisy,f),cfg=Settings(.02,3.),noise=True)
        q,g = p,f
        for _ in range(3):
            q,g = refine_facets(q,g,rng.choice(len(g),len(g)//5,replace=False))
            if name == 'sphere' and _ == 0:
                test('irregular-sphere',shape,(q,g))
        g = rng.permutation(g)
        if name == 'sphere':
            # Keep the difficult example. OCCT 8.0.2 reports intersections
            # on this refinement. Do not waive the strict native check.
            from freeform_tools_mesh_cad import native_mesh,NativeMeshError,native_arrays
            from freeform_tools_mesh_exact import audit_facets
            try:
                native_mesh(q,g)
            except NativeMeshError as exc:
                assert exc.failures == ('Autointersecciones detectadas por FreeCAD.',)
                ids = exc.details['native_ids']
                print('Independent audit',len(ids),audit_facets(*native_arrays(exc.mesh),ids))
                test('irregular-sphere-guard',shape,(q,g),'failed',{})
            else:
                test('irregular-sphere-guard',shape,(q,g))
        else:
            test('irregular-'+name,shape,(q,g))
        for _ in range(3 if name=='cone' else 2):
            p,f = refine_facets(p,f,np.arange(len(f)))
        test('dense-'+name,shape,(p,f))
    # Fault injection tests the isolation path. The retained face must still
    # pass real OCCT area, topology, BOP and bidirectional sample checks.
    from unittest.mock import patch
    import freeform_tools_brep_cad as bridge
    original = bridge.sample_region
    def reject_one(model,region,face,part):
        if face.CenterOfMass.z > 1:
            raise ValueError('Injected sample failure')
        return original(model,region,face,part)
    sheet = np.array([[0,0,0],[1,0,0],[1,1,0],[0,1,0]],float)
    triangles = np.array([[0,1,2],[0,2,3]])
    model = analyze(np.vstack((sheet,sheet+[0,0,5])),np.vstack((triangles,triangles+4)))
    with patch.object(bridge,'sample_region',side_effect=reject_one):
        surviving = reconstruct(model)
    assert surviving.status == 'partial' and surviving.coverage == .5
    assert len(surviving.shape.Faces) == 1 and not surviving.shape.check(True)
    assert surviving.pending.tolist() == [2,3] and surviving.issues
    print('PASS isolated region with injected sample failure')
    import freeform_tools_brep_mixed as mixed
    analytic = mixed.sample_analytic
    def reject_cone(model,region,face,part):
        if region.surface.kind == 'cone':
            raise ValueError('Injected cone sample failure')
        return analytic(model,region,face,part)
    m = analyze(*mesh(step),Settings(.02))
    omitted = next(k for k in m.curved if m.regions[k].surface.kind == 'cone')
    with patch.object(mixed,'sample_analytic',side_effect=reject_cone):
        kept = reconstruct(m)
    assert kept.status == 'partial' and not kept.shape.Solids and kept.volume is None
    assert types(kept.shape) == {'Plane':2,'Cylinder':2}
    assert set(kept.issues) == {omitted} and np.array_equal(kept.pending,np.flatnonzero(m.labels==omitted))
    assert kept.shape.isValid() and not kept.shape.check(True)
    assert max(kept.forward.maximum,kept.reverse.maximum) <= m.settings.tolerance
    print('PASS mixed region isolation',len(kept.pending),kept.coverage)
    assert before==list(App.listDocuments())
    assert not failures,failures
    print('PASS')


if __name__ == '__main__':
    import native_brep_0293
    native_brep_0293.exercise()
