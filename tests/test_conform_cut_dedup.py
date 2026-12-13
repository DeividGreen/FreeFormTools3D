import unittest
import numpy as np
from freeform_tools_conform import _coalesce_cuts

class CutDedup(unittest.TestCase):
    def test_close_cuts(self):
        class CAD:
            def point(self,f,u,v):return (u*5,v*8,0.)
        x=_coalesce_cuts(CAD(),None,[0.,.175,.35044884753,.35044885844,.675,1.],1,(0.,1.,0.,1.))
        self.assertEqual(len(x),5)
        self.assertEqual(x[0],0.);self.assertEqual(x[-1],1.)
    def test_parametric_proximity_is_not_enough(self):
        class CAD:
            def point(self,f,u,v):return (u,v*100,0.)
        x=[0.,.5,.50000002,1.]
        self.assertEqual(_coalesce_cuts(CAD(),None,x,1,(0.,1.,0.,1.)),x)
    def test_check_whole_patch(self):
        class CAD:
            def point(self,f,u,v):return (u,v*(1+100*u*(1-u)),0.)
        x=[0.,.5,.50000002,1.]
        self.assertEqual(_coalesce_cuts(CAD(),None,x,1,(0.,1.,0.,1.)),x)
    def test_no_chained_merge(self):
        class CAD:
            def point(self,f,u,v):return (u,v,0.)
        x=[0.,.5,.50000007,.50000014,1.]
        self.assertEqual(_coalesce_cuts(CAD(),None,x,1,(0.,1.,0.,1.)),[0.,.5,.50000014,1.])
    def test_keep_bounds(self):
        class CAD:
            def point(self,f,u,v):return (u,v,0.)
        self.assertEqual(_coalesce_cuts(CAD(),None,[0.,.00000005,.4,.99999995,1.],0,(0.,1.,0.,1.)),[0.,.4,1.])
