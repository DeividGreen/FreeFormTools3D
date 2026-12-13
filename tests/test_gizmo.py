import ast, math, unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
from freeform_tools_gizmo_math import (euler_axis,ring_points,ring_hit,plane_intersection,radial,signed_increment,scale_factor,snap,tangent_handle,handle_setting,AXES)
from freeform_tools_math import transform_nodes,axis_parameter
from freeform_tools_profile_math import dot,sub,norm
from freeform_tools_sweep_frames import rotate
from freeform_tools_pole_tangent_math import adjust_poles,endpoint_data
from freeform_tools_interpolation_math import MODES,prepare

BASE=Path(__file__).resolve().parents[1]

def function(file,name,env,cls=None):
    tree=ast.parse((BASE/file).read_text()); nodes=tree.body
    if cls: nodes=next(n for n in nodes if isinstance(n,ast.ClassDef) and n.name==cls).body
    node=next(n for n in nodes if isinstance(n,ast.FunctionDef) and n.name==name)
    exec(compile(ast.Module(body=ast.parse("from freeform_tools_i18n import text as _fftr, texts as _fflist, add_choices as _ffchoices, choice as _ffchoice").body+[node],type_ignores=[]),file,'exec'),env)
    return env[name]

class GeometryTests(unittest.TestCase):
    def assertVec(self,a,b):
        for x,y in zip(a,b): self.assertAlmostEqual(x,y,places=8)
    def test_ring_plane_radius(self):
        c=(3,-4,8); axis=(1,0,0); pts=ring_points(c,axis,15)
        self.assertEqual(len(pts),73); self.assertVec(pts[0],pts[-1])
        for p in pts: self.assertAlmostEqual(dot(sub(p,c),axis),0); self.assertAlmostEqual(norm(sub(p,c)),15)
    def test_ring_hit(self):
        self.assertAlmostEqual(ring_hit((4,2),[(0,0),(8,0)]),2)
        self.assertAlmostEqual(ring_hit((9,0),[(0,0),(8,0)]),1)
    def test_plane_intersection(self): self.assertVec(plane_intersection((1,2,-5),(1,2,5),(0,0,3),(0,0,1)),(1,2,3))
    def test_parallel_rejected(self): self.assertIsNone(plane_intersection((1,2,3),(5,2,3),(0,0,0),(0,0,1)))
    def test_radial(self): self.assertVec(radial((4,3,-4),(4,3,4),(1,3,0),(0,0,1)),(1,0,0))
    def test_radial_center_rejected(self): self.assertIsNone(radial((0,0,-1),(0,0,1),(0,0,0),(0,0,1)))
    def test_signed_angles(self):
        self.assertAlmostEqual(signed_increment((1,0,0),(0,1,0),(0,0,1)),90)
        self.assertAlmostEqual(signed_increment((1,0,0),(0,-1,0),(0,0,1)),-90)
    def test_cross_branch(self):
        a=lambda d:(math.cos(math.radians(d)),math.sin(math.radians(d)),0)
        self.assertAlmostEqual(signed_increment(a(179),a(-179),(0,0,1)),2)
    def test_euler_parameter_axis(self):
        p=[(-1,-2,-3),(1,2,3)]; angles=(20,30,40); q=transform_nodes(p,[0,1],angles=angles)[1]
        for i in range(3):
            v=list(angles); v[i]+=23; expected=transform_nodes(p,[0,1],angles=tuple(v))[1]
            self.assertVec(rotate(q,euler_axis(i,angles),math.radians(23)),expected)
    def test_scale_axes_rotated(self): self.assertVec(euler_axis(0,(0,0,90),True),(0,1,0))
    def test_scale_factor(self):
        self.assertAlmostEqual(scale_factor(2,5,10),3); self.assertAlmostEqual(scale_factor(2,-5,10),1)
        self.assertEqual(scale_factor(2,-20,10),.001); self.assertEqual(scale_factor(1000,20,10),1000)
    def test_snap(self): self.assertAlmostEqual(snap(23,5),25); self.assertAlmostEqual(snap(-.27,.1),-.3)
    def test_tangent_round_trip(self):
        for end in (False,True):
            p=tangent_handle((3,4,5),(0,2,0),10,end); u,L=handle_setting((3,4,5),p,end)
            self.assertVec(u,(0,1,0)); self.assertAlmostEqual(L,10)
    def test_end_sign(self): self.assertEqual(tangent_handle((100,0,0),(1,0,0),20,True),(80,0,0))
    def test_zero_handle_rejected(self):
        with self.assertRaises(ValueError): handle_setting((1,2,3),(1,2,3))
    def test_poles_from_handles(self):
        p=[(0,0,0),(10,10,0),(50,20,0),(80,20,0),(100,0,0)]
        q=adjust_poles(p,handle_setting(p[0],(20,0,0)),handle_setting(p[-1],(75,0,0),True))
        self.assertEqual(q,[p[0],(20,0,0),p[2],(75,0,0),p[-1]])
    def test_shared_pole(self):
        p=[(0,0,0),(10,10,0),(50,0,0)]; q=adjust_poles(p,handle_setting(p[0],(20,0,0)))
        self.assertEqual(tangent_handle(q[-1],*endpoint_data(q)[1],True),q[1])
    def test_interpolated_direction_only(self):
        p=[(0,0,0),(10,10,0),(50,0,0)]; u,_=handle_setting(p[-1],(30,0,0),True)
        pts,vs,flags=prepare(p,MODES[0],MODES[2],end=u)
        self.assertEqual(pts,p); self.assertEqual(flags,[False,False,True]); self.assertVec(vs[-1],(1,0,0))

class DragDispatchTests(unittest.TestCase):
    def panel(self,d,uniform=False,stepped=False,step=5):
        return SimpleNamespace(drag=d,angle_fields=['X','Y','Z'],scale_fields=['sx','sy','sz'],step=SimpleNamespace(value=lambda:step),snap=SimpleNamespace(isChecked=lambda:stepped),uniform=SimpleNamespace(isChecked=lambda:uniform),write_field=Mock(),transform_changed=Mock())
    def drag(self,d,ray,**kwargs):
        p=self.panel(d,**kwargs); cb=Mock(); f=function('freeform_tools_gizmo.py','motion',dict(ray=lambda *_:ray,radial=radial,signed_increment=signed_increment,snap=snap,axis_parameter=axis_parameter,scale_factor=scale_factor))
        f(p,cb); cb.setHandled.assert_called_once(); p.transform_changed.assert_called_once(); self.assertIs(p.drag,d); return p.write_field.call_args.args
    def test_rotation_dispatch(self):
        d=dict(mode=1,i=2,axis=(0,0,1),origin=(0,0,0),previous=(1,0,0),total=0.,initial=10.,length=10.)
        self.assertEqual(self.drag(d,((0,1,-1),(0,1,1))),('Z',100.))
    def test_rotation_accumulation(self):
        d=dict(mode=1,i=2,axis=(0,0,1),origin=(0,0,0),previous=(0,1,0),total=90.,initial=10.,length=10.)
        self.assertEqual(self.drag(d,((-1,0,-1),(-1,0,1))),('Z',190.))
    def test_scale_axis(self):
        d=dict(mode=2,i=1,axis=(0,1,0),origin=(0,0,0),previous=10.,total=0.,initial=1.,length=10.)
        self.assertEqual(self.drag(d,((0,15,-1),(0,15,1))),('sy',1.5))
    def test_scale_uniform(self):
        d=dict(mode=2,i=1,axis=(0,1,0),origin=(0,0,0),previous=10.,total=0.,initial=1.,length=10.)
        self.assertEqual(self.drag(d,((0,15,-1),(0,15,1)),uniform=True),('sx',1.5))
    def test_scale_snap(self):
        d=dict(mode=2,i=1,axis=(0,1,0),origin=(0,0,0),previous=10.,total=0.,initial=1.,length=10.)
        field,value=self.drag(d,((0,14.4,-1),(0,14.4,1)),stepped=True,step=.1); self.assertEqual(field,'sy'); self.assertAlmostEqual(value,1.4)

class KernelTests(unittest.TestCase):
    def test_pole_drag_kernel(self):
        import test_pole_tangents as existing
        if not existing.HAS_OCC: self.skipTest('OCP not installed')
        p=existing.P; a=handle_setting(p[0],(20,0,0)); b=handle_setting(p[-1],(80,10,20),True)
        existing.KernelTests().run_case(p,3,a,b)
    def test_interpolated_drag_kernel(self):
        import test_interpolation as existing
        if not existing.HAS_OCC: self.skipTest('OCP not installed')
        p=existing.P; u,_=handle_setting(p[-1],(100,0,0),True)
        existing.KernelTests().run_case(p,MODES[0],MODES[2],e=u)
