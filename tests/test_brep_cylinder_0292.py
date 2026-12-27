"""NumPy-only cylinder evidence, topology and approximation budgets."""
import math
import unittest
from unittest.mock import patch
import numpy as np

from freeform_tools_brep_regions import analyze, Settings
from freeform_tools_brep_cylinder import subset
from freeform_tools_brep_trim import _chains
from freeform_tools_mesh_ffd import refine_facets


def band(n=64, radius=5., angle=360., levels=2, noise=0.):
    full = angle == 360
    width = n if full else n+1
    t = np.arange(width)*np.deg2rad(angle)/n
    ring = np.column_stack((radius*np.cos(t), radius*np.sin(t), np.zeros(width)))
    p = np.vstack([ring + [0, 0, z] for z in np.linspace(-5., 5., levels)])
    p += np.random.default_rng(413).uniform(-noise, noise, p.shape)
    a = np.arange(n)
    b = (a+1) % width
    layer = np.vstack((np.c_[a,b,b+width], np.c_[a,b+width,a+width]))
    f = np.vstack([layer+i*width for i in range(levels-1)])
    return p, f


class CylinderEvidence(unittest.TestCase):
    def fit(self, p, f, settings=Settings()):
        m = analyze(p, f, settings)
        self.assertEqual(len(m.cylinders), 1)
        self.assertFalse(len(m.pending))
        return m.regions[m.cylinders[0]].surface

    def test_radius_orientation_and_span(self):
        p, f = band()
        for triangles, inward in ((f, False), (f[:, ::-1], True)):
            c = self.fit(p, triangles)
            np.testing.assert_allclose(c.axis, [0,0,1], atol=1e-8)
            self.assertAlmostEqual(c.radius, 5.)
            self.assertEqual(c.inward, inward)
            self.assertAlmostEqual(c.sweep, 360.)
            self.assertAlmostEqual(c.high-c.low, 10.)

    def test_oblique_permuted(self):
        p, f = band(levels=7)
        rng = np.random.default_rng(58)
        q, _ = np.linalg.qr(rng.normal(size=(3,3)))
        v = np.array([357., -899., 480.])
        c = self.fit(p @ q + v, rng.permutation(f))
        self.assertAlmostEqual(abs(c.axis @ q[2]), 1.)
        self.assertAlmostEqual(c.radius, 5.)
        np.testing.assert_allclose(c.radial(v), 0., atol=1e-8)

    def test_sector_minor_major(self):
        for angle in (30, 95, 180, 260):
            p, f = band(n=48, angle=angle)
            m = analyze(p, f)
            c = m.regions[m.cylinders[0]].surface
            self.assertAlmostEqual(c.sweep, angle)
            chains = _chains(m, m.cylinders[0])
            self.assertEqual(len(chains), 4)
            self.assertEqual(sum(ch.axial for ch in chains), 2)

    def test_evidence_too_short(self):
        self.assertFalse(analyze(*band(n=12, angle=12.)).cylinders)

    def test_reject_oval(self):
        p, f = band()
        p[:, 0] *= 1.01
        self.assertFalse(analyze(p, f, Settings(.5)).cylinders)

    def test_reject_taper_barrel(self):
        for power in (1, 2):
            p, f = band(levels=9)
            p[:, :2] *= 1.+.001*(p[:, 2:]/5.)**power
            self.assertFalse(analyze(p, f, Settings(.2)).cylinders)

    def test_noisy(self):
        p, f = band(n=96, levels=5, noise=.0002)
        c = self.fit(p, f)
        self.assertLess(abs(c.radius-5.), .0001)
        self.assertLess(c.residual, .001)

    def test_chord_extrema(self):
        p, f = band(n=32)
        m = analyze(p, f)
        self.assertFalse(m.cylinders)
        self.assertEqual(len(m.rejected), 1)
        c = m.rejected[0]
        self.assertLess(c.residual, 1e-12)
        self.assertAlmostEqual(c.facet, 5*(1-math.cos(math.pi/32)))
        self.assertEqual(len(m.pending), len(f))

    def test_compensation_requires_explicit_opt_in(self):
        p, f = band(n=32)
        self.assertFalse(analyze(p,f,Settings(.02)).cylinders)
        c = self.fit(p,f,Settings(.02, balance_radius=True))
        self.assertLess(c.radius, c.fitted_radius)
        self.assertGreater(c.raw_facet, .02)
        self.assertLessEqual(c.facet, .02)
        self.assertLess(c.residual, .02)
        self.assertFalse(analyze(p,f,Settings(.01, balance_radius=True)).cylinders)

    def test_exact_fit_kept_if_feasible(self):
        c = self.fit(*band(), Settings(.01, balance_radius=True))
        self.assertEqual(c.radius, c.fitted_radius)

    def test_prism_guard(self):
        self.assertFalse(analyze(*band(n=8), Settings(.5)).cylinders)
        self.assertFalse(analyze(*band(n=20), Settings(.5, cylinder_step=15)).cylinders)
        self.assertEqual(len(analyze(*band(n=20), Settings(.5)).cylinders), 1)

    def test_settings(self):
        for step in (0., 2.9, math.nan, 36.):
            with self.assertRaises(ValueError):
                Settings(cylinder_step=step)

    def test_irregular_subdivision_preserves_fit(self):
        p, f = band()
        rng = np.random.default_rng(223)
        for _ in range(4):
            p, f = refine_facets(p, f, rng.choice(len(f), len(f)//4, replace=False))
        c = self.fit(p, f)
        self.assertAlmostEqual(c.radius, 5., places=7)
        self.assertGreater(c.residual, .005)
        self.assertAlmostEqual(c.facet, 5*(1-math.cos(math.pi/64)))

    def test_disconnected_coaxial(self):
        p, f = band()
        q, g = band(radius=4.98)
        m = analyze(np.vstack((p,q)), np.vstack((f, g[:, ::-1]+len(p))))
        self.assertEqual(len(m.cylinders), 2)
        self.assertEqual({r.surface.inward for r in m.regions}, {False, True})
        reduced, keep = subset(m, {0})
        self.assertEqual(keep.tolist(), [1])
        np.testing.assert_array_equal(reduced.pending, np.arange(len(f)))
        self.assertEqual(len(reduced.regions), 1)
        self.assertTrue(np.all(reduced.borders[:, 2:] < 1))

    def test_disabled(self):
        m = analyze(*band(), Settings(cylinders=False))
        self.assertFalse(m.cylinders)
        self.assertEqual(len(m.pending), len(m.faces))

    def test_failed_mixed_sewing_keeps_pending_ids(self):
        from freeform_tools_brep_cad import reconstruct
        m = analyze(*band())
        with patch.dict('sys.modules', {'FreeCAD':object(), 'Part':object()}), \
             patch('freeform_tools_brep_cad._check_mesh'), \
             patch('freeform_tools_brep_mixed.build_mixed', side_effect=ValueError('bad seam')):
            result = reconstruct(m)
        self.assertEqual(result.status, 'failed')
        self.assertIsNone(result.shape)
        self.assertEqual(result.issues[0], 'bad seam')
        np.testing.assert_array_equal(result.pending, np.arange(len(m.faces)))
