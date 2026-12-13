import math,unittest
from types import SimpleNamespace
from freeform_tools_diagnostics import with_source_diagnostic
from freeform_tools_cap_core import edit_cap
from freeform_tools_analytic_extrude_core import extend
from test_cap_edit import CapCAD,grip
from test_solid import HAS,shapes

class Diagnostic(unittest.TestCase):
    def test_original_invalid(self):
        def fail(): raise RuntimeError('SelfIntersect')
        with self.assertRaisesRegex(ValueError,'ORIGINAL no supera'):
            with_source_diagnostic(SimpleNamespace(check=lambda flag: ['C0']),fail)
    def test_result_invalid(self):
        def fail(): raise RuntimeError('SelfIntersect')
        with self.assertRaisesRegex(ValueError,'original supera BOP'):
            with_source_diagnostic(SimpleNamespace(check=lambda flag: None),fail)
    def test_original_check_raises(self):
        def fail(): raise RuntimeError('loft failed')
        def invalid(flag): raise RuntimeError('BOPAlgo_InvalidCurveOnSurface')
        with self.assertRaisesRegex(ValueError,'ORIGINAL no supera'):
            with_source_diagnostic(SimpleNamespace(check=invalid),fail)
    def test_success_no_source_check(self):
        self.assertEqual(with_source_diagnostic(None,lambda: 7),7)

if HAS:
    from OCP.gp import gp_GTrsf,gp_Pnt,gp_Vec,gp_Trsf
    from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform,BRepBuilderAPI_GTransform,BRepBuilderAPI_MakeWire,BRepBuilderAPI_MakeEdge,BRepBuilderAPI_MakeFace
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Fuse
    from OCP.BRepCheck import BRepCheck_Analyzer
    from OCP.BRepPrimAPI import BRepPrimAPI_MakePrism
    from OCP.GeomAPI import GeomAPI_Interpolate
    from OCP.TColgp import TColgp_HArray1OfPnt
    from OCP.TopAbs import TopAbs_SOLID
    from OCP.TopoDS import TopoDS
    from freeform_tools_region_math import on_station

class RecoveryCAD(CapCAD):
    def __init__(self):self.affine_calls=0;self.confirmed=0;self.loft_counts=[]
    def affine_band(self,s,axis,start,factor,shift):
        self.affine_calls+=1; t=gp_GTrsf()
        for i in range(3):
            t.SetValue(i+1,axis+1,float(i==axis)+factor*shift[i]);t.SetValue(i+1,4,-start*factor*shift[i])
        transformed=self.single(BRepBuilderAPI_GTransform(s,t,True).Shape())
        lo,hi=self.bounds(s)[axis];end=hi if factor>0 else lo;tol=max(1e-6,(hi-lo)*1e-7)
        base=next(f for f in self.faces(s) if self.is_plane(f) and on_station(self.bounds(f),axis,start,tol))
        cap=next(f for f in self.faces(s) if self.is_plane(f) and on_station(self.bounds(f),axis,end,tol))
        tr=gp_Trsf();tr.SetTranslation(gp_Vec(*shift));cap=TopoDS.Face_s(BRepBuilderAPI_Transform(cap,tr,True).Shape())
        return self.close([base if on_station(self.bounds(f),axis,start,tol) else cap if on_station(self.bounds(f),axis,end+shift[axis],tol) else f for f in self.faces(transformed)])
    def confirm_union(self,s,e,result):
        self.confirmed+=1
        ref=self.single(BRepAlgoAPI_Fuse(s,e).Shape());self.equivalent(ref,result)
    def loft_solid(self,wires):
        self.loft_counts.append(len(wires));return super().loft_solid(wires)

def spline_grip(c):
    wires=[]
    for z,a,b,x in [(0,2.4,1.8,0),(2,2.7,1.8,-.4),(4,2.1,1.7,.1),(6,2.6,1.8,-.25),(8,2.15,1.7,.2),(10,2.4,1.8,0)]:
        pts=TColgp_HArray1OfPnt(1,12)
        for i in range(12):
            t=2*math.pi*i/12;r=1+.07*math.sin(3*t)+.035*math.cos(5*t)
            pts.SetValue(i+1,gp_Pnt(x+a*r*math.cos(t),b*r*math.sin(t),z))
        interp=GeomAPI_Interpolate(pts,True,1e-8);interp.Perform()
        wires.append(BRepBuilderAPI_MakeWire(BRepBuilderAPI_MakeEdge(interp.Curve()).Edge()).Wire())
    return c.loft_solid(wires)

@unittest.skipUnless(HAS,'OCP unavailable')
class Kernel(unittest.TestCase):
    def force_affine(self,c):
        original=c.loft_solid
        def fail_five(wires):
            if len(wires)==5: c.loft_counts.append(5);raise ValueError('simulated loft failure')
            return original(wires)
        c.loft_solid=fail_five
    def select(self,c,s,z):return next(i for i,f in enumerate(c.faces(s)) if c.is_plane(f) and abs(c.cap_data(f)[0][2]-z)<1e-6)
    def test_affine_move(self):
        c=RecoveryCAD();s=grip(c);i=self.select(c,s,100);c.loft_counts=[];self.force_affine(c)
        r=edit_cap(c,s,i,11,shift=(1,0,1)); self.assertEqual(c.affine_calls,1);self.assertEqual(c.loft_counts,[5])
        j=self.select(c,r,101);p,_,a=c.cap_data(c.faces(r)[j]);self.assertAlmostEqual(p[0],1,places=5);self.assertAlmostEqual(a,c.cap_data(c.faces(s)[i])[2],places=5)
    def test_affine_inversion(self):
        c=RecoveryCAD();s=grip(c);i=self.select(c,s,100)
        with self.assertRaisesRegex(ValueError,'colapsa'):edit_cap(c,s,i,11,shift=(0,0,-12))
    def test_retry(self):
        class Retry(RecoveryCAD):
            def loft_solid(self,wires):
                if len(wires)==5: self.loft_counts.append(5);raise ValueError('simulated loft failure')
                return super().loft_solid(wires)
        c=Retry();s=grip(c);i=self.select(c,s,100);c.loft_counts=[]
        r=edit_cap(c,s,i,35,scale=.8);self.assertEqual(c.loft_counts,[5,7]);self.assertAlmostEqual(c.cap_data(c.faces(r)[self.select(c,r,100)])[2],c.cap_data(c.faces(s)[i])[2]*.64,places=4)
    def test_affine_bottom(self):
        c=RecoveryCAD();s=grip(c);i=self.select(c,s,0);c.loft_counts=[];self.force_affine(c)
        r=edit_cap(c,s,i,11,shift=(0,0,-1));self.assertEqual(c.loft_counts,[5]);self.select(c,r,-1)
    def test_mass_fallback(self):
        class Biased(RecoveryCAD):
            def prism(self,f,d): self.e=super().prism(f,d);return self.e
            def volume(self,s):return super().volume(s)*(1.003 if hasattr(self,'e') and s.IsSame(self.e) else 1)
        c=Biased();s=grip(c);r=extend(c,s,self.select(c,s,100),3);self.assertEqual(c.confirmed,1);self.select(c,r,103)
    def test_mass_fallback_requires_equivalence(self):
        class Biased(RecoveryCAD):
            def prism(self,f,d): self.e=super().prism(f,d);return self.e
            def volume(self,s):return super().volume(s)*(1.003 if hasattr(self,'e') and s.IsSame(self.e) else 1)
            def confirm_union(self,s,e,result): raise ValueError('boolean comparison failed')
        c=Biased();s=grip(c)
        with self.assertRaisesRegex(ValueError,'boolean comparison failed'):extend(c,s,self.select(c,s,100),3)
    def test_mass_large_rejected(self):
        class Biased(RecoveryCAD):
            def prism(self,f,d): self.e=super().prism(f,d);return self.e
            def volume(self,s):return super().volume(s)*(1.02 if hasattr(self,'e') and s.IsSame(self.e) else 1)
        c=Biased();s=grip(c)
        with self.assertRaisesRegex(ValueError,'diferencia'):extend(c,s,self.select(c,s,100),3)
    def test_spline_extrude(self):
        c=RecoveryCAD();s=spline_grip(c);i=self.select(c,s,10);r=extend(c,s,i,3);self.select(c,r,13);self.assertEqual(c.confirmed,1)
    def test_spline_scale(self):
        c=RecoveryCAD();s=spline_grip(c);i=self.select(c,s,10);r=edit_cap(c,s,i,35,scale=.8);self.select(c,r,10)
    def test_spline_move(self):
        c=RecoveryCAD();s=spline_grip(c);i=self.select(c,s,10);r=edit_cap(c,s,i,11,shift=(0,0,1));self.select(c,r,11);self.assertEqual(c.affine_calls,1)
