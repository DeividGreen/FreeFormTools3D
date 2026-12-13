import math, unittest
import test_solid as solid
import test_solid_ruled as ruled
from freeform_tools_planarity import preserve_planarity, orthogonal_minimum, face_constraints
from freeform_tools_solid_math import planar_convex, validate_base, reconstruction, MODES, volume
from freeform_tools_math import transform_nodes
P,L=solid.P,solid.L

class PlanarityMathTests(unittest.TestCase):
    def assertPlanar(self,q,loops=L):
        self.assertTrue(all(planar_convex(q,f) for f in loops))
        self.assertEqual(reconstruction(q,loops,MODES[1]),[(f,False) for f in loops])
    def test_corner_z(self):
        q=preserve_planarity(P,L,[6],(0,0,10)); self.assertEqual(q[:5],P[:5]); self.assertEqual(q[5:],[(20,0,25),(20,20,30),(0,20,25)]); self.assertPlanar(q); self.assertAlmostEqual(volume(q,L),10000)
    def test_corner_negative(self):
        q=preserve_planarity(P,L,[6],(0,0,-10)); self.assertEqual(q[5:],[(20,0,15),(20,20,10),(0,20,15)]); self.assertPlanar(q)
    def test_corner_x(self):
        q=preserve_planarity(P,L,[6],(10,0,0)); self.assertEqual(q[2],(25,20,0)); self.assertEqual(q[5],(25,0,20)); self.assertEqual(q[6],(30,20,20)); self.assertPlanar(q)
    def test_two_adjacent(self):
        q=preserve_planarity(P,L,[5,6],(0,0,10)); self.assertEqual(q,transform_nodes(P,[5,6],delta=(0,0,10))); self.assertPlanar(q)
    def test_whole_face(self):
        q=preserve_planarity(P,L,[4,5,6,7],(0,0,10)); self.assertEqual(q,transform_nodes(P,[4,5,6,7],delta=(0,0,10))); self.assertPlanar(q)
    def test_lock_one(self):
        q=preserve_planarity(P,L,[6],(0,0,10),locked=[5]); self.assertEqual(q[5],P[5]); self.assertEqual(q[7],(0,20,30)); self.assertPlanar(q)
    def test_lock_both_incompatible(self):
        with self.assertRaisesRegex(ValueError,'incompatibles'): preserve_planarity(P,L,[6],(0,0,10),locked=[5,7])
    def test_lock_selected_rejected(self):
        with self.assertRaises(ValueError): preserve_planarity(P,L,[6],(0,0,10),locked=[6])
    def test_oblique_neighbors_incompatible(self):
        with self.assertRaisesRegex(ValueError,'incompatibles'): preserve_planarity(P,L,[6],(4,3,5))
    def test_oblique_global(self):
        q=preserve_planarity(P,L,[6],(4,3,5),scope='all'); self.assertEqual(q[6],(24,23,25)); self.assertPlanar(q)
        for p,r in zip(P,q):
            v=tuple(b-a for a,b in zip(p,r)); self.assertAlmostEqual(v[0]/4,v[1]/3); self.assertAlmostEqual(v[0]/4,v[2]/5)
    def test_global_opposite_locked(self):
        q=preserve_planarity(P,L,[6],(0,0,10),locked=[4],scope='all'); self.assertEqual(q[4],P[4]); self.assertAlmostEqual(q[5][2],25); self.assertAlmostEqual(q[7][2],25); self.assertPlanar(q)
    def test_no_movement(self): self.assertEqual(preserve_planarity(P,L,[6],(0,0,0),locked=[5,7]),P)
    def test_curved_source_rejected(self):
        q=transform_nodes(P,[6],delta=(0,0,10))
        with self.assertRaisesRegex(ValueError,'iniciales'): preserve_planarity(q,L,[6],(0,0,1))
    def test_collapsed_rejected(self):
        with self.assertRaises(ValueError): preserve_planarity(P,L,[6],(0,0,-20))
    def test_restore(self):
        q=preserve_planarity(P,L,[6],(0,0,10)); self.assertEqual(preserve_planarity(q,L,[6],(0,0,-10)),P)
    def test_translated_rotated_solid(self):
        ang=.3; c,s=math.cos(ang),math.sin(ang)
        def rot(p): x,y,z=p; return (x,c*y-s*z,s*y+c*z)
        shift=(120,-30,50); base=[tuple(a+b for a,b in zip(rot(p),shift)) for p in P]; delta=rot((0,0,10))
        q=preserve_planarity(base,L,[6],delta)
        expected=[tuple(a+b for a,b in zip(rot(p),shift)) for p in preserve_planarity(P,L,[6],(0,0,10))]
        for a,b in zip(q,expected): self.assertLess(math.dist(a,b),1e-8)
        self.assertPlanar(q)
    def test_pentagonal_prism(self):
        p=[(10*math.cos(i*math.tau/5),10*math.sin(i*math.tau/5),z) for z in (0,20) for i in range(5)]
        loops=validate_base(p,[(0,1,2,3,4),(5,6,7,8,9)]+[(i,(i+1)%5,(i+1)%5+5,i+5) for i in range(5)])
        q=preserve_planarity(p,loops,[5],(0,0,5),scope='all'); self.assertPlanar(q,loops); self.assertEqual(q[5][2],25); self.assertEqual(q[:5],p[:5])
    def test_minimum_norm(self):
        self.assertEqual(len(orthogonal_minimum([({0:1,1:1},1)],2)),2)
        for v in orthogonal_minimum([({0:1,1:1},1),({0:2,1:2},2)],2): self.assertAlmostEqual(v,.5)
    def test_dependent_inconsistent(self):
        with self.assertRaises(ValueError): orthogonal_minimum([({0:1,1:1},1),({0:2,1:2},3)],2)
    def test_parallel_face(self): self.assertEqual(face_constraints(P,(0,1,5,4),(0,0,1)),[])

@unittest.skipUnless(solid.HAS,'OCP not installed')
class PlanarityKernelTests(unittest.TestCase):
    def test_cube_corner(self):
        v,f,e=ruled.RuledKernelTests().run_shape(preserve_planarity(P,L,[6],(0,0,10))); self.assertAlmostEqual(v,10000.); self.assertEqual((f,e),(6,12))
    def test_oblique(self): self.assertEqual(ruled.RuledKernelTests().run_shape(preserve_planarity(P,L,[6],(4,3,5),scope='all'))[1:],(6,12))
    def test_locked(self): self.assertEqual(ruled.RuledKernelTests().run_shape(preserve_planarity(P,L,[6],(0,0,10),locked=[5]))[1:],(6,12))
    def test_restore(self):
        q=preserve_planarity(P,L,[6],(0,0,10)); q=preserve_planarity(q,L,[6],(0,0,-10)); v,f,e=ruled.RuledKernelTests().run_shape(q); self.assertAlmostEqual(v,8000.); self.assertEqual((f,e),(6,12))
    def test_pentagon(self):
        p=[(10*math.cos(i*math.tau/5),10*math.sin(i*math.tau/5),z) for z in (0,20) for i in range(5)]
        loops=validate_base(p,[(0,1,2,3,4),(5,6,7,8,9)]+[(i,(i+1)%5,(i+1)%5+5,i+5) for i in range(5)])
        q=preserve_planarity(p,loops,[5],(0,0,5),scope='all'); self.assertEqual(solid.KernelTests().run_shape(q,loops)[1],7)
