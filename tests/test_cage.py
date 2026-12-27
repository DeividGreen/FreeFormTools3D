import math,random,unittest
from freeform_tools_cage_math import *
from freeform_tools_math import transform_nodes
from freeform_tools_solid_math import bilinear_value,bilinear_poles
from test_solid import P,L,HAS
from test_curved_extrusion import poly,surface,solid_check

B=bounds_of(P);D=(3,3,3);C=lattice(B,D)

def move(dims,ijk,v):
    p=lattice(B,dims);q=transform_nodes(p,[indices(dims).index(ijk)],delta=v);return offsets(p,q)

class Field(unittest.TestCase):
    def test_grid(self):
        self.assertEqual(len(C),27);self.assertEqual(len(list(links(D))),54);self.assertEqual(C[13],(10,10,10));self.assertEqual(C[14],(10,10,20))
    def test_weights(self):
        for p in P+[(3,9,15),(10,10,10)]:self.assertAlmostEqual(sum(weights(p,B,D)),1.)
    def test_identity(self):
        for p in P+[(4,9,12)]:self.assertEqual(deform(p,B,D,offsets(C,C)),p)
    def test_translation(self):
        delta=offsets(C,transform_nodes(C,range(27),delta=(5,-2,3)))
        self.assertEqual(deform((10,10,10),B,D,delta),(15,8,13));self.assertAlmostEqual(check_field(B,D,delta),1.)
    def test_face_center(self):
        delta=move(D,(1,1,2),(0,0,8));self.assertEqual(deform((10,10,20),B,D,delta),(10,10,22));self.assertEqual([deform(p,B,D,delta) for p in P],P)
        net,du,dv=patch_net(P[4:],B,D,delta);self.assertEqual((du,dv),(2,2));self.assertAlmostEqual(sample_net(net,.5,.5)[2],22.)
    def test_internal_control(self):
        delta=move(D,(1,1,1),(3,4,5));self.assertEqual(deform((10,10,20),B,D,delta),(10,10,20));self.assertGreater(deform((10,10,10),B,D,delta)[2],10)
    def test_fold_rejected(self):
        delta=offsets(C,transform_nodes(C,[i for i,q in enumerate(indices(D)) if q[2]==2],delta=(0,0,-30)))
        with self.assertRaises(ValueError):check_field(B,D,delta)
    def test_general_exact_patch(self):
        rng=random.Random(45)
        for dims in [(2,2,2),(3,3,3),(4,3,2),(4,4,4)]:
            c=lattice(B,dims);delta=[tuple(rng.uniform(-1,1) for _ in range(3)) for p in c]
            for corners in [P[4:],[(1,2,3),(19,5,4),(17,18,16),(2,15,12)]]:
                net,du,dv=patch_net(corners,B,dims,delta);a,b,c,d=corners
                for u,v in [(0,0),(1,1),(.1,.8),(.35,.91),(.5,.5),(.99,.12)]:
                    p=bilinear_value(((a,d),(b,c)),u,v)
                    self.assertLess(math.dist(sample_net(net,u,v),deform(p,B,dims,delta)),1e-8)
    def test_shared_edge_reversed(self):
        delta=move((4,4,4),(1,0,2),(1,3,4));dims=(4,4,4)
        a,_,_=patch_net([P[i] for i in (0,1,5,4)],B,dims,delta);b,_,_=patch_net([P[i] for i in (4,5,6,7)],B,dims,delta)
        for t in (0,.21,.53,.9,1):self.assertLess(math.dist(sample_net(a,t,1),sample_net(b,t,0)),1e-9)
    def test_resolution(self):
        for dims in [(1,3,3),(5,3,3),(3,3)]:
            with self.assertRaises(ValueError):lattice(B,dims)

if HAS:
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace

@unittest.skipUnless(HAS,'OCP not installed')
class Kernel(unittest.TestCase):
    def run_case(self,p,loops,dims,controls):
        b=bounds_of(p);delta=offsets(lattice(b,dims),controls);check_field(b,dims,delta);faces=[]
        for loop in loops:
            net,du,dv=patch_net([p[i] for i in loop],b,dims,delta)
            if is_planar_linear(net,du,dv):faces.append(poly(patch_points(net)))
            else:faces.append(BRepBuilderAPI_MakeFace(surface(net,[0.,1.],[0.,1.],[du+1]*2,[dv+1]*2,du,dv),1e-7).Face())
        return solid_check(self,faces,len(p),len({tuple(sorted((i,j))) for f in loops for i,j in zip(f,f[1:]+f[:1])}))
    def test_bump_cube(self):
        q=transform_nodes(C,[14],delta=(0,0,8));v=self.run_case(P,L,D,q)
        self.assertAlmostEqual(v,8000+400*8/9,delta=.0001)
    def test_translate_layer(self):
        q=transform_nodes(C,[i for i,ijk in enumerate(indices(D)) if ijk[2]==1],delta=(6,0,0));v=self.run_case(P,L,D,q);self.assertAlmostEqual(v,8000,delta=.001)
    def test_rotate_layer(self):
        q=transform_nodes(C,[i for i,ijk in enumerate(indices(D)) if ijk[2]==2],angles=(0,0,40));v=self.run_case(P,L,D,q);self.assertGreater(v,6000)
    def test_scale_layer(self):
        q=transform_nodes(C,[i for i,ijk in enumerate(indices(D)) if ijk[2]==2],factors=(1.3,1.3,1.));v=self.run_case(P,L,D,q);self.assertAlmostEqual(v,8000*(1+2*.3/3+.09/5),delta=.001)
    def test_trapezoid(self):
        p=[(0,0,0),(20,0,0),(17,20,0),(3,20,0),(0,0,20),(20,0,20),(17,20,20),(3,20,20)];q=transform_nodes(C,[14],delta=(0,0,5));v=self.run_case(p,L,D,q);self.assertGreater(v,6800)
    def test_bilinear_source(self):
        p=P[:];p[6]=(20,20,24);b=bounds_of(p);c=lattice(b,D);q=transform_nodes(c,[14],delta=(0,0,3));v=self.run_case(p,L,D,q);self.assertGreater(v,8000)
    def test_four_nodes(self):
        dims=(4,4,4);c=lattice(B,dims);q=transform_nodes(c,[indices(dims).index((1,1,3))],delta=(0,0,5));v=self.run_case(P,L,dims,q);self.assertAlmostEqual(v,8000+400*5/16,delta=.001)

class Integration(unittest.TestCase):
    def test_shortcut(self):
        import os
        from test_shortcuts import load,BASE
        from types import SimpleNamespace
        c=load('freeform_tools_cage.py','CageCommand',dict(os=os,common=SimpleNamespace(ICONS=str(BASE/'Resources/icons'))))
        r=c().GetResources();self.assertEqual(r['Accel'],'J, K');self.assertTrue(os.path.isfile(r['Pixmap']))
    def test_toolbar(self):
        import ast
        from pathlib import Path
        path=Path(__file__).resolve().parents[1]/'freeform_tools_workbench.py'
        tree=ast.parse(path.read_text());commands=next(ast.literal_eval(n.value) for n in ast.walk(tree) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='commands' for t in n.targets));self.assertIn('FFT3D_DeformationCage',commands);self.assertEqual(len(commands),40)

class Interaction(unittest.TestCase):
    def _panel(self):
        from test_shortcuts import load
        from freeform_tools_gizmo_math import AXES
        from unittest.mock import Mock
        import traceback
        cls=load('freeform_tools_cage.py','CagePanel',dict(MovePanel=Mock(),AXES=AXES,axis_parameter=lambda *args:4.,report=Mock(),traceback=traceback))
        p=cls.__new__(cls);p.ids=[14];p.controls=list(C);p.fields=[Mock() for _ in range(3)]
        for w in p.fields:
            w.minimum.return_value=-1e7;w.maximum.return_value=1e7;w.decimals.return_value=4
        p.mode=Mock();p.mode.currentIndex.return_value=0;p.redraw=Mock();p.status=Mock()
        p.syncing_fields=p.closed=p.loading=False;p.stage=None;p.drag=None;p.box_start=None;p.ray=lambda a:((0,0,0),(0,0,1))
        return p
    def test_numeric_moves_selection_only(self):
        p=self._panel()
        for w,v in zip(p.fields,(0,0,8)):w.value.return_value=v
        p.numeric()
        self.assertEqual(p.controls[14],(10,10,28));self.assertEqual(p.controls[:14],C[:14]);self.assertIsNone(p.drag);p.redraw.assert_called_once()
        p.fields[2].value.return_value=9;p.numeric()
        self.assertEqual(p.controls[14],(10,10,29))
    def test_layer_selection(self):
        from test_gizmo import function
        from types import SimpleNamespace as NS
        p=NS(dims=D,layer_axis=NS(currentIndex=lambda:2),layer=NS(value=lambda:3),select=lambda ids:setattr(p,'ids',list(ids)))
        function('freeform_tools_cage.py','select_layer',dict(indices=indices),'CagePanel')(p);self.assertEqual(p.ids,[2,5,8,11,14,17,20,23,26])
    def test_drag_reuses_initial_nodes(self):
        from unittest.mock import Mock
        p=self._panel();p.start_stage();p.drag=dict(mode=0,axis=0,origin=(10,10,20),start=0.,size=10.,points=C,ids=[14])
        cb=Mock();p.motion(cb);p.motion(cb)
        self.assertEqual(p.controls[14],(14,10,20));self.assertEqual(p.controls[:14],C[:14]);self.assertEqual(cb.setHandled.call_count,2)
    def test_source_data_rejects_nonquad_and_higher_degree(self):
        from test_gizmo import function
        from types import SimpleNamespace as NS
        from unittest.mock import Mock
        s=NS(Faces=[1],Vertexes=[NS(Point=p) for p in P]);validate=Mock(return_value=[((0,1,2),None)])
        f=function('freeform_tools_cage_object.py','source_data',dict(xyz=lambda p:p,validate_source=validate,bounds_of=bounds_of))
        with self.assertRaises(ValueError):f(s)
        validate.return_value=[((0,1,2,3),([],[],[],[],[],2,2))]
        with self.assertRaises(ValueError):f(s)
        validate.return_value=[((0,1,2,3),None)];points,faces,b=f(s);self.assertEqual(b,B);self.assertEqual(faces[0][1],P[:4])

@unittest.skipUnless(HAS,'OCP not installed')
class MoreKernel(unittest.TestCase):
    def test_subdivided_cube(self):
        from test_subdivide import planar_layout
        p,c,e=planar_layout([1]);loops=[f for _,_,f in c];q=transform_nodes(C,[14],delta=(0,0,8));v=Kernel().run_case(p,loops,D,q);self.assertAlmostEqual(v,8000+400*8/9,delta=.001)
