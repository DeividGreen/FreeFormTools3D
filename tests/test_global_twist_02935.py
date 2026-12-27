"""Pure-field and command dispatch regression tests."""
import os,sys,unittest
from types import SimpleNamespace as NS
from unittest.mock import Mock,patch
import numpy as np
from freeform_tools_global_twist_core import GlobalTwistField
from test_shortcuts import load


class Field(unittest.TestCase):
    def test_exact_section_and_inverse(self):
        for axis in ([1,0,0],[0,1,0],[0,0,1],[2,3,4]):
            base=np.array([2.,-3.,5.])
            q=np.random.default_rng(42).normal(size=(5,8,3))*6
            f=GlobalTwistField(base,axis,10,360)
            y=f(q)
            a=f.axis
            np.testing.assert_allclose((y-base)@a,(q-base)@a,atol=1e-12)
            np.testing.assert_allclose(np.linalg.norm(y-base,axis=-1),np.linalg.norm(q-base,axis=-1),atol=1e-12)
            np.testing.assert_allclose(GlobalTwistField(base,axis,10,-360)(y),q,atol=1e-12)
    def test_full_turn_not_identity(self):
        f=GlobalTwistField([0,0,0],[0,0,1],10,360)
        np.testing.assert_allclose(f([[1,0,0],[1,0,5],[1,0,10]]),[[1,0,0],[-1,0,5],[1,0,10]],atol=1e-12)
    def test_reversed_endpoint(self):
        f=GlobalTwistField([0,0,10],[0,0,-1],10,90)
        np.testing.assert_allclose(f([[1,0,0],[1,0,10]]),[[0,-1,0],[1,0,10]],atol=1e-12)
    def test_invalid(self):
        for a,l,ang in [([0,0,0],1,90),([0,0,1],0,90),([1,0,0],4,721),([1,0,0],4,float('nan'))]:
            with self.assertRaises(ValueError):GlobalTwistField([0,0,0],a,l,ang)


class Dispatch(unittest.TestCase):
    def setup_cmd(self,names,legacy_error=True,is_twisted=False):
        self.obj=NS(); self.gui=Mock(); self.gui.Control.activeDialog.return_value=False
        self.gui.Selection.getSelectionEx.return_value=[NS(Object=self.obj,SubElementNames=names)]
        self.common=NS(SESSION=None,ICONS='');self.message=Mock()
        self.legacy=Mock();self.selection=Mock(side_effect=ValueError('not prism') if legacy_error else None,return_value=('legacy',))
        env=dict(os=os,Gui=self.gui,App=NS(ActiveDocument=object()),common=self.common,
                 message=self.message,report=Mock(),TwistPanel=self.legacy,selection=self.selection,
                 is_twisted=lambda o:is_twisted)
        return load('freeform_tools_solid_twist.py','TwistCommand',env)()
    def test_whole_object(self):
        cmd=self.setup_cmd([]); factory=Mock()
        with patch.dict(sys.modules,{'freeform_tools_global_twist':NS(GlobalTwistPanel=factory)}):
            cmd.Activated()
        factory.assert_called_once_with(self.obj);self.selection.assert_not_called();self.message.assert_not_called()
    def test_old_feature_editable(self):
        cmd=self.setup_cmd([],False,True);cmd.Activated()
        self.legacy.assert_called_once_with('legacy');self.message.assert_not_called()
    def test_face_failure(self):
        cmd=self.setup_cmd(['Face2']);new=Mock();old=Mock(side_effect=ValueError('no grid'))
        with patch.dict(sys.modules,{'freeform_tools_global_twist':NS(GlobalTwistPanel=new),
                                     'freeform_tools_local_twist':NS(general_modifier_panel=lambda:old)}):
            cmd.Activated()
        old.assert_called_once_with(self.obj,['Face2'],full=True)
        new.assert_called_once_with(self.obj,'Face2');self.message.assert_not_called()
