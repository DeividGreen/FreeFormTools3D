"""Regression: opt-in mild crease, topology index, staged diagnostics."""
import unittest
import math
import numpy as np
from test_reconstruct import CAD,HAS
from freeform_tools_reconstruct_core import reconstruct, selected, _topology_index


class Index(unittest.TestCase):
    def test_hash_collision_and_fallback(self):
        a=[('a',1),('b',2),('c',1)]
        lookup=_topology_index(a,lambda x,y:x[0]==y[0],lambda x:x[1])
        self.assertEqual(lookup(('c',1)),2)
        self.assertEqual(lookup(('b',99)),1)
        self.assertIsNone(lookup(('missing',1)))
        def broken(x):raise RuntimeError('unavailable')
        self.assertEqual(_topology_index(a,lambda x,y:x==y,broken)(a[2]),2)


@unittest.skipUnless(HAS,'OCP unavailable')
class Kernel(unittest.TestCase):
    def fixture(self):
        from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
        c=CAD();s=BRepPrimAPI_MakeBox(10,10,10).Shape();fs=c.faces(s)
        top=next(f for f in fs if c.bounds(f)[2]>9.99)
        # Two patches with a ~4 degree internal crease. The polynomial
        # v^2(1-v)^2 vanishes with its derivative on both outer sides.
        patches=[]
        for j in range(2):
            p=np.array([[[5*(j+i/3),10*k/4,10+2.8*(i/3 if j==0 else 1-i/3)*(1/6 if k==2 else 0)] for k in range(5)] for i in range(4)])
            patches.append(c.make_relief_patch(top,p,[0,1],[4,4],[0,1],[5,5],3,4,None))
        s=c.sew([f for f in fs if not c.same(f,top)]+patches)
        self.assertFalse(c.bop_error(s));names=['Face%d'%(i+1) for i,f in enumerate(c.faces(s)) if c.bounds(f)[2]>9.99]
        self.assertEqual(len(names),2)
        return c,s,names
    def test_default_and_opt_in_crease(self):
        c,s,names=self.fixture()
        for tol,limit in ((.006,1.),(.1,3.)):
            with self.assertRaisesRegex(ValueError,'Cresta interna medida:'):reconstruct(c,s,names,'fit',tol,limit)
        out,info=reconstruct(c,s,names,'fit',.006,5.)
        self.assertEqual(info['after'],info['before']-1)
        self.assertGreater(info['crease_before'],4.)
        self.assertLessEqual(info['crease_after'],.2)
        self.assertLessEqual(info['error'],.006)
        self.assertLessEqual(info['rim'],4e-8)
        self.assertLessEqual(info['perimeter_angle'],.2)
        self.assertGreater(info['sample_hits'],0)
        self.assertFalse(c.bop_error(out))
        self.assertTrue(all(math.isfinite(t) and t>=0 for t in info['times'].values()))
        print('mild crease',info)
    def test_strong_crease_rejected_even_opt_in(self):
        from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
        with self.assertRaisesRegex(ValueError,'Cresta interna medida:'):
            reconstruct(CAD(),BRepPrimAPI_MakeBox(10,10,10).Shape(),['Face1','Face3'],'fit',.1,5.)
    def test_dense_selection_index(self):
        from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
        from freeform_tools_uv_core import partition
        from time import perf_counter
        class Count(CAD):
            calls=0
            def same(self,a,b):self.calls+=1;return super().same(a,b)
        c=Count();s,_=partition(c,BRepPrimAPI_MakeBox(10,10,10).Shape(),list(range(6)),6,6)
        names=['Face%d'%(i+1) for i,f in enumerate(c.faces(s)) if max(abs(c.bounds(f)[j]) for j in (0,3))<1e-8 and c.bounds(f)[1]>=3.333333-1e-6 and c.bounds(f)[4]<=6.666667+1e-6 and c.bounds(f)[2]>=3.333333-1e-6 and c.bounds(f)[5]<=6.666667+1e-6]
        self.assertEqual(len(names),4)
        c.calls=0;t=perf_counter();fast=selected(c,s,names);dt=perf_counter()-t;nfast=c.calls
        c.topology_key=None;c.calls=0;t=perf_counter();slow=selected(c,s,names);ds=perf_counter()-t;nslow=c.calls
        self.assertEqual(fast[1],slow[1]);self.assertEqual(fast[3],slow[3]);self.assertLess(nfast,nslow/10)
        print('topology selection',{'fast_calls':nfast,'slow_calls':nslow,'fast_s':dt,'slow_s':ds})
