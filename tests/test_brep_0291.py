"""GUI-free tests for region membership, topology, simplification and distances."""
import ast
import json
import math
from pathlib import Path
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET

import numpy as np

from freeform_tools_brep_regions import Settings, analyze
from freeform_tools_brep_limits import boundaries, _loops, signed_area
from freeform_tools_brep_quality import TriangleSearch, stats, trimmed_distances
from freeform_tools_mesh_ffd import MeshBudgetError, refine_facets
from native_brep_0291 import grid_cube, curved_sheet

ROOT = Path(__file__).resolve().parents[1]


def plate():
    # Rectangular sheet with two internal holes. No spatial welding in the engine.
    i, j = np.indices((8, 6))
    p = np.column_stack((i.ravel(), j.ravel(), np.zeros(i.size)))
    ids = np.arange(len(p)).reshape(i.shape)
    a = ids[:-1, :-1].ravel()
    a = a[~np.isin(a, (ids[1, 1], ids[4, 3]))]
    return p, np.vstack((np.c_[a, a+6, a+7], np.c_[a, a+7, a+1]))


class Regions(unittest.TestCase):
    def test_closed_dense(self):
        for n in (1, 4, 16):
            p, f = grid_cube(n)
            m = analyze(p, f)
            self.assertEqual(len(m.regions), 6)
            self.assertAlmostEqual(m.volume, 1000)
            self.assertAlmostEqual(m.area, 600)
            self.assertEqual(m.euler, 2)
            self.assertEqual(len(m.pending), 0)
            self.assertAlmostEqual(m.coverage, 1.)
            self.assertTrue(all(r.surface.kind == 'plane' for r in m.regions))

    def test_irregular_density_and_permutation(self):
        p, f = grid_cube(2)
        rng = np.random.default_rng(411)
        for _ in range(4):
            p, f = refine_facets(p, f, rng.choice(len(f), len(f)//5, replace=False))
        order = rng.permutation(len(f))
        axis, _ = np.linalg.qr(rng.normal(size=(3, 3)))
        m = analyze(p @ axis + [4000., -125., 630.], f[order])
        self.assertEqual(len(m.regions), 6)
        self.assertAlmostEqual(m.volume, 1000, places=7)
        np.testing.assert_allclose([r.area for r in m.regions], 100.)
        self.assertFalse(boundaries(m).issues)

    def test_no_input_mutation(self):
        p, f = grid_cube(3)
        pc, fc = p.copy(), f.copy()
        m = analyze(p, f)
        boundaries(m)
        np.testing.assert_array_equal(p, pc)
        np.testing.assert_array_equal(f, fc)
        p[:] = -1
        self.assertFalse((m.points == -1).any())
        self.assertTrue(f.flags.writeable)

    def test_disconnected_coplanar(self):
        p, f = plate()
        m = analyze(np.vstack((p, p + [7.000001, 0, 0])), np.vstack((f, f + len(p))))
        self.assertEqual(len(m.regions), 2)
        self.assertIsNone(m.volume)
        self.assertEqual([len(x) for x in boundaries(m).rings.values()], [3, 3])

    def test_distance_budget(self):
        p, f = grid_cube(8)
        p[np.all(p == (5, 5, 10), axis=1), 2] += .02
        tight = analyze(p, f, Settings(.005, 3))
        loose = analyze(p, f, Settings(.03, 3))
        self.assertEqual(len(tight.regions), 5)
        self.assertEqual(len(loose.regions), 6)
        self.assertAlmostEqual(tight.coverage, 500/tight.area)
        self.assertEqual(len(tight.pending), 128)
        self.assertEqual(tight.reasons['fit'], 128)
        self.assertTrue(np.all(p[f[tight.pending], 2] >= 10))

    def test_global_angle_guard(self):
        p, f = curved_sheet(48)
        # Each step changes the normal by far less than the angular tolerance.
        self.assertFalse(analyze(p, f, Settings(1., 1.)).regions)

    def test_small_quadratic_bend(self):
        p, f = curved_sheet(48)
        p[:, 2] *= .02
        self.assertLess(np.ptp(p[:, 2]), .01)
        self.assertFalse(analyze(p, f, Settings(.01, 1.)).regions)

    def test_coarse_and_refined_curved_strips(self):
        n = 32
        t = np.arange(n) * (2*math.pi/n)
        q = np.column_stack((5*np.cos(t), 5*np.sin(t), np.zeros(n)))
        p = np.vstack((q, q + [0, 0, 10]))
        a = np.arange(n)
        b = (a+1) % n
        f = np.vstack((np.c_[a, b, b+n], np.c_[a, b+n, a+n]))
        for _ in range(3):
            m = analyze(p, f)
            self.assertFalse(m.regions)
            self.assertEqual(m.reasons['bend'], len(f))
            p, f = refine_facets(p, f, range(len(f)))

    def test_unrelated_triangles_never_become_brep(self):
        p = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0], [0, 0, 1]])
        f = [[0, 2, 1], [1, 2, 3], [0, 1, 3], [0, 3, 2]]
        self.assertEqual(len(analyze(p, f).pending), 4)

    def test_invalid_input(self):
        p, f = grid_cube(1)
        flip = f.copy()
        flip[0] = flip[0, ::-1]
        for bad in (flip, f[:, ::-1], np.vstack((f, f[0])), f+.1, f+1):
            with self.assertRaises(ValueError):
                analyze(p, bad)
        with self.assertRaises(MeshBudgetError):
            analyze(p, np.tile(f, (25001, 1)))
        p[0] = np.nan
        with self.assertRaises(ValueError):
            analyze(p, f)

    def test_pinched_vertex(self):
        with self.assertRaisesRegex(ValueError, 'abanicos'):
            analyze([[0, 0, 0], [1, 0, 0], [0, 1, 0], [-1, 0, 0], [0, -1, 0]],
                    [[0, 1, 2], [0, 3, 4]])

    def test_settings(self):
        for t, a in [(0., 1.), (.01, math.nan), (math.inf, 1.), (.1, 16.)]:
            with self.assertRaises(ValueError):
                Settings(t, a)


class Limits(unittest.TestCase):
    def test_holes_winding(self):
        m = analyze(*plate())
        limits = boundaries(m)
        outer, *holes = limits.rings[0]
        self.assertEqual(len(outer), 4)
        self.assertEqual(len(holes), 2)
        self.assertEqual([signed_area(limits.xyz[r], m.regions[0].surface.normal)
                          for r in (outer, *holes)], [35, -1, -1])

    def test_shared_simplification(self):
        m = analyze(*grid_cube(16))
        limits = boundaries(m)
        directed = set()
        for (ring,) in limits.rings.values():
            self.assertEqual(len(ring), 4)
            directed.update(zip(ring, ring[1:] + ring[:1]))
        self.assertEqual(len(directed), 24)
        self.assertEqual(directed, {(b, a) for a, b in directed})

    def test_branch_or_open(self):
        for edges in ([(0, 1), (1, 2)], [(0, 1), (1, 2), (2, 0), (1, 3), (3, 1)]):
            with self.assertRaises(ValueError):
                list(_loops(edges))

    def test_minimum_displacement(self):
        p, f = grid_cube(5)
        original = p.copy()
        p += np.random.default_rng(7).uniform(-.001, .001, p.shape)
        limits = boundaries(analyze(p, f))
        self.assertFalse(limits.issues)
        self.assertLess(limits.max_move, .01)
        self.assertGreater(limits.max_move, 0.)
        corners = np.unique([r[0] for r in limits.rings.values()])
        self.assertEqual(len(corners), 8)
        np.testing.assert_allclose(limits.xyz[corners], original[corners], atol=.002)


class Distances(unittest.TestCase):
    def test_edge_vertex_and_inside(self):
        t = np.array([[[0., 0, 0], [1, 0, 0], [0, 1, 0]]])
        for triangles in (t, np.repeat(t, 100, axis=0)):
            search = TriangleSearch(triangles)
            self.assertAlmostEqual(search.distance([.2, .2, .4]), .4)
            self.assertAlmostEqual(search.distance([1., 1., 0]), math.sqrt(.5))
            self.assertAlmostEqual(search.distance([1., -1., 1.]), math.sqrt(2.))

    def test_trimmed_distance_is_not_distance_to_support(self):
        model = analyze(*plate())
        limits = boundaries(model)
        edges = np.array([[limits.xyz[a], limits.xyz[b]] for r in limits.rings[0]
                          for a, b in zip(r, r[1:] + r[:1])])
        samples = np.array([[1.5, 1.5, 0], [4.5, 3.5, 0], [3, 2, .5], [8, 0, 0], [0, 0, 0]])
        np.testing.assert_allclose(trimmed_distances(samples, edges, [0, 0, 1]), [.5, .5, .5, 1., 0.])

    def test_rms(self):
        s = stats([0., 3., 4.])
        self.assertEqual(s.maximum, 4.)
        self.assertAlmostEqual(s.rms, math.sqrt(25/3))
        for bad in ([], [math.nan], [-.3]):
            with self.assertRaises(ValueError):
                stats(bad)


class Integration(unittest.TestCase):
    def test_geometry_rejection_returns_no_shape(self):
        from freeform_tools_brep_cad import reconstruct
        m = analyze(*grid_cube(1))
        with patch.dict('sys.modules', {'FreeCAD': object(), 'Part': object()}), \
             patch('freeform_tools_brep_cad._check_mesh', side_effect=ValueError('bad input')):
            result = reconstruct(m)
        self.assertEqual(result.status, 'failed')
        self.assertIsNone(result.shape)
        self.assertEqual(len(result.pending), 12)
        self.assertIn('bad input', result.issues.values())

    def test_resources(self):
        tree = ast.parse((ROOT/'freeform_tools_workbench.py').read_text(encoding='utf-8'))
        ids = next(ast.literal_eval(n.value) for n in ast.walk(tree) if isinstance(n, ast.Assign)
                   and getattr(n.targets[0], 'id', '') == 'commands')
        self.assertEqual(ids.count('FFT3D_MeshToBRep'), 1)
        self.assertEqual(ET.parse(ROOT/'package.xml').findtext('{*}version'), '0.29.8')
        ET.parse(ROOT/'Resources/icons/mesh_brep.svg')

    def test_catalog(self):
        strings = json.loads((ROOT/'Resources/translations/en.json').read_text(encoding='utf-8'))
        for filename in ROOT.glob('freeform_tools_brep_*.py'):
            for node in ast.walk(ast.parse(filename.read_text(encoding='utf-8'))):
                if (isinstance(node, ast.Call) and getattr(node.func, 'id', '') in ('tr', 'ValueError')
                        and node.args and isinstance(node.args[0], ast.Constant)):
                    self.assertIn(node.args[0].value, strings)
