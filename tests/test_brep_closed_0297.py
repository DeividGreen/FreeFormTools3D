"""Closed radial atlas: math tests and optional independent native OCCT checks."""
import unittest
import numpy as np
from freeform_tools_brep_regions import analyze,Settings
from freeform_tools_brep_closed import check_edges,fit,radial_center,evaluate
from freeform_tools_spline_math import knot_data
from native_brep_0291 import grid_cube


def organic(n=24,variant=0):
    p,f=grid_cube(n)
    p=p-5
    p*=5/np.linalg.norm(p,axis=1)[:,None]
    x,y,z=p.T/5
    if variant==0:
        p*=np.array([1.2,.83,1.05])
        p[:,2]+=.5*x*x
    elif variant==1:
        p*= (1+.13*(x*x-y*y)+.12*x*y*z)[:,None]
        p[:,1]+=.3*z*z
    else:
        p*= (1+.25*np.exp(-((x-.8)**2+(y-.4)**2+(z-.2)**2)/.13))[:,None]
    return p,f


def ocp_solid(patches):
    from OCP.Geom import Geom_BSplineSurface
    from OCP.TColgp import TColgp_Array2OfPnt
    from OCP.TColStd import TColStd_Array1OfReal,TColStd_Array1OfInteger
    from OCP.gp import gp_Pnt
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace,BRepBuilderAPI_Sewing,BRepBuilderAPI_MakeSolid
    from OCP.TopoDS import TopoDS
    from OCP.TopAbs import TopAbs_SHELL
    from OCP.TopExp import TopExp_Explorer
    sewing=BRepBuilderAPI_Sewing(1e-7)
    for patch,_,_ in patches:
        n=len(patch.net);degree,mults,knots=knot_data(n)
        poles=TColgp_Array2OfPnt(1,n,1,n)
        k=TColStd_Array1OfReal(1,len(knots));m=TColStd_Array1OfInteger(1,len(knots))
        for i,(a,b) in enumerate(zip(knots,mults),1): k.SetValue(i,a);m.SetValue(i,b)
        for i in range(n):
            for j in range(n): poles.SetValue(i+1,j+1,gp_Pnt(*patch.net[i,j]))
        surf=Geom_BSplineSurface(poles,k,k,m,m,degree,degree,False,False)
        sewing.Add(BRepBuilderAPI_MakeFace(surf,1e-7).Face())
    sewing.Perform()
    assert sewing.NbFreeEdges()==0 and sewing.NbMultipleEdges()==0
    ex=TopExp_Explorer(sewing.SewedShape(),TopAbs_SHELL)
    assert ex.More()
    shell=TopoDS.Shell_s(ex.Current());ex.Next();assert not ex.More()
    assert shell.Closed()
    return BRepBuilderAPI_MakeSolid(shell).Solid()


class ClosedAtlas(unittest.TestCase):
    def test_variants(self):
        for i in range(3):
            with self.subTest(i=i):
                p,f=organic(24,i)
                model=analyze(p,f,Settings(freeform=True,organic_tolerance=.15))
                self.assertIsNotNone(model.closed_atlas,model.freeform_issues)
                self.assertEqual(len(model.regions),6)
                self.assertEqual(len(model.pending),0)
                self.assertAlmostEqual(model.coverage,1.)
                check_edges([r.surface for r in model.regions])
                for patch,a,b in model.closed_atlas:
                    self.assertLessEqual(max(a.max(),b.max()),.15)

    def test_rotated_translated_and_face_order(self):
        p,f=organic(24,1);rng=np.random.default_rng(16)
        q,_=np.linalg.qr(rng.normal(size=(3,3)));q[:,0]*=np.linalg.det(q)
        m=analyze(p@q+[21,-37,12],f[rng.permutation(len(f))],Settings(freeform=True,organic_tolerance=.15))
        self.assertIsNotNone(m.closed_atlas,m.freeform_issues)
        self.assertAlmostEqual(m.coverage,1.)

    def test_strict_tolerance_rejected(self):
        with self.assertRaises(ValueError): fit(*organic(12,1),1e-6)

    def test_fold_rejected(self):
        p,f=organic();p[np.argmax(p[:,2])]=[0,0,-8]
        with self.assertRaises(ValueError): radial_center(p,f)

    def test_keeps_analytic_and_opt_in(self):
        p,f=grid_cube(8)
        m=analyze(p,f,Settings(freeform=True));self.assertIsNone(m.closed_atlas)
        self.assertEqual(len(m.regions),6)
        m=analyze(*organic(),Settings());self.assertIsNone(m.closed_atlas)

    def test_native_gate_is_not_bypassed(self):
        from unittest.mock import patch
        from freeform_tools_brep_cad import reconstruct
        m=analyze(*organic(24),Settings(freeform=True,organic_tolerance=.1))
        with patch('freeform_tools_brep_cad._check_mesh',side_effect=ValueError('native rejected')):
            r=reconstruct(m)
        self.assertEqual(r.status,'failed')
        self.assertIsNone(r.shape)
        self.assertEqual(len(r.pending),len(m.faces))
        self.assertIn('native rejected',r.issues[-1])

    def test_ocp(self):
        try:
            from OCP.BRepCheck import BRepCheck_Analyzer
        except ImportError:
            self.skipTest('OCP not installed')
        from OCP.BRepGProp import BRepGProp
        from OCP.GProp import GProp_GProps
        from OCP.BOPAlgo import BOPAlgo_ArgumentAnalyzer
        from OCP.TopAbs import TopAbs_FACE,TopAbs_EDGE,TopAbs_VERTEX
        from OCP.TopTools import TopTools_IndexedMapOfShape
        from OCP.TopExp import TopExp
        from OCP.BRep import BRep_Tool
        for i in (0,1,2):
            with self.subTest(i=i):
                m=analyze(*organic(24,i),Settings(freeform=True,organic_tolerance=.15))
                shape=ocp_solid(m.closed_atlas)
                self.assertTrue(BRepCheck_Analyzer(shape).IsValid())
                for kind,num in ((TopAbs_FACE,6),(TopAbs_EDGE,12),(TopAbs_VERTEX,8)):
                    idx=TopTools_IndexedMapOfShape();TopExp.MapShapes_s(shape,kind,idx);self.assertEqual(idx.Extent(),num)
                self.assertLessEqual(BRep_Tool.MaxTolerance_s(shape,TopAbs_EDGE),2.01e-7)
                g=GProp_GProps();BRepGProp.VolumeProperties_s(shape,g,1e-6,True);vol=g.Mass()
                self.assertGreater(vol,0);self.assertLess(abs(vol-m.volume),m.area*.15)
                bop=BOPAlgo_ArgumentAnalyzer();bop.SetShape1(shape);bop.SelfInterMode=True;bop.Perform()
                self.assertFalse(bop.HasFaulty())
                print(f'case {i}: {len(m.faces)} triangles, {len(m.regions)} faces, {sum(np.prod(r.surface.net.shape[:2]) for r in m.regions)} poles; max {max(r.surface.peak for r in m.regions):.6g} mm, volume delta {(vol/m.volume-1)*100:.5g}%')

if __name__=='__main__': unittest.main()
