import unittest
import numpy as np
from test_reconstruct_organic import OrganicCAD,HAS
from freeform_tools_reconstruct_core import reconstruct
from freeform_tools_reconstruct_irregular import boundary_loop
from freeform_tools_uv_core import partition

class RegionTopology(unittest.TestCase):
    def test_loops(self):
        for cells in ({(0,0),(1,0),(0,1)}, {(0,0),(1,0),(1,1),(2,1)}, {(0,1),(1,0),(1,1),(1,2),(2,1)}):
            loop=boundary_loop(cells)
            self.assertEqual(len(set(loop)),len(loop))
            self.assertEqual(sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(loop,loop[1:]+loop[:1])),2*len(cells))
    def test_hole_and_pinch(self):
        for cells in ({(i,j) for i in range(3) for j in range(3)}-{(1,1)}, {(0,0),(1,1)}):
            with self.assertRaises(ValueError):boundary_loop(cells)

class TrimCAD(OrganicCAD):
    def trim_region(self,support,loop):
        from OCP.BRep import BRep_Tool
        from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge,BRepBuilderAPI_MakeWire,BRepBuilderAPI_MakeFace
        from OCP.GCE2d import GCE2d_MakeSegment
        from OCP.gp import gp_Pnt2d
        from OCP.BRepLib import BRepLib
        from OCP.BRepCheck import BRepCheck_Analyzer
        surf=BRep_Tool.Surface_s(support);builder=BRepBuilderAPI_MakeWire()
        for a,b in zip(loop,loop[1:]+loop[:1]):
            e=BRepBuilderAPI_MakeEdge(GCE2d_MakeSegment(gp_Pnt2d(*map(float,a)),gp_Pnt2d(*map(float,b))).Value(),surf).Edge()
            BRepLib.BuildCurve3d_s(e);builder.Add(e)
        f=BRepBuilderAPI_MakeFace(surf,builder.Wire(),True).Face();f.Orientation(support.Orientation())
        if not BRepCheck_Analyzer(f).IsValid():raise ValueError('invalid trim')
        return f
    def in_domain(self,f,u,v):
        from OCP.BRepClass import BRepClass_FaceClassifier
        from OCP.gp import gp_Pnt2d
        from OCP.TopAbs import TopAbs_IN,TopAbs_ON
        return BRepClass_FaceClassifier(f,gp_Pnt2d(float(u),float(v)),1e-8).State() in (TopAbs_IN,TopAbs_ON)

@unittest.skipUnless(HAS,'OCP unavailable')
class IrregularCAD(unittest.TestCase):
    def fixture(self,n=3,deformed=False):
        from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
        from freeform_tools_general_edit_core import Model
        c=TrimCAD();s,_=partition(c,BRepPrimAPI_MakeBox(9,9,9).Shape(),list(range(6)) if deformed else [0],n,n)
        if deformed:s,_=Model(c,s).build_modifier(lambda p:p+np.stack((.004*p[...,2]**2,0*p[...,1],0*p[...,2]),axis=-1),'test')
        ids={}
        for i,f in enumerate(c.faces(s)):
            a,b,d,e=c.bounds_uv(f);p=np.asarray([c.point(f,u,v) for u,v in ((a,d),(a,e),(b,d),(b,e))]);center=p.mean(axis=0)
            if max(abs(p[:,0]-(.004*p[:,2]**2 if deformed else 0)))<1e-6:
                ids[(int(center[1]*n/9),int(center[2]*n/9))]=i
        self.assertEqual(len(ids),n*n);return c,s,ids
    def run_region(self,c,s,ids,mask):
        names=['Face%d'%(ids[k]+1) for k in sorted(mask)]
        out,info=reconstruct(c,s,names,'organic',.02,3.,.5,1e-6)
        self.assertEqual(info['after'],len(c.faces(s))-len(mask)+1)
        self.assertIn('región irregular recortada',info['method']);self.assertFalse(c.bop_error(out));self.assertLessEqual(info['rim'],1e-6)
        print('irregular',info,flush=True)
        return out,info
    def test_l_plane(self):
        c,s,ids=self.fixture();self.run_region(c,s,ids,{(0,0),(1,0),(0,1)})
    def test_stair_plane(self):
        c,s,ids=self.fixture();self.run_region(c,s,ids,{(0,0),(1,0),(1,1),(2,1)})
    def test_cross_plane(self):
        c,s,ids=self.fixture();self.run_region(c,s,ids,{(0,1),(1,0),(1,1),(1,2),(2,1)})
    def test_curved_l(self):
        c,s,ids=self.fixture(2,True);self.run_region(c,s,ids,{(0,0),(1,0),(0,1)})
    def test_hole_rejected(self):
        c,s,ids=self.fixture()
        with self.assertRaisesRegex(ValueError,'huecos'):reconstruct(c,s,['Face%d'%(ids[k]+1) for k in ids if k!=(1,1)],'organic',.02,3.,.5,1e-6)

    def test_reverse_selection(self):
        c,s,ids=self.fixture();mask=[(0,0),(1,0),(0,1)]
        names=['Face%d'%(ids[k]+1) for k in reversed(mask)]
        out,info=reconstruct(c,s,names,'organic',.02,3.,.5,1e-6)
        self.assertEqual(info['after'],len(c.faces(s))-2);self.assertFalse(c.bop_error(out))
    def test_incorrect_trim_rejected(self):
        from unittest.mock import patch
        c,s,ids=self.fixture();names=['Face%d'%(ids[k]+1) for k in ((0,0),(1,0),(0,1))]
        with patch.object(c,'in_domain',return_value=True):
            with self.assertRaisesRegex(ValueError,'máscara de selección'):reconstruct(c,s,names,'organic',.02,3.,.5,1e-6)
