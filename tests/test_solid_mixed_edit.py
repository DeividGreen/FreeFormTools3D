"""Regression: extrude and preserve planarity on mixed planar/ruled solids."""
import ast, json, math, unittest
from pathlib import Path
from types import SimpleNamespace
from test_solid import P,L,HAS
import test_solid_ruled
from freeform_tools_math import transform_nodes
from freeform_tools_solid_math import MODES, validate_base, reconstruction, planar_convex, edges
from freeform_tools_solid_extrude_math import extrude_face, editable_volume, check_extrude_source
from freeform_tools_planarity import preserve_planarity

Q=transform_nodes(P,[6],delta=(0,0,10))
R=transform_nodes(P,[4,5,6,7],angles=(0,0,45))
CAP=(4,5,6,7)
BASE=(0,1,2,3)

def count_curved(p,f): return sum(c for _,c in reconstruction(p,f,MODES[1]))

class MixedMathTests(unittest.TestCase):
    def test_base_mixed(self):
        self.assertEqual(validate_base(Q,L,allow_ruled=True),L)
        with self.assertRaises(ValueError): validate_base(Q,L)
    def test_base_reversed(self):
        self.assertEqual(validate_base(Q,[tuple(reversed(f)) for f in L],True),L)
    def test_extrude_flat_face(self):
        p,f,n=extrude_face(Q,L,BASE,5,allow_ruled=True)
        self.assertEqual(p[:8],Q); self.assertEqual(len(f),10); self.assertEqual(n,(8,9,10,11))
        self.assertEqual(count_curved(p,f),1); self.assertAlmostEqual(editable_volume(p,f),11000)
        self.assertIn(L[1],f)
    def test_extrude_adjacent(self):
        p,f,n=extrude_face(Q,L,(1,2,5,6),5,allow_ruled=True)
        self.assertAlmostEqual(editable_volume(p,f),11500); self.assertEqual(count_curved(p,f),1)
    def test_extrude_rotated_cap(self):
        p,f,n=extrude_face(R,L,CAP,10,.5,allow_ruled=True)
        self.assertEqual(count_curved(p,f),4); self.assertAlmostEqual(editable_volume(p,f),editable_volume(R,L)+4000*1.75/3)
    def test_curved_target_reject(self):
        with self.assertRaisesRegex(ValueError,'cara seleccionada'): extrude_face(Q,L,CAP,5,allow_ruled=True)
    def test_partial_target_reject(self):
        with self.assertRaisesRegex(ValueError,'completa'): extrude_face(Q,L,(4,5,6),5,allow_ruled=True)
    def test_repeat(self):
        p,f,n=extrude_face(R,L,CAP,10,.5,allow_ruled=True)
        p,f,n=extrude_face(p,f,n,5,1.2,allow_ruled=True)
        self.assertEqual((len(p),len(f),count_curved(p,f)),(16,14,4))
        self.assertEqual(validate_base(p,f,True),f)
    def test_strict_stays_strict(self):
        with self.assertRaisesRegex(ValueError,'iniciales'): preserve_planarity(Q,L,[6],(3,0,0))
    def test_partial_constraints_adjust(self):
        q=preserve_planarity(Q,L,[6],(3,0,0),only_initially_planar=True)
        self.assertEqual(q[6],(23,20,30)); self.assertNotEqual(q[5],Q[5]); self.assertNotEqual(q[2],Q[2])
        self.assertEqual(count_curved(q,L),1)
        self.assertTrue(all(planar_convex(q,f) for f in L if planar_convex(Q,f)))
    def test_partial_edge_and_lock(self):
        q=preserve_planarity(Q,L,[5,6],(2,1,3),locked=[0],scope='all',only_initially_planar=True)
        self.assertEqual(q[0],Q[0]); self.assertEqual(q[5],(22,1,23)); self.assertEqual(q[6],(22,21,33))
        self.assertTrue(all(planar_convex(q,f) for f in L if planar_convex(Q,f)))
    def test_partial_incompatible_locks(self):
        with self.assertRaisesRegex(ValueError,'incompatibles'):
            preserve_planarity(Q,L,[6],(3,0,0),locked=[2,5],only_initially_planar=True)
    def test_partial_no_movement(self):
        self.assertEqual(preserve_planarity(Q,L,[6],(0,0,0),only_initially_planar=True),Q)
    def test_partial_can_recover_planar(self):
        q=preserve_planarity(Q,L,[6],(0,0,-10),only_initially_planar=True)
        self.assertEqual(q,P); self.assertEqual(count_curved(q,L),0)
    def test_partial_same_on_planar_source(self):
        self.assertEqual(preserve_planarity(P,L,[6],(0,0,10),only_initially_planar=True),preserve_planarity(P,L,[6],(0,0,10)))
    def test_stored_data_round_trip(self):
        path=Path(__file__).resolve().parents[1]/'freeform_tools_solid_object.py'
        node=next(n for n in ast.parse(path.read_text()).body if isinstance(n,ast.FunctionDef) and n.name=='stored')
        ns={'xyz':tuple,'json':json,'validate_base':validate_base}
        exec(compile(ast.Module(body=[node],type_ignores=[]),str(path),'exec'),ns)
        p,f,n=extrude_face(R,L,CAP,10,.5,allow_ruled=True)
        off=[(0,0,2) if i in n else (0,0,0) for i in range(len(p))]
        o=SimpleNamespace(BaseVertices=p,FaceTopology=json.dumps(f),VertexOffsets=off,BaseAllowsRuled=True)
        base,loops,q=ns['stored'](o); self.assertEqual(base,p); self.assertEqual(loops,f); self.assertEqual(q[n[0]][2],32); self.assertEqual(count_curved(q,f),4)
        del o.BaseAllowsRuled
        with self.assertRaises(ValueError): ns['stored'](o)
        o.BaseVertices=P; o.FaceTopology=json.dumps(L); o.VertexOffsets=[(0,0,0)]*8
        self.assertEqual(ns['stored'](o),(P,L,P))

@unittest.skipUnless(HAS,'OCP not installed')
class MixedKernelTests(unittest.TestCase):
    def check(self,p,f):
        self.assertEqual(test_solid_ruled.RuledKernelTests().run_shape(p,loops=f)[1:],(len(f),len({tuple(sorted(e)) for loop in f for e in edges(loop)})))
    def test_extrude_base(self):
        p,f,n=extrude_face(Q,L,BASE,5,allow_ruled=True); self.check(p,f)
    def test_extrude_adjacent(self):
        p,f,n=extrude_face(Q,L,(1,2,5,6),5,allow_ruled=True); self.check(p,f)
    def test_extrude_rotated(self):
        p,f,n=extrude_face(R,L,CAP,10,.5,allow_ruled=True); self.check(p,f)
        p,f,n=extrude_face(p,f,n,5,1.2,allow_ruled=True); self.check(p,f)
    def test_reedit_extrusion(self):
        p,f,n=extrude_face(R,L,CAP,10,.5,allow_ruled=True); p=transform_nodes(p,n,delta=(1,2,3)); self.check(p,f)
    def test_partial_vertex(self):
        self.check(preserve_planarity(Q,L,[6],(3,0,0),only_initially_planar=True),L)
    def test_partial_edge(self):
        self.check(preserve_planarity(Q,L,[5,6],(2,1,3),locked=[0],scope='all',only_initially_planar=True),L)
