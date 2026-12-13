import math,unittest
from freeform_tools_deviation import measure,band,face_names,summarize,Sample
from test_reconstruct_irregular import TrimCAD,HAS

class MapCAD(TrimCAD):
    def deviation_boundary(self,s):
        from OCP.BRep import BRep_Builder
        from OCP.TopoDS import TopoDS_Compound
        c=TopoDS_Compound();b=BRep_Builder();b.MakeCompound(c)
        for f in self.faces(s):b.Add(c,f)
        return c
    def deviation_distance(self,target,p):
        from OCP.BRepExtrema import BRepExtrema_DistShapeShape
        from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeVertex
        from OCP.gp import gp_Pnt
        d=BRepExtrema_DistShapeShape(BRepBuilderAPI_MakeVertex(gp_Pnt(*p)).Vertex(),target)
        if not d.IsDone():raise ValueError('distance failed')
        return d.Value()
    def deviation_uv(self,f,p):
        from OCP.GeomAPI import GeomAPI_ProjectPointOnSurf
        from OCP.BRep import BRep_Tool
        from OCP.gp import gp_Pnt
        return GeomAPI_ProjectPointOnSurf(gp_Pnt(*p),BRep_Tool.Surface_s(f)).LowerDistanceParameters()

class Numbers(unittest.TestCase):
    def test_scale(self):
        self.assertEqual([band(x,1.) for x in (0,.1,.11,.25,.26,.5,.51,.75,.76,1,1.01)],[0,0,1,1,2,2,3,3,4,4,5]);self.assertRaises(ValueError,band,float('nan'),1)
    def test_stats(self):
        s=summarize([Sample('Face1',(0,0,0),(0,0,1),0),Sample('Face2',(0,0,0),(0,0,1),2)])
        self.assertEqual(s['maximum'],2);self.assertEqual(s['mean'],1);self.assertAlmostEqual(s['rms'],math.sqrt(2));self.assertEqual(s['faces'],2)
    def test_adapted_names(self):
        self.assertEqual(face_names(['Face1','Face2'],{'adaptation':{'details':{'Face2':{},'Face3':{}}}}),('Face1','Face2','Face3'))

@unittest.skipUnless(HAS,'OCP unavailable')
class Kernel(unittest.TestCase):
    def setUp(self):
        from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
        self.c=MapCAD();self.s=BRepPrimAPI_MakeBox(10,10,10).Shape()
    def top(self):return next('Face%d'%(i+1) for i,f in enumerate(self.c.faces(self.s)) if self.c.bounds(f)[2]>9.99)
    def test_identity(self):
        samples,stats=measure(self.c,self.s,self.s,[self.top()]);self.assertGreater(stats['count'],100);self.assertLess(stats['maximum'],1e-10)
    def test_interior_distance_not_zero(self):
        from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
        result=BRepPrimAPI_MakeBox(10,10,10.1).Shape();samples,stats=measure(self.c,self.s,result,[self.top()]);self.assertAlmostEqual(stats['maximum'],.1,places=8);self.assertGreater(stats['mean'],.07)
    def test_outside_distance(self):
        from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
        result=BRepPrimAPI_MakeBox(10,10,9.9).Shape();_,stats=measure(self.c,self.s,result,[self.top()]);self.assertAlmostEqual(stats['maximum'],.1,places=8);self.assertAlmostEqual(stats['mean'],.1,places=8)
    def test_budget(self):
        names=['Face%d'%i for i in range(1,7)];samples,stats=measure(self.c,self.s,self.s,names,19,100);self.assertLessEqual(len(samples),100);self.assertEqual(stats['faces'],6)
    def test_trimmed_region(self):
        from test_reconstruct_irregular import IrregularCAD
        from freeform_tools_reconstruct_core import reconstruct
        c,s,ids=IrregularCAD().fixture();names=['Face%d'%(ids[k]+1) for k in ((0,0),(0,1),(1,0))];r,info=reconstruct(c,s,names,'organic',.02,3,.5,1e-6)
        # Locate the L-shaped result; no sampling in its missing quadrant.
        original=self.c.faces(s);region=next(i for i,f in enumerate(self.c.faces(r)) if self.c.area(f)>26.9 and self.c.area(f)<27.1)
        points,stats=measure(self.c,r,r,['Face%d'%(region+1)],11)
        self.assertLess(stats['maximum'],1e-7);self.assertTrue(all(not(p.point[1]>3.00001 and p.point[2]>3.00001) for p in points))
    def test_simplified_surface(self):
        from test_simplify_surface import Simplify
        from freeform_tools_simplify_core import simplify
        c,s,name=Simplify().fixture(curved=True,elevate=True);r,info=simplify(c,s,[name]);_,stats=measure(self.c,s,r,[name],7)
        self.assertLess(stats['maximum'],1e-7);self.assertEqual(stats['faces'],1)
    def test_adapted_region(self):
        import numpy as np
        from freeform_tools_reconstruct_core import reconstruct
        c=self.c;s=self.s;fs=c.faces(s);top=next(f for f in fs if c.bounds(f)[2]>9.99)
        heights=[0.,.12,.18,0.];patches=[]
        for j in range(3):
            p=np.array([[[10*(j+i/3)/3,10*k/4,10+((1-i/3)*heights[j]+i/3*heights[j+1])*(1 if k==2 else 0)] for k in range(5)] for i in range(4)])
            patches.append(c.make_relief_patch(top,p,[0,1],[4,4],[0,1],[5,5],3,4,None))
        s=c.sew([f for f in fs if not c.same(f,top)]+patches)
        names=sorted(['Face%d'%(i+1) for i,f in enumerate(c.faces(s)) if c.bounds(f)[2]>9.99],key=lambda name:c.bounds(c.faces(s)[int(name[4:])-1])[0])
        r,info=reconstruct(c,s,names[:2],'organic',.02,3,.5,1e-6,False,True)
        self.assertIsNotNone(info['adaptation']);points,stats=measure(c,s,r,face_names(names[:2],info),7)
        self.assertEqual(stats['faces'],3);self.assertGreater(stats['maximum'],1e-6);self.assertLess(stats['maximum'],.02)
        print('MAP ADAPTATION',stats,flush=True)
    def test_rescue_missed_extremum(self):
        from unittest.mock import patch
        with patch.object(self.c,'deviation_distance',return_value=3.):
            _,stats=measure(self.c,self.s,self.s,[self.top()],7)
        self.assertLess(stats['maximum'],1e-8);self.assertEqual(stats['refined'],stats['count'])
    def test_invalid_distance(self):
        from unittest.mock import patch
        with patch.object(self.c,'deviation_distance',return_value=float('nan')):
            with self.assertRaises(ValueError):measure(self.c,self.s,self.s,[self.top()])
