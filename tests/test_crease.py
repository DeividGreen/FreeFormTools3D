import unittest
from unittest.mock import patch
from freeform_tools_crease_core import blend,selection,angle,adjacent,radii_factors
from test_curved_local import CAD,HAS
if HAS:
    from OCP.BRepFilletAPI import BRepFilletAPI_MakeFillet
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox,BRepPrimAPI_MakeCylinder
    from OCP.BRepAdaptor import BRepAdaptor_Curve
    from OCP.GeomAbs import GeomAbs_Circle,GeomAbs_Line
    from OCP.BRepCheck import BRepCheck_Analyzer
    from OCP.TopAbs import TopAbs_SOLID,TopAbs_SHELL
    from test_solid import shapes
    from freeform_tools_uv_core import partition
    from freeform_tools_curved_local_core import inset,extrude,cells
class KernelCAD(CAD):
    def basic(self,s):
        if s.IsNull() or not BRepCheck_Analyzer(s).IsValid() or len(shapes(s,TopAbs_SOLID))!=1 or len(shapes(s,TopAbs_SHELL))!=1 or self.volume(s)<=1e-9:raise ValueError('invalid solid')
    def fillet(self,s,ids,r):
        maker=BRepFilletAPI_MakeFillet(s)
        for i in ids:maker.Add(r,self.edges(s)[i])
        maker.Build()
        if not maker.IsDone():raise ValueError('fillet not done')
        return maker.Shape()
    def fillet_variable(self,s,index,r1,r2):
        maker=BRepFilletAPI_MakeFillet(s);maker.Add(r1,r2,self.edges(s)[index]);maker.Build()
        if not maker.IsDone():raise ValueError('variable fillet not done')
        return maker.Shape()
@unittest.skipUnless(HAS,'OCP unavailable')
class Kernel(unittest.TestCase):
    def setUp(self):self.c=KernelCAD()
    def test_box_edge(self):
        s=BRepPrimAPI_MakeBox(10,12,15).Shape();r,i=blend(self.c,s,['Edge1'],1.);self.assertEqual(i['radius'],1.);self.assertLess(self.c.volume(r),self.c.volume(s));self.assertFalse(self.c.bop_error(r));print('box',i)
    def test_cylinder_rim(self):
        s=BRepPrimAPI_MakeCylinder(4,10).Shape();names=['Edge%d'%(i+1) for i,e in enumerate(self.c.edges(s)) if BRepAdaptor_Curve(e).GetType()==GeomAbs_Circle];r,i=blend(self.c,s,names,.8);self.assertEqual(len(i['selected']),2);self.assertFalse(self.c.bop_error(r));print('rims',i)
        tang=[angle(self.c,adjacent(self.c,r,e),e) for e in self.c.edges(r)];print('tangent angles',tang);self.assertLess(max(a for a in tang if a is not None),.01)
    def test_adaptive(self):
        s=BRepPrimAPI_MakeBox(10,10,10).Shape()
        with self.assertRaises(ValueError):blend(self.c,s,['Face1'],12.)
        r,i=blend(self.c,s,['Face1'],12.,adaptive=True);self.assertLess(i['radius'],12.);self.assertGreater(i['attempts'],1);self.assertFalse(self.c.bop_error(r));print('adaptive',i)
    def test_variable_box(self):
        s=BRepPrimAPI_MakeBox(10,12,15).Shape();v=self.c.volume(s)
        a,ia=blend(self.c,s,['Edge1'],.5,end_radius=2.)
        b,ib=blend(self.c,s,['Edge1'],2.,end_radius=.5)
        lo,_=blend(self.c,s,['Edge1'],.5);hi,_=blend(self.c,s,['Edge1'],2.)
        self.assertLess(self.c.volume(hi),self.c.volume(a));self.assertLess(self.c.volume(a),self.c.volume(lo));self.assertFalse(self.c.bop_error(b))
        self.assertEqual((ia['radius'],ia['end_radius']),(.5,2.));self.assertEqual((ib['radius'],ib['end_radius']),(2.,.5));self.assertAlmostEqual(self.c.volume(s),v)
        print('variable box volumes',self.c.volume(hi),self.c.volume(a),self.c.volume(lo))
    def test_taper_variable_succeeds_where_constant_fails(self):
        from OCP.BRepBuilderAPI import BRepBuilderAPI_MakePolygon,BRepBuilderAPI_MakeFace
        from OCP.BRepPrimAPI import BRepPrimAPI_MakePrism
        from OCP.gp import gp_Pnt,gp_Vec
        p=BRepBuilderAPI_MakePolygon()
        for x,y in [(0,0),(10,0),(10,4),(0,1)]:p.Add(gp_Pnt(x,y,0))
        p.Close();s=BRepPrimAPI_MakePrism(BRepBuilderAPI_MakeFace(p.Wire()).Face(),gp_Vec(0,0,5)).Shape()
        idx=next(i for i,e in enumerate(self.c.edges(s)) if all(abs(a[1])<1e-8 and abs(a[2]-5)<1e-8 for a in self.c.edge_samples(e,[0.,1.])) and abs(self.c.edge_samples(e,[0,1])[0][0]-self.c.edge_samples(e,[0,1])[1][0])>9)
        names=['Edge%d'%(idx+1)]
        with self.assertRaises(ValueError):blend(self.c,s,names,4.)
        r,i=blend(self.c,s,names,.3,end_radius=4.);self.assertFalse(self.c.bop_error(r));self.assertEqual(i['end_radius'],4.);print('taper',i)
    def test_variable_selection(self):
        s=BRepPrimAPI_MakeBox(10,10,10).Shape()
        for names in (['Face1'],['Edge1','Edge2']):
            with self.assertRaisesRegex(ValueError,'sola arista'):blend(self.c,s,names,1.,end_radius=2.)
        c=BRepPrimAPI_MakeCylinder(4,10).Shape();idx=next(i for i,e in enumerate(self.c.edges(c)) if BRepAdaptor_Curve(e).GetType()==GeomAbs_Circle)
        with self.assertRaisesRegex(ValueError,'extremos distintos'):blend(self.c,c,['Edge%d'%(idx+1)],1.,end_radius=.5)
        for x in (0,-1,float('nan')):
            with self.assertRaises(ValueError):blend(self.c,s,['Edge1'],1.,end_radius=x)
    def test_variable_adaptive(self):
        s=BRepPrimAPI_MakeBox(10,10,10).Shape()
        r,i=blend(self.c,s,['Edge1'],18.,adaptive=True,end_radius=36.)
        self.assertLess(i['radius'],18.);self.assertAlmostEqual(i['end_radius']/i['radius'],2.);self.assertFalse(self.c.bop_error(r))
        print('variable adaptive',i)
    def test_extended_search(self):
        s=BRepPrimAPI_MakeBox(10,10,10).Shape()
        self.assertEqual(len(radii_factors(True,True)),8);self.assertEqual(radii_factors(True,True)[-1],.015625)
        with self.assertRaises(ValueError):blend(self.c,s,['Edge1'],100.,adaptive=True)
        r,i=blend(self.c,s,['Edge1'],100.,adaptive=True,extended=True);self.assertGreater(i['attempts'],5);self.assertFalse(self.c.bop_error(r));print('extended',i)
    def test_rebalance_candidates(self):
        from freeform_tools_crease_core import radius_candidates
        old=list(radius_candidates(.00001,.3,True,True))
        self.assertEqual(len(old),8);self.assertTrue(all(not c[3] for c in old))
        new=list(radius_candidates(.00001,.3,True,True,True))
        self.assertLessEqual(len(new),14);self.assertEqual(new[0],old[0]);self.assertEqual(new[1],(.015,.3,1.,True))
        reverse=list(radius_candidates(.3,.00001,True,True,True));self.assertEqual(reverse[1],(.3,.015,1.,True))
        self.assertEqual(list(radius_candidates(.00001,.3,False,True,True)),old[:1])
        self.assertEqual(list(radius_candidates(1.,None,True,True,True)),list(radius_candidates(1.,None,True,True)))
    def test_rebalance_opt_in(self):
        s=BRepPrimAPI_MakeBox(10,10,10).Shape();native=self.c.fillet_variable
        def fail_tiny(shape,index,r1,r2):
            if min(r1,r2)<.01:raise ValueError('tiny endpoint')
            return native(shape,index,r1,r2)
        with patch.object(self.c,'fillet_variable',side_effect=fail_tiny):
            with self.assertRaisesRegex(ValueError,'extremo casi nulo'):blend(self.c,s,['Edge1'],.00001,.1,True,.3)
            r,i=blend(self.c,s,['Edge1'],.00001,.1,True,.3,False,True)
        self.assertTrue(i['rebalanced']);self.assertEqual(i['radius'],.015);self.assertEqual(i['end_radius'],.3);self.assertEqual(i['attempts'],2);self.assertFalse(self.c.bop_error(r))
    def test_smooth_ignored(self):
        s=partition(self.c,BRepPrimAPI_MakeCylinder(4,10).Shape(),[0],4,3)[0];i=next(i for i,f in enumerate(self.c.faces(s)) if not self.c.planar(f) and all(angle(self.c,adjacent(self.c,s,e),e)<.01 for e in self.c.face_edges(f)))
        with self.assertRaisesRegex(ValueError,'No hay crestas'):selection(self.c,s,['Face%d'%(i+1)])
    def test_curved_extrusion(self):
        s=partition(self.c,BRepPrimAPI_MakeCylinder(4,10).Shape(),[0],4,2)[0];q=inset(self.c,s,0,.6);b=cells(self.c,self.c.faces(s)[0],.6)[4];index=next(i for i,f in enumerate(self.c.faces(q)) if not self.c.planar(f) and max(abs(x-y) for x,y in zip(self.c.bounds_uv(f),b))<1e-6);ex=extrude(self.c,q,index,.5)
        errors=[]
        for i,e in enumerate(self.c.edges(ex)):
            if BRepAdaptor_Curve(e).GetType()==GeomAbs_Line:continue
            p=self.c.edge_samples(e,[.5])[0]
            if not (.1<p[2]<9.9 and (p[0]**2+p[1]**2)**.5>4.1):continue
            x=angle(self.c,adjacent(self.c,ex,e),e)
            if x is None or x<15:continue
            try:r,info=blend(self.c,ex,['Edge%d'%(i+1)],.08);self.assertFalse(self.c.bop_error(r));print('curved extrusion',info);rv,iv=blend(self.c,ex,['Edge%d'%(i+1)],.03,end_radius=.08);self.assertFalse(self.c.bop_error(rv));print('variable curved extrusion',iv);return
            except ValueError as exc:errors.append(str(exc))
        self.fail(str(errors))
    def test_invalid_selection(self):
        s=BRepPrimAPI_MakeBox(10,10,10).Shape()
        for names in ([],['Vertex1'],['Edge100']):
            with self.assertRaises(ValueError):selection(self.c,s,names)
    def test_bop_rejection(self):
        s=BRepPrimAPI_MakeBox(10,10,10).Shape()
        with patch.object(self.c,'bop_error',return_value='bad'):
            with self.assertRaisesRegex(ValueError,'original no supera'):blend(self.c,s,['Edge1'],1)

class Dispatch(unittest.TestCase):
    def test_resources(self):
        import os
        from pathlib import Path
        from types import SimpleNamespace as NS
        from test_shortcuts import load,BASE
        cls=load('freeform_tools_crease.py','CreaseCommand',dict(os=os,common=NS(ICONS=str(BASE/'Resources/icons'))))
        r=cls().GetResources();self.assertEqual(r['Accel'],'J, Q');self.assertTrue(Path(r['Pixmap']).exists())
    def test_command(self):
        from types import SimpleNamespace as NS
        from unittest.mock import Mock
        from test_shortcuts import load
        gui=Mock();gui.Control.activeDialog.return_value=False;sel=NS(Object=object(),SubElementNames=['Edge1']);common=NS(SESSION=None,selected_one=lambda:sel);panel=Mock();factory=Mock(return_value=panel);msg=Mock()
        cls=load('freeform_tools_crease.py','CreaseCommand',dict(Gui=gui,common=common,CreasePanel=factory,message=msg,report=Mock()));cls().Activated();factory.assert_called_once_with(sel.Object,sel.SubElementNames);gui.Control.showDialog.assert_called_once_with(panel);panel.activate.assert_called_once();msg.assert_not_called()
