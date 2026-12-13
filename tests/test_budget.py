import unittest
import numpy as np
from collections import OrderedDict
from freeform_tools_budget import check_topology, initial_resolution, SOURCE_CACHE_BYTES
from freeform_tools_general_edit_core import Model
from freeform_tools_smooth_field import squared_distances

class Budget(unittest.TestCase):
    def test_limits(self):
        check_topology(216,218,432)
        for args in [(301,218,432),(216,501,432),(216,218,1201)]:
            with self.assertRaises(ValueError):check_topology(*args)
    def test_resolution(self):
        self.assertEqual(initial_resolution(50,100),17)
        self.assertEqual(initial_resolution(216,432),9)
    def test_distances(self):
        p=np.random.default_rng(42).normal(size=(50,3));q=np.vstack([p[:5],p[:10]+1e-12])
        np.testing.assert_allclose(squared_distances(q,p),np.sum((q[:,None]-p[None])**2,axis=-1),rtol=1e-15,atol=0)
    def test_cache(self):
        m=Model.__new__(Model);m._source_samples=OrderedDict();m._source_bytes=0;m.sample_hits=m.sample_misses=0
        a=m._source_sample('a',lambda:np.zeros((1024,1024,3)))
        self.assertIs(a,m._source_sample('a',lambda:None));self.assertFalse(a.flags.writeable)
        m._source_sample('b',lambda:np.zeros((1024,1024,3)))
        self.assertNotIn('a',m._source_samples);self.assertLessEqual(m._source_bytes,SOURCE_CACHE_BYTES)
        self.assertEqual((m.sample_hits,m.sample_misses),(1,2))

from test_general_edit import Adapter,HAS
@unittest.skipUnless(HAS,'OCP unavailable')
class Kernel(unittest.TestCase):
    def test_dense_and_reuse(self):
        from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
        from freeform_tools_uv_core import partition
        from freeform_tools_conform import conform
        from time import perf_counter
        c=Adapter();s=partition(c,BRepPrimAPI_MakeBox(10,10,10).Shape(),range(6),6,6)[0]
        m=Model(c,conform(c,s));self.assertEqual(len(m.faces),216)
        for dx in (.1,.2):
            hits=m.sample_hits;started=perf_counter()
            def field(q):return q+np.array([dx,0.,0.])*(q[...,2:3]/10.)
            r,info=m.build_modifier(field,'budget-test')
            print('dense',dx,len(c.faces(r)),info,'seconds',perf_counter()-started,'cache_hits',m.sample_hits-hits,flush=True)
            self.assertEqual(len(c.faces(r)),216);self.assertLessEqual(info['error'],m.tol);self.assertFalse(c.bop_error(r))
            if dx==.2:self.assertGreater(m.sample_hits-hits,0)
