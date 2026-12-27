"""Pure-Python tests of the one-click dispatcher and its acceptance gates."""
import unittest
from types import SimpleNamespace
from unittest.mock import patch
import numpy as np
import freeform_tools_brep_auto as auto
from freeform_tools_brep_cad import Result
from freeform_tools_brep_quality import stats
from test_brep_general_0299 import torus


class Shape:
    Volume = 1.
    Faces = [object()] * 6
    Solids = [object()]
    def isNull(self): return False
    def isClosed(self): return True
    def isValid(self): return True


def result(n, status='complete', deviation=.02, shape=None):
    r = Result(status, Shape() if shape is None else shape, np.zeros(n, dtype=int))
    r.forward = r.reverse = stats([deviation])
    return r


class Automatic(unittest.TestCase):
    def setUp(self):
        self.p, self.f = torus(8, 4)
        self.n = len(self.f)

    def test_tolerance_is_scale_aware_bounded(self):
        t = auto.automatic_tolerance(self.p, self.f)
        self.assertGreater(t, 0.)
        self.assertAlmostEqual(auto.automatic_tolerance(self.p*.1,self.f),t*.1)
        self.assertLessEqual(auto.automatic_tolerance(self.p*100,self.f),.5)

    def test_complete_reduced_only(self):
        r = result(self.n)
        self.assertTrue(auto.complete_candidate(r,.1,self.n))
        self.assertFalse(auto.complete_candidate(r,.01,self.n))
        self.assertFalse(auto.complete_candidate(r,.1,6))
        r.labels[0] = -1
        self.assertFalse(auto.complete_candidate(r,.1,self.n))
        r.labels[0] = 0
        r.status = 'partial'
        self.assertFalse(auto.complete_candidate(r,.1,self.n))

    def test_first_valid_stops_and_tolerance_stays_fixed(self):
        calls = []
        def general(model, mode, checkpoint):
            calls.append((mode,model.settings.organic_tolerance))
            return result(self.n,deviation=.15 if mode=='section' else .04)
        with patch.object(auto,'analyze',return_value=object()), \
             patch.object(auto,'reconstruct',return_value=result(self.n,status='partial')), \
             patch('freeform_tools_brep_subd.reconstruct_subd',return_value=result(self.n,status='partial')), \
             patch.object(auto,'reconstruct_general',side_effect=general):
            model,r,report=auto.reconstruct_auto(self.p,self.f,.1)
        self.assertEqual(calls,[('section',.1),('adaptive',.1)])
        self.assertEqual(r.status,'complete')
        self.assertEqual(model.settings.tolerance,.1)
        self.assertIn('accepted',report[-1])

    def test_cancel_stops_fallback(self):
        def progress(stage):
            if stage == 'Periodic section atlas':
                raise auto.StopReconstruction('cancelled')
        with patch.object(auto,'analyze',return_value=object()), \
             patch.object(auto,'reconstruct',return_value=result(self.n,status='partial')), \
             patch.object(auto,'reconstruct_general') as general:
            model,r,report=auto.reconstruct_auto(self.p,self.f,.1,progress=progress)
        general.assert_not_called()
        self.assertIsNone(r.shape)
        self.assertIn('cancelled',report)

    def test_no_result_if_all_fail(self):
        with patch.object(auto,'analyze',return_value=object()), \
             patch.object(auto,'reconstruct',return_value=result(self.n,deviation=.2)), \
             patch('freeform_tools_brep_subd.reconstruct_subd',return_value=result(self.n,deviation=.2)), \
             patch.object(auto,'reconstruct_general',return_value=result(self.n,deviation=.2)):
            _,r,report=auto.reconstruct_auto(self.p,self.f,.1,fallback_seconds=0)
        self.assertEqual(r.status,'failed')
        self.assertIsNone(r.shape)
        self.assertEqual(len(report),6)

if __name__ == '__main__': unittest.main()
