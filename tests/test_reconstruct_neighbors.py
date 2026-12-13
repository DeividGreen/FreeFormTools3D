import unittest
from unittest.mock import patch
import numpy as np
import test_reconstruct_irregular as fixtures
from test_reconstruct_organic import HAS
from freeform_tools_reconstruct_core import reconstruct
from freeform_tools_reconstruct_grid import GridRimError

class Adaptive(unittest.TestCase):
    def test_retry_only_margin(self):
        with patch('freeform_tools_reconstruct_core._reconstruct',side_effect=[GridRimError('rim'),('result',{'times':{}})]) as f:
            out,info=reconstruct(None,None,[],'organic',.02,3,.5,1e-6,True)
            self.assertEqual(out,'result');self.assertEqual(info['rim_attempts'],[1e-6,2e-6]);self.assertEqual(f.call_count,2)
            self.assertEqual(f.call_args.args[7],2e-6)
        with patch('freeform_tools_reconstruct_core._reconstruct',side_effect=ValueError('BOP')) as f:
            with self.assertRaisesRegex(ValueError,'BOP'):reconstruct(None,None,[],'organic',.02,3,.5,1e-6,True)
            self.assertEqual(f.call_count,1)
    def test_disabled_and_maximum(self):
        for rim,flag in ((1e-6,False),(2e-6,True)):
            with patch('freeform_tools_reconstruct_core._reconstruct',side_effect=GridRimError('rim')) as f:
                with self.assertRaises(GridRimError):reconstruct(None,None,[],'organic',.02,3,.5,rim,flag)
                self.assertEqual(f.call_count,1)

@unittest.skipUnless(HAS,'OCP unavailable')
class Neighbors(unittest.TestCase):
    def test_plane_strip(self):
        c,s,ids=fixtures.IrregularCAD().fixture();names=['Face%d'%(ids[k]+1) for k in ((0,0),(1,0))]
        out,info=reconstruct(c,s,names,'organic',.02,3,.5,1e-6,False,True)
        print('ADAPT PLANE',info,flush=True)
        self.assertIsNotNone(info['adaptation']);self.assertEqual(info['after'],len(c.faces(s))-1)
        self.assertLessEqual(len(info['adaptation']['details']),4);self.assertFalse(c.bop_error(out))
        self.assertTrue(set(names).isdisjoint(info['adaptation']['details']))
    def test_curved_strip(self):
        c,s,ids=fixtures.IrregularCAD().fixture(3,True);names=['Face%d'%(ids[k]+1) for k in ((0,0),(1,0))]
        out,info=reconstruct(c,s,names,'organic',.02,3,.5,1e-6,False,True)
        print('ADAPT CURVE',info,flush=True)
        self.assertIsNotNone(info['adaptation']);self.assertFalse(c.bop_error(out));self.assertLessEqual(info['error'],.02)
    def test_mild_creases_move_neighbor(self):
        from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
        c=fixtures.TrimCAD();s=BRepPrimAPI_MakeBox(10,10,10).Shape();fs=c.faces(s)
        top=next(f for f in fs if c.bounds(f)[2]>9.99)
        heights=[0.,.12,.18,0.];patches=[]
        for j in range(3):
            p=np.array([[[10*(j+i/3)/3,10*k/4,10+((1-i/3)*heights[j]+i/3*heights[j+1])*(1 if k==2 else 0)] for k in range(5)] for i in range(4)])
            patches.append(c.make_relief_patch(top,p,[0,1],[4,4],[0,1],[5,5],3,4,None))
        s=c.sew([f for f in fs if not c.same(f,top)]+patches)
        names=sorted(['Face%d'%(i+1) for i,f in enumerate(c.faces(s)) if c.bounds(f)[2]>9.99],key=lambda name:c.bounds(c.faces(s)[int(name[4:])-1])[0])
        self.assertEqual(len(names),3);self.assertFalse(c.bop_error(s))
        out,info=reconstruct(c,s,names[:2],'organic',.02,3,.5,1e-6,False,True)
        print('ADAPT MOVEMENT',info,flush=True)
        self.assertIsNotNone(info['adaptation']);self.assertIn(names[2],info['adaptation']['details']);self.assertGreater(info['adaptation']['details'][names[2]]['error'],1e-6)
        self.assertGreater(info['adaptation']['join'],1e-6);self.assertLessEqual(info['adaptation']['join'],.02);self.assertFalse(c.bop_error(out))
    def test_no_strip_fallback(self):
        c,s,ids=fixtures.IrregularCAD().fixture(2);names=['Face%d'%(ids[k]+1) for k in sorted(ids)]
        out,info=reconstruct(c,s,names,'organic',.02,3,.5,1e-6,False,True)
        self.assertIsNone(info['adaptation']);self.assertTrue(info['adaptation_note']);self.assertFalse(c.bop_error(out))
