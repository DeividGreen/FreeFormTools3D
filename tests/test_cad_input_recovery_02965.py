"""Contract tests: no unclassified diagnostics or invalid candidates accepted."""
import unittest
from unittest.mock import patch, Mock
from freeform_tools_cad_input_recovery import prepare_source,seam_diagnostic

SELF=ValueError('BOP validation: BOP check found the following errors:\nError in Face: BOPAlgo SelfIntersect\nError in Edge: BOPAlgo GeomAbs_C0')

class RecoveryPolicy(unittest.TestCase):
    def test_diagnostics(self):
        self.assertTrue(seam_diagnostic(SELF))
        self.assertFalse(seam_diagnostic(ValueError('BOP validation: Error in Face: BOPAlgo SelfIntersect\nError in Face: BOPAlgo BadPositioning')))
        self.assertFalse(seam_diagnostic(ValueError('BOP validation: Error in Face: BOPAlgo GeomAbs_C0')))
    def test_healthy(self):
        cad=Mock();src=object()
        with patch('freeform_tools_cad_input_recovery.bop',return_value=['notice']):
            self.assertEqual(prepare_source(cad,src),(src,['notice']))
        cad.sew.assert_not_called()
    def test_no_seam(self):
        cad=Mock();src=Mock(Faces=[object()])
        with patch('freeform_tools_cad_input_recovery.bop',side_effect=SELF), patch('freeform_tools_cad_input_recovery.validate_basic'), patch('freeform_tools_cad_input_recovery.periodic_axes',return_value=()):
            with self.assertRaisesRegex(ValueError,'SelfIntersect'):prepare_source(cad,src)
        cad.sew.assert_not_called()
    def test_invalid_candidate(self):
        cad=Mock();src=Mock(Faces=[object()]);out=Mock(Faces=[object(),object()])
        cad.sew.return_value=out
        with patch('freeform_tools_cad_input_recovery.bop',side_effect=SELF), patch('freeform_tools_cad_input_recovery.validate_basic'), patch('freeform_tools_cad_input_recovery.periodic_axes',return_value=(0,)), patch('freeform_tools_cad_input_recovery.subdivided_faces',return_value=[object(),object()]):
            with self.assertRaisesRegex(ValueError,'SelfIntersect'):prepare_source(cad,src)
        cad.verify_split.assert_not_called()
    def test_coverage_failure(self):
        cad=Mock();src=Mock(Faces=[object()]);out=Mock(Faces=[object(),object()])
        cad.sew.return_value=out
        cad.verify_split.side_effect=ValueError('Falta cobertura')
        def check(s):
            if s is src:raise SELF
            return []
        with patch('freeform_tools_cad_input_recovery.bop',side_effect=check), patch('freeform_tools_cad_input_recovery.validate_basic'), patch('freeform_tools_cad_input_recovery.periodic_axes',return_value=(0,)), patch('freeform_tools_cad_input_recovery.subdivided_faces',return_value=[object(),object()]):
            with self.assertRaisesRegex(ValueError,'Falta cobertura'):prepare_source(cad,src)
        self.assertEqual(cad.verify_split.call_count,3)
if __name__=='__main__':unittest.main()
