"""Independent periodic-section and local Jacobian regressions."""
import unittest
import numpy as np
from freeform_tools_brep_general import (analyze_general,ProjectionTree,reverse_samples,
                                         check_edges,check_regular_patch)
from freeform_tools_brep_section_atlas import section_patches, meridian
from freeform_tools_brep_regions import Settings
from test_brep_general_0299 import torus,ocp_shape

class SectionAtlas(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p,f=torus(96,48)
        # Move and tilt the mesh, so the axis is derived from the triangles.
        a=.37; rot=np.array([[1.,0.,0.],[0.,np.cos(a),-np.sin(a)],[0.,np.sin(a),np.cos(a)]])
        cls.p=p@rot.T+[7.,-4.,11.]; cls.f=f
        cls.model=analyze_general(cls.p,f,Settings(organic_tolerance=.25))
        cls.tree=ProjectionTree(cls.p[f]); cls.patches,cls.info=section_patches(cls.model,4,.0875)

    def test_patch_reduction(self):
        self.assertEqual(self.info['angular'],4)
        self.assertLessEqual(len(self.patches),32)
        self.assertEqual(check_edges(self.patches),2*len(self.patches))
        self.assertLess(reverse_samples(self.patches,self.tree,.25).maximum,.1)

    def test_native_independent(self):
        try:from OCP.BRepCheck import BRepCheck_Analyzer
        except ImportError:self.skipTest('Independent OCP not installed')
        from OCP.BOPAlgo import BOPAlgo_ArgumentAnalyzer
        from OCP.BRepGProp import BRepGProp
        from OCP.GProp import GProp_GProps
        from OCP.BRepExtrema import BRepExtrema_DistShapeShape
        from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeVertex
        from OCP.TopAbs import TopAbs_FACE
        from OCP.TopExp import TopExp_Explorer
        from OCP.TopoDS import TopoDS_Compound
        from OCP.BRep import BRep_Builder
        from OCP.gp import gp_Pnt
        solid=ocp_shape(self.patches);self.assertTrue(BRepCheck_Analyzer(solid).IsValid())
        bop=BOPAlgo_ArgumentAnalyzer();bop.SetShape1(solid);bop.SelfInterMode=True;bop.StopOnFirstFaulty=True;bop.Perform()
        self.assertFalse(bop.HasFaulty());self.assertFalse(bop.HasErrors())
        prop=GProp_GProps(); BRepGProp.VolumeProperties_s(solid,prop)
        self.assertLess(abs(prop.Mass()-self.model.volume),self.model.area*.25)
        boundary=TopoDS_Compound();builder=BRep_Builder();builder.MakeCompound(boundary)
        ex=TopExp_Explorer(solid,TopAbs_FACE)
        while ex.More():builder.Add(boundary,ex.Current());ex.Next()
        for q in self.p[::73]:
            d=BRepExtrema_DistShapeShape(boundary,BRepBuilderAPI_MakeVertex(gp_Pnt(*q)).Vertex())
            self.assertTrue(d.IsDone());self.assertLess(d.Value(),.25)

    def test_fold_rejected(self):
        u,v=np.meshgrid(np.linspace(0,1,4),np.linspace(0,1,4),indexing='ij')
        net=np.stack((u,v,0*u),axis=-1)
        check_regular_patch(net)
        net[:,:,1]=0.
        with self.assertRaises(ValueError):check_regular_patch(net)

    def test_topology_guard(self):
        from dataclasses import replace
        with self.assertRaises(ValueError):section_patches(replace(self.model,euler=2),4,.1)

if __name__=='__main__':unittest.main()
