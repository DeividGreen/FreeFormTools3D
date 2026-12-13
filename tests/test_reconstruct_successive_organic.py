"""Regression: segmented UV rectangles and successive organic reconstruction."""
import unittest
import numpy as np
from freeform_tools_reconstruct_grid import rectangular_boundary
from test_reconstruct_organic import OrganicCAD,HAS
from freeform_tools_reconstruct_core import reconstruct
from freeform_tools_uv_core import partition

class UVBoundary(unittest.TestCase):
    class CAD:
        def __init__(self,edges,wires=None):self.e=edges;self.ws=[edges] if wires is None else wires
        def wires(self,f):return self.ws
        def face_edges(self,f):return self.e
        def bounds_uv(self,f):return (0.,1.,0.,1.)
        def edge_uv(self,f,e,t):return np.array(e[0])+(np.array(e[1])-e[0])*t[:,None]
        def edge_samples(self,e,t):return np.c_[self.edge_uv(None,e,t),np.zeros(len(t))]
    def edges(self):
        return [((0,0),(0,.5)),((0,.5),(0,1)),((0,1),(.5,1)),((.5,1),(1,1)),((1,1),(1,.5)),((1,.5),(1,0)),((1,0),(.5,0)),((.5,0),(0,0))]
    def test_segmented_rectangle(self):
        self.assertTrue(rectangular_boundary(self.CAD(self.edges()),None))
    def test_gap(self):
        e=self.edges();e[0]=((0,0),(0,.4));self.assertFalse(rectangular_boundary(self.CAD(e),None))
    def test_overlap(self):
        e=self.edges();e[0]=((0,0),(0,.6));self.assertFalse(rectangular_boundary(self.CAD(e),None))
    def test_diagonal(self):
        e=self.edges();e[0]=((0,0),(.1,.5));self.assertFalse(rectangular_boundary(self.CAD(e),None))
    def test_hole(self):
        e=self.edges();self.assertFalse(rectangular_boundary(self.CAD(e,[e,[]]),None))
    def test_collapsed_3d_edge(self):
        c=self.CAD(self.edges());c.edge_samples=lambda e,t:np.zeros((len(t),3));self.assertFalse(rectangular_boundary(c,None))

@unittest.skipUnless(HAS,'OCP unavailable')
class Successive(unittest.TestCase):
    def test_area_false_negative_reconstruction(self):
        from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
        from unittest.mock import patch
        c=OrganicCAD();s,_=partition(c,BRepPrimAPI_MakeBox(10,10,10).Shape(),[0],3,3)
        ids=[i for i,f in enumerate(c.faces(s)) if max(abs(c.bounds(f)[j]) for j in (0,3))<1e-8]
        with patch.object(c,'rectangular',return_value=False):
            r,i=reconstruct(c,s,['Face%d'%(j+1) for j in ids],'organic',.02,3.,.5,1e-6)
        self.assertEqual(i['after'],6);self.assertFalse(c.bop_error(r));self.assertLessEqual(i['rim'],1e-6)
