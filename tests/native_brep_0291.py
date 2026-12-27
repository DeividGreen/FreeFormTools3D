"""Run with the bundled FreeCAD 26.3 Python. No GUI or document required."""
import argparse
import math
import os
from pathlib import Path
import sys
import time

import numpy as np


def bootstrap():
    root = Path(sys.executable).parent.parent
    if sys.platform == 'win32':
        os.environ['PATH'] = str(root/'bin') + os.pathsep + os.environ.get('PATH', '')
        handles = [os.add_dll_directory(str(root/d)) for d in ('bin', 'lib')]
    else:
        handles = []
    sys.path.extend(str(root/d) for d in ('lib', 'Mod', 'Ext'))
    return handles


def grid_cube(n):
    """Integer lattice on six oriented faces, two triangles per cell."""
    i, j = np.indices((n+1, n+1))
    cells = np.arange((n+1)**2).reshape(i.shape)
    a = cells[:-1, :-1].ravel()
    f = np.vstack((np.c_[a, a+n+1, a+n+2], np.c_[a, a+n+2, a+1]))
    coords, faces = [], []
    for axis in range(3):
        for side in (0, n):
            xyz = np.stack((np.full_like(i, side), i, j), axis=-1).reshape(-1, 3)
            coords.append(np.roll(xyz, axis, axis=1))
            faces.append((f if side else f[:, ::-1]) + (len(coords)-1)*len(xyz))
    p, inv = np.unique(np.vstack(coords), axis=0, return_inverse=True)
    return p * (10. / n), inv.ravel()[np.vstack(faces)]


def curved_sheet(n):
    x, y = np.indices((n+1, n+1)) * (10./n)
    p = np.stack((x, y, .008*(x-5)**2), axis=-1).reshape(-1, 3)
    a = np.arange(len(p)).reshape(x.shape)[:-1, :-1].ravel()
    return p, np.vstack((np.c_[a, a+n+1, a+n+2], np.c_[a, a+n+2, a+1]))


def native(dense=False):
    handles = bootstrap()
    import FreeCAD as App
    import Part
    import MeshPart
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from freeform_tools_brep_regions import analyze, Settings
    from freeform_tools_brep_cad import reconstruct
    from freeform_tools_mesh_cad import topology
    from freeform_tools_mesh_ffd import refine_facets
    print('FreeCAD', App.Version()[:4], 'OCCT', Part.OCC_VERSION, 'Python', sys.version.split()[0])
    assert tuple(App.Version()[:3]) == ('26', '3', '0')
    print('Local engine', sys.modules[analyze.__module__].__file__)
    assert Path(sys.modules[analyze.__module__].__file__).parent == Path(__file__).resolve().parents[1]
    initial = list(App.listDocuments())
    V = App.Vector

    def extrude(points):
        wire = Part.makePolygon([V(x, y, 0) for x, y in points + points[:1]])
        return Part.Face(wire).extrude(V(0, 0, 10))

    def test(name, data, status, count, holes=0, reference=None, settings=Settings(cylinders=False)):
        p, f = data
        start = time.perf_counter()
        from dataclasses import replace
        m = analyze(p, f, replace(settings, cones=False, spheres=False))
        r = reconstruct(m)
        elapsed = time.perf_counter() - start
        fields = [name, len(p), len(f), len(m.regions), r.status,
                  len(r.shape.Faces) if r.shape else 0, len(r.pending),
                  round(r.coverage*100, 5)]
        for direction in (r.forward, r.reverse):
            fields.extend(['%.6g' % direction.maximum, '%.6g' % direction.rms] if direction else ['-', '-'])
        fields.extend(['%.12g' % m.volume if m.volume else '-', '%.12g' % r.volume if r.volume else '-',
                       '%.6g' % (100*(r.volume/m.volume-1.)) if r.volume else '-',
                       '%.3f' % m.seconds, '%.3f' % elapsed])
        print(*fields, r.issues, flush=True)
        assert r.status == status, (name, r.issues, m.reasons)
        if status == 'failed':
            assert not r.shape and len(r.pending) == len(f) and not len(m.regions)
            return
        assert len(r.shape.Faces) == count and r.shape.isValid() and not r.shape.check(True)
        assert sum(len(face.Wires)-1 for face in r.shape.Faces) == holes
        assert all(type(face.Surface).__name__ == 'Plane' for face in r.shape.Faces)
        assert max(r.forward.maximum, r.reverse.maximum) <= settings.tolerance
        assert r.tolerance <= 2.01e-7
        if status == 'complete':
            assert r.shape.ShapeType == 'Solid' and r.shape.isClosed() and not len(r.pending)
            assert math.isclose(r.coverage, 1.) and r.volume > 0
            if reference is not None:
                assert math.isclose(r.volume, reference, rel_tol=1e-6)
        else:
            assert not r.shape.Solids and r.volume is None
            if m.volume:
                assert len(r.pending) and r.coverage < 1 and np.array_equal(r.pending, m.pending)
        return m, r

    print('case vertices triangles regions status faces pending area% maxMB rmsMB maxBM rmsBM meshV cadV change% analysis_s total_s')
    cube = Part.makeBox(10, 10, 10)
    oblique = Part.makeBox(13, 9, 7)
    oblique.rotate(V(), V(2, 1, 3), 38.)
    oblique.translate(V(-12, 4, 19))
    triangle = extrude([(0, 0), (8, 0), (0, 6)])
    concave = extrude([(0, 0), (10, 0), (10, 3), (4, 3), (4, 9), (0, 9)])
    holes = cube.cut(Part.makeBox(2, 3, 12, V(1, 2, -1))).cut(Part.makeBox(2, 4, 12, V(6, 4, -1)))
    split = cube.cut(Part.makeBox(2, 12, 6, V(4, -1, 5)))
    cyl = Part.makeCylinder(5, 10)
    tube = cyl.cut(Part.makeCylinder(3, 12, V(0, 0, -1)))
    bore = cube.cut(Part.makeCylinder(2, 12, V(5, 5, -1)))

    def tess(shape, linear=.1, angular=.5):
        return topology(MeshPart.meshFromShape(Shape=shape.cleaned(), LinearDeflection=linear,
                                               AngularDeflection=angular, Relative=False))

    for name, shape, count, nh in [('cube', cube, 6, 0), ('tri-prism', triangle, 5, 0),
                                   ('oblique', oblique, 6, 0), ('L', concave, 8, 0),
                                   ('two-holes', holes, 14, 4), ('channel', split, 10, 0)]:
        m, r = test(name, tess(shape), 'complete', count, nh, shape.Volume)
        if name == 'channel':
            assert sum(abs(face.CenterOfMass.z - 10) < 1e-6 for face in r.shape.Faces) == 2
    for name, shape, count, nh in [('cylinder', cyl, 2, 0), ('tube', tube, 2, 2), ('bore', bore, 6, 2)]:
        for i, density in enumerate(((.1, .5), (.02, .2), (.002, .05))):
            m, r = test(name + str(i), tess(shape, *density), 'partial', count, nh)
            tri = m.points[m.faces[r.pending]]
            assert np.all(np.ptp(tri[:, :, 2], axis=1) > 0)
    rng = np.random.default_rng(411)
    for name, shape, count, nh in [('random-oblique', oblique, 6, 0),
                                   ('random-holes', holes, 14, 4), ('random-tube', tube, 2, 2)]:
        p, f = tess(shape)
        for _ in range(5):
            ids = rng.choice(len(f), len(f)//4, replace=False)
            p, f = refine_facets(p, f, ids)
        test(name, (p, rng.permutation(f)), 'partial' if shape is tube else 'complete',
             count, nh, shape.Volume)
    test('open', tess(cube.Faces[0]), 'partial', 1)
    test('curved', curved_sheet(80), 'failed', 0)
    p, f = curved_sheet(48)
    p[:, 2] *= .02
    test('shallow', (p, f), 'failed', 0)
    # Both shells are closed and individually valid but intersect each other.
    p, f = tess(cube)
    crossing = analyze(np.vstack((p, p + [3., 4., 5.])), np.vstack((f, f + len(p))))
    rejection = reconstruct(crossing)
    print('intersecting', rejection.status, rejection.issues)
    assert rejection.status == 'failed' and rejection.shape is None and len(rejection.pending) == 24
    p, f = grid_cube(8)
    noise = np.random.default_rng(42).uniform(-.001, .001, p.shape)
    m, r = test('noise', (p+noise, f), 'complete', 6)
    assert r.forward.maximum > 1e-5 and r.reverse.maximum > 1e-5
    p[np.all(p == (5, 5, 10), axis=1), 2] += .04
    test('outside', (p, f), 'partial', 5, settings=Settings(.01, 4.))
    for n in ([16, 64, 128, 158] if dense else [16]):
        test('grid%d' % n, grid_cube(n), 'complete', 6, reference=1000.)
    assert list(App.listDocuments()) == initial
    print('PASS')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--dense', action='store_true')
    # FreeCAD clears names in __main__ during initialization.
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import native_brep_0291
    native_brep_0291.native(parser.parse_args().dense)
