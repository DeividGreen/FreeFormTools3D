import unittest
import ast
from pathlib import Path
import numpy as np
from freeform_tools_bend_core import BendField,minimum_jacobian,transverse_axes,preview_refine
class BendTests(unittest.TestCase):
    def f(self,angle):return BendField([0,0,0],[0,0,1],100,angle,[1,0,0])
    def test_identity_and_small_angle(self):
        p=np.array([[4,5,6],[-1,8,100]])
        np.testing.assert_array_equal(self.f(0)(p),p)
        np.testing.assert_allclose(self.f(1e-10)(p),p,atol=1e-8)
    def test_endpoint_and_section(self):
        f=self.f(90);R=200/np.pi
        np.testing.assert_allclose(f([0,0,100]),[R,0,R])
        np.testing.assert_allclose(f([3,5,100])-f([0,0,100]),[0,5,-3],atol=1e-10)
    def test_signed_and_vectorized(self):
        p=np.array([[2,3,4],[-3,7,90]])
        np.testing.assert_allclose(self.f(-65)(p),self.f(65)(p*[-1,1,1])*[-1,1,1])
        np.testing.assert_allclose(self.f(65)(p),np.array([self.f(65)(q) for q in p]))
    def test_volume_jacobian(self):
        f=self.f(90)
        self.assertAlmostEqual(f.expected_volume(100,[5,0,25]),100*(1-f.k*5))
        self.assertGreater(minimum_jacobian(f,[-2,5]),0)
        self.assertLess(minimum_jacobian(f,[-2,80]),0)
    def test_differential(self):
        f=self.f(-62);p=np.array([5.,3.,64.]);h=1e-4
        J=np.column_stack([(f(p+h*e)-f(p-h*e))/(2*h) for e in np.eye(3)])
        self.assertAlmostEqual(np.linalg.det(J),1-f.k*p[0],places=7)
    def test_axes(self):
        for a in np.eye(3):
            u,v=transverse_axes(a)
            np.testing.assert_allclose(np.cross(u,v),a)
    def test_registration(self):
        root=Path(__file__).resolve().parents[1]
        tree=ast.parse((root/'freeform_tools_workbench.py').read_text())
        commands=next(ast.literal_eval(n.value) for n in ast.walk(tree) if isinstance(n,ast.Assign) and any(isinstance(x,ast.Name) and x.id=='commands' for x in n.targets))
        self.assertIn('FFT3D_Bend',commands)
        self.assertEqual(len(commands),len(set(commands)))
        self.assertTrue((root/'Resources/icons/bend.svg').is_file())
        self.assertFalse(any('J, O' in p.read_text() for p in root.glob('freeform_tools_*.py') if p.name!='freeform_tools_bend.py'))
    def test_preview_planar_triangle_refines(self):
        p=np.array([[0,0,0],[1,0,0],[0,0,100.]])
        q,f=preview_refine(p,[[0,1,2]],np.array([0,0,1]),100)
        self.assertGreater(len(f),1)
        self.assertLessEqual(np.max(np.ptp(q[f][:,:,2],axis=1)),100/32+1e-8)
if __name__=='__main__':unittest.main()
