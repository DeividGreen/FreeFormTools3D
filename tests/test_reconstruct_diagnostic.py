import json, tempfile, unittest
from pathlib import Path
from zipfile import ZipFile
from types import SimpleNamespace as NS
from test_reconstruct import CAD,HAS
from freeform_tools_reconstruct_core import reconstruct
from freeform_tools_reconstruct_diagnostic import export_case

class Export(unittest.TestCase):
    def test_exact_case_payload(self):
        surface=NS(UDegree=3,VDegree=5,getUKnots=lambda:[0.,1.])
        face=NS(Surface=surface,ParameterRange=(0.,1.,0.,1.),Area=4.,Edges=[0]*4,Wires=[0])
        source=NS(getElement=lambda name:face,Volume=10.,Faces=[face]*3,exportBrepToString=lambda:'BREP example')
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'case.zip';export_case(path,source,['Face3','Face1'],('fit',.006,5.),'error',['26','3'])
            with ZipFile(path) as z:
                self.assertEqual(z.read('solid.brep'),b'BREP example');d=json.loads(z.read('case.json'))
                self.assertEqual(d['selection'],['Face3','Face1']);self.assertEqual(d['faces'][0]['VDegree'],5);self.assertEqual(d['interior_tolerance_mm'],.006)
                self.assertEqual(d['diagnostic'],'error');self.assertEqual(d['rim_tolerance_mm'],4e-8)
            export_case(path,source,['Face3','Face1'],('organic',.02,3.,.5,1e-6),'error',['26','3'])
            with ZipFile(path) as z:
                d=json.loads(z.read('case.json'));self.assertEqual(d['mode'],'organic');self.assertEqual(d['rim_tolerance_mm'],1e-6);self.assertEqual(d['volume_limit_percent'],.5)
            export_case(path,source,['Face3','Face1'],('organic',.02,3.,.5,1e-6,True,True),'error',['26','3'])
            with ZipFile(path) as z:
                d=json.loads(z.read('case.json'));self.assertTrue(d['adaptive_rim']);self.assertTrue(d['adapt_neighbors'])


@unittest.skipUnless(HAS,'OCP unavailable')
class Retry(unittest.TestCase):
    def test_retry_after_first_volume_rejection(self):
        from test_reconstruct_crease import Kernel
        base,s,names=Kernel().fixture()
        class RejectFirst(CAD):
            def __init__(self):self.candidates=[]
            def sew(self,faces):
                result=super().sew(faces);self.candidates.append(result);return result
            def volume(self,shape):
                v=super().volume(shape)
                if self.candidates and shape.IsSame(self.candidates[0]):return v+100.
                return v
        c=RejectFirst();out,info=reconstruct(c,s,names,'fit',.006,5.)
        self.assertGreaterEqual(len(c.candidates),2);self.assertFalse(c.bop_error(out));self.assertEqual(info['after'],6)
        self.assertLessEqual(info['rim'],4e-8)
