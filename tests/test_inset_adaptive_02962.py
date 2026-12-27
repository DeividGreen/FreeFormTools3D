import unittest,math
import numpy as np
from freeform_tools_inset_distance import MetricField,inside_polygon,contour_paths

def plane(u,v):return (20*u,10*v,0.)
def cylinder(u,v):return (12*math.cos(u*math.pi/2),12*math.sin(u*math.pi/2),30*v)

class AdaptiveField(unittest.TestCase):
    def test_plane_and_heap(self):
        a=MetricField(plane,resolution=45,accelerate=False)
        b=MetricField(plane,resolution=45)
        np.testing.assert_allclose(a.values,b.values,atol=1e-10)
        self.assertAlmostEqual(a.maximum,5,delta=.1)
        p=a.contours(1)[0];true=np.minimum.reduce((20*p[:,0],20*(1-p[:,0]),10*p[:,1],10*(1-p[:,1])))
        self.assertLess(float(np.max(abs(true-1))),.25)
    def test_cylinder(self):
        field=MetricField(cylinder,resolution=97)
        p=field.contours(2)[0]
        true=np.minimum.reduce((6*math.pi*p[:,0],6*math.pi*(1-p[:,0]),30*p[:,1],30*(1-p[:,1])))
        self.assertLess(float(np.max(abs(true-2))),.25)
    def test_trimmed_and_hole(self):
        outer=np.array([[.05,.05],[.95,.05],[.95,.95],[.05,.95]])
        hole=np.array([[.4,.35],[.6,.35],[.6,.65],[.4,.65]])
        field=MetricField(plane,[outer,hole],resolution=65)
        paths=field.contours(.5);self.assertEqual(len(paths),2)
        for p in paths:
            self.assertTrue(np.all(inside_polygon(p[:,0],p[:,1],outer)))
            self.assertFalse(np.any(inside_polygon(p[:,0],p[:,1],hole)))
    def test_impossible_margin(self):
        field=MetricField(plane,resolution=45)
        for value in (0,-1,6,float('nan')):
            with self.assertRaises(ValueError):field.contours(value)
