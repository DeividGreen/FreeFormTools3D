"""Organic fitting without FreeCAD or a GUI."""
import unittest
import numpy as np

from freeform_tools_brep_regions import analyze,Settings
from freeform_tools_brep_freeform import ProjectedDisk,_controls,_basis
from native_brep_0294 import box,sheet
from test_brep_quadric_0293 import spherical


class Projection(unittest.TestCase):
    def test_partition(self):
        for k in ([0.,1.],[0.,.1,.2,.6,.87,1.]):
            x = np.linspace(0.,1.,51)
            b = _basis(x,k)
            np.testing.assert_allclose(b.sum(axis=1),1.)
            np.testing.assert_allclose(b@_controls(k),x,atol=1e-12)
            self.assertGreaterEqual(b.min(),0.)

    def test_warped_corners(self):
        disk = ProjectedDisk(np.array([[0,0,0],[6,0,1],[5,4,0],[1,3,1]],float))
        uv = np.random.default_rng(42).uniform(size=(100,2))
        points = disk.base(uv)+disk.normal*.3
        coords,h = disk.parameters(points)
        np.testing.assert_allclose(coords,uv,atol=1e-9)
        np.testing.assert_allclose(h,.3)

    def test_fold(self):
        with self.assertRaises(ValueError):
            ProjectedDisk(np.array([[0,0,0],[1,0,0],[.2,.2,0],[0,1,0]],float))

    def test_singular(self):
        with self.assertRaises(ValueError):
            ProjectedDisk(np.zeros((4,3)))


class Organic(unittest.TestCase):
    def test_opt_in(self):
        m = analyze(*box())
        self.assertFalse(m.curved)
        self.assertEqual(len(m.regions),5)

    def test_budget(self):
        for t in (0,-1.,np.inf,np.nan):
            with self.assertRaises(ValueError):
                Settings(organic_tolerance=t)
        self.assertEqual(Settings(organic_tolerance=2.).tolerance,.01)

    def test_tight_keeps_planes(self):
        m = analyze(*box(),Settings(freeform=True,organic_tolerance=1e-5))
        self.assertEqual(len(m.regions),5)
        self.assertTrue(len(m.pending))
        self.assertTrue(m.freeform_issues)

    def test_adaptivity(self):
        p,f = box()
        snapshot = p.copy(),f.copy()
        sizes = []
        for t in (.05,.1,.25,.5):
            model = analyze(p,f,Settings(freeform=True,organic_tolerance=t))
            self.assertEqual(len(model.pending),0)
            s = model.regions[-1].surface
            sizes.append(len(s.net))
            self.assertEqual(s.kind,'bspline')
            self.assertAlmostEqual(model.coverage,1.)
            self.assertLessEqual(s.peak,t)
            self.assertFalse(s.tangent)
            self.assertGreaterEqual(s.net[:,:,2].min(),10.-1e-12)
            for edge in (s.net[0],s.net[-1],s.net[:,0],s.net[:,-1]):
                np.testing.assert_allclose(edge[:,2],10.)
        self.assertGreater(sizes[0],sizes[-1])
        np.testing.assert_array_equal(snapshot[0],p)
        np.testing.assert_array_equal(snapshot[1],f)

    def test_wave(self):
        m = analyze(*sheet(22),Settings(freeform=True,organic_tolerance=.05))
        self.assertIsNone(m.volume)
        self.assertEqual(len(m.curved),1)
        self.assertEqual(len(m.regions[0].surface.sides),4)

    def test_two_patches(self):
        m = analyze(*box(24,True),Settings(freeform=True))
        self.assertEqual(len(m.curved),2)
        self.assertEqual(len(m.regions),6)

    def test_nonprojectable(self):
        p,f = sheet()
        p[np.argmin(np.linalg.norm(p[:,:2]-5.,axis=1)),0] -= 2.
        m = analyze(p,f,Settings(freeform=True,organic_tolerance=1.))
        self.assertFalse(any(r.surface.kind=='bspline' for r in m.regions))

    def test_annulus(self):
        p,f = spherical()
        m = analyze(p,f,Settings(freeform=False,spheres=False))
        self.assertFalse(any(r.surface.kind=='bspline' for r in m.regions))
        fitted = analyze(p,f,Settings(freeform=True,spheres=False))
        self.assertEqual(len(fitted.curved),1)
        self.assertTrue(fitted.regions[fitted.curved[0]].surface.periodic)

    def test_permutation(self):
        p,f = box()
        m = analyze(p,np.random.default_rng(94).permutation(f),Settings(freeform=True))
        self.assertEqual(len(m.pending),0)
        self.assertEqual(len(m.curved),1)
