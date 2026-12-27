"""Fitting and selection without GUI, OCCT or OCP."""
import math
from types import SimpleNamespace
import sys
import unittest
from unittest.mock import patch

import numpy as np
from freeform_tools_brep_candidates import Proposal, best
from freeform_tools_brep_regions import analyze, Settings
from freeform_tools_mesh_ffd import refine_facets
from test_brep_cylinder_0292 import band
from native_brep_0293 import sectorfan
from test_mesh_ffd_0271 import P, F


def frustum(n=64, slope=.2, levels=6):
    p,f = band(n=n,radius=4.,levels=levels)
    p[:,:2] *= 1.+slope*p[:,2:]/4.
    return p,f


def spherical(n=64, levels=16):
    p,f = band(n=n,radius=5.,levels=levels)
    a = p[:,2]/5.
    p[:,:2] *= np.cos(a)[:,None]
    p[:,2] = 5*np.sin(a)
    return p,f


class AnalyticFits(unittest.TestCase):
    def fit(self,p,f,kind,settings=Settings(.03)):
        m = analyze(p,f,settings)
        self.assertEqual(len(m.regions),1)
        self.assertEqual(len(m.pending),0)
        s = m.regions[0].surface
        self.assertEqual(s.kind,kind)
        self.assertLessEqual(s.facet,settings.tolerance)
        return s

    def test_frustum(self):
        c = self.fit(*frustum(),'cone')
        self.assertAlmostEqual(c.slope,.2)
        self.assertAlmostEqual(c.semiangle,math.atan(.2))
        np.testing.assert_allclose(c.apex,[0.,0.,-20.],atol=1e-8)
        self.assertAlmostEqual(c.radius_at(c.low),3.)
        self.assertAlmostEqual(c.radius_at(c.high),5.)
        self.assertFalse(c.inward)

    def test_inward(self):
        p,f = frustum()
        c = self.fit(p,f[:,::-1],'cone')
        self.assertTrue(c.inward)
        p,f = spherical()
        self.assertTrue(self.fit(p,f[:,::-1],'sphere').inward)

    def test_very_small_angle(self):
        c = self.fit(*frustum(slope=.002),'cone')
        self.assertAlmostEqual(c.slope,.002)

    def test_apex_sector(self):
        p,f = sectorfan()
        m = analyze(p,f)
        self.assertEqual(len(m.curved),1)
        self.assertFalse(len(m.pending))
        cone = m.regions[m.curved[0]].surface
        self.assertAlmostEqual(cone.sweep,120.)
        np.testing.assert_allclose(cone.apex,[0.,0.,10.],atol=1e-8)

    def test_cone_oblique(self):
        p,f = frustum()
        rotation,_ = np.linalg.qr(np.random.default_rng(413).normal(size=(3,3)))
        shift = np.array([43.,7.,-23.])
        c = self.fit(p@rotation + shift,f,'cone')
        self.assertAlmostEqual(abs(rotation[2]@c.axis),1.)
        np.testing.assert_allclose(c.apex,shift-20*rotation[2],atol=1e-7)

    def test_sphere(self):
        p,f = spherical()
        s = self.fit(p+[5,4,3],f,'sphere')
        self.assertAlmostEqual(s.radius,5.)
        np.testing.assert_allclose(s.origin,[5.,4.,3.],atol=1e-7)
        self.assertGreater(s.facet,s.residual+.001)
        self.assertAlmostEqual(abs(s.errors(s.witness)),s.facet)

    def test_sphere_permutation_and_density(self):
        p,f = spherical()
        rng = np.random.default_rng(79)
        q,g = refine_facets(p,f,rng.choice(len(f),len(f)//4,replace=False))
        s = self.fit(q,rng.permutation(g),'sphere')
        self.assertAlmostEqual(s.radius,5.,places=6)

    def test_cone_refinement(self):
        p,f = frustum()
        p,f = refine_facets(p,f,range(len(f)))
        c = self.fit(p,f,'cone')
        self.assertAlmostEqual(c.slope,.2,places=7)
        self.assertGreater(c.residual,1e-4)

    def test_noisy_sphere(self):
        p,f = spherical()
        p += np.random.default_rng(22).uniform(-.0001,.0001,p.shape)
        s = self.fit(p,f,'sphere')
        self.assertLess(np.linalg.norm(s.origin),.0001)
        self.assertLess(abs(s.radius-5.),.0001)

    def test_strict_budget(self):
        m = analyze(*spherical(),Settings(.00001))
        self.assertFalse(m.curved)
        self.assertTrue(m.rejected)
        self.assertGreater(m.rejected[0].facet,.00001)

    def test_reject_ellipsoid(self):
        p,f = spherical()
        m = analyze(p*[1.,1.02,1.],f,Settings(.5))
        self.assertFalse(m.curved)

    def test_barrel(self):
        p,f = frustum()
        p[:,:2] *= 1.+.001*p[:,2:]**2
        self.assertFalse(analyze(p,f,Settings(.25)).curved)

    def test_disable(self):
        self.assertFalse(analyze(*frustum(),Settings(cones=False)).curved)
        self.assertFalse(analyze(*spherical(),Settings(.03,spheres=False)).curved)

    def test_cylinder_retained(self):
        self.fit(*band(),'cylinder')

    def test_disconnected(self):
        p,f = spherical()
        q,g = frustum()
        m = analyze(np.vstack((p,q+[20,0,0])),np.vstack((f,g+len(p))),Settings(.03))
        self.assertEqual({r.surface.kind for r in m.regions},{'sphere','cone'})
        self.assertEqual(len(m.regions),2)


class Competition(unittest.TestCase):
    def alternative(self,kind,**options):
        values = dict(peak=.005,rms=.002,coverage=1.,complexity=5.,instability=0.,trim_cost=0.)
        values.update(options)
        return Proposal(SimpleNamespace(kind=kind),**values)

    def test_order_and_complexity(self):
        a,b = self.alternative('plane',complexity=3),self.alternative('cone',complexity=6)
        for series in ([a,b],[b,a]):
            self.assertIs(best(series,.01),a)

    def test_incompatible(self):
        a = self.alternative('sphere',peak=.025)
        self.assertIsNone(best([a],.01))

    def test_coverage_and_neighbors(self):
        a = self.alternative('cone')
        for b in (self.alternative('sphere',trim_cost=1.),
                  self.alternative('plane',coverage=.3),self.alternative('cylinder',instability=.9)):
            self.assertIs(best([b,a],.01),a)


class IndexedRetry(unittest.TestCase):
    def setUp(self):
        from test_mesh_recovery_0272 import RecoveryTests
        RecoveryTests.setUpClass()
        self.adapter = RecoveryTests.adapter

    def retry(self,coords,faces):
        class Mesh:
            def addFacets(self,pair,check):
                assert check is True
                self.Topology = coords.tolist(),faces.tolist()
        with patch.object(self.adapter,'App',SimpleNamespace(Vector=lambda *x:x)):
            return self.adapter._indexed_retry(P,F,SimpleNamespace(Mesh=Mesh))

    def test_indexed(self):
        self.assertIsNotNone(self.retry(P,F))

    def test_changed_point(self):
        coords = P.copy()
        coords[2,0] += .01
        with self.assertRaises(ValueError):
            self.retry(coords,F)

    def test_changed_orientation(self):
        with self.assertRaises(ValueError):
            self.retry(P,F[:,::-1])

    def test_no_bypass_after_retry(self):
        old = SimpleNamespace(CountPoints=len(P)+1,CountFacets=len(F))
        bad = SimpleNamespace(CountPoints=len(P),CountFacets=len(F),isSolid=lambda:False,
                              hasNonManifolds=lambda:False,countNonUniformOrientedFacets=lambda:0,
                              hasSelfIntersections=lambda:False)
        with patch.dict(sys.modules,{'Mesh':SimpleNamespace(Mesh=lambda _:old)}), \
             patch.object(self.adapter,'_indexed_retry',return_value=bad):
            with self.assertRaises(self.adapter.NativeMeshError):
                self.adapter.native_mesh(P,F)

    def test_no_retry_lost_facets(self):
        old = SimpleNamespace(CountPoints=len(P)+1,CountFacets=len(F)-1)
        with patch.dict(sys.modules,{'Mesh':SimpleNamespace(Mesh=lambda _:old)}), \
             patch.object(self.adapter,'_indexed_retry') as retry:
            with self.assertRaises(self.adapter.NativeMeshError):
                self.adapter.native_mesh(P,F)
            retry.assert_not_called()
