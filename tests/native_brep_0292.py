"""FreeCAD 26.3 native analytic mesh regression. Run with the bundled Python."""
import json
import math
import os
from pathlib import Path
import sys
import time

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import native_brep_0291


def exercise(legacy=False):
    handles = native_brep_0291.bootstrap()
    import FreeCAD as App
    import Part
    import MeshPart
    root = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(root))
    from freeform_tools_brep_regions import analyze, Settings
    from freeform_tools_brep_cad import reconstruct
    from freeform_tools_mesh_cad import topology
    from freeform_tools_mesh_ffd import refine_facets
    assert Path(sys.modules[analyze.__module__].__file__).parent == root
    assert tuple(App.Version()[:3]) == ('26', '3', '0')
    print('FreeCAD', App.Version()[:4], Part.OCC_VERSION, root, flush=True)
    before = list(App.listDocuments())
    V = App.Vector

    def cylinder(r=5, h=10, pos=V(), axis=V(0, 0, 1), angle=360):
        return Part.makeCylinder(r, h, pos, axis, angle)

    def mesh(shape, d=.01, angle=.15):
        assert shape.isValid()
        m = MeshPart.meshFromShape(Shape=shape.cleaned(), LinearDeflection=d, AngularDeflection=angle, Relative=False)
        return topology(m)

    failures = []

    def case(name, data, state, count, radii=(), cfg=Settings(), reference=None,
             holes=None, axes=None, ellipses=None, inner=None, verify_radius=2e-5, source=None):
        p, f = data
        start = time.perf_counter()
        from dataclasses import replace
        # These historical controls require cones and spheres to remain pending.
        # Exercise all unchanged expectations with the current defaults too.
        if legacy or name in ('cone', 'taper', 'sphere', 'mixed'):
            cfg = replace(cfg, cones=False, spheres=False)
        m = analyze(p, f, cfg)
        r = reconstruct(m)
        total = time.perf_counter()-start
        surfaces = [m.regions[k].surface for k in m.cylinders]
        faces = r.shape.Faces if r.shape else []
        native = [g.Surface for g in faces if type(g.Surface).__name__ == 'Cylinder']
        recovered = sorted(c.Radius for c in native)
        axis_error, position_error = [], []
        if source is not None and native:
            for original in (g.Surface for g in source.Faces if type(g.Surface).__name__ == 'Cylinder'):
                actual = min(native, key=lambda c: abs(c.Radius-original.Radius))
                axis_error.append(math.degrees(math.asin(min(1., actual.Axis.cross(original.Axis).Length))))
                position_error.append((actual.Center-original.Center).cross(original.Axis).Length)
        report = dict(name=name, triangles=len(f), vertices=len(p), regions=len(m.regions),
                      status=r.status, faces=len(faces), pending=len(r.pending), area=r.coverage*100,
                      radii=recovered, tol=cfg.tolerance, inward=sum(s.inward for s in surfaces),
                      axis_deg=max(axis_error, default=None), axis_mm=max(position_error, default=None),
                      angle=cfg.angle, balanced=cfg.balance_radius,
                      vr=max((c.residual for c in surfaces + m.rejected), default=None),
                      facet=max((c.facet for c in surfaces + m.rejected), default=None),
                      forward=[r.forward.maximum, r.forward.rms] if r.forward else [],
                      reverse=[r.reverse.maximum, r.reverse.rms] if r.reverse else [],
                      volume=r.volume, input_volume=m.volume, reference=reference,
                      analysis=round(m.seconds, 4), total=round(total, 4), issues=r.issues)
        print(json.dumps(report, ensure_ascii=False), flush=True)
        try:
            assert r.status == state and len(faces) == count, (r.status, len(faces), r.issues)
            assert len(native) == len(radii) and np.allclose(recovered, sorted(radii), rtol=0., atol=verify_radius), recovered
            assert max(axis_error, default=0.) < .001 and max(position_error, default=0.) < 2e-5
            for face in faces:
                if type(face.Surface).__name__ == 'Cylinder':
                    curves = [e for e in face.Edges if type(e.Curve).__name__ in ('Ellipse', 'Circle')]
                    assert len(curves) == 2
                    if all(e.isClosed() for e in curves):
                        assert len(face.Edges) == 3 and len(face.OuterWire.OrderedEdges) == 4
                    else:
                        assert len(face.Edges) == 4 and not any(e.isClosed() for e in curves)
            if state == 'failed':
                assert not surfaces and len(r.pending) == len(f) and not r.shape
                return
            assert not r.issues, r.issues
            assert r.shape.isValid() and not r.shape.check(True)
            assert max(r.forward.maximum, r.reverse.maximum) <= cfg.tolerance
            assert r.tolerance <= 2.01e-7
            if holes is not None:
                assert sum(len(g.Wires)-1 for g in faces) == holes
            if inner is not None:
                assert sum(s.inward for s in surfaces) == inner
            if axes is not None:
                for v in axes:
                    assert any(abs(v.dot(s.Axis))/v.Length >= 1.-1e-8 for s in native)
            if ellipses is not None:
                assert sum(type(e.Curve).__name__ == 'Ellipse' for e in r.shape.Edges) == ellipses
            if state == 'complete':
                assert r.shape.ShapeType == 'Solid' and r.shape.isClosed() and r.shape.Volume > 0
                assert not len(r.pending) and math.isclose(r.coverage, 1.)
                assert len(r.shape.Shells) == 1
                if reference is not None:
                    assert math.isclose(r.volume, reference, rel_tol=2e-5), (r.volume, reference)
            else:
                assert not r.shape.Solids and r.volume is None
                if m.volume:
                    assert len(r.pending) and r.coverage < 1
            if name == 'thin':
                assert abs(max(recovered)-min(recovered)-.1) < 1e-5
            if name == 'strict':
                assert len(m.rejected) == 1 and m.rejected[0].facet > cfg.tolerance
            if name == 'balanced':
                assert surfaces[0].raw_facet > cfg.tolerance and surfaces[0].radius < surfaces[0].fitted_radius
        except AssertionError as exc:
            failures.append(name)
            print('FAIL', name, str(exc), flush=True)

    tube = cylinder().cut(cylinder(3))
    thin = cylinder().cut(cylinder(4.9))
    step = cylinder().fuse(cylinder(4, 5, V(0, 0, 10))).cut(cylinder(2, 17, V(0, 0, -1))).removeSplitter()
    box = Part.makeBox(30, 24, 10)
    drilled = box.cut(cylinder(3, 12, V(7, 8, -1)))
    blind = box.cut(cylinder(3, 7, V(7, 8, 4)))
    multi = drilled.cut(cylinder(2, 12, V(19, 8, -1))).cut(cylinder(1, 6, V(13, 16, 5)))
    cross = drilled.cut(cylinder(1.5, 32, V(-1, 17, 5), V(1, 0, 0)))
    tilted = cylinder(5, 10, V(-5, 3, 8), V(3, 2, 1))
    clip = Part.Plane(V(0, 0, 10), V(.3, .1, 1)).toShape(-100, 100, -100, 100).makeHalfSpace(V())
    oblique = cylinder(h=16).common(clip)
    cut_sector = cylinder(h=15, angle=100).common(clip)
    tilted_sector = cylinder(axis=V(2, 3, 4), angle=120)
    sector = cylinder(angle=120)
    annular = cylinder(angle=240).cut(cylinder(3))
    notch = box.cut(cylinder(4, 12, V(12, 1, -1)))
    polygon = [V(5*math.cos(i*math.pi/4), 5*math.sin(i*math.pi/4), 0) for i in range(8)]
    prism = Part.Face(Part.makePolygon(polygon + polygon[:1])).extrude(V(0, 0, 10))
    for name, shape, faces, radii, nh, inner, axes, ellipses in (
            ('solid', cylinder(), 3, [5], 0, 0, [V(0,0,1)], 0),
            ('rotated', tilted, 3, [5], 0, 0, [V(3,2,1)], 0),
            ('tube', tube, 4, [3,5], 2, 1, None, 0),
            ('thin', thin, 4, [4.9,5], 2, 1, None, 0),
            ('step', step, 6, [2,4,5], 3, 1, None, 0),
            ('through', drilled, 7, [3], 2, 1, None, 0),
            ('blind', blind, 8, [3], 1, 1, None, 0),
            ('multi', multi, 10, [1,2,3], 5, 3, None, 0),
            ('axes', cross, 8, [1.5,3], 4, 2, [V(0,0,1), V(1,0,0)], 0),
            ('sector', sector, 5, [5], 0, 0, None, 0),
            ('tilted-sector', tilted_sector, 5, [5], 0, 0, [V(2,3,4)], 0),
            ('oblique-sector', cut_sector, 5, [5], 0, 0, None, 1),
            ('annular', annular, 6, [3,5], 0, 1, None, 0),
            ('notch', notch, 8, [4], 0, 1, None, 0),
            ('oblique', oblique, 3, [5], 0, 0, None, 1),
            ('octagon', prism, 10, [], 0, 0, None, 0)):
        case(name, mesh(shape), 'complete', faces, radii, reference=shape.Volume,
             holes=nh, inner=inner, axes=axes, ellipses=ellipses, source=shape)
    coarse = mesh(cylinder(), .1, .5)
    case('strict', coarse, 'partial', 2)
    case('balanced', coarse, 'complete', 3, [5], Settings(.025, balance_radius=True), verify_radius=.02)
    case('loose', coarse, 'complete', 3, [5], Settings(.04))
    case('planes', mesh(tube), 'partial', 2, cfg=Settings(cylinders=False), holes=2)
    case('open', mesh(cylinder().Faces[0]), 'partial', 1, [5])
    case('cone', mesh(Part.makeCone(5, 4, 10)), 'partial', 2)
    case('taper', mesh(Part.makeCone(5, 4.99, 10)), 'partial', 2, cfg=Settings(.1))
    case('sphere', mesh(Part.makeSphere(5)), 'failed', 0)
    case('torus', mesh(Part.makeTorus(10, 3)), 'failed', 0)
    p, f = mesh(cylinder())
    twist = (p[:,2] / 10.)**2
    organic = p.copy()
    organic[:,0] += .9*twist
    organic[:,1] *= 1. + .14*twist
    case('deformed', (organic, f), 'partial', 2, cfg=Settings(.25))
    mixed = cylinder().fuse(Part.makeCone(5, 2, 2, V(0,0,10)))
    case('mixed', mesh(mixed), 'partial', 3, [5])
    rng = np.random.default_rng(411)
    q = p + rng.uniform(-.0001, .0001, p.shape)
    case('noise', (q, f), 'complete', 3, [5], verify_radius=.0001)
    case('noise-large', (p+10*(q-p), f), 'complete', 3, [5], cfg=Settings(.01, 8.), verify_radius=.001)
    for _ in range(4):
        p, f = refine_facets(p, f, rng.choice(len(f), len(f)//4, replace=False))
    case('irregular', (p, rng.permutation(f)), 'complete', 3, [5], reference=cylinder().Volume)
    p, f = mesh(cylinder(), .001, .04)
    for _ in range(3):
        p, f = refine_facets(p, f, np.arange(len(f)))
    case('dense', (p, f), 'complete', 3, [5], reference=cylinder().Volume)
    assert list(App.listDocuments()) == before
    assert not failures, failures
    print('PASS')


if __name__ == '__main__':
    import native_brep_0292
    native_brep_0292.exercise(legacy='--legacy' in sys.argv)
