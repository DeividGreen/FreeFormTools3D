"""Anisotropic internal refinement without splitting BRep faces."""
import unittest
import numpy as np
from freeform_tools_general_edit_core import Model,fit_surface_rect,interp
from test_general_edit import Adapter,HAS

class Math(unittest.TestCase):
    def test_rectangular_fit(self):
        u=np.linspace(0,1,65);v=np.linspace(0,1,17)
        q=np.stack(np.broadcast_arrays(u[:,None],v[None,:],u[:,None]**3+v[None,:]**2),axis=-1)
        p,e,eu,ev=fit_surface_rect(q,33,9)
        self.assertEqual(p.shape,(33,9,3));self.assertLess(e,1e-12)
    def test_directional_error(self):
        u=np.linspace(0,1,33);v=np.linspace(0,1,33)
        q=np.stack(np.broadcast_arrays(u[:,None],v[None,:],.4*np.sin(10*np.pi*u[:,None])+0*v[None,:]),axis=-1)
        _,e,eu,ev=fit_surface_rect(q,17,17)
        self.assertGreater(e,.005);self.assertGreater(eu,.005);self.assertLess(ev,1e-12)

@unittest.skipUnless(HAS,'OCP unavailable')
class Kernel(unittest.TestCase):
    def test_adaptive_cylinder(self):
        from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder
        from test_uv_general import partition
        c=Adapter();s=BRepPrimAPI_MakeCylinder(5,20).Shape()
        s=partition(c,s,[i for i,f in enumerate(c.faces(s)) if not c.planar(f)],4,2)[0];m=Model(c,s)
        def field(q):
            q=np.array(q,copy=True);q[...,0]+=.3*np.sin(q[...,2]*2*np.pi/2.5);return q
        ep,fp,ns,dims,levels,err,count=m._adaptive_fit(field)
        print('adaptive cylinder:',min(ns),max(ns),'dims',dims,'error',err,'points',count,flush=True)
        self.assertGreater(max(ns),17);self.assertLess(min(ns),max(ns));self.assertLessEqual(err,m.tol)
        self.assertLess(count,len(m.faces)*(2*max(ns)-1)**2)
        groups,dirs=m._resolution_groups()
        for spec,dim in zip(m.specs,dims):
            if spec[0]!='quad':continue
            self.assertEqual([ns[j] for j,_,_ in spec[2]],list(dim)*2)
        r=m._assemble(field(m.points),ep,fp,ns,dims)
        self.assertEqual(len(c.faces(r)),len(m.faces));self.assertFalse(c.bop_error(r))
