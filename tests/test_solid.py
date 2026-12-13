import ast, math, unittest
from pathlib import Path
from freeform_tools_solid_math import *
from freeform_tools_math import transform_nodes
P=[(0,0,0),(20,0,0),(20,20,0),(0,20,0),(0,0,20),(20,0,20),(20,20,20),(0,20,20)]
F=[(0,1,2,3),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
L=validate_base(P,F)
class TopologyTests(unittest.TestCase):
    def test_loop_unordered(self): self.assertEqual(loop_from_edges([(2,3),(0,3),(1,0),(2,1)]),(0,1,2,3))
    def test_open_loop_reject(self):
        with self.assertRaises(ValueError): loop_from_edges([(0,1),(1,2)])
    def test_disconnected_loops(self):
        with self.assertRaises(ValueError): loop_from_edges([(0,1),(1,2),(2,0),(3,4),(4,5),(5,3)])
    def test_volume(self): self.assertAlmostEqual(volume(P,L),8000)
    def test_open_shell(self):
        with self.assertRaises(ValueError): validate_base(P,F[:-1])
    def test_planar_move(self): self.assertEqual(len(facets(transform_nodes(P,[4,5,6,7],delta=(0,0,10)),L)),6)
    def test_nonplanar(self):
        q=transform_nodes(P,[6],delta=(0,0,10)); self.assertEqual(len(facets(q,L)),7); self.assertEqual(q[6],(20,20,30))
    def test_restore(self): self.assertEqual(facets(P,L),L)
    def test_coincident(self):
        with self.assertRaises(ValueError): facets(P[:6]+[P[5]]+P[7:],L)
    def test_inverted(self):
        with self.assertRaises(ValueError): facets([(x,y,-z) for x,y,z in P],L)
    def test_concave_source_reject(self):
        q=P[:]; q[2]=(5,5,0); q[6]=(5,5,20)
        with self.assertRaises(ValueError): validate_base(q,F)
    def test_rotation_volume(self): self.assertAlmostEqual(volume(transform_nodes(P,range(8),angles=(17,28,30)),L),8000)
    def test_scaling_volume(self): self.assertAlmostEqual(volume(transform_nodes(P,range(8),factors=(2,1,1)),L),16000)
    def test_proportional(self):
        q=transform_nodes(P,[6],delta=(0,0,10),radius=30); self.assertEqual(q[6],(20,20,30)); self.assertGreater(q[5][2],20); self.assertEqual(q[0],P[0])
try:
    from OCP.gp import gp_Pnt
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakePolygon,BRepBuilderAPI_MakeFace,BRepBuilderAPI_Sewing,BRepBuilderAPI_MakeSolid
    from OCP.BRepCheck import BRepCheck_Analyzer
    from OCP.BRep import BRep_Tool
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps
    from OCP.TopAbs import TopAbs_SHELL,TopAbs_VERTEX,TopAbs_SOLID
    from OCP.TopoDS import TopoDS
    from OCP.TopExp import TopExp
    from OCP.TopTools import TopTools_IndexedMapOfShape
    from OCP.BOPAlgo import BOPAlgo_ArgumentAnalyzer
    HAS=True
except ImportError: HAS=False

def shapes(s,kind):
    m=TopTools_IndexedMapOfShape(); TopExp.MapShapes_s(s,kind,m); return [m.FindKey(i) for i in range(1,m.Extent()+1)]

@unittest.skipUnless(HAS,'OCP not installed')
class KernelTests(unittest.TestCase):
    def run_shape(self,points,loops=L):
        fs=facets(points,loops); sew=BRepBuilderAPI_Sewing(1e-7)
        for f in fs:
            poly=BRepBuilderAPI_MakePolygon()
            for i in f: poly.Add(gp_Pnt(*points[i]))
            poly.Close(); face=BRepBuilderAPI_MakeFace(poly.Wire()).Face(); self.assertTrue(BRepCheck_Analyzer(face).IsValid()); sew.Add(face)
        sew.Perform(); shells=shapes(sew.SewedShape(),TopAbs_SHELL); self.assertEqual(len(shells),1)
        shell=TopoDS.Shell_s(shells[0]); self.assertTrue(BRep_Tool.IsClosed_s(shell)); self.assertTrue(BRepCheck_Analyzer(shell).IsValid())
        solid=BRepBuilderAPI_MakeSolid(shell).Solid(); self.assertTrue(BRepCheck_Analyzer(solid).IsValid()); props=GProp_GProps(); BRepGProp.VolumeProperties_s(solid,props)
        self.assertAlmostEqual(props.Mass(),volume(points,fs),places=6)
        vs=[BRep_Tool.Pnt_s(TopoDS.Vertex_s(v)).Coord() for v in shapes(solid,TopAbs_VERTEX)]
        self.assertEqual(len(vs),len(points)); self.assertTrue(all(any(math.dist(v,p)<1e-6 for v in vs) for p in points))
        check=BOPAlgo_ArgumentAnalyzer(); check.SetShape1(solid); check.SelfInterMode=True; check.Perform(); self.assertFalse(check.HasFaulty())
        return props.Mass(),len(fs)
    def test_cube(self): self.assertEqual(self.run_shape(P)[1],6)
    def test_lift_corner(self): self.assertEqual(self.run_shape(transform_nodes(P,[6],delta=(0,0,10)))[1],7)
    def test_pull_corner(self): self.assertGreater(self.run_shape(transform_nodes(P,[6],delta=(4,3,5)))[1],6)
    def test_top_face(self): self.assertAlmostEqual(self.run_shape(transform_nodes(P,[4,5,6,7],delta=(0,0,10)))[0],12000)
    def test_scale_top(self): self.assertEqual(self.run_shape(transform_nodes(P,[4,5,6,7],factors=(.5,.5,.5)))[1],6)
    def test_rotate_top(self): self.assertGreater(self.run_shape(transform_nodes(P,[4,5,6,7],angles=(0,0,15)))[1],6)
    def test_reedit_restore(self):
        q=transform_nodes(P,[6],delta=(0,0,10)); self.run_shape(q); r=transform_nodes(q,[6],delta=(0,0,-10)); self.assertEqual(self.run_shape(r)[1],6)
    def test_tetra(self):
        p=[(0,0,0),(20,0,0),(0,20,0),(0,0,20)]; f=validate_base(p,[(0,1,2),(0,1,3),(0,2,3),(1,2,3)])
        self.assertEqual(self.run_shape(transform_nodes(p,[3],delta=(4,0,10)),f)[1],4)
