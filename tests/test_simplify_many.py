import unittest
from unittest.mock import patch
import numpy as np
from test_simplify_surface import SimplifyCAD,HAS
from freeform_tools_simplify_core import simplify_many
from freeform_tools_reconstruct_core import selected
if HAS:
    from OCP.BRepAdaptor import BRepAdaptor_Surface
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
    from OCP.GeomAbs import GeomAbs_BSplineSurface

@unittest.skipUnless(HAS,'OCP unavailable')
class Batch(unittest.TestCase):
    def fixture(self):
        c=SimplifyCAD();s=BRepPrimAPI_MakeBox(10,10,10).Shape();fs=c.faces(s)
        for i in (0,1): # opposite faces; no shared edge
            f=fs[i];a,b,d,e=c.bounds_uv(f)
            p=np.array([[c.point(f,a+(b-a)*u,d+(e-d)*v) for v in np.linspace(0,1,4)] for u in np.linspace(0,1,4)])
            q=c.make_relief_patch(f,p,[a,b],[4,4],[d,e],[4,4],3,3,None)
            surf=BRepAdaptor_Surface(q).BSpline().Copy()
            for x in np.linspace(a,b,10)[1:-1]:surf.InsertUKnot(float(x),1,1e-12)
            for x in np.linspace(d,e,10)[1:-1]:surf.InsertVKnot(float(x),1,1e-12)
            g=BRepBuilderAPI_MakeFace(surf,1e-7).Face();g.Orientation(f.Orientation());fs[i]=g
        s=c.sew_organic(fs,1e-6)
        names=['Face%d'%(i+1) for i,h in enumerate(c.faces(s)) if BRepAdaptor_Surface(h).GetType()==GeomAbs_BSplineSurface]
        other=next('Face%d'%(i+1) for i,h in enumerate(c.faces(s)) if BRepAdaptor_Surface(h).GetType()!=GeomAbs_BSplineSurface)
        return c,s,names,other
    def test_batch_and_validation_counts(self):
        c,s,names,_=self.fixture()
        with patch.object(c,'bop_error',wraps=c.bop_error) as bop,patch.object(c,'sew_organic',wraps=c.sew_organic) as sew:
            out,i=simplify_many(c,s,names)
            self.assertEqual(bop.call_count,2);self.assertEqual(sew.call_count,1)
        self.assertEqual((i['changed'],i['before_total'],i['after_total'],i['faces']),(2,288,32,6));self.assertFalse(c.bop_error(out));print('BATCH',i,flush=True)
    def test_skip_unsupported(self):
        c,s,names,other=self.fixture();out,i=simplify_many(c,s,names+[other]);self.assertEqual(i['changed'],2);self.assertIn(other,i['skipped']);self.assertEqual(i['faces'],6);self.assertFalse(c.bop_error(out))
    def test_reject_combined(self):
        c,s,names,_=self.fixture()
        with patch.object(c,'bop_error',side_effect=['','invalid']):
            with self.assertRaisesRegex(ValueError,'no supera BOP'):simplify_many(c,s,names)
        self.assertFalse(c.bop_error(s))
    def test_disconnected_only_for_selection_panel(self):
        c,s,names,_=self.fixture()
        self.assertEqual(len(selected(c,s,names,allow_single=True,allow_disconnected=True)[1]),2)
        with self.assertRaisesRegex(ValueError,'conectada'):selected(c,s,names)
    def test_invalid_selection(self):
        c,s,names,_=self.fixture()
        for invalid in [[],[names[0],names[0]],['Edge1',names[0]],['Face999',names[0]]]:
            with self.assertRaises(ValueError):simplify_many(c,s,invalid)
