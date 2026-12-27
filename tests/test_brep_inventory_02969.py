import unittest
from types import SimpleNamespace
import numpy as np
from freeform_tools_brep_inventory import recognition_inventory, type_labels, native_inventory, KINDS
from freeform_tools_brep_auto import recognition_settings, automatic_tolerance
from freeform_tools_brep_regions import analyze
from freeform_tools_brep_diagnostic import Diagnostic
from test_brep_general_0299 import torus
import tempfile,zipfile,io,json

class InventoryTests(unittest.TestCase):
    def test_analysis_is_conservative_and_nonmutating(self):
        p,f=torus(24,12)
        cfg=recognition_settings(automatic_tolerance(p,f))
        model=analyze(p,f,cfg)
        old=model.labels.copy()
        inv=recognition_inventory(model)
        self.assertEqual(sum(r['triangles'] for r in inv['types'].values()),len(f))
        self.assertAlmostEqual(sum(r['area_percent'] for r in inv['types'].values()),100.)
        self.assertEqual(len(type_labels(model)),len(f))
        np.testing.assert_array_equal(old,model.labels)
        diag=Diagnostic()
        diag.source(p,f)
        diag.recognition(model,'preview')
        with tempfile.TemporaryDirectory() as d:
            path=d+'/test.zip';diag.save(path)
            with zipfile.ZipFile(path) as z:
                self.assertEqual(json.loads(z.read('diagnostic.json'))['recognition']['preview']['types'],inv['types'])
                with np.load(io.BytesIO(z.read('recognition_labels.npz'))) as arrays:
                    np.testing.assert_array_equal(arrays['preview'],old)

    def test_native_types_not_inferred_from_labels(self):
        def face(name,area,edges=()):
            return SimpleNamespace(Surface=type(name,(),{})(),Area=area,Edges=edges,Wires=[object()])
        edge=SimpleNamespace(Curve=type('Line',(),{})())
        solid=SimpleNamespace(Faces=[face('Plane',3,[edge]*3),face('Cylinder',6),face('BSplineSurface',1)])
        r=native_inventory(solid)
        self.assertEqual(r['types']['cylinder']['faces'],1)
        self.assertEqual(r['types']['cylinder']['area_percent'],60.)
        self.assertEqual(r['triangular_planar_faces'],1)
        self.assertEqual(r['total_faces'],3)

    def test_unknown_pending_and_torus_colors(self):
        m=SimpleNamespace(regions=[SimpleNamespace(surface=SimpleNamespace(kind='torus')),
                                    SimpleNamespace(surface=SimpleNamespace(kind='bspline'))],
                          labels=np.array([0,1,-1,50]))
        self.assertEqual(type_labels(m).tolist(),[KINDS.index(k) for k in ('torus','bspline','pending','pending')])

if __name__=='__main__':unittest.main()
