"""Axis-to-axis revolution: synthetic and native regressions, no STL fixtures."""
import unittest
from unittest.mock import patch
import numpy as np
from freeform_tools_brep_revolution import (axis_frames,half_section,fit_profile,
    symmetry_error,reconstruct_revolution)
from freeform_tools_brep_general import analyze_general
from freeform_tools_brep_regions import Settings
from freeform_tools_brep_auto import complete_candidate,StopReconstruction


def lathe(profile,n=64):
    p=[];rings=[]
    for r,z in profile:
        if r==0:
            rings.append([len(p)]*n);p.append([0.,0.,z])
        else:
            rings.append(list(range(len(p),len(p)+n)))
            p.extend([[r*np.cos(t),r*np.sin(t),z] for t in 2*np.pi*np.arange(n)/n])
    f=[]
    for a,b in zip(rings[:-1],rings[1:]):
        for i in range(n):
            j=(i+1)%n
            for tri in ((a[i],a[j],b[j]),(a[i],b[j],b[i])):
                if len(set(tri))==3:f.append(tri)
    return np.array(p),np.array(f)


def blind_profile():
    # A broad base, rounded shoulder, straight wall, and a blind axial recess.
    arc=np.linspace(0,np.pi/2,18)
    return np.vstack(([[0,0],[6,0]], np.column_stack((6+2*np.sin(arc),2-2*np.cos(arc)))[1:],
                      [[8,9],[4,9],[4,4],[0,4]]))


class RevolutionMath(unittest.TestCase):
    def test_exact_poles_and_section(self):
        p,f=lathe([[0,0],[6,0],[6,7],[0,7]])
        frame,profile=half_section(p,f,np.zeros(3),np.eye(3),.31)
        self.assertEqual(profile[0,0],0.)
        self.assertEqual(profile[-1,0],0.)
        self.assertTrue(np.all(profile[1:-1,0]>0))
        fit=fit_profile(profile,.01)
        self.assertEqual(len(fit),3)
        self.assertTrue(all(len(s)==2 for s in fit))

    def test_tilted_blind_profile(self):
        p,f=lathe(blind_profile(),96)
        a=.72;b=.41
        rot=np.array([[np.cos(a),0,np.sin(a)],[0,1,0],[-np.sin(a),0,np.cos(a)]]) @ np.array([[1,0,0],[0,np.cos(b),-np.sin(b)],[0,np.sin(b),np.cos(b)]])
        p=p@rot.T+[17.,-11.,3.]
        c,frame=next(axis_frames(p,f))
        self.assertGreater(abs(frame[:,2]@rot[:,2]),.999999)
        fr,prof=half_section(p,f,c,frame)
        self.assertLess(symmetry_error(p,c,fr,prof,.1),.05)
        fit=fit_profile(prof,.015)
        self.assertLess(len(fit),20)
        self.assertTrue(any(len(s)==4 for s in fit))
        self.assertTrue(any(len(s)==2 for s in fit))

    def test_asymmetric_feature_screen(self):
        p,f=lathe([[0,0],[6,0],[6,7],[0,7]],96)
        # One protruding mesh vertex, deliberately outside tolerance.
        p[1,0]+=1.2
        fr,prof=half_section(p,f,np.zeros(3),np.eye(3),.37)
        self.assertGreater(symmetry_error(p,np.zeros(3),fr,prof,.1),.9)

    def test_through_hole_rejected_by_half_section(self):
        from test_brep_general_0299 import torus
        p,f=torus(48,24)
        with self.assertRaises(ValueError):half_section(p,f,np.zeros(3),np.eye(3),.37)

    def test_dispatch_only_euler_two(self):
        from freeform_tools_brep_auto import reconstruct_auto
        from freeform_tools_brep_cad import Result
        p,f=lathe([[0,0],[6,0],[6,7],[0,7]])
        failed=Result('failed',None,np.full(len(f),-1,dtype=int))
        with patch('freeform_tools_brep_auto.analyze',return_value=object()),patch('freeform_tools_brep_auto.reconstruct',return_value=failed),patch('freeform_tools_brep_revolution.reconstruct_revolution',side_effect=StopReconstruction('cancel')) as new:
            _,r,report=reconstruct_auto(p,f,.1)
            new.assert_called_once();self.assertIsNone(r.shape);self.assertIn('cancel',report)


class NativeRevolution(unittest.TestCase):
    def setUp(self):
        try:import FreeCAD,Part
        except ImportError:self.skipTest('FreeCAD native libraries not available')
    def test_complete_revolution(self):
        p,f=lathe(blind_profile(),64)
        # Keep source native precision so the native validator examines the
        # exact stored vertices, including both poles.
        a=.37; rot=np.array([[1.,0.,0.],[0.,np.cos(a),-np.sin(a)],[0.,np.sin(a),np.cos(a)]])
        p=np.asarray(p@rot.T+[4.,-7.,11.],dtype=np.float32).astype(float)
        model=analyze_general(p,f,Settings(tolerance=.12,organic_tolerance=.12))
        r=reconstruct_revolution(model)
        self.assertTrue(complete_candidate(r,.12,len(f)),r.general)
        self.assertEqual(r.general['strategy'],'revolution')
        self.assertLess(len(r.shape.Faces),20)
        self.assertIn('Plane',r.general['surface_types'])
        self.assertIn('SurfaceOfRevolution',r.general['surface_types'])
        self.assertFalse(r.shape.check(True))

    def test_cone_pole_and_disk(self):
        p,f=lathe([[0,0],[6,0],[0,9]],96)
        model=analyze_general(p.astype(np.float32).astype(float),f,Settings(tolerance=.1,organic_tolerance=.1))
        r=reconstruct_revolution(model)
        self.assertTrue(complete_candidate(r,.1,len(f)),r.general)
        self.assertEqual(len(r.shape.Faces),2)
        self.assertIn('Cone',r.general['surface_types'])

if __name__=='__main__':unittest.main()
