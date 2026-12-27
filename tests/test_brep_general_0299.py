"""Local atlas math, shared seams, topology and independent OCCT sewing."""
import unittest
import numpy as np
from freeform_tools_brep_general import (ProjectionTree,fit_patches,check_edges,reverse_samples,
                                         analyze_general,source_samples,evaluate)
from freeform_tools_brep_regions import Settings
from freeform_tools_brep_quality import _distance


def torus(n,m):
    u,v=np.meshgrid(np.arange(n)*2*np.pi/n,np.arange(m)*2*np.pi/m,indexing='ij')
    p=np.stack(((8+2*np.cos(v))*np.cos(u),(8+2*np.cos(v))*np.sin(u),2*np.sin(v)),axis=-1).reshape(-1,3)
    f=[]
    for i in range(n):
        for j in range(m):
            a=i*m+j;b=((i+1)%n)*m+j;c=((i+1)%n)*m+(j+1)%m;d=i*m+(j+1)%m
            f.extend([(a,b,c),(a,c,d)])
    return p,np.array(f)


def ocp_shape(patches):
    from OCP.Geom import Geom_BezierSurface
    from OCP.TColgp import TColgp_Array2OfPnt
    from OCP.gp import gp_Pnt
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace,BRepBuilderAPI_Sewing,BRepBuilderAPI_MakeSolid
    from OCP.TopAbs import TopAbs_SHELL
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopoDS import TopoDS
    sewing=BRepBuilderAPI_Sewing(1e-7)
    for patch in patches:
        poles=TColgp_Array2OfPnt(1,4,1,4)
        for i in range(4):
            for j in range(4): poles.SetValue(i+1,j+1,gp_Pnt(*patch.net[i,j]))
        sewing.Add(BRepBuilderAPI_MakeFace(Geom_BezierSurface(poles),1e-7).Face())
    sewing.Perform()
    assert sewing.NbFreeEdges()==0 and sewing.NbMultipleEdges()==0
    ex=TopExp_Explorer(sewing.SewedShape(),TopAbs_SHELL)
    assert ex.More(); shell=TopoDS.Shell_s(ex.Current());ex.Next();assert not ex.More()
    assert shell.Closed()
    return BRepBuilderAPI_MakeSolid(shell).Solid()


class General(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p,cls.f=torus(96,48)
        cls.model=analyze_general(cls.p,cls.f,Settings(organic_tolerance=.1))
        cls.tree=ProjectionTree(cls.p[cls.f]); cls.patches=fit_patches(*torus(8,4),cls.tree)

    def test_exact_projection(self):
        for q in np.random.default_rng(42).uniform(-10,10,(20,3)):
            point,d,i=self.tree.closest(q)
            self.assertAlmostEqual(d,_distance(q,self.p[self.f]),places=10)
            self.assertAlmostEqual(d,np.linalg.norm(q-point),places=10)

    def test_closed_local_atlas(self):
        self.assertEqual(self.model.euler,0)
        self.assertEqual(len(self.patches),192)
        self.assertEqual(check_edges(self.patches),384)
        metric=reverse_samples(self.patches,self.tree,.1)
        self.assertLess(metric.maximum,.1)
        with self.assertRaises(ValueError): reverse_samples(self.patches,self.tree,1e-6)

    def test_reject_open(self):
        with self.assertRaises(ValueError): analyze_general(self.p,self.f[:-1],Settings())

    def test_reject_seam_break(self):
        from dataclasses import replace
        patches=list(self.patches); net=patches[0].net.copy();net[0,0,0]+=.001
        patches[0]=replace(patches[0],net=net)
        with self.assertRaises(ValueError): check_edges(patches)

    def test_ocp(self):
        try: from OCP.BRepCheck import BRepCheck_Analyzer
        except ImportError: self.skipTest('Independent OCP not installed')
        from OCP.BRepGProp import BRepGProp
        from OCP.GProp import GProp_GProps
        from OCP.BRepExtrema import BRepExtrema_DistShapeShape
        from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeVertex
        from OCP.gp import gp_Pnt
        from OCP.TopAbs import TopAbs_FACE
        from OCP.TopExp import TopExp_Explorer
        from OCP.TopoDS import TopoDS_Compound
        from OCP.BRep import BRep_Builder
        solid=ocp_shape(self.patches)
        self.assertTrue(BRepCheck_Analyzer(solid).IsValid())
        prop=GProp_GProps(); BRepGProp.VolumeProperties_s(solid,prop)
        self.assertLess(abs(prop.Mass()-self.model.volume),self.model.area*.1)
        compound=TopoDS_Compound(); builder=BRep_Builder(); builder.MakeCompound(compound)
        ex=TopExp_Explorer(solid,TopAbs_FACE); count=0
        while ex.More(): builder.Add(compound,ex.Current()); count+=1; ex.Next()
        self.assertEqual(count,192)
        samples=source_samples(self.p,self.f,limit=24); samples=samples[::max(1,len(samples)//96)]
        distances=[]
        for q in samples:
            d=BRepExtrema_DistShapeShape(compound,BRepBuilderAPI_MakeVertex(gp_Pnt(*q)).Vertex())
            self.assertTrue(d.IsDone()); distances.append(d.Value())
        self.assertLess(max(distances),.1)
        print('OCP local atlas: faces',count,'volume',prop.Mass(),'mesh volume',self.model.volume,'forward max',max(distances),flush=True)

if __name__=='__main__': unittest.main()
