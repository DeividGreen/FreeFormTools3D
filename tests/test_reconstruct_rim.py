"""Regression: boundary correspondence is geometric, not parameter speed."""
import unittest
import numpy as np
from test_reconstruct import CAD,HAS
from freeform_tools_reconstruct_core import _geometric_rim, _closest_parameter, reconstruct

class Math(unittest.TestCase):
    def test_fold_rejected(self):
        from freeform_tools_reconstruct_core import _projected_target
        def at(u,v):return np.array([u+.3*np.sin(2*np.pi*u),v,0.])
        at.maps=();at.crest=0.
        with self.assertRaisesRegex(ValueError,'no monótono'):_projected_target(at,.5)
    def test_same_segment_different_speed(self):
        curve=lambda t:np.array([t+.2*t*(1-t),0.,0.])
        t,d=_closest_parameter(curve,np.array([.37,0.,0.]),.37,[0.,1.])
        self.assertLess(d,4e-8);self.assertGreater(abs(t-.37),.01)
    def test_real_displacement_rejected(self):
        class Fake:
            def bounds_uv(self,f):return 0,1,0,1
            def point(self,f,u,v):return (u,v,1e-5*np.sin(np.pi*u))
        at=lambda u,v:np.array([u,v,0.])
        d,m=_geometric_rim(Fake(),None,at,.5,[0,.5,1],[0,1]);self.assertGreater(d,4e-8);self.assertIsNone(m)
    def test_bidirectional_reparametrized_rectangle(self):
        class Fake:
            def bounds_uv(self,f):return 0,1,0,1
            def point(self,f,u,v):return (u+.2*u*(1-u),v,0.)
        d,m=_geometric_rim(Fake(),None,lambda u,v:np.array([u,v,0.]),.5,[0,.5,1],[0,1]);self.assertLess(d,4e-8);self.assertIsNotNone(m)

@unittest.skipUnless(HAS,'OCP unavailable')
class Kernel(unittest.TestCase):
    def test_smooth_geometry_different_parameter_speeds(self):
        from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
        from freeform_tools_smooth_local_core import degree_basis
        c=CAD();s=BRepPrimAPI_MakeBox(10,10,10).Shape();fs=c.faces(s);top=next(f for f in fs if c.bounds(f)[2]>9.99)
        # Same smooth geometric top on both sides; each has a different
        # nonlinear U parameter. All four outer edges are straight.
        u=np.linspace(0,1,5);v=np.linspace(0,1,5);inv=np.linalg.inv(degree_basis([0,1],[5,5],u,4));patches=[]
        for j in range(2):
            q=[]
            for a in u:
                row=[]
                for b in v:
                    x=5*(j+a)+(.1+.2*b if j==0 else -.05+.1*b)*a*(1-a)
                    row.append([x,10*b,10+.001*x*(10-x)*b*(1-b)])
                q.append(row)
            p=np.einsum('ia,abc,jb->ijc',inv,np.array(q),inv)
            patches.append(c.make_relief_patch(top,p,[0,1],[5,5],[0,1],[5,5],4,4,None))
        s=c.sew([f for f in fs if not c.same(f,top)]+patches);self.assertFalse(c.bop_error(s))
        names=['Face%d'%(i+1) for i,f in enumerate(c.faces(s)) if c.bounds(f)[2]>9.99]
        out,info=reconstruct(c,s,names,'fit',.006);print('rim regression',info)
        self.assertLessEqual(info['rim'],4e-8);self.assertFalse(c.bop_error(out));self.assertEqual(info['after'],6)
        self.assertIn('reparametrización geométrica longitudinal',info['method'])
