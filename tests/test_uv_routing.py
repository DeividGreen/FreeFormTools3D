"""Test the actual command's editor-selection logic without a FreeCAD GUI."""
import ast,sys,unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock,patch

ROOT=Path(__file__).resolve().parents[1]

def function(name,file,env):
    p=ROOT/file
    node=next(n for n in ast.parse(p.read_text(encoding='utf-8')).body if isinstance(n,ast.FunctionDef) and n.name==name)
    exec(compile(ast.Module(body=[node],type_ignores=[]),str(p),'exec'),env)
    return env[name]

class Routing(unittest.TestCase):
    def setUp(self):
        self.general=Mock(name='GeneralPanel');self.curved=Mock(name='CurvedPanel');self.cap=Mock(name='CapPanel');self.solid=Mock(name='SolidPanel');self.selected=Mock(return_value=('source',))
        self.choose=function('choose_solid_panel','freeform_tools_solid.py',dict(SolidPanel=self.solid,selected=self.selected))
        self.modules={'freeform_tools_general_edit':NS(GeneralPanel=self.general),'freeform_tools_curved_edit':NS(CurvedPanel=self.curved),'freeform_tools_cap_panel':NS(CapPanel=self.cap)}
    def test_uv_wins_before_and_after_conversion(self):
        with patch.dict(sys.modules,self.modules):
            for geometry in ('AnalyticBRep','CurvedBRep'):
                for mode in range(3):
                    o=NS(FFT3DUVEditable=True,FFT3DGeometry=geometry)
                    self.assertIs(self.choose([NS(Object=o,SubElementNames=['Face1'])],mode,lambda o:o.FFT3DGeometry=='CurvedBRep'),self.general.return_value)
                    self.general.assert_called_with(o,['Face1'],mode)
            self.curved.assert_not_called();self.solid.assert_not_called();self.cap.assert_not_called()
    def test_marked_failure_not_silently_downgraded(self):
        o=NS(FFT3DUVEditable=True);self.general.side_effect=ValueError('retícula incompatible')
        with patch.dict(sys.modules,self.modules):
            with self.assertRaisesRegex(ValueError,'retícula incompatible'):self.choose([NS(Object=o,SubElementNames=['Face1'])],0,lambda _:True)
        self.curved.assert_not_called();self.cap.assert_not_called();self.solid.assert_not_called()
    def test_specialized_editors_still_available(self):
        with patch.dict(sys.modules,self.modules):
            o=NS(FFT3DUVEditable=False)
            self.assertIs(self.choose([NS(Object=o,SubElementNames=['Face1'])],2,lambda _:True),self.curved.return_value)
            self.curved.return_value.tabs.setCurrentIndex.assert_called_with(2)
            self.assertIs(self.choose([NS(Object=o,SubElementNames=['Face1'])],1,lambda _:False),self.solid.return_value)
            self.solid.return_value.tabs.setCurrentIndex.assert_called_with(1)
    def test_unmarked_fallback(self):
        o=NS();self.solid.side_effect=ValueError('not polygonal')
        with patch.dict(sys.modules,self.modules):
            self.assertIs(self.choose([NS(Object=o,SubElementNames=['Edge1'])],0,lambda _:False),self.general.return_value)
    def test_mixed_selection_rejected(self):
        with patch.dict(sys.modules,self.modules):
            with self.assertRaises(ValueError):self.choose([NS(Object=NS(FFT3DUVEditable=True),SubElementNames=['Face1']),NS(Object=NS(FFT3DUVEditable=False),SubElementNames=['Face1'])],0,lambda _:True)
        self.general.assert_not_called()

class Planarity(unittest.TestCase):
    def test_all_poles_not_only_corners(self):
        check=function('coplanar_poles','freeform_tools_cap_object.py',{})
        p=[(x,y,3*x-2*y+4) for x in range(4) for y in range(4)]
        self.assertTrue(check(p))
        p[5]=(1,1,6)
        self.assertFalse(check(p))
    def test_degenerate_or_nonfinite(self):
        check=function('coplanar_poles','freeform_tools_cap_object.py',{})
        self.assertFalse(check([(0,0,0),(1,0,0),(2,0,0)]))
        self.assertFalse(check([(0,0,0),(1,0,0),(0,1,float('nan'))]))
