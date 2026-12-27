import ast,unittest
from types import SimpleNamespace
from unittest.mock import Mock
import numpy as np
from freeform_tools_mesh_brush import BrushStroke,stroke_weights
from freeform_tools_mesh_smoothing import LocalSmoother
from test_mesh_smoothing_02811 import patch
from test_mesh_live_panel_0285 import BASE,env,methods
from test_mesh_contours_0287 import tube
from freeform_tools_mesh_ffd import validate
import traceback

class Brush(unittest.TestCase):
    def test_swept_radial_weights(self):
        s=np.array([[0,0],[5,0],[10,0],[5,1],[5,2],[5,3]],float)
        w=stroke_weights(s,[0,0],[10,0],2.)
        np.testing.assert_allclose(w,[1,1,1,.5,0,0])
    def test_visibility_filter(self):
        p=np.array([[0,0],[0,0],[1,0]],float)
        v=SimpleNamespace(visible=lambda ids:ids[ids!=1]);w=stroke_weights(p,[0,0],[0,0],2,v)
        self.assertEqual(w[1],0);self.assertEqual(w[0],1)
    def test_strength_100_and_locality(self):
        p,f=patch();p[112,2]=1.;w=stroke_weights(p[:,:2],[7,7],[7,7],4)
        weak=BrushStroke(p,f,p[:,:2],None,4,.1,False);strong=BrushStroke(p,f,p[:,:2],None,4,1,False)
        weak.move([7,7]);strong.move([7,7]);self.assertLess(strong.points[112,2],weak.points[112,2]);np.testing.assert_array_equal(strong.points[w==0],p[w==0]);np.testing.assert_array_equal(strong.initial,p)
    def test_repeated_stroke_and_release(self):
        p,f=patch();p[112,2]=1.;b=BrushStroke(p,f,p[:,:2],None,4,1,False);self.assertTrue(b.move([7,7]));q=b.points.copy();self.assertFalse(b.move([7,7],True));np.testing.assert_array_equal(q,b.points);b.move([8,7],True);self.assertFalse(np.array_equal(q,b.points))
    def test_protect(self):
        p,f=tube(32);s=LocalSmoother(p,f,True);b=BrushStroke(p,f,p[:,:2],None,100,1,True);b.move([0,0]);np.testing.assert_array_equal(b.points[s.protected],p[s.protected]);validate(b.points,f)
    def test_local_matches_global(self):
        p,f=patch();p[112,2]=1.;w=stroke_weights(p[:,:2],[7,7],[8,7],4);s=LocalSmoother(p,f,False)
        np.testing.assert_allclose(s.smooth_local(p,w,.5,5),s.smooth(p,w,.5,5),rtol=0,atol=1e-12)
    def test_real_visibility_two_layers(self):
        from freeform_tools_mesh_selection import Visibility
        p,f=patch(8);p[27,2]=.3;back=p+[0,0,2];pts=np.vstack((p,back));faces=np.vstack((f,f+len(p)));v=Visibility(pts,faces);b=BrushStroke(pts,faces,pts[:,:2],v,3,1,False);b.move(p[27,:2]);self.assertTrue(np.any(b.points[:len(p)]!=p));np.testing.assert_array_equal(b.points[len(p):],back)
    def test_auto_binary_neighborhood(self):
        p,f=patch();w=np.zeros(len(p));w[112]=1;q=p+w[:,None]*[0,0,4];s=LocalSmoother(p,f,False);a=s.regularize(p,q,w,1,expand_binary=True);np.testing.assert_array_equal(a[112],q[112]);self.assertTrue(np.any(a!=q));front=w==1
        for _ in range(2):
            prev=front.copy();front[s.dst[prev[s.src]]]=True
        np.testing.assert_array_equal(a[~front],q[~front])
    def test_auto_strength(self):
        p,f=patch();w=np.zeros(len(p));w[112]=1;q=p+w[:,None]*[0,0,4];s=LocalSmoother(p,f,False);a=s.regularize(p,q,w,.1,expand_binary=True);b=s.regularize(p,q,w,1,expand_binary=True);self.assertGreater(np.linalg.norm(b-q),np.linalg.norm(a-q))

# Actual panel finish/rollback logic with native validator double.
local=dict(env,BrushStroke=BrushStroke,LocalSmoother=LocalSmoother,validate=validate,verified_native=Mock(),report=Mock(),traceback=traceback)
t=ast.parse((BASE/'freeform_tools_mesh_edit.py').read_text());c=next(n for n in t.body if isinstance(n,ast.ClassDef) and n.name=='MeshEditPanel');c.body=[n for n in c.body if isinstance(n,ast.FunctionDef) and n.name in {'finish_smooth_brush','remember','changed','undo','end_stage','sync_fields'}];exec(compile(ast.Module(body=[c],type_ignores=[]),'brushpanel','exec'),local)
class BrushPanel(unittest.TestCase):
    def setUp(self):
        p=self.p=local['MeshEditPanel']();a,f=tube(32);p.initial=a.copy();p.faces=f;p.points=a.copy();p.brush_stroke=BrushStroke(a,f,a[:,:2],None,100,.5,False);p.brush_stroke.move([0,0]);p.points=p.brush_stroke.points;p.history=[];p.revision=0;p.status=Mock();p.redraw=Mock();p.draw_box=Mock();p.cancel_area=Mock();p.mode=SimpleNamespace(currentIndex=lambda:0);p.box_start=([0,0],False);p.stroke=[];local['verified_native'].reset_mock();local['verified_native'].side_effect=None
    def test_one_history_entry(self):
        self.p.finish_smooth_brush([1,0]);self.assertEqual(len(self.p.history),1);self.assertIsNone(self.p.brush_stroke);self.p.undo();np.testing.assert_array_equal(self.p.points,self.p.initial)
    def test_invalid_rolls_back(self):
        local['verified_native'].side_effect=ValueError('bad mesh');self.p.finish_smooth_brush([1,0]);self.assertEqual(len(self.p.history),0);np.testing.assert_array_equal(self.p.points,self.p.initial)
