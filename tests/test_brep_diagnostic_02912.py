import io
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import numpy as np
import freeform_tools_brep_auto as auto
from freeform_tools_brep_diagnostic import Diagnostic
from test_brep_auto_02911 import result
from test_brep_general_0299 import torus


class DiagnosticTests(unittest.TestCase):
    def setUp(self):
        self.p, self.f = torus(8, 4)
        self.diag = Diagnostic(('0','26'), .1)
        self.diag.source(self.p,self.f)

    def test_roundtrip(self):
        self.diag.stage('Fitting patch 1 / 20')
        self.diag.stage('Fitting patch 2 / 20')
        self.diag.finish('failed')
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'diagnostic.zip'; self.diag.save(path)
            with zipfile.ZipFile(path) as z:
                self.assertIsNone(z.testzip())
                j=json.loads(z.read('diagnostic.json'))
                self.assertEqual(j['stages'][0]['checkpoints'],2)
                self.assertEqual(j['outcome'],'failed')
                with np.load(io.BytesIO(z.read('source_mesh.npz')),allow_pickle=False) as m:
                    np.testing.assert_array_equal(m['points'],self.p)
                    np.testing.assert_array_equal(m['faces'],self.f)

    def test_rejected_then_interrupted_keeps_attempts(self):
        def general(model, mode, checkpoint, diagnostic):
            diagnostic.event('attempt_rejected', reason='fold')
            checkpoint('Fitting local patches')
            raise AssertionError('not reached')
        def progress(stage):
            if stage=='Fitting local patches':
                raise auto.StopReconstruction('cancelled')
        with patch.object(auto,'analyze',return_value=SimpleNamespace(regions=[],freeform_issues=[])), \
             patch.object(auto,'reconstruct',return_value=result(len(self.f),status='partial')), \
             patch.object(auto,'reconstruct_general',side_effect=general):
            _,r,report=auto.reconstruct_auto(self.p,self.f,.1,progress=progress,diagnostic=self.diag)
        self.diag.finish('cancelled', report)
        self.assertEqual(r.status,'failed')
        self.assertEqual([x['status'] for x in self.diag.data['engines']],['rejected','interrupted'])
        self.assertEqual(self.diag.data['events'][0]['reason'],'fold')
        self.assertEqual(self.diag.data['tolerance_mm'],.1)

    def test_success_same_acceptance(self):
        with patch.object(auto,'analyze',return_value=SimpleNamespace(regions=[],freeform_issues=[])), \
             patch.object(auto,'reconstruct',return_value=result(len(self.f))):
            _,r,report=auto.reconstruct_auto(self.p,self.f,.1,diagnostic=self.diag)
        self.assertEqual(r.status,'complete')
        self.assertEqual(self.diag.data['engines'][0]['status'],'accepted')
        self.assertEqual(self.diag.data['engines'][0]['forward']['maximum'],.02)

if __name__=='__main__': unittest.main()
