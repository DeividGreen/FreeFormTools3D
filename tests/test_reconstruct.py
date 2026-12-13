import unittest
import numpy as np
from test_curved_local import CAD as Adapter,HAS
from freeform_tools_reconstruct_core import reconstruct,selected
from freeform_tools_uv_core import partition
if HAS:
    from OCP.ShapeUpgrade import ShapeUpgrade_UnifySameDomain
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox,BRepPrimAPI_MakeCylinder
    from OCP.GeomAbs import GeomAbs_Cylinder
    from OCP.BRepAdaptor import BRepAdaptor_Surface
class CAD(Adapter):
    def topology_key(self,s):return hash(s)
    def orientation_sign(self,f):
        from OCP.TopAbs import TopAbs_FORWARD,TopAbs_REVERSED
        return {TopAbs_FORWARD:1,TopAbs_REVERSED:-1}.get(f.Orientation())
    def unify(self,s,keep):
        u=ShapeUpgrade_UnifySameDomain(s,False,True,False);u.SetSafeInputMode(True);u.SetLinearTolerance(1e-7);u.SetAngularTolerance(1e-7)
        for e in keep:u.KeepShape(e)
        u.Build();return u.Shape()
class ValidationCopy:
    """FreeCAD-like façade for the actual equivalence routine, using OCCT."""
    def __init__(self,s,null_empty=False):self.s=s;self.null_empty=null_empty
    @property
    def Volume(self):return CAD().volume(self.s) if not self.s.IsNull() else 0.
    @property
    def Solids(self):
        from test_uv_general import shapes
        from OCP.TopAbs import TopAbs_SOLID
        return [] if self.s.IsNull() else shapes(self.s,TopAbs_SOLID)
    def isNull(self):return self.s.IsNull()
    def isValid(self):
        from OCP.BRepCheck import BRepCheck_Analyzer
        return not self.isNull() and BRepCheck_Analyzer(self.s).IsValid()
    def removeSplitter(self):
        op=ShapeUpgrade_UnifySameDomain(self.s,True,True,False);op.SetSafeInputMode(True);op.Build();return ValidationCopy(op.Shape(),self.null_empty)
    def cut(self,b):
        from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut
        from OCP.TopoDS import TopoDS_Shape
        r=BRepAlgoAPI_Cut(self.s,b.s);r.Build()
        if not r.IsDone():raise ValueError('boolean failed')
        q=ValidationCopy(r.Shape(),self.null_empty)
        return ValidationCopy(TopoDS_Shape()) if self.null_empty and not q.Solids else q
    def common(self,b):
        from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
        r=BRepAlgoAPI_Common(self.s,b.s);r.Build()
        if not r.IsDone():raise ValueError('common failed')
        return ValidationCopy(r.Shape())

class RefinedCAD(CAD):
    def equivalent(self,a,b):
        from freeform_tools_reconstruct_core import equivalent_refined
        equivalent_refined(ValidationCopy(a,True),ValidationCopy(b,True))

@unittest.skipUnless(HAS,'OCP unavailable')
class Kernel(unittest.TestCase):
    def setUp(self):self.c=CAD()
    def names(self,s,fs):return ['Face%d'%(i+1) for i in fs]
    def test_dense_local_exact(self):
        c=RefinedCAD();s,_=partition(c,BRepPrimAPI_MakeBox(10,10,10).Shape(),list(range(6)),6,6)
        fs=c.faces(s);a=[]
        for i,f in enumerate(fs):
            b=c.bounds(f)
            if max(abs(b[j]) for j in (0,3))<1e-8 and b[1]>=3.333333-1e-6 and b[4]<=6.666667+1e-6 and b[2]>=3.333333-1e-6 and b[5]<=6.666667+1e-6:a.append(i)
        self.assertEqual(len(a),4)
        r,i=reconstruct(c,s,self.names(s,a));self.assertEqual(i['after'],213);self.assertFalse(c.bop_error(r));print('dense exact',i)
    def test_refined_cylinder(self):
        c=RefinedCAD();s,_=partition(c,BRepPrimAPI_MakeCylinder(4,10).Shape(),[0],4,2)
        r,i=reconstruct(c,s,['Face1','Face2','Face3','Face4']);self.assertEqual(i['after'],7);self.assertFalse(c.bop_error(r))
    def test_reject_equal_volume_different_solid(self):
        from OCP.gp import gp_Pnt
        from freeform_tools_reconstruct_core import equivalent_refined
        a=BRepPrimAPI_MakeBox(10,10,10).Shape();b=BRepPrimAPI_MakeBox(gp_Pnt(1,0,0),10,10,10).Shape()
        with self.assertRaises(ValueError):equivalent_refined(ValidationCopy(a,True),ValidationCopy(b,True))
    def test_rational_successive(self):
        from OCP.BRepBuilderAPI import BRepBuilderAPI_NurbsConvert
        c=self.c;s,_=partition(c,BRepPrimAPI_MakeCylinder(4,10).Shape(),[0],4,3)
        s=BRepBuilderAPI_NurbsConvert(s,True).Shape()
        r,i=reconstruct(c,s,['Face1','Face2'],'fit');self.assertEqual(i['after'],13);self.assertEqual(i['method'],'nudos NURBS')
        ids=[]
        for j,f in enumerate(c.faces(r)):
            b=c.bounds(f)
            if b[0]>-1e-5 and b[1]>-1e-5 and b[3]>3.99 and b[4]>3.99:ids.append(j)
        self.assertEqual(len(ids),2)
        r2,i=reconstruct(c,r,self.names(r,ids),'fit');self.assertEqual(i['after'],12);self.assertLess(i['rim'],4e-8);self.assertFalse(c.bop_error(r2));print('successive NURBS',i)
    def test_loft_high_degree(self):
        from test_cap_edit import grip,CapCAD
        c=self.c;s=grip(CapCAD());s,_=partition(c,s,[i for i,f in enumerate(c.faces(s)) if not c.planar(f)],4,4)
        r,i=reconstruct(c,s,['Face1','Face13'],'fit');self.assertEqual(i['after'],17);self.assertEqual(i['method'],'nudos NURBS');self.assertLess(i['rim'],4e-8);self.assertFalse(c.bop_error(r));print('loft',i)
    def test_exact_plane(self):
        c=self.c;s,_=partition(c,BRepPrimAPI_MakeBox(10,10,10).Shape(),[0],2,2)
        fs=c.faces(s);a=[i for i,f in enumerate(fs) if all(abs(c.bounds(f)[j])<1e-8 for j in (0,3))];self.assertEqual(len(a),4)
        r,i=reconstruct(c,s,self.names(s,a));self.assertEqual(i['after'],6);self.assertFalse(c.bop_error(r));print('plane',i)
    def test_exact_cylinder(self):
        c=self.c;s,_=partition(c,BRepPrimAPI_MakeCylinder(4,10).Shape(),[0],4,2)
        a=[i for i,f in enumerate(c.faces(s)) if BRepAdaptor_Surface(f).GetType()==GeomAbs_Cylinder];self.assertEqual(len(a),8)
        a=a[:2];r,i=reconstruct(c,s,self.names(s,a));self.assertEqual(i['after'],len(c.faces(s))-1);print('cylinder',i)
    def test_exact_four_cylinder(self):
        c=self.c;s,_=partition(c,BRepPrimAPI_MakeCylinder(4,10).Shape(),[0],4,2)
        r,i=reconstruct(c,s,['Face1','Face2','Face3','Face4']);self.assertEqual(i['after'],7)
        self.assertAlmostEqual(c.volume(s),c.volume(r),places=7)
    def test_fit_curved_deformed(self):
        from freeform_tools_general_edit_core import Model
        c=self.c;s,_=partition(c,BRepPrimAPI_MakeCylinder(4,10).Shape(),[0],4,2)
        m=Model(c,s);r,_=m.build_modifier(lambda p:p+np.stack((.004*p[...,2]**2,0*p[...,1],0*p[...,2]),axis=-1),'test')
        self.assertFalse(any(c.planar(f) for f in c.faces(r)[:2]))
        out,info=reconstruct(c,r,['Face1','Face2'],'fit');self.assertEqual(info['after'],9);self.assertLessEqual(info['rim'],4e-8);self.assertFalse(c.bop_error(out));print('curved fit',info)
    def test_reject_corner(self):
        c=self.c;s=BRepPrimAPI_MakeBox(10,10,10).Shape()
        for mode in ('exact','fit'):
            with self.assertRaises(ValueError):reconstruct(c,s,['Face1','Face3'],mode)
    def test_reject_disconnected(self):
        c=self.c;s=BRepPrimAPI_MakeBox(10,10,10).Shape()
        with self.assertRaisesRegex(ValueError,'conectada'):reconstruct(c,s,['Face1','Face2'])
    def test_fit_deformed(self):
        from freeform_tools_general_edit_core import Model
        c=self.c;s,_=partition(c,BRepPrimAPI_MakeBox(10,10,10).Shape(),list(range(6)),2,2)
        m=Model(c,s);r,_=m.build_modifier(lambda p:p+np.stack((.004*p[...,2]**2,0*p[...,1],0*p[...,2]),axis=-1),'test')
        from freeform_tools_crease_core import adjacent
        from freeform_tools_reconstruct_core import _pair
        fs=c.faces(r)
        for e in c.edges(r):
            fa=adjacent(c,r,e)
            if len(fa)!=2:continue
            try:_pair(c,*fa,e)
            except ValueError:continue
            ids=[next(i for i,f in enumerate(fs) if c.same(f,g)) for g in fa]
            out,info=reconstruct(c,r,self.names(r,ids),'fit');self.assertEqual(info['after'],23);self.assertFalse(c.bop_error(out));print('fit',info);return
        self.fail('no compatible pair')
class Dispatch(unittest.TestCase):
    def test_resources(self):
        import os
        from types import SimpleNamespace as NS
        from test_shortcuts import load,BASE
        cls=load('freeform_tools_reconstruct.py','ReconstructCommand',dict(os=os,common=NS(ICONS=str(BASE/'Resources/icons'))));r=cls().GetResources();self.assertEqual(r['Accel'],'J, W');self.assertTrue((BASE/'Resources/icons/reconstruct.svg').exists())

class SideCoverage(unittest.TestCase):
    def test_segmented_side(self):
        from freeform_tools_reconstruct_core import _mapping,_side_coverage
        class Fake:
            def bounds_uv(self,f):return 0,1,0,1
            def edge_uv(self,f,e,t):return [(1,x) for x in np.linspace(*e,len(t))]
        c=Fake();m=_mapping(None,c,0)
        self.assertTrue(_side_coverage(c,None,m,[(0,.3),(.3,1)],1))
        self.assertFalse(_side_coverage(c,None,m,[(0,.3),(.4,1)],1))
