import unittest
import numpy as np
from freeform_tools_mesh_inspect import inspect,repair_proposal,near_groups
from freeform_tools_mesh_repair import face_delta,fill_small_planar_holes,validate_native_delta,candidates
from freeform_tools_mesh_exact import audit_facets
from freeform_tools_mesh_ffd import _split_edges,edge_data
P=np.array([[0,0,0],[1,0,0],[0,1,0],[0,0,1]],float)
F=np.array([[0,2,1],[0,1,3],[0,3,2],[1,2,3]],int)

class RepairTests(unittest.TestCase):
    def test_group_weld(self):
        for scale in (.01,1.,100.):
            p=np.vstack((P, [1e-14,0,0], [0,1e-14,0]))*scale;f=F.copy();f[0,0]=4;f[1,0]=5
            q,g,c=repair_proposal(p,f);self.assertEqual(c['near_groups_welded'],1);self.assertEqual(c['near_pairs_welded'],2);self.assertTrue(inspect(q,g).clean_topology)
            self.assertEqual(len(q),4);self.assertEqual(len(g),4);self.assertEqual(audit_facets(q,g,range(4))['status'],'clear')
    def test_chain_not_welded(self):
        p=np.array([[0,0,0],[.75,0,0],[1.5,0,0]],float)
        self.assertEqual(near_groups(p,np.arange(3),1.),[])
    def test_small_hole(self):
        p,f=P.copy(),F.copy()
        for _ in range(4):
            _,e,inv,_=edge_data(f);p,f=_split_edges(p,f,e,inv,np.ones(len(e),bool),300000)
        g=np.delete(f,10,axis=0)
        q,h,c=repair_proposal(p,g,fill_holes=True)
        self.assertEqual(c['hole_faces_added'],1);self.assertTrue(inspect(q,h).clean_topology)
        self.assertEqual(len(h),len(f));self.assertEqual(len(face_delta(p,f,q,h)[0]),0)
    def test_large_hole_not_filled(self):
        with self.assertRaises(ValueError):repair_proposal(P,F[:-1],fill_holes=True)
    def test_face_delta_reindexed(self):
        removed,added=face_delta(P,F,P[::-1],3-F[:,::-1]);self.assertEqual(len(removed),0);self.assertEqual(len(added),0)
        removed,added=face_delta(P,F,P,F[:-1]);self.assertEqual(removed.tolist(),[3]);self.assertEqual(len(added),0)
    def test_native_unrelated_change_rejected(self):
        r=inspect(P,F);q=P.copy();q[0]+=.01
        with self.assertRaisesRegex(ValueError,'outside defect'):validate_native_delta(r,q,F)
    def test_native_no_change_rejected(self):
        r=inspect(P,F)
        with self.assertRaisesRegex(ValueError,'no geometric change'):validate_native_delta(r,P,F)
    def test_native_local_candidate(self):
        # Artificial tiny planar defect, with all healthy source faces retained.
        outer=P[F[0]];center=outer.mean(0);inner=center+(outer-center)*1e-4
        p=np.vstack((P,inner));a,b,c=F[0];x,y,z=4,5,6
        f=np.vstack((F[1:],[[a,b,y],[a,y,x],[b,c,z],[b,z,y],[c,a,x],[c,x,z]]))
        g=np.vstack((f,[[x,y,z]]));r=inspect(p,f)
        self.assertTrue(inspect(p,g).clean_topology)
        result=validate_native_delta(r,p,g)
        self.assertEqual(result['native_added_faces'],1);self.assertEqual(result['native_removed_faces'],0)
        # A fake native object tests the adapter call contract and isolation,
        # not FreeCAD's implementation of hole filling.
        class Mesh:
            def __init__(self,faces):self.faces=faces.copy()
            def copy(self):return Mesh(self.faces)
            def fillupHoles(self,n,level):self.faces=g.copy()
            def harmonizeNormals(self):pass
        m=Mesh(f);results=list(candidates(r,m,lambda m:(p,m.faces),lambda _:None))
        self.assertTrue(any(tag=='FreeCAD fillupHoles' for tag,*_ in results));self.assertTrue(np.array_equal(m.faces,f))
    def test_candidates_no_mutation(self):
        p=np.vstack((P,[1e-14,0,0]));f=F.copy();f[0,0]=4;r=inspect(p,f)
        class Mesh:
            def copy(self):raise AssertionError('Native not required for first candidate')
        gen=candidates(r,Mesh(),lambda _:None,lambda _:None);tag,q,g,changes=next(gen);gen.close()
        self.assertEqual(tag,'numerical cleanup');self.assertEqual(f[0,0],4);self.assertTrue(inspect(q,g).clean_topology)

if __name__=='__main__':unittest.main()
