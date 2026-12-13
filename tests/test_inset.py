import math,unittest
from freeform_tools_inset_core import inset_ring,inset,recess
from freeform_tools_solid_math import dot,cross,sub,norm,normal,edges,planar_convex,loop_from_edges,validate_base
from test_solid import HAS,shapes
from test_analytic_extrude import Adapter
from test_region import plate

class Math(unittest.TestCase):
    def test_rectangle(self):
        p=[(0,0,0),(30,0,0),(30,20,0),(0,20,0)]
        self.assertEqual(inset_ring(p,3),[(3,3,0),(27,3,0),(27,17,0),(3,17,0)])
    def test_trapezoid_offset(self):
        p=[(0,0,0),(30,0,0),(22,18,0),(7,18,0)]
        q=inset_ring(p,2); n=normal(p,tuple(range(4)))
        for i,j in edges(tuple(range(4))):
            v=sub(p[j],p[i]); inward=cross(n,tuple(x/norm(v) for x in v))
            self.assertAlmostEqual(dot(sub(q[i],p[i]),inward),2)
            self.assertAlmostEqual(dot(sub(q[j],p[i]),inward),2)
    def test_reversed_tilted(self):
        p=[(0,0,0),(10,0,0),(10,6,8),(0,6,8)][::-1]
        q=inset_ring(p,2); self.assertTrue(planar_convex(q,tuple(range(4))))
        self.assertAlmostEqual(math.dist(q[0],q[1]),6)
        self.assertAlmostEqual(math.dist(q[1],q[2]),6)
    def test_excess(self):
        p=[(0,0,0),(30,0,0),(30,20,0),(0,20,0)]
        for d in (0,-1,10,11,100,float('nan')):
            with self.assertRaises(ValueError): inset_ring(p,d)
    def test_concavity(self):
        with self.assertRaises(ValueError): inset_ring([(0,0,0),(5,0,0),(2,2,0),(5,5,0),(0,5,0)],.1)

if HAS:
    from OCP.gp import gp_Pnt,gp_Vec
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakePolygon,BRepBuilderAPI_MakeFace
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox,BRepPrimAPI_MakePrism,BRepPrimAPI_MakeCylinder
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Common,BRepAlgoAPI_Cut
    from OCP.BRepCheck import BRepCheck_Analyzer
    from OCP.TopAbs import TopAbs_EDGE,TopAbs_VERTEX,TopAbs_FACE
    from OCP.TopoDS import TopoDS
    from OCP.BRep import BRep_Tool
    from OCP.BRepAdaptor import BRepAdaptor_Curve,BRepAdaptor_Surface
    from OCP.GeomAbs import GeomAbs_Cylinder
    from freeform_tools_analytic_extrude_core import plane_member,extend

class InsetCAD(Adapter):
    def polygon(self,p):
        w=BRepBuilderAPI_MakePolygon()
        for q in p: w.Add(gp_Pnt(*q))
        w.Close(); return BRepBuilderAPI_MakeFace(w.Wire()).Face()
    def reversed(self,f): return TopoDS.Face_s(f.Reversed())
    def contained(self,source,tool,expected):
        c=self.common(source,tool)
        if c.IsNull() or not BRepCheck_Analyzer(c).IsValid() or not math.isclose(self.volume(c),expected,rel_tol=2e-6,abs_tol=1e-6): raise ValueError('outside')
    def entrance_contact_only(self,f,tool,origin,n):
        c=self.common(f,tool)
        if c.IsNull(): return
        if not BRepCheck_Analyzer(c).IsValid(): raise ValueError('invalid common')
        p=self.points(c)
        for e in shapes(c,TopAbs_EDGE):
            a=BRepAdaptor_Curve(TopoDS.Edge_s(e)); p.extend(a.Value(a.FirstParameter()+(a.LastParameter()-a.FirstParameter())*i/8).Coord() for i in range(9))
        if shapes(c,TopAbs_FACE) or (p and not plane_member(p,origin,n)): raise ValueError('contact')
    def contour(self,f):
        p=self.points(f)
        pairs=[tuple(p.index(q) for q in self.points(e)) for e in shapes(f,TopAbs_EDGE)]
        return [p[i] for i in loop_from_edges(pairs)]

@unittest.skipUnless(HAS,'OCP not installed')
class Kernel(unittest.TestCase):
    def setUp(self): self.c=InsetCAD(); self.s=self.c.box((0,0,0),(20,20,20))
    def cap(self,s,z,area=None):
        return next(i for i,f in enumerate(self.c.faces(s)) if self.c.is_plane(f) and all(abs(p[2]-z)<1e-6 for p in self.c.points(f)) and (area is None or abs(self.c.cap_data(f)[2]-area)<1e-6))
    def ins(self,s,i,d): return inset(self.c,s,i,self.c.contour(self.c.faces(s)[i]),d)
    def test_inset_cube(self):
        s=self.ins(self.s,self.cap(self.s,20),3)
        self.assertEqual((len(self.c.faces(s)),len(shapes(s,TopAbs_EDGE)),len(shapes(s,TopAbs_VERTEX))),(10,20,12))
        self.assertAlmostEqual(self.c.volume(s),8000)
        self.cap(s,20,196)
    def test_recess_cube(self):
        s=self.ins(self.s,self.cap(self.s,20),3); s=recess(self.c,s,self.cap(s,20,196),5)
        self.assertEqual((len(self.c.faces(s)),len(shapes(s,TopAbs_EDGE)),len(shapes(s,TopAbs_VERTEX))),(14,28,16))
        self.assertAlmostEqual(self.c.volume(s),7020); self.cap(s,15,196)
        p=self.c.points(s); loops=[tuple(p.index(q) for q in self.c.contour(f)) for f in self.c.faces(s)]; validate_base(p,loops)
    def test_positive_after_inset(self):
        s=self.ins(self.s,self.cap(self.s,20),3); s=extend(self.c,s,self.cap(s,20,196),5)
        self.assertAlmostEqual(self.c.volume(s),8980); self.cap(s,25,196)
    def test_bottom(self):
        s=self.ins(self.s,self.cap(self.s,0),3); s=recess(self.c,s,self.cap(s,0,196),5)
        self.assertAlmostEqual(self.c.volume(s),7020); self.cap(s,5,196)
    def test_repeated(self):
        s=self.ins(self.s,self.cap(self.s,20),3); s=recess(self.c,s,self.cap(s,20,196),5); s=self.ins(s,self.cap(s,15,196),2)
        s=recess(self.c,s,self.cap(s,15,100),4); self.assertAlmostEqual(self.c.volume(s),6620)
    def test_excessive_depth(self):
        s=self.ins(self.s,self.cap(self.s,20),3)
        for depth in (20,21,0):
            with self.assertRaises((ValueError,AssertionError)): recess(self.c,s,self.cap(s,20,196),depth)
    def test_full_face_rejected(self):
        with self.assertRaises((ValueError,AssertionError)): recess(self.c,self.s,self.cap(self.s,20),5)
    def test_hexagon(self):
        p=[(10*math.cos(i*math.pi/3),10*math.sin(i*math.pi/3),0) for i in range(6)]
        s=self.c.prism(self.c.polygon(p),(0,0,20)); before=self.c.volume(s); s=self.ins(s,self.cap(s,20),2)
        self.assertEqual(len(self.c.faces(s)),14); self.assertAlmostEqual(self.c.volume(s),before)
    def test_analytic_surfaces_preserved(self):
        s=plate(); i=next(i for i,f in enumerate(self.c.faces(s)) if self.c.is_plane(f) and len(self.c.points(f))==4 and abs(self.c.cap_data(f)[1][1])>.99)
        s=self.ins(s,i,1)
        self.assertEqual(sum(BRepAdaptor_Surface(f).GetType()==GeomAbs_Cylinder for f in self.c.faces(s)),4)
    def test_internal_hole_rejected(self):
        # Crosswise tunnel under an otherwise intact top face.
        from OCP.gp import gp_Ax2,gp_Dir
        tube=BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(-1,10,10),gp_Dir(1,0,0)),3,22).Shape()
        s=self.c.single(BRepAlgoAPI_Cut(self.s,tube).Shape()); s=self.ins(s,self.cap(s,20),3)
        with self.assertRaises(ValueError): recess(self.c,s,self.cap(s,20,196),12)

class Integration(unittest.TestCase):
    def test_toolbar_replacement(self):
        import ast
        from pathlib import Path
        path=Path(__file__).resolve().parents[1]/'freeform_tools_workbench.py'
        tree=ast.parse(path.read_text(encoding='utf-8'))
        commands=next(ast.literal_eval(n.value) for n in ast.walk(tree) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='commands' for t in n.targets))
        self.assertEqual(len(commands),39); self.assertEqual(len(set(commands)),39)
        self.assertIn('FFT3D_Inset',commands); self.assertNotIn('FFT3D_TestWire',commands)
    def test_shortcut(self):
        from test_shortcuts import load,BASE
        from types import SimpleNamespace
        import os
        cls=load('freeform_tools_inset.py','InsetCommand',dict(os=os,common=SimpleNamespace(ICONS=str(BASE/'Resources/icons'))))
        r=cls().GetResources(); self.assertEqual(r['Accel'],'J, I'); self.assertTrue(os.path.isfile(r['Pixmap']))
    def test_signed_factor(self):
        from test_gizmo import function
        from types import SimpleNamespace
        from unittest.mock import Mock
        from pathlib import Path
        # Extract the methods without requiring FreeCAD/Qt.
        import ast
        base=Path(__file__).resolve().parents[1]
        for file,cls in [('freeform_tools_solid_extrude.py','ExtrudePanel'),('freeform_tools_curved_extrude.py','CurvedExtrudePanel')]:
            tree=ast.parse((base/file).read_text()); node=next(n for c in tree.body if isinstance(c,ast.ClassDef) and c.name==cls for n in c.body if isinstance(n,ast.FunctionDef) and n.name=='update_direction')
            env={}; exec(compile(ast.Module(body=ast.parse("from freeform_tools_i18n import text as _fftr, texts as _fflist, add_choices as _ffchoices, choice as _ffchoice").body+[node],type_ignores=[]),file,'exec'),env)
            f=Mock(); obj=SimpleNamespace(distance=Mock(),factor=f); obj.distance.value.return_value=-5
            env['update_direction'](obj); f.setValue.assert_called_once_with(1.); f.setEnabled.assert_called_with(False)
            obj.distance.value.return_value=5; env['update_direction'](obj); f.setEnabled.assert_called_with(True)
