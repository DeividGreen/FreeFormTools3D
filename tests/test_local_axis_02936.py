"""Local field invariants and selection routing."""
import unittest,os,sys
import numpy as np
from unittest.mock import Mock,patch
from types import SimpleNamespace as NS
from freeform_tools_local_axis_core import LocalAxisField
from test_shortcuts import load


class Field(unittest.TestCase):
    def test_transition(self):
        f=LocalAxisField([0,0,0],[0,0,1],10,90,.2,.8)
        q=np.array([[2,0,z] for z in [-1,0,2,5,8,10,12]])
        y=f(q)
        np.testing.assert_allclose(y[:3],q[:3],atol=1e-12)
        np.testing.assert_allclose(y[3],[np.sqrt(2),np.sqrt(2),5],atol=1e-12)
        np.testing.assert_allclose(y[4:,:2],[[0,2]]*3,atol=1e-12)
    def test_peak(self):
        f=LocalAxisField([0,0,0],[0,0,1],10,90,.2,.8,True)
        q=np.array([[2,0,z] for z in [0,2,5,8,10]])
        y=f(q);np.testing.assert_allclose(y[[0,1,3,4]],q[[0,1,3,4]],atol=1e-12)
        np.testing.assert_allclose(y[2],[0,2,5],atol=1e-12)
    def test_inverse_and_sections(self):
        for peak in (False,True):
            q=np.random.default_rng(42).normal(size=(5,8,3))*10
            args=([1,2,3],[2,-3,4],10)
            f=LocalAxisField(*args,360,.1,.9,peak)
            y=f(q);g=LocalAxisField(*args,-360,.1,.9,peak)
            np.testing.assert_allclose(g(y),q,atol=1e-11)
            np.testing.assert_allclose((y-f.base)@f.axis,(q-f.base)@f.axis,atol=1e-11)
            np.testing.assert_allclose(np.linalg.norm(y-f.base,axis=-1),np.linalg.norm(q-f.base,axis=-1),atol=1e-11)
    def test_smooth_join(self):
        for peak in (False,True):
            f=LocalAxisField([0,0,0],[0,0,1],10,90,.2,.8,peak)
            for z in [2,8]+([5] if peak else []):
                w=f.weight([[1,0,z-1e-4],[1,0,z],[1,0,z+1e-4]])
                self.assertLess(abs(w[2]-w[0]),1e-9)
                self.assertLess(abs(w[2]-2*w[1]+w[0]),1e-9)
    def test_invalid(self):
        for a,b in [(0,0),(.9,.2),(-.1,.8),(.2,1.1),(float('nan'),1)]:
            with self.assertRaises(ValueError):LocalAxisField([0,0,0],[0,0,1],10,30,a,b)
class Dispatch(unittest.TestCase):
    def test_whole_and_legacy(self):
        gui=Mock();gui.Control.activeDialog.return_value=False;obj=NS();common=NS(SESSION=None,ICONS='')
        new=Mock();legacy=Mock();curved=Mock();msg=Mock()
        env=dict(os=os,Gui=gui,App=NS(ActiveDocument=object()),common=common,message=msg,report=Mock(),
                 LocalPanel=legacy,selection=lambda:('legacy',),is_local=lambda o:getattr(o,'local',False),
                 general_modifier_panel=lambda:Mock())
        cmd=load('freeform_tools_local_twist.py','LocalCommand',env)()
        modules={'freeform_tools_curved_object':NS(is_curved_family=lambda o:getattr(o,'curved',False)),
                 'freeform_tools_curved_twist_object':NS(is_curved_twist=lambda o:getattr(o,'curved',False)),
                 'freeform_tools_curved_twist':NS(CurvedLocalPanel=curved),
                 'freeform_tools_local_axis':NS(LocalAxisPanel=new)}
        with patch.dict(sys.modules,modules):
            gui.Selection.getSelectionEx.return_value=[NS(Object=obj,SubElementNames=[])]
            cmd.Activated();new.assert_called_once_with(obj)
            obj.local=True;cmd.Activated();legacy.assert_called_once_with('legacy')
            obj.local=False;obj.curved=True;cmd.Activated();curved.assert_called_once_with(obj,None)
            msg.assert_not_called()
