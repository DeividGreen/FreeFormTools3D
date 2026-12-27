"""Reproducible CAD-only bend tests under native FreeCAD."""
import os,sys,types,time,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
if os.path.isdir('/usr/lib/freecad-python3/lib'):sys.path.insert(0,'/usr/lib/freecad-python3/lib')
import FreeCAD as App,Part,numpy as np
gui=types.ModuleType('FreeCADGui');gui.addCommand=lambda *a:None;sys.modules['FreeCADGui']=gui
sys.modules['freeform_tools_commands']=types.ModuleType('freeform_tools_commands')
from freeform_tools_bend_core import BendField,build_bend
from freeform_tools_global_twist_core import frame
from freeform_tools_organic_policy import validate_basic,boundary_euler,bop
V=App.Vector
box=Part.makeBox(10,8,50)
def check(name,s,axis,angle,direction):
    t=time.monotonic();sig=s.exportBrepToString()
    field=BendField(*frame(s,axis),angle,direction);r,info=build_bend(s,field)
    validate_basic(r);assert boundary_euler(s)==boundary_euler(r)
    assert sig==s.exportBrepToString()
    with tempfile.TemporaryDirectory() as d:
        path=os.path.join(d,'solid.brep');r.exportBrep(path);q=Part.Shape();q.read(path);validate_basic(q);bop(q)
    print('PASS',name,len(s.Faces),'->',len(r.Faces),'sampled error',info['error'],'volume change',info['volume_error_percent'],'expected deviation',info['expected_volume_error_percent'],'warnings',info['warnings'],'seconds',round(time.monotonic()-t,2),flush=True)
    return r
r=check('box',box,(0,0,1),60,(1,0,0))
check('successive',r,(0,0,1),-20,(0,1,0))
check('tube',Part.makeCylinder(8,50).cut(Part.makeCylinder(5,50)),(0,0,1),-45,(1,0,0))
check('eccentric hole',Part.makeBox(14,12,50).cut(Part.makeCylinder(2,50,V(10,6,0))),(0,0,1),60,(1,0,0))
s=Part.makeBox(50,10,8,V(20,30,40));check('placed X axis oblique direction',s,(1,0,0),45,(0,1,1))
assert build_bend(box,BendField(*frame(box,(0,0,1)),0,(1,0,0)))[0] is box
try:build_bend(box,BendField(*frame(box,(1,0,0)),180,(0,0,1)))
except ValueError as exc:assert 'pliega' in str(exc)
else:raise AssertionError('fold not rejected')
print('PASS identity and local collapse rejection',flush=True)
