import unittest
from unittest.mock import patch
import numpy as np
import freeform_tools_brep_auto as auto
from freeform_tools_brep_fallback import planar_partition,compare
from test_brep_auto_02911 import result
from test_brep_general_0299 import torus


def cube():
    p=np.array([[0,0,0],[1,0,0],[1,1,0],[0,1,0],[0,0,1],[1,0,1],[1,1,1],[0,1,1]],float)
    q=[[0,3,2,1],[4,5,6,7],[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7]]
    return p,np.array([[a,b,c] for x in q for a,b,c in ((x[0],x[1],x[2]),(x[0],x[2],x[3]))])

class Fallback(unittest.TestCase):
    def test_cube_partitions_exactly(self):
        p,f=cube(); r,rings=planar_partition(p,f)
        self.assertEqual(len(r),6); self.assertTrue(all(len(x.indices)==2 for x in r))
        self.assertTrue(all(len(x)==1 and len(x[0])==4 for x in rings.values()))
        np.testing.assert_array_equal(np.sort(np.concatenate([x.indices for x in r])),np.arange(len(f)))
    def test_no_merge_for_nonplanar_quad(self):
        p,f=cube(); p[6,2]+=.01; r,_=planar_partition(p,f)
        self.assertGreater(len(r),6)
    def test_original_faces(self):
        p,f=cube(); r,rings=planar_partition(p,f,merge=False)
        self.assertEqual(len(r),len(f));self.assertTrue(all(len(x[0])==3 for x in rings.values()))
    def test_holes_are_preserved(self):
        # A square annular tube with planar endcaps.
        outer=np.array([[-2,-2],[2,-2],[2,2],[-2,2]],float); inner=outer*.5
        p=np.vstack([np.c_[outer,np.zeros(4)],np.c_[outer,np.ones(4)],np.c_[inner,np.zeros(4)],np.c_[inner,np.ones(4)]])
        faces=[]
        for i in range(4):
            j=(i+1)%4
            for a,b,c,d in ((i,j,j+4,i+4),(i+8,i+12,j+12,j+8),(i,i+8,j+8,j),(i+4,j+4,j+12,i+12)):
                faces.extend(((a,b,c),(a,c,d)))
        r,rings=planar_partition(p,np.array(faces)); self.assertEqual(len(r),10)
        self.assertEqual(sum(len(x)==2 for x in rings.values()),2)
    def test_distance_bidirectional(self):
        p,f=cube(); a,b=compare(p,f,p,f,1e-5); self.assertLess(a.maximum,1e-6);self.assertLess(b.maximum,1e-6)
        with self.assertRaises(ValueError): compare(p,f,p+.1,f,.02)
    def test_same_count_only_exact_fallback(self):
        r=result(6);self.assertFalse(auto.complete_candidate(r,.1,6))
        r.general.update(strategy='faceted_exact',fallback_validated=True)
        self.assertTrue(auto.complete_candidate(r,.1,6));self.assertFalse(auto.complete_candidate(r,.01,6))
    def test_fallback_after_effort_not_cancellation(self):
        p,f=torus(8,4); r=result(len(f));r.general.update(strategy='hybrid_planar',fallback_validated=True)
        with patch.object(auto,'analyze',side_effect=auto.EffortLimit('deadline')),patch('freeform_tools_brep_fallback.reconstruct_fallback',return_value=r) as fb:
            _,out,_=auto.reconstruct_auto(p,f,.1); self.assertIs(out,r);fb.assert_called_once()
        with patch.object(auto,'analyze',side_effect=auto.StopReconstruction('cancelled')),patch('freeform_tools_brep_fallback.reconstruct_fallback') as fb:
            _,out,_=auto.reconstruct_auto(p,f,.1); self.assertIsNone(out.shape);fb.assert_not_called()
    def test_previous_success_does_not_invoke_fallback(self):
        p,f=torus(8,4); r=result(len(f))
        with patch.object(auto,'analyze',return_value=object()),patch.object(auto,'reconstruct',return_value=r),patch('freeform_tools_brep_fallback.reconstruct_fallback') as fb:
            _,out,_=auto.reconstruct_auto(p,f,.1); self.assertIs(out,r);fb.assert_not_called()

if __name__=='__main__':unittest.main()
