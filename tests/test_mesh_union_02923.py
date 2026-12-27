import shutil,unittest,importlib.util
import numpy as np
from freeform_tools_mesh_inspect import inspect
from freeform_tools_mesh_union import split_shells,prepare,validate_union,openscad_union,face_components

P=np.array([[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]],float)
F=np.array([[0,2,1],[0,3,2],[4,5,6],[4,6,7],[0,1,5],[0,5,4],[1,2,6],[1,6,5],[2,3,7],[2,7,6],[3,0,4],[3,4,7]])

def pair(shift=(1,.3,.2),scale=.5,flip=False):
    return np.vstack((P,P*scale+shift)),np.vstack((F,(F[:,::-1] if flip else F)+8))

class ShellTests(unittest.TestCase):
    def test_components(self):
        p,f=pair();labels=face_components(f);self.assertEqual(len(np.unique(labels)),2)
        shells=split_shells(p,f);self.assertEqual(len(shells),2)
        self.assertAlmostEqual(sum(r.signed_volume for _,_,r in shells),9.)
    def test_cavity_not_filled(self):
        p,f=pair(shift=(0,0,0),flip=True)
        with self.assertRaisesRegex(ValueError,'cavity'):split_shells(p,f)
    def test_nonmanifold_deferred(self):
        p,f=pair();f=np.vstack((f,f[0]))
        with self.assertRaisesRegex(ValueError,'edge-manifold'):split_shells(p,f)
    @unittest.skipUnless(importlib.util.find_spec('vtkmodules'),'VTK optional')
    def test_separate_and_touching(self):
        for shift in [(4,0,0),(1.5,0,0)]:
            p,f=pair(shift=shift)
            with self.assertRaisesRegex(ValueError,'Separate or merely touching'):prepare(inspect(p,f),lambda x:None)
    @unittest.skipUnless(importlib.util.find_spec('vtkmodules'),'VTK optional')
    def test_nested_positive_deferred(self):
        p,f=pair(shift=(0,0,0));
        with self.assertRaisesRegex(ValueError,'Nested'):prepare(inspect(p,f),lambda x:None)
    @unittest.skipUnless(importlib.util.find_spec('vtkmodules'),'VTK optional')
    def test_missing_protrusion_rejected(self):
        p,f=pair();prep=prepare(inspect(p,f),lambda x:None)
        with self.assertRaisesRegex(ValueError,'lost source'):validate_union(prep,P,F)
    @unittest.skipUnless(importlib.util.find_spec('vtkmodules') and shutil.which('openscad'),'Optional OpenSCAD/VTK')
    def test_boolean_actual(self):
        for scale,angle in [(1.,0.),(.25,.37)]:
            p,f=pair();R=np.array([[np.cos(angle),-np.sin(angle),0],[np.sin(angle),np.cos(angle),0],[0,0,1]])
            p=p@R.T*scale+np.array([.7,-.2,1.1]);old=p.copy();prep=prepare(inspect(p,f),lambda x:None)
            q,g=openscad_union(prep[0]);q,g,c=validate_union(prep,q,g)
            self.assertTrue(c['global_exact_audit']['complete']);self.assertEqual(c['global_exact_audit']['status'],'clear');self.assertTrue(inspect(q,g).clean_topology)
            self.assertAlmostEqual(c['union_volume_mm3'],8.5*scale**3,delta=8.5*scale**3*1e-4)
            np.testing.assert_array_equal(p,old)

if __name__=='__main__':unittest.main()
