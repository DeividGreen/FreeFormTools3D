"""Total Bend recovery on independent synthetic geometry.

Forced exceptions verify that recovery actually runs, not that every
naturally failing OCC trim can be repaired.
"""
import os,sys,types,time
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
if os.path.isdir('/usr/lib/freecad-python3/lib'):sys.path.insert(0,'/usr/lib/freecad-python3/lib')
import FreeCAD as App,Part,numpy as np
gui=types.ModuleType('FreeCADGui');gui.addCommand=lambda *a:None;sys.modules['FreeCADGui']=gui
sys.modules['freeform_tools_commands']=types.ModuleType('freeform_tools_commands')
from freeform_tools_bend_core import BendField,build_bend
from freeform_tools_global_twist_core import frame,build_global_twist,GlobalTwistField
from freeform_tools_organic_policy import validate_basic,boundary_euler,bop
from freeform_tools_organic_surface import fitted_face
from freeform_tools_bend_recovery import _rectangular_fit
V=App.Vector

def check(s,angle=35):
    t=time.monotonic();sig=s.exportBrepToString()
    r,info=build_bend(s,BendField(*frame(s,[0,0,1]),angle,[1,0,0]))
    validate_basic(r);bop(r);assert boundary_euler(s)==boundary_euler(r)
    assert sig==s.exportBrepToString()
    print('PASS',len(s.Faces),'->',len(r.Faces),'seconds',round(time.monotonic()-t,2),info,flush=True)
    return r,info

def synthetic():
    # Revolved spline with curved support; all supports converted to NURBS.
    c=Part.BSplineCurve()
    c.interpolate([V(8,0,0),V(10,0,10),V(12,0,23),V(8,0,36),V(6,0,48)])
    w=Part.Wire([c.toShape(),Part.makeLine(V(6,0,48),V(0,0,48)),Part.makeLine(V(0,0,48),V(0,0,0)),Part.makeLine(V(0,0,0),V(8,0,0))])
    return Part.Face(w).revolve(V(),V(0,0,1),360).toNurbs()

mode=sys.argv[1]
if mode=='spline':
    check(synthetic())
elif mode=='trim':
    # Off-axis bore entering the side of a curved spline support.
    s=synthetic().cut(Part.makeCylinder(3,30,V(-15,0,24),V(1,0,0)))
    validate_basic(s);check(s,25)
elif mode=='holed':
    s=Part.makeBox(12,10,40).cut(Part.makeCylinder(2.5,20,V(-4,5,21),V(1,0,0))).toNurbs()
    validate_basic(s);check(s,30)
elif mode=='rect':
    s=Part.makeBox(8,10,40).toNurbs()
    def fail(p,*args):
        if p.Area>300:raise ValueError('simulated BRep_API failure')
        return fitted_face(p,*args)
    with patch('freeform_tools_organic_surface.fitted_face',side_effect=fail):
        r,i=check(s);assert any('rectangular' in w for w in i['warnings']),i
elif mode=='multipatch':
    s=synthetic()
    def fail(p,*args):
        if p.Area>450:raise ValueError('simulated BRep_API failure on spline domain')
        return fitted_face(p,*args)
    def fail_rect(cad,p,*args):
        if p.Area>450:raise ValueError('simulated full rectangle failure')
        return _rectangular_fit(cad,p,*args)
    with patch('freeform_tools_organic_surface.fitted_face',side_effect=fail),patch('freeform_tools_bend_recovery._rectangular_fit',side_effect=fail_rect):
        r,i=check(s);assert any('multipatch' in w for w in i['warnings']),i
elif mode=='sewing':
    s=Part.makeBox(8,10,40)
    with patch('freeform_tools_organic_surface.sew_adaptive',side_effect=ValueError('forced initial sew failure')),patch('freeform_tools_organic_surface.guarded_sew',side_effect=ValueError('forced strict edge correspondence failure')):
        r,i=check(s)
        assert i['sew_method']=='bend-recovery',i
elif mode=='twist':
    s=Part.makeBox(8,10,40)
    with patch('freeform_tools_bend_recovery.fit_central_face',side_effect=AssertionError('Bend recovery called by twist')):
        r,i=build_global_twist(s,GlobalTwistField(*frame(s,[0,0,1]),25))
        validate_basic(r);bop(r)
        print('PASS original twist route',i,flush=True)
else:raise ValueError(mode)
