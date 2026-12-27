import unittest
import numpy as np
from freeform_tools_mesh_smoothing import LocalSmoother
from freeform_tools_mesh_edit_core import influence
from freeform_tools_mesh_transform_stage import TransformStage
from freeform_tools_mesh_ffd import validate
from test_mesh_contours_0287 import tube


def patch(n=15):
    p=np.array([(i,j,0.) for j in range(n) for i in range(n)],float)
    f=[]
    for j in range(n-1):
        for i in range(n-1):
            a=j*n+i;f.extend(((a,a+1,a+n),(a+1,a+n+1,a+n)))
    return p,np.array(f)


class LocalSmoothing(unittest.TestCase):
    def test_spike_local_and_no_mutation(self):
        p,f=patch();p[112,2]=1.;old=p.copy();w=np.zeros(len(p));w[97:128]=1
        s=LocalSmoother(p,f,False);q=s.smooth(p,w)
        self.assertLess(q[112,2],p[112,2]);np.testing.assert_array_equal(q[w==0],p[w==0]);np.testing.assert_array_equal(p,old)
    def test_planar_interior_stays_planar(self):
        p,f=patch();w=np.zeros(len(p));w[32:193]=1
        q=LocalSmoother(p,f,True).smooth(p,w);np.testing.assert_array_equal(q[:,2],p[:,2])
    def test_crease_protection(self):
        p,f=tube(32);s=LocalSmoother(p,f,True);self.assertGreater(s.protected.sum(),0)
        q=s.smooth(p,np.ones(len(p)));np.testing.assert_array_equal(q[s.protected],p[s.protected]);validate(q,f)
    def test_boundary_protected(self):
        p,f=patch();s=LocalSmoother(p,f,True);self.assertTrue(s.protected[0]);self.assertFalse(s.protected[112]);np.testing.assert_array_equal(s.smooth(p,np.ones(len(p)))[s.protected],p[s.protected])
    def test_auto_low_strain_unchanged(self):
        p,f=patch();w=influence(p,[112],4.);q=p+w[:,None]*[0,0,.001];s=LocalSmoother(p,f,True);np.testing.assert_array_equal(s.regularize(p,q,w),q)
    def test_auto_high_strain_preserves_selection(self):
        p,f=patch();w=influence(p,[112],4.);q=p+w[:,None]*[0,0,8.];s=LocalSmoother(p,f,True);a=s.regularize(p,q,w)
        self.assertGreater(np.count_nonzero(np.any(a!=q,axis=1)),0);np.testing.assert_array_equal(a[(w==0)|(w==1)],q[(w==0)|(w==1)]);np.testing.assert_array_equal(a[s.protected],q[s.protected])
    def test_auto_neutral_and_absolute(self):
        p,f=patch();w=influence(p,[112],4.);stage=TransformStage(p,[112],0,w);s=LocalSmoother(p,f,True)
        def preview(v):return s.regularize(p,stage.preview(v),w)
        a=preview([0,0,8]);preview([0,0,9]);np.testing.assert_array_equal(a,preview([0,0,8]));np.testing.assert_array_equal(preview([0,0,0]),p)
    def test_auto_rigid_translation(self):
        p,f=patch();w=np.ones(len(p));q=p+[2,3,4];np.testing.assert_array_equal(LocalSmoother(p,f,False).regularize(p,q,w),q)
    def test_manual_invalid_parameters(self):
        p,f=patch();s=LocalSmoother(p,f)
        with self.assertRaises(ValueError):s.smooth(p,np.ones(len(p)),.9)
    def test_bounded_preserves_triangle_orientation(self):
        p,f=patch();q=p.copy();q[112]=[0,0,0];s=LocalSmoother(p,f,False);r=s.bounded(p,q)
        n=np.cross(r[f[:,1]]-r[f[:,0]],r[f[:,2]]-r[f[:,0]]);self.assertTrue(np.all(n[:,2]>0))

if __name__=='__main__':unittest.main()

# Exercise actual panel methods with doubles; no FreeCAD/Qt runtime required.
import ast
from types import SimpleNamespace
from unittest.mock import Mock
from test_mesh_live_panel_0285 import BASE, methods, env, Field
import traceback
tr=str
native=Mock();report=Mock();message=Mock()
t=ast.parse((BASE/'freeform_tools_mesh_edit.py').read_text());c=next(n for n in t.body if isinstance(n,ast.ClassDef) and n.name=='MeshEditPanel');c.body=[n for n in c.body if isinstance(n,ast.FunctionDef) and n.name in methods|{'smooth_selection','quality_changed'}]
local_env=dict(env,LocalSmoother=LocalSmoother,validate=validate,verified_native=native,report=report,message=message,traceback=traceback)
exec(compile(ast.Module(body=[c],type_ignores=[]),'smoothingpanel','exec'),local_env)
class SmoothPanel(unittest.TestCase):
    def setUp(self):
        native.reset_mock();native.side_effect=None
        p=self.p=local_env['MeshEditPanel']();p.initial,p.faces=tube(32);p.points=p.initial.copy();p.ids=[0];p.fields=[Field() for _ in range(3)];p.stage=None;p.drag=None;p.cache=None;p.history=[];p.closed=False;p.revision=0;p.syncing_fields=False;p.mode=SimpleNamespace(currentIndex=lambda:0);p.weights=lambda:influence(p.points,p.ids,3.);p.mirror_active=lambda:False;p.side=lambda:1;p.redraw=Mock();p.cancel_area=Mock();p.status=Mock();p.auto_smooth=SimpleNamespace(isChecked=lambda:True);p.proportional=SimpleNamespace(isChecked=lambda:True);p.smooth_protect=SimpleNamespace(isChecked=lambda:False);p.smooth_strength=SimpleNamespace(value=lambda:35.)
        for w in p.fields:w.cb=p.numeric
    def test_auto_numeric_is_absolute_and_undo(self):
        p=self.p;p.fields[0].setValue(2);self.assertIsNotNone(p.stage.smoother);q=p.points.copy();p.fields[0].setValue(3);p.fields[0].setValue(2);np.testing.assert_array_equal(q,p.points);self.assertEqual(len(p.history),1);p.undo();np.testing.assert_array_equal(p.points,p.initial)
    def test_manual_undo_and_validation(self):
        p=self.p;p.smooth_selection();self.assertEqual(len(p.history),1);native.assert_called_once();self.assertFalse(np.array_equal(p.points,p.initial));p.undo();np.testing.assert_array_equal(p.points,p.initial)
    def test_manual_native_rejection_no_commit(self):
        p=self.p;native.side_effect=ValueError('bad mesh');p.smooth_selection();np.testing.assert_array_equal(p.points,p.initial);self.assertEqual(len(p.history),0)
    def test_specular_manual_refused(self):
        p=self.p;p.mirror_active=lambda:True;p.smooth_selection();native.assert_not_called();np.testing.assert_array_equal(p.points,p.initial)
