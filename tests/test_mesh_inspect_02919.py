import unittest
import numpy as np
from freeform_tools_mesh_inspect import inspect, repair_proposal, near_pairs
from freeform_tools_mesh_exact import audit_facets
from freeform_tools_mesh_ffd import validate

P=np.array([[0,0,0],[1,0,0],[0,1,0],[0,0,1]],float)
F=np.array([[0,2,1],[0,1,3],[0,3,2],[1,2,3]],int)

class InspectionTests(unittest.TestCase):
    def test_closed(self):
        r=inspect(P,F);self.assertTrue(r.clean_topology);self.assertEqual(r.euler,2);self.assertEqual(r.components,1)
        self.assertAlmostEqual(r.signed_volume,1/6);self.assertEqual(r.intersection_status,'not_checked')
    def test_missing_face(self):
        r=inspect(P,F[:-1]);self.assertEqual(r.counts['open_edges'],3);self.assertEqual(r.boundary_groups,1)
        with self.assertRaises(ValueError):repair_proposal(P,F[:-1])
    def test_near_seam(self):
        for scale in [.01,1.,100.]:
            p=np.vstack((P*scale,(P[0]+np.array([1e-13,0,0]))*scale));f=F.copy();f[0,0]=4
            r=inspect(p,f);self.assertEqual(r.counts['near_boundary_pairs'],1);self.assertEqual(r.counts['open_edges'],4)
            q,g,changes=repair_proposal(p,f);self.assertEqual(changes['near_pairs_welded'],1);self.assertEqual(len(q),4);self.assertEqual(len(g),4)
            self.assertTrue(inspect(q,g).clean_topology);self.assertEqual(audit_facets(q,g,range(len(g)))['status'],'clear')
            self.assertEqual(f[0,0],4)
    def test_real_gap_not_welded(self):
        p=np.vstack((P,[1e-5,0,0]));f=F.copy();f[0,0]=4
        self.assertEqual(inspect(p,f).counts['near_boundary_pairs'],0)
        with self.assertRaises(ValueError):repair_proposal(p,f)
    def test_duplicate_vertex_and_face(self):
        p=np.vstack((P,P[0]));f=np.vstack((F,F[0]));f[0,0]=4
        q,g,changes=repair_proposal(p,f);self.assertEqual(changes['exact_vertices_merged'],1);self.assertEqual(changes['duplicate_faces_removed'],1)
        self.assertAlmostEqual(validate(q,g),1/6)
    def test_zero_area(self):
        f=np.vstack((F,[0,0,1]));self.assertEqual(inspect(P,f).counts['degenerate_faces'],1)
        q,g,c=repair_proposal(P,f);self.assertEqual(c['zero_area_faces_removed'],1);self.assertTrue(inspect(q,g).clean_topology)
    def test_reverse_one(self):
        f=F.copy();f[0]=f[0,::-1];self.assertEqual(inspect(P,f).counts['orientation_edges'],3)
        q,g,c=repair_proposal(P,f);self.assertEqual(c['faces_reoriented'],1);self.assertTrue(inspect(q,g).clean_topology)
    def test_reverse_all(self):
        f=F[:,::-1];self.assertEqual(inspect(P,f).counts['inverted_shell'],4)
        q,g,c=repair_proposal(P,f);self.assertEqual(c['faces_reoriented'],4);self.assertTrue(inspect(q,g).clean_topology)
    def test_multiple_shells_no_merge(self):
        p=np.vstack((P,P+3));f=np.vstack((F,F+4));self.assertEqual(inspect(p,f).components,2)
        with self.assertRaises(ValueError):repair_proposal(p,f)
    def test_disconnected_fan(self):
        p=np.vstack((P,-P[1:]));f=np.vstack((F,np.array([[0,5,4],[0,4,6],[0,6,5],[4,5,6]])))
        self.assertIn(0,inspect(p,f).defects['vertex_fans'][1])
    def test_ambiguous_pairs(self):
        p=np.array([[0,0,0],[1e-12,0,0],[2e-12,0,0]])
        self.assertEqual(len(near_pairs(p,np.arange(3),1e-10)),0)
    def test_unused_vertex(self):
        p=np.vstack((P,[10,10,10]));r=inspect(p,F);self.assertEqual(r.counts['unused_vertices'],1)
        q,g,c=repair_proposal(p,F);self.assertEqual(c['unused_vertices_removed'],1);self.assertTrue(inspect(q,g).clean_topology)
    def test_nonmanifold(self):
        f=np.vstack((F,[0,1,2]));self.assertGreater(inspect(P,f).counts['nonmanifold_edges'],0)
    def test_no_changes_on_clean(self):
        q,g,c=repair_proposal(P,F);self.assertTrue(inspect(q,g).clean_topology);self.assertFalse(any(c.values()))

if __name__=='__main__':unittest.main()
