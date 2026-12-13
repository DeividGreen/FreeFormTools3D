"""Bilinear patch mathematics and real OpenCascade BRep regression tests."""
import math, unittest
from freeform_tools_solid_math import (MODES, reconstruction, reconstruction_volume,
    bilinear_poles, bilinear_value, check_patch, validate_base, edges)
from freeform_tools_math import transform_nodes
from test_solid import P,L,HAS,shapes

class RuledMathTests(unittest.TestCase):
    def test_patch_corners(self):
        q=[(0,0,0),(2,0,0),(2,2,2),(0,2,0)]; p=bilinear_poles(q,(0,1,2,3))
        self.assertEqual([bilinear_value(p,u,v) for u,v in [(0,0),(1,0),(1,1),(0,1)]],q)
        self.assertEqual(bilinear_value(p,.5,.5),(1,1,.5))
    def test_lift_corner(self):
        q=transform_nodes(P,[6],delta=(0,0,10)); plan=reconstruction(q,L,MODES[1]); self.assertEqual(len(plan),6); self.assertEqual(sum(f for _,f in plan),1)
        self.assertAlmostEqual(reconstruction_volume(q,plan),9000)
        self.assertEqual(len(reconstruction(q,L,MODES[0])),7)
    def test_rotation(self):
        for a in (15,30,45,90,-90):
            with self.subTest(a=a):
                q=transform_nodes(P,[4,5,6,7],angles=(0,0,a)); plan=reconstruction(q,L,MODES[1]); self.assertEqual(len(plan),6); self.assertEqual(sum(f for _,f in plan),4)
                self.assertAlmostEqual(reconstruction_volume(q,plan),8000*(2+math.cos(math.radians(a)))/3)
    def test_restore(self): self.assertEqual(reconstruction(P,L,MODES[1]),[(f,False) for f in L])
    def test_fold_reject(self):
        q=[(0,0,0),(2,2,0),(0,2,0),(2,0,0)]
        with self.assertRaises(ValueError): check_patch(bilinear_poles(q,(0,1,2,3)))
    def test_inversion_reject(self):
        with self.assertRaises(ValueError): reconstruction([(x,y,-z) for x,y,z in P],L,MODES[1])
    def test_invalid_mode(self):
        with self.assertRaises(ValueError): reconstruction(P,L,'unknown')
    def test_ngon(self):
        p=[(10*math.cos(i*math.tau/5),10*math.sin(i*math.tau/5),z) for z in (0,20) for i in range(5)]
        loops=validate_base(p,[(0,1,2,3,4),(5,6,7,8,9)]+[(i,(i+1)%5,(i+1)%5+5,i+5) for i in range(5)])
        self.assertEqual(len(reconstruction(p,loops,MODES[1])),7)
        q=transform_nodes(p,[5],delta=(0,0,4))
        with self.assertRaisesRegex(ValueError,'cuatro vértices'): reconstruction(q,loops,MODES[1])
        self.assertGreater(len(reconstruction(q,loops,MODES[0])),7)

if HAS:
    from OCP.gp import gp_Pnt
    from OCP.TColgp import TColgp_Array2OfPnt
    from OCP.TColStd import TColStd_Array1OfReal,TColStd_Array1OfInteger
    from OCP.Geom import Geom_BSplineSurface
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakePolygon,BRepBuilderAPI_MakeFace,BRepBuilderAPI_Sewing,BRepBuilderAPI_MakeSolid
    from OCP.BRepCheck import BRepCheck_Analyzer
    from OCP.BRep import BRep_Tool
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps
    from OCP.TopAbs import TopAbs_SHELL,TopAbs_VERTEX,TopAbs_EDGE,TopAbs_FACE
    from OCP.TopoDS import TopoDS
    from OCP.BOPAlgo import BOPAlgo_ArgumentAnalyzer

@unittest.skipUnless(HAS,'OCP not installed')
class RuledKernelTests(unittest.TestCase):
    def run_shape(self,points,mode=MODES[1],loops=L):
        plan=reconstruction(points,loops,mode); sew=BRepBuilderAPI_Sewing(1e-7)
        for loop,curved in plan:
            if curved:
                poles=TColgp_Array2OfPnt(1,2,1,2)
                for i,row in enumerate(bilinear_poles(points,loop),1):
                    for j,p in enumerate(row,1): poles.SetValue(i,j,gp_Pnt(*p))
                knots=TColStd_Array1OfReal(1,2); knots.SetValue(1,0); knots.SetValue(2,1)
                mults=TColStd_Array1OfInteger(1,2); mults.SetValue(1,2); mults.SetValue(2,2)
                surf=Geom_BSplineSurface(poles,knots,knots,mults,mults,1,1,False,False)
                face=BRepBuilderAPI_MakeFace(surf,1e-7).Face()
            else:
                poly=BRepBuilderAPI_MakePolygon()
                for i in loop: poly.Add(gp_Pnt(*points[i]))
                poly.Close(); face=BRepBuilderAPI_MakeFace(poly.Wire()).Face()
            self.assertTrue(BRepCheck_Analyzer(face).IsValid()); sew.Add(face)
        sew.Perform(); shells=shapes(sew.SewedShape(),TopAbs_SHELL); self.assertEqual(len(shells),1)
        shell=TopoDS.Shell_s(shells[0]); self.assertTrue(BRep_Tool.IsClosed_s(shell)); self.assertTrue(BRepCheck_Analyzer(shell).IsValid())
        solid=BRepBuilderAPI_MakeSolid(shell).Solid(); self.assertTrue(BRepCheck_Analyzer(solid).IsValid()); props=GProp_GProps(); BRepGProp.VolumeProperties_s(solid,props)
        self.assertAlmostEqual(props.Mass(),reconstruction_volume(points,plan),places=5)
        self.assertEqual(len(shapes(solid,TopAbs_FACE)),len(plan))
        vs=[BRep_Tool.Pnt_s(TopoDS.Vertex_s(v)).Coord() for v in shapes(solid,TopAbs_VERTEX)]
        self.assertEqual(len(vs),len(points)); self.assertTrue(all(any(math.dist(v,p)<1e-6 for v in vs) for p in points))
        es=shapes(solid,TopAbs_EDGE); self.assertEqual(len(es),len({tuple(sorted(e)) for f,_ in plan for e in edges(f)}))
        for e in es:
            ep=[BRep_Tool.Pnt_s(TopoDS.Vertex_s(v)).Coord() for v in shapes(e,TopAbs_VERTEX)]; self.assertEqual(len(ep),2)
            props1=GProp_GProps(); BRepGProp.LinearProperties_s(e,props1); self.assertAlmostEqual(props1.Mass(),math.dist(*ep),places=6)
        check=BOPAlgo_ArgumentAnalyzer(); check.SetShape1(solid); check.SelfInterMode=True; check.Perform(); self.assertFalse(check.HasFaulty())
        return props.Mass(),len(plan),len(es)
    def test_lift(self): self.assertEqual(self.run_shape(transform_nodes(P,[6],delta=(0,0,10)))[1:],(6,12))
    def test_xyz(self): self.assertEqual(self.run_shape(transform_nodes(P,[6],delta=(4,3,5)))[1:],(6,12))
    def test_rot15(self): self.assertEqual(self.run_shape(transform_nodes(P,[4,5,6,7],angles=(0,0,15)))[1:],(6,12))
    def test_rot45(self): self.assertEqual(self.run_shape(transform_nodes(P,[4,5,6,7],angles=(0,0,45)))[1:],(6,12))
    def test_rot90(self): self.assertEqual(self.run_shape(transform_nodes(P,[4,5,6,7],angles=(0,0,90)))[1:],(6,12))
    def test_rot_negative(self): self.assertEqual(self.run_shape(transform_nodes(P,[4,5,6,7],angles=(0,0,-90)))[1:],(6,12))
    def test_restore(self):
        q=transform_nodes(P,[6],delta=(0,0,10)); self.run_shape(q); self.assertEqual(self.run_shape(transform_nodes(q,[6],delta=(0,0,-10)))[1:],(6,12))
    def test_mode_switch(self):
        q=transform_nodes(P,[6],delta=(0,0,10)); self.assertEqual(self.run_shape(q,MODES[0])[1:],(7,13)); self.assertEqual(self.run_shape(q)[1:],(6,12))

class CompatibilityTests(unittest.TestCase):
    def setUp(self):
        import ast
        from pathlib import Path
        path=Path(__file__).resolve().parents[1]/'freeform_tools_solid_object.py'
        tree=ast.parse(path.read_text(encoding='utf-8'))
        nodes=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ('ensure_properties','reconstruction_mode')]
        self.ns={'MODES':MODES}; exec(compile(ast.Module(body=nodes,type_ignores=[]),str(path),'exec'),self.ns)
        class Obj:
            def addProperty(self,typ,name,*args): setattr(self,name,None); return self
            def setEditorMode(self,*args): pass
        self.obj=Obj()
    def test_legacy_defaults(self):
        self.assertEqual(self.ns['reconstruction_mode'](self.obj),MODES[0]); self.ns['ensure_properties'](self.obj)
        self.assertEqual(self.obj.ReconstructionMode,MODES[0]); self.assertTrue(hasattr(self.obj,'CurvedFaces'))
    def test_existing_mode_preserved(self):
        self.obj.ReconstructionMode=MODES[1]; self.obj.CurvedFaces=4; self.ns['ensure_properties'](self.obj)
        self.assertEqual(self.obj.ReconstructionMode,MODES[1]); self.assertEqual(self.obj.CurvedFaces,4)
