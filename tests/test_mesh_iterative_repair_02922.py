import unittest
import numpy as np
from freeform_tools_mesh_inspect import inspect
from freeform_tools_mesh_global_audit import audit_global,_bvh_pairs
from freeform_tools_mesh_iterative_repair import iterative_planar
from freeform_tools_mesh_exact import audit_facets
from freeform_tools_mesh_planar_repair import planar_candidates


def double_defect(scale=1.,rotate=False):
    p=np.array([[0,0,0],[1,0,0],[1,1,0],[0,1,0],[0,0,1],[1,0,1],[1,1,1],[0,1,1],[1.0001,.5,1.],[-.0001,.5,0.]])*scale
    f=np.array([[0,9,1],[1,9,2],[2,9,3],[3,9,0],[0,1,5],[0,5,4],[1,2,6],[1,6,5],[2,3,7],[2,7,6],[3,0,4],[3,4,7],[4,5,8],[5,6,8],[6,7,8],[7,4,8]])
    if rotate:
        a=.37;b=.81
        R=np.array([[np.cos(a),-np.sin(a),0],[np.sin(a),np.cos(a),0],[0,0,1]])@np.array([[np.cos(b),0,np.sin(b)],[0,1,0],[-np.sin(b),0,np.cos(b)]])
        p=p@R.T+np.array([.7,-.3,1.9])*scale
    return p,f


class GlobalAuditTests(unittest.TestCase):
    def test_bvh_all_pairs_once(self):
        rng=np.random.default_rng(42);lo=rng.normal(size=(145,3));hi=lo+rng.random((145,3));hi[::5,2]=lo[::5,2]
        # Force closed box contact, including zero-thickness boxes.
        lo[1]=hi[0];hi[1]=lo[1]
        pairs=[(int(a),int(b)) for aa,bb in _bvh_pairs(lo,hi,leaf=9) for a,b in zip(aa,bb)]
        expected={(i,j) for i in range(len(lo)) for j in range(i+1,len(lo)) if np.all(lo[i]<=hi[j]) and np.all(lo[j]<=hi[i])}
        self.assertEqual(len(pairs),len(set(pairs)));self.assertEqual(set(pairs),expected)
    def test_global_same_as_local(self):
        p,f=double_defect();expected=audit_facets(p,f,np.arange(len(f)),max_hits=100)
        for use in (False,True):
            a=audit_global(p,f,max_hits=100,use_shapely=use)
            self.assertTrue(a['complete']);self.assertEqual(a['pairs'],expected['pairs']);self.assertEqual(set(a['intersections']),set(expected['intersections']))
    def test_budget_not_clear(self):
        p,f=double_defect();a=audit_global(p,f,max_pairs=1,use_shapely=False)
        self.assertFalse(a['complete']);self.assertNotEqual(a['status'],'clear')
    def test_two_repairs_and_preserve_original(self):
        for scale,rotate in ((1.,False),(10.,True),(.125,False)):
            with self.subTest(scale=scale,rotate=rotate):
                p,f=double_defect(scale,rotate);oldp=p.copy();oldf=f.copy();r=inspect(p,f)
                self.assertTrue(r.clean_topology)
                a=audit_global(p,f,max_hits=100,use_shapely=False);r.defects['intersections']=('face',np.unique(a['intersections']))
                logs=[];out=next(iterative_planar(r,logs.append,use_shapely=False),None)
                self.assertIsNotNone(out,logs);tag,q,g,changes=out
                self.assertEqual(changes['iterative_steps'],2);self.assertEqual(len(g),12)
                self.assertTrue(changes['global_exact_audit']['complete']);self.assertEqual(changes['global_exact_audit']['status'],'clear')
                self.assertTrue(inspect(q,g).clean_topology);np.testing.assert_array_equal(p,oldp);np.testing.assert_array_equal(f,oldf)
    def test_no_partial_output(self):
        p,f=double_defect();r=inspect(p,f);a=audit_global(p,f);r.defects['intersections']=('face',np.unique(a['intersections']))
        self.assertEqual(list(iterative_planar(r,lambda _:None,use_shapely=False,max_steps=1)),[])

if __name__=='__main__':unittest.main()
