"""UV fitting and third scaffold backend, independent of FreeCAD."""
import unittest
from unittest.mock import patch
import numpy as np
from freeform_tools_brep_regions import analyze,Settings,_topology
from freeform_tools_brep_uv import parameterize,fit_disk
from freeform_tools_brep_freeform import _basis
from freeform_tools_brep_scaffold import scaffolds,vtk_backend
from freeform_tools_brep_general import _geometry
from native_brep_0294 import sheet
from test_brep_general_0299 import torus


class UV(unittest.TestCase):
    def setUp(self):
        try: import scipy
        except ImportError: self.skipTest('Optional SciPy absent')
    def test_square_with_nonuniform_interior(self):
        p=np.array([[0,0,0],[1,0,0],[1,1,0],[0,1,0],[.4,.6,.35]])
        f=np.array([[0,1,4],[1,2,4],[2,3,4],[3,0,4]])
        uv,method=parameterize(p,f,[0,1,2,3],p[:4,:2])
        np.testing.assert_array_equal(uv[:4],p[:4,:2]); self.assertTrue(np.all(uv[4]>0));self.assertTrue(np.all(uv[4]<1))
        with self.assertRaises(ValueError): parameterize(p,f,[0,2,1,3],p[:4,:2])
        with self.assertRaises(ValueError): parameterize(p,f[:,::-1],[0,1,2,3],p[:4,:2])
    def test_variable_poles_and_boundary(self):
        p,f=sheet(22)
        m=analyze(p,f,Settings(cylinders=False,cones=False,spheres=False,organic_tolerance=.08))
        d,i,j,outer,*_=_topology(p,f)
        q=p[f]; n=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]); a=np.linalg.norm(n,axis=1)*.5; n/=2*a[:,None]
        edges=[(*d[e],-2,e//3) for e in outer]
        s=fit_disk(m,np.arange(len(f)),edges,a,n)
        self.assertIn(s.method,('constrained LSCM','positive-weight harmonic'))
        self.assertGreater(len(s.net),4); self.assertLessEqual(s.peak,.08)
        for edge in (s.net[0],s.net[-1],s.net[:,0],s.net[:,-1]):
            np.testing.assert_allclose(edge[:,2],0,atol=1e-12)
        np.testing.assert_array_equal(p,m.points)
    def test_optional_uv_fallback(self):
        p,f=sheet(22)
        with patch('freeform_tools_brep_freeform._fit',side_effect=ValueError('forced projection failure')):
            old=analyze(p,f,Settings(freeform=True,organic_tolerance=.08))
            new=analyze(p,f,Settings(freeform=True,organic_tolerance=.08,uv_freeform=True))
        self.assertTrue(len(old.pending)); self.assertFalse(len(new.pending)); self.assertEqual(len(new.regions),1)
        self.assertIn(new.regions[0].surface.method,('constrained LSCM','positive-weight harmonic'))
    def test_missing_dependency_preserves_partial(self):
        p,f=sheet(12)
        with patch('freeform_tools_brep_freeform._fit',side_effect=ValueError('forced')), patch('freeform_tools_brep_uv.fit_disk',side_effect=ImportError('no scipy')):
            m=analyze(p,f,Settings(freeform=True,uv_freeform=True))
        self.assertTrue(len(m.pending)); self.assertTrue(any('no scipy' in r for _,r in m.freeform_issues))


class Quadric(unittest.TestCase):
    def test_third_backend_and_exact_audit(self):
        p,f=torus(24,12); q,g=torus(8,4)
        def factory(quadric=False): return lambda p,f,n:(q,g) if quadric else (p,f)
        ev=[]
        with patch('freeform_tools_brep_scaffold.vtk_backend',side_effect=factory):
            out=list(scaffolds(p,f,[64],lambda n:(p,f),_geometry,128,lambda s:None,lambda s:None,lambda k,**kw:ev.append((k,kw))))
        self.assertEqual(len(out),1);self.assertEqual(out[0][3],'quadric')
        self.assertEqual([x[1]['status'] for x in ev if x[0]=='scaffold_exact_audit'],['clear','clear'])
    def test_quadric_inconclusive_rejected(self):
        p,f=torus(24,12); q,g=torus(8,4)
        def factory(quadric=False): return lambda p,f,n:(q,g) if quadric else (p,f)
        with patch('freeform_tools_brep_scaffold.vtk_backend',side_effect=factory), patch('freeform_tools_mesh_exact.audit_facets',return_value={'status':'inconclusive','pairs':0}):
            out=list(scaffolds(p,f,[64],lambda n:(p,f),_geometry,128,lambda s:None,lambda s:None))
        self.assertFalse(out)
    def test_real_vtk(self):
        try: dec=vtk_backend(quadric=True)
        except ImportError:self.skipTest('optional VTK absent')
        p,f=torus(32,16);q,g=dec(p,f,256)
        self.assertLessEqual(len(g),256);self.assertEqual(_geometry(q,g)[-1],_geometry(p,f)[-1])

if __name__=='__main__':unittest.main()
