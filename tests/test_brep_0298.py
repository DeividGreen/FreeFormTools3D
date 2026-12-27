"""Compound analytic clipping, independent volume checks and command access."""
import ast
import math
from pathlib import Path
import unittest
from unittest.mock import patch
import numpy as np
from freeform_tools_brep_regions import analyze,Settings
from freeform_tools_brep_compound_trim import plan
from freeform_tools_brep_volume import flux,converged
from freeform_tools_brep_cad import reconstruct


def clipped_tube(n=128,offset=0.,slope=.8):
    a=np.arange(n)*2*np.pi/n
    p=[]
    for r,y,top in ((5.,0.,False),(5.,0.,True),(3.,offset,False),(3.,offset,True)):
        x=r*np.cos(a);y=y+r*np.sin(a)
        z=np.minimum(10.,10.-slope*x) if top else np.zeros(n)
        p.extend(np.c_[x,y,z])
    f=[]
    for i in range(n):
        j=(i+1)%n
        for x,y,rev in ((0,n,False),(2*n,3*n,True),(n,3*n,False),(0,2*n,True)):
            t=[(x+i,x+j,y+j),(x+i,y+j,y+i)]
            f.extend([v[::-1] if rev else v for v in t])
    return np.array(p),np.array(f)


class Compound(unittest.TestCase):
    def test_plan_and_rigid_transforms(self):
        p,f=clipped_tube(offset=.4)
        rng=np.random.default_rng(42);q,_=np.linalg.qr(rng.normal(size=(3,3)));q[:,0]*=np.linalg.det(q)
        for points,faces in ((p,f),(p@q+[80,90,-30],f[rng.permutation(len(f))])):
            m=analyze(points,faces)
            self.assertEqual(len(m.regions),5)
            self.assertFalse(len(m.pending))
            spec=plan(m);self.assertIsNotNone(spec)
            self.assertEqual(len(spec.holes),1)
            self.assertEqual(len(spec.planes),3)

    def test_no_partial_or_incompatible_planes(self):
        m=analyze(*clipped_tube());self.assertIsNotNone(plan(m))
        m.labels[0]=-1;self.assertIsNone(plan(m))
        m=analyze(*clipped_tube());m.points=m.points.copy();m.points[0,2]=100.
        self.assertIsNone(plan(m))

    def test_no_reconstruction_after_native_gate_failure(self):
        m=analyze(*clipped_tube())
        with patch('freeform_tools_brep_cad._check_mesh',side_effect=ValueError('native rejected')), \
             patch('freeform_tools_brep_compound_trim.build') as builder:
            r=reconstruct(m);builder.assert_not_called()
        self.assertEqual(r.status,'failed')
        self.assertEqual(r.issues[-1],'native rejected')

    def test_ocp_compound(self):
        try:
            from OCP.gp import gp_Pnt,gp_Dir,gp_Ax2,gp_Pln
        except ImportError:
            self.skipTest('OCP unavailable')
        from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder,BRepPrimAPI_MakeHalfSpace
        from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace
        from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut,BRepAlgoAPI_Common
        from OCP.ShapeUpgrade import ShapeUpgrade_UnifySameDomain
        from OCP.BRepCheck import BRepCheck_Analyzer
        from OCP.BOPAlgo import BOPAlgo_ArgumentAnalyzer
        from OCP.TopAbs import TopAbs_FACE,TopAbs_EDGE,TopAbs_SOLID
        from OCP.TopTools import TopTools_IndexedMapOfShape
        from OCP.TopExp import TopExp
        from OCP.BRep import BRep_Tool
        from OCP.BRepGProp import BRepGProp
        from OCP.GProp import GProp_GProps
        for offset,slope in ((0.,.8),(.55,1.2)):
            with self.subTest(offset=offset,slope=slope):
                m=analyze(*clipped_tube(offset=offset,slope=slope));spec=plan(m);self.assertIsNotNone(spec)
                solids={k:BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(*base),gp_Dir(*axis)),r,h).Shape()
                        for k,base,axis,r,h in spec.cylinders}
                shape=solids[spec.outer]
                for k in spec.holes:
                    op=BRepAlgoAPI_Cut(shape,solids[k]);self.assertTrue(op.IsDone());shape=op.Shape()
                for k in spec.planes:
                    p=m.regions[k].surface;w=8*spec.extent
                    face=BRepBuilderAPI_MakeFace(gp_Pln(gp_Pnt(*p.origin),gp_Dir(*p.normal)),-w,w,-w,w).Face()
                    half=BRepPrimAPI_MakeHalfSpace(face,gp_Pnt(*(p.origin-spec.extent*p.normal))).Solid()
                    op=BRepAlgoAPI_Common(shape,half);self.assertTrue(op.IsDone());shape=op.Shape()
                op=ShapeUpgrade_UnifySameDomain(shape,True,True,False);op.Build();shape=op.Shape()
                self.assertTrue(BRepCheck_Analyzer(shape).IsValid())
                for kind,n in ((TopAbs_FACE,5),(TopAbs_SOLID,1)):
                    idx=TopTools_IndexedMapOfShape();TopExp.MapShapes_s(shape,kind,idx);self.assertEqual(idx.Extent(),n)
                g=GProp_GProps();BRepGProp.VolumeProperties_s(shape,g,1e-8,True)
                self.assertLess(abs(g.Mass()-m.volume),m.area*m.settings.tolerance)
                self.assertLessEqual(BRep_Tool.MaxTolerance_s(shape,TopAbs_EDGE),2.01e-7)
                bop=BOPAlgo_ArgumentAnalyzer();bop.SetShape1(shape);bop.SelfInterMode=True;bop.Perform();self.assertFalse(bop.HasFaulty())


class Volume(unittest.TestCase):
    def test_flux_sphere(self):
        r=4.5;origin=np.array([20.,-3.,5.])
        def evaluate(q):
            u,v=q.T
            p=r*np.c_[np.cos(v)*np.cos(u),np.cos(v)*np.sin(u),np.sin(v)]
            du=r*np.c_[-np.cos(v)*np.sin(u),np.cos(v)*np.cos(u),np.zeros(len(q))]
            dv=r*np.c_[-np.sin(v)*np.cos(u),-np.sin(v)*np.sin(u),np.cos(v)]
            return p+origin,du,dv
        a=flux(evaluate,np.linspace(0,2*np.pi,5),[-np.pi/2,0,np.pi/2],(6,6),origin)
        b=flux(evaluate,np.linspace(0,2*np.pi,5),[-np.pi/2,0,np.pi/2],(12,12),origin)
        expected=4*np.pi*r**3/3
        self.assertAlmostEqual(a,expected,places=6);self.assertAlmostEqual(b,expected,places=9)
        self.assertTrue(converged(expected,.01,a,b))
    def test_margin_rejects_bad_volume(self):
        self.assertTrue(converged(1000,10,1001,1001.1))
        self.assertFalse(converged(1000,10,1011,1011))
        self.assertFalse(converged(1000,10,995,1003))
        self.assertFalse(converged(1000,10,np.nan,1000))
        self.assertFalse(converged(1000,10,-1000,1000))
    def test_shortcut_and_last_toolbar(self):
        root=Path(__file__).resolve().parents[1]
        tree=ast.parse((root/'freeform_tools_workbench.py').read_text())
        tool=next(n for n in ast.walk(tree) if isinstance(n,ast.Call) and getattr(n.func,'attr','')=='appendToolbar')
        ids=ast.literal_eval(tool.args[1]);self.assertEqual(ids[-1],'FFT3D_MeshToBRep');self.assertEqual(ids.count('FFT3D_MeshToBRep'),1)
        self.assertIn("'Accel': 'J, Y'",(root/'freeform_tools_brep_panel.py').read_text())
