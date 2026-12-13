import unittest
import numpy as np
from test_reconstruct_organic import OrganicCAD,HAS
from freeform_tools_simplify_core import simplify,count
if HAS:
    from OCP.BRepAdaptor import BRepAdaptor_Surface
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox,BRepPrimAPI_MakeCylinder
    from OCP.GeomAbs import GeomAbs_BSplineSurface
    from OCP.BRepCheck import BRepCheck_Analyzer
    from freeform_tools_uv_core import partition
class SimplifyCAD(OrganicCAD):
    def remove_redundant_knots(self,f,bounds,tol):
        s=BRepAdaptor_Surface(f).BSpline().Copy();s.Segment(*bounds);changed=False
        for axis in ('U','V'):
            nk=getattr(s,'Nb'+axis+'Knots');mult=getattr(s,axis+'Multiplicity');remove=getattr(s,'Remove'+axis+'Knot')
            for i in range(nk()-1,1,-1):
                for target in range(mult(i)):
                    try:
                        if remove(i,target,tol):changed=True;break
                    except Exception:continue
        if not changed:return None
        q=BRepBuilderAPI_MakeFace(s,1e-7).Face();q.Orientation(f.Orientation());return q

@unittest.skipUnless(HAS,'OCP unavailable')
class Simplify(unittest.TestCase):
    def fixture(self,curved=False,elevate=False):
        c=SimplifyCAD();s=BRepPrimAPI_MakeBox(10,10,10).Shape();fs=c.faces(s);f=fs[0]
        a,b,d,e=c.bounds_uv(f);p=np.array([[c.point(f,a+(b-a)*u,d+(e-d)*v) for v in np.linspace(0,1,4)] for u in np.linspace(0,1,4)])
        if curved:p[1:3,1:3,0]-=.3
        q=c.make_relief_patch(f,p,[a,b],[4,4],[d,e],[4,4],3,3,None)
        surf=BRepAdaptor_Surface(q).BSpline().Copy()
        if elevate:surf.IncreaseDegree(8,8)
        for x in np.linspace(a,b,10)[1:-1]:surf.InsertUKnot(float(x),1,1e-12)
        for x in np.linspace(d,e,10)[1:-1]:surf.InsertVKnot(float(x),1,1e-12)
        g=BRepBuilderAPI_MakeFace(surf,1e-7).Face();g.Orientation(f.Orientation());s=c.sew_organic([g]+fs[1:],1e-6)
        name=next('Face%d'%(i+1) for i,h in enumerate(c.faces(s)) if BRepAdaptor_Surface(h).GetType()==GeomAbs_BSplineSurface)
        return c,s,name
    def test_native(self):
        c,s,name=self.fixture();out,i=simplify(c,s,[name]);print('NATIVE',i,flush=True)
        self.assertEqual(i['before'],(12,12));self.assertEqual(i['after'],(4,4));self.assertEqual(i['faces'],6);self.assertFalse(c.bop_error(out));self.assertLess(i['rim'],1e-6)
    def test_compact(self):
        c,s,name=self.fixture();c.remove_redundant_knots=lambda *args:None
        out,i=simplify(c,s,[name]);print('COMPACT',i,flush=True);self.assertEqual(i['after'],(4,4));self.assertFalse(c.bop_error(out))
    def test_curved_degree_reduction(self):
        c,s,name=self.fixture(curved=True,elevate=True);out,i=simplify(c,s,[name]);print('CURVED DEGREE',i,flush=True)
        self.assertEqual(i['degree_before'],(8,8));self.assertEqual(i['degree_after'],(3,3));self.assertEqual(i['after'],(4,4));self.assertFalse(c.bop_error(out))
    def test_selection_reject(self):
        c,s,name=self.fixture()
        for names in ([],[name,name],['Face0'],['Edge1']):
            with self.assertRaises(ValueError):simplify(c,s,names)
    def test_rim_reject(self):
        c,s,name=self.fixture();orig=c.point
        # Independently reject a geometrically shifted candidate.
        from freeform_tools_simplify_core import measure
        f=c.faces(s)[int(name[4:])-1];a,b,d,e=c.bounds_uv(f)
        p=np.array([[np.array(orig(f,a+(b-a)*u,d+(e-d)*v))+[.01,0,0] for v in np.linspace(0,1,4)] for u in np.linspace(0,1,4)])
        g=c.make_relief_patch(f,p,[a,b],[4,4],[d,e],[4,4],3,3,None)
        old=c.native_relief_data(f,c.bounds_uv(f));new=c.native_relief_data(g,c.bounds_uv(g));error,rim,ang,n=measure(c,f,g,old,new,c.bounds_uv(f));self.assertGreater(rim,1e-6)
    def test_no_reduction(self):
        c,s,name=self.fixture();out,i=simplify(c,s,[name]);f=next(j for j,h in enumerate(c.faces(out)) if BRepAdaptor_Surface(h).GetType()==GeomAbs_BSplineSurface)
        with self.assertRaisesRegex(ValueError,'No se encontró'):simplify(c,out,['Face%d'%(f+1)])
